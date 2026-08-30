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
    [[tokensPerCharacter]].

The first of those caveats is now written down per row rather than left to
whoever reads the table. `read_range` holds a short phrase naming the window
the call asked for — `lines 40-99`, `first 20 lines`, `matching lines only` —
and NULL when the call asked for the whole file, which is the ordinary case.
It comes from the call's own arguments and never from the file: the Read tool's
offset and limit, the count on a `head` or a `tail`, the range on a line-ranged
`sed`, and the fact that a grep of any kind prints only what matched. Nothing
here guesses at the truncation Claude Code's own Read applies to a long file,
because the payload does not say whether it happened.

The estimate is deliberately left alone when a range is present. Scaling it by
the fraction of lines asked for would be a second guess layered on the first —
lines are not equal in length — and the whole-file figure is still the bound
worth budgeting against. See
notes/features/telemetry/adrs/partialReadsNamedNotDeducted.md.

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

# The Read tool's two window arguments, and the phrase each shape prints as.
# Both are line counts, so the window is stated in lines whichever is given.
_OFFSET_KEY = "offset"
_LIMIT_KEY = "limit"

# The Bash words that read part of a file, and how the part is named. head and
# tail take a count and default to ten when given none; sed takes a range and
# is only partial when it was given one, since a bare `sed` streams the lot.
_HEAD_WORDS = frozenset({"head"})
_TAIL_WORDS = frozenset({"tail"})
_SED_WORDS = frozenset({"sed"})
_DEFAULT_HEAD_TAIL_LINES = 10

# A grep of any kind prints the lines that matched and nothing else, so the
# read is partial by construction and there is no window to name. The Grep tool
# is the same read by another route and gets the same phrase.
_GREP_WORDS = frozenset({"grep", "egrep", "fgrep", "rg", "ag"})
_GREP_TOOL_NAME = "Grep"
_MATCHING_LINES = "matching lines only"

# `-n 20` and `-20` both mean twenty lines to head and tail.
_COUNT_FLAG = "-n"
_SHORT_COUNT = re.compile(r"^-(\d+)$")

# A sed script that selects a range of lines and prints it: `1,50p`, `40p`,
# and the same with the addresses quoted, which shlex has already unwrapped.
_SED_RANGE = re.compile(r"^(\d+)(?:,(\d+))?p$")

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
        named_path, path_on_disk, window = resolve_read(payload)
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
            opus_tokens=opus_tokens,
            read_range=window)
    except Exception:
        return False


def resolve_read(payload):
    """(the path the call named, the file on disk, the window it asked for).

    The first two are separate because they are wanted for separate things. The
    named path is what the row stores and what a person reads back — a relative
    path, as the call wrote it. The path on disk is what the estimate measures,
    and is None whenever the named one is not a readable regular file, which a
    directory handed to Grep or Glob is not.

    Both are None when the call named nothing this could find. The third is
    None far more often than that: None there means the call asked for the
    whole file, which is what most calls do.

    The window comes out of the same pass that finds the path, for Bash, and
    not out of a second look at the command. One shell line can hold two
    read-like words, and the count belonging to a `head` that named nothing on
    disk is not the window of the `sed` further along that did.
    """
    tool_input = _tool_input(payload)
    if payload.get(_TOOL_NAME_FIELD) == _BASH_TOOL_NAME:
        return _bash_read(tool_input, payload)
    named = _first_named_path(tool_input)
    if named is None:
        return None, None, None
    return named, _on_disk(named, payload), _tool_range(payload, tool_input)


def resolve_paths(payload):
    """(the path the call named, the file on disk it resolves to).

    The pair resolve_read returns without its window, kept because the paths
    and the window are asked for separately as often as together.
    """
    named_path, path_on_disk, _ = resolve_read(payload)
    return named_path, path_on_disk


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


def _bash_read(tool_input, payload):
    """The first argument of a read-like word in the command that is a file.

    Every read-like word is tried, not only the first, so a line whose first
    read-like command names nothing on disk still answers with the file a
    later one names. The window is read off the word that won, from the tokens
    between it and the next separator — the same span _arguments_after walks.
    """
    tokens = _tokens(tool_input.get(_COMMAND_KEY))
    for index, token in enumerate(tokens):
        if not _is_read_like(token):
            continue
        for argument in _arguments_after(tokens, index):
            path_on_disk = _on_disk(argument, payload)
            if path_on_disk:
                return argument, path_on_disk, _bash_range(tokens, index)
    return None, None, None


def _tool_range(payload, tool_input):
    """The window a Read, Grep or Glob call asked for, or None for the whole file.

    Read is the only one that names a window: `offset` is the first line it
    wants and `limit` how many, and either can be given without the other. Grep
    prints what matched and nothing else, which is partial for a reason no
    argument states — so it gets the phrase rather than a range. Glob reads no
    contents at all and names nothing here; a Glob row's estimate is NULL far
    more often than not, which already says more than a window would.
    """
    if payload.get(_TOOL_NAME_FIELD) == _GREP_TOOL_NAME:
        return _MATCHING_LINES
    offset = _positive_integer(tool_input.get(_OFFSET_KEY))
    limit = _positive_integer(tool_input.get(_LIMIT_KEY))
    if offset and limit:
        return "lines {}-{}".format(offset, offset + limit - 1)
    if offset:
        return "from line {}".format(offset)
    if limit:
        return "first {} lines".format(limit)
    return None


def _bash_range(tokens, index):
    """The window the read-like word at `index` asked for, or None for all of it.

    Only the tokens belonging to that word are looked at, so a `head -5` early
    in a pipeline never answers for the `cat` that actually named the file.
    """
    word = os.path.basename(tokens[index])
    span = _own_tokens(tokens, index)
    if word in _GREP_WORDS:
        return _MATCHING_LINES
    if word in _HEAD_WORDS:
        return "first {} lines".format(_line_count(span))
    if word in _TAIL_WORDS:
        return "last {} lines".format(_line_count(span))
    if word in _SED_WORDS:
        return _sed_range(span)
    return None


def _own_tokens(tokens, index):
    """The tokens after `index` that belong to that command, flags included.

    _arguments_after drops the flags, which is right when it is looking for a
    filename and wrong here: `-n 20` is the whole answer.
    """
    span = []
    for token in tokens[index + 1:]:
        if token in _COMMAND_SEPARATORS:
            break
        span.append(token)
    return span


def _line_count(span):
    """How many lines a head or a tail was asked for, defaulting to ten.

    Ten is what both commands do when given no count, so a bare `head file` is
    as partial a read as `head -n 10 file` and says so with the same number.
    """
    for position, token in enumerate(span):
        if token == _COUNT_FLAG:
            count = _positive_integer(_next_token(span, position))
            if count:
                return count
        short = _SHORT_COUNT.match(token)
        if short:
            return int(short.group(1))
    return _DEFAULT_HEAD_TAIL_LINES


def _sed_range(span):
    """The lines a `sed -n '1,50p'` selected, or None when it selected none.

    A sed with no print script is not a partial read — it streams the file
    through whatever it was given and the whole of it goes past. Only the
    range-and-print form names a window, so only that form answers here.
    """
    for token in span:
        match = _SED_RANGE.match(token)
        if not match:
            continue
        first, last = match.group(1), match.group(2)
        if last is None:
            return "line {}".format(first)
        return "lines {}-{}".format(first, last)
    return None


def _next_token(span, position):
    return span[position + 1] if position + 1 < len(span) else None


def _positive_integer(value):
    """`value` as a line number, or None when it is not one.

    A payload is JSON and a command line is text, so the same field arrives as
    an int from one and a string from the other. Zero and below are dropped:
    neither names a line, and a `limit` of 0 is not a read of no lines.
    """
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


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
