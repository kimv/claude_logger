"""Which file a finished tool call read, what it cost, and the row that says so.

claude_hook.py already recognises a read: every Read, Grep or Glob call is one,
and a Bash call is one when its command looks like it printed a file rather
than changed it. That recognition lives here, next to the other half of the
same knowledge — *which* file was read — because the two are the same question
asked at different depths, and splitting them across modules is how they drift
apart.

Getting the file out of the call is exact for Read, Grep and Glob, which name
it in a field. Bash is a heuristic: the command is tokenised the way a shell
would tokenise it, the first word identifying a read is found, and the first
argument after it that is a real file on disk is the answer. Everything about
that is deliberately cautious. A flag is skipped, a segment ends at the first
pipe, semicolon or ampersand so one command's arguments never answer for
another's, and a token naming nothing on disk is passed over rather than
recorded as a file that does not exist. When no argument survives, the read is
recorded with no file rather than with a guess — a Grep across a whole
directory really did not read one file, and saying so is more useful than
naming the directory as though it were.

The cost is vault_doctor/token_estimate.py's estimate, per model, from the
file's character count — the same figure that script reports for a note, so a
read logged here and a note costed there are the same number. Two caveats are
worth knowing when reading these rows:

  * It is the whole file. Claude Code's Read tool truncates a long file, and a
    line-ranged sed reads part of one, so for either the estimate is the file's
    full cost rather than what actually entered the context. It is an upper
    bound, and the right one to budget against.
  * It is characters divided by a constant, not a tokeniser. See
    [[Tokens estimated per character]].

Either estimate is NULL when no file could be measured, which covers a Glob
that read no contents, a Grep over a directory, a Bash command this could not
pick a file out of, and a file that would not open as text. NULL is "not
measured" and never "measured as nothing".

The import of token_estimate is guarded rather than plain. Nothing in a hook
may disrupt a session, and a bare import failure here would break every hook
this module is reached from, not just the estimate — so a vault_doctor that
cannot be imported costs the two token columns and nothing else.

The row goes to the `file_reads` table, carrying the session id and the agent
id of whoever made the call, so a read traces back to the exact agent — main
thread or a subagent at any depth — without a lookup. The `logs` row for the
same read is still written, by claude_hook: that one is part of the shape of
the session, this one is the measurement.

It carries the parent agent id too, resolved the same way the log line's is.
Two ids say which agent read; the third is what lets those agents be arranged
into a tree — which is what `session_panel.py` draws, off `file_reads` alone
and without joining to `logs`. It is resolved here rather than passed in from
claude_hook, which worked it out moments earlier for the log row: this function
is written to stand on its own, and `agent_ids.observe()` has already run by
the time either call is made, so the two cannot disagree about what the lineage
map says. The cost is one more open of an append-only file the hook has already
opened once.
"""

import os
import re
import shlex
import sys

_HOOK_DIR = os.path.dirname(os.path.abspath(__file__))
_LOGGER_DIR = os.path.dirname(_HOOK_DIR)
_PROJECT_DIR = os.path.dirname(_LOGGER_DIR)
for _directory in (_LOGGER_DIR, _PROJECT_DIR):
    if _directory not in sys.path:
        sys.path.insert(0, _directory)

import agent_ids  # noqa: E402
import file_read_store  # noqa: E402
import time_utils  # noqa: E402

try:
    from vault_doctor import token_estimate
except Exception:  # pragma: no cover - a vault_doctor that is not importable
    token_estimate = None

_SESSION_ID_FIELD = "session_id"
_TOOL_NAME_FIELD = "tool_name"
_TOOL_INPUT_FIELD = "tool_input"
_CWD_FIELD = "cwd"
_PROJECT_DIR_ENV = "CLAUDE_PROJECT_DIR"

_BASH_TOOL_NAME = "Bash"
_COMMAND_KEY = "command"

# Where a tool that names its file names it, most specific first. Read carries
# file_path; Grep and Glob carry path, which is as often a directory as a file
# and is recorded either way — what it estimates to is the estimate's problem.
_PATH_KEYS = ("file_path", "path")

# The first word of a Bash command that identifies it as a read rather than a
# write: cat, grep and their kin print a file's contents without changing it,
# which is the same thing Read, Grep and Glob do directly. This is a
# heuristic, not a parse of the shell — a command with side effects earlier in
# a pipeline still reads what it reads and is still logged, and a read hidden
# inside another program is invisible to it, the same way it would be
# invisible to a person skimming the command. It is deliberately narrow:
# mislabelling a write as a read would be worse than missing a read this
# cannot see.
READ_LIKE_BASH_COMMANDS = frozenset({
    "cat", "head", "tail", "less", "more", "grep", "egrep", "fgrep", "rg",
    "ag", "sed", "awk", "wc", "strings", "xxd", "hexdump", "od", "file",
})

# Where one command in a shell line ends and the next begins. A read's
# arguments are the tokens between its own word and the first of these, so a
# pattern given to the second command in a pipeline is never mistaken for
# something the first one read.
_COMMAND_SEPARATORS = frozenset({
    "|", "||", "&", "&&", ";", ";;", "(", ")", "<", ">", ">>", "<<",
})

# The cheap tokeniser used when the shell lexer refuses the command outright,
# which an unbalanced quote will do. It splits on whitespace and on the
# separators above, which is enough for the first read-like word and its
# arguments and no more.
_ROUGH_TOKEN_SPLIT = re.compile(r"[\s|;&()<>]+")

# Past this, the file is not read to count its characters. A read of this size
# is not the ordinary case this measures, and opening it inside a hook that
# shares a ten second budget with the session is a worse outcome than the NULL
# it gets instead.
_MEASURABLE_BYTES_LIMIT = 8 * 1024 * 1024


def is_read_like_bash(tool_input):
    """Whether a Bash call's command looks like it read a file.

    claude_hook asks this to decide whether a finished Bash call is a read at
    all. It is the same set of words this module later searches for arguments,
    which is why both live here.
    """
    return _first_read_like_index(_tokens(tool_input.get(_COMMAND_KEY))) >= 0


def record(payload, config):
    """One finished read, as a row in `file_reads`. Returns whether it landed.

    Called by claude_hook for the events it has already decided are reads, so
    the tool name is not re-checked here.

    Everything is caught. This runs after the read's own log line is already
    written, and a measurement that could not be taken must not cost the line
    that says the read happened — a path holding a null byte would stop
    os.path.isfile, and there is no version of that worth a broken hook.
    """
    try:
        named_path, path_on_disk = resolve_paths(payload)
        sonnet_tokens, opus_tokens = estimate_tokens(path_on_disk)
        return file_read_store.append(
            config.db_path,
            read_at=time_utils.current_iso(),
            session_id=payload.get(_SESSION_ID_FIELD),
            agent_id=agent_ids.resolve_agent_id(payload),
            parent_agent_id=agent_ids.resolve_parent_agent_id(
                payload, config.lineage_root_path),
            tool_name=payload.get(_TOOL_NAME_FIELD),
            file_path=named_path,
            sonnet_tokens=sonnet_tokens,
            opus_tokens=opus_tokens)
    except Exception:
        return False


def resolve_paths(payload):
    """(the path the call named, the file on disk it resolves to).

    The two are separate because they are wanted for separate things. The named
    path is what the row stores and what a person reads back — a relative path,
    as the call wrote it. The path on disk is what the estimate measures, and
    is None whenever the named one is not a readable regular file, which a
    directory handed to Grep or Glob is not.

    Both are None when the call named nothing this could find.
    """
    tool_input = _tool_input(payload)
    if payload.get(_TOOL_NAME_FIELD) == _BASH_TOOL_NAME:
        return _bash_paths(tool_input, payload)
    named = _first_named_path(tool_input)
    if named is None:
        return None, None
    return named, _on_disk(named, payload)


def estimate_tokens(path_on_disk):
    """(sonnet tokens, opus tokens) for a file, or (None, None) if unmeasured.

    Both are None together: an estimate this could not make says nothing about
    either model, and a half-filled row would read as though one of them had
    been measured.
    """
    if token_estimate is None or not path_on_disk:
        return None, None
    try:
        if os.path.getsize(path_on_disk) > _MEASURABLE_BYTES_LIMIT:
            return None, None
        estimate = token_estimate.estimate(
            token_estimate.characters(path_on_disk))
        return estimate["sonn"], estimate["opus"]
    except Exception:
        return None, None


def _tool_input(payload):
    """The tool call's arguments, or an empty dict when it carries none."""
    tool_input = payload.get(_TOOL_INPUT_FIELD)
    return tool_input if isinstance(tool_input, dict) else {}


def _first_named_path(tool_input):
    """The path a Read, Grep or Glob call names, or None when it names none."""
    for key in _PATH_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _bash_paths(tool_input, payload):
    """The first argument of a read-like word in the command that is a file.

    Every read-like word is tried, not only the first, so a line whose first
    read-like command names nothing on disk still answers with the file a
    later one names.
    """
    tokens = _tokens(tool_input.get(_COMMAND_KEY))
    for index, token in enumerate(tokens):
        if not _is_read_like(token):
            continue
        for argument in _arguments_after(tokens, index):
            path_on_disk = _on_disk(argument, payload)
            if path_on_disk:
                return argument, path_on_disk
    return None, None


def _arguments_after(tokens, index):
    """The tokens that belong to the command at `index`, flags dropped.

    Stops at the first separator, so one command's arguments never bleed into
    the next's.
    """
    for token in tokens[index + 1:]:
        if token in _COMMAND_SEPARATORS:
            return
        if token.startswith("-"):
            continue
        yield token


def _tokens(command):
    """A shell command split the way a shell would split it.

    punctuation_chars is what puts a semicolon or a pipe in a token of its own
    instead of gluing it to the word beside it, which is what makes a separator
    recognisable at all. A command the lexer refuses — an unbalanced quote is
    the usual cause — falls back to a regex split rather than to nothing: a
    rough tokenisation still finds a read-like word and a filename.
    """
    if not isinstance(command, str) or not command:
        return []
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        return list(lexer)
    except Exception:
        return [token for token in _ROUGH_TOKEN_SPLIT.split(command) if token]


def _first_read_like_index(tokens):
    for index, token in enumerate(tokens):
        if _is_read_like(token):
            return index
    return -1


def _is_read_like(token):
    """Whether a token is one of the read-like words, path and all.

    The basename is what is compared, so an absolute path to one of them counts
    the same as the bare word.
    """
    return os.path.basename(token) in READ_LIKE_BASH_COMMANDS


def _on_disk(named_path, payload):
    """The named path as a readable regular file, or None if it is not one.

    A relative path is resolved against the directory the call ran in, which
    the payload carries; CLAUDE_PROJECT_DIR and this process's own cwd stand in
    when it does not, since a hook's cwd is not something this can assume. The
    first base that turns the name into a real file wins.
    """
    if os.path.isabs(named_path):
        return named_path if os.path.isfile(named_path) else None
    for base in _bases(payload):
        candidate = os.path.join(base, named_path)
        if os.path.isfile(candidate):
            return candidate
    return None


def _bases(payload):
    """The directories a relative path is tried against, most likely first."""
    for base in (payload.get(_CWD_FIELD), os.environ.get(_PROJECT_DIR_ENV),
                 os.getcwd()):
        if isinstance(base, str) and base:
            yield base
