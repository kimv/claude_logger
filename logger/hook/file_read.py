"""Which file a finished tool call read, what it cost, and the row that says so.

claude_hook.py already recognises a read: every Read, Grep or Glob call is one,
and a Bash call is one when its command looks like it printed a file rather
than changed it. That recognition lives here, next to the other half of the
same knowledge — *which* file was read — because the two are the same question
asked at different depths, and splitting them across modules is how they drift
apart.

Getting the file out of the call is exact for Read, Grep and Glob, which name
it in a field. Bash is a heuristic in two halves. bash_read.py reads the syntax
and offers, in command order, every argument that a read-like word was given;
this module tests each of them against the disk and takes the first that is
really a file. Only that second half can tell, which is why it is the half that
picks. A token naming nothing on disk is passed over rather than recorded as a
file that does not exist, and when no argument survives the read is recorded
with no file rather than with a guess — a Grep across a whole directory really
did not read one file, and saying so is more useful than naming the directory
as though it were.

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
the call asked for — read_window.py owns every phrasing of it — and NULL when
the call asked for the whole file, which is the ordinary case. It comes from
the call's own arguments and never from the file: the Read tool's offset and
limit, the count on a `head` or a `tail`, the range on a line-ranged `sed`, and
the fact that a grep of any kind prints only what matched. Nothing here guesses
at the truncation Claude Code's own Read applies to a long file, because the
payload does not say whether it happened.

The estimate is deliberately left alone when a range is present. Scaling it by
the fraction of lines asked for would be a second guess layered on the first —
lines are not equal in length — and the whole-file figure is still the bound
worth budgeting against. See
notes/features/telemetry/adrs/partialReadsNamedNotDeducted.md.

When no file could be measured, the call's own output is measured instead. A
Bash line whose read-like word sits to the right of a pipe read a stream and
not a file, and there is nothing on disk to cost — but what it put into the
context is exactly what it printed, and that arrives on this hook's stdin as
`tool_response`. The same fallback catches a Glob that read no contents, a Grep
over a directory, and a binary that would not open as text. `estimate_of` says
which of the two a row's figures are, so a number costed off an output is never
read as a file's. See
notes/features/telemetry/adrs/outputMeasuredWhenNoFile.md.

Either estimate is NULL only when neither could be taken — a payload carrying
no response at all, or a vault_doctor that would not import. NULL is still
"not measured" and never "measured as nothing"; a response of nothing is a
real zero.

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
is written to stand on its own, and `agent_spawns.observe()` has already run by
the time either call is made, so the two cannot disagree about what the lineage
map says. The cost is one more open of an append-only file the hook has already
opened once.
"""

import os
import sys

_HOOK_DIR = os.path.dirname(os.path.abspath(__file__))
_LOGGER_DIR = os.path.dirname(_HOOK_DIR)
_PROJECT_DIR = os.path.dirname(_LOGGER_DIR)
for _directory in (_LOGGER_DIR, _PROJECT_DIR):
    if _directory not in sys.path:
        sys.path.insert(0, _directory)

import agent_ids  # noqa: E402
import bash_read  # noqa: E402
import file_read_store  # noqa: E402
import time_utils  # noqa: E402
import tool_output  # noqa: E402
from hook_payload import HookPayload  # noqa: E402
from read_window import ReadWindow, line_number  # noqa: E402

try:
    from vault_doctor import token_estimate
except Exception:  # pragma: no cover - a vault_doctor that is not importable
    token_estimate = None

_PROJECT_DIR_ENV = "CLAUDE_PROJECT_DIR"

_BASH_TOOL_NAME = "Bash"

# Where a tool that names its file names it, most specific first. Read carries
# file_path; Grep and Glob carry path, which is as often a directory as a file
# and is recorded either way — what it estimates to is the estimate's problem.
_PATH_KEYS = ("file_path", "path")

# A Grep prints the lines that matched and nothing else, so the read is partial
# by construction and there is no range to name.
_GREP_TOOL_NAME = "Grep"

# Past this, the file is not read to count its characters. A read of this size
# is not the ordinary case this measures, and opening it inside a hook that
# shares a ten second budget with the session is a worse outcome than falling
# back to the output it gets instead.
_MEASURABLE_BYTES_LIMIT = 8 * 1024 * 1024


def is_read_like_bash(tool_input):
    """Whether a Bash call's command looks like it read a file.

    claude_hook asks this to decide whether a finished Bash call is a read at
    all. It is the same reading of the command that later finds the file, which
    is why one module answers both.
    """
    return bash_read.BashRead(
        HookPayload({"tool_input": tool_input}).command).is_read_like()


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
        return file_read_store.append(config.db_path,
                                      _row(HookPayload(payload), config))
    except Exception:
        return False


def _row(event, config):
    """The `file_reads` row one finished read becomes, a column at a time.

    The two ids beside the session's are resolved here rather than handed in,
    so this stands on its own; `agent_spawns.observe()` has already run by the
    time either is asked, so neither can disagree with the log line's.
    """
    named_path, path_on_disk, window = resolve_read(event)
    sonnet_tokens, opus_tokens, estimate_of = measure(event, path_on_disk)
    return file_read_store.Read(
        read_at=time_utils.current_iso(),
        session_id=event.session_id,
        agent_id=agent_ids.resolve_agent_id(event),
        parent_agent_id=agent_ids.resolve_parent_agent_id(
            event, config.lineage_root_path),
        tool_name=event.tool_name,
        file_path=named_path,
        sonnet_tokens=sonnet_tokens,
        opus_tokens=opus_tokens,
        read_range=window,
        estimate_of=estimate_of)


def measure(event, path_on_disk):
    """(sonnet tokens, opus tokens, what the two are of) for one finished read.

    The file when the call named one this could open, and what the call handed
    back when it did not — a pipeline that read no file, a binary that is not
    text. The third value names which happened, and is None for the file, which
    is the ordinary case and the one every reader already assumes.

    All three are None only when neither could be measured, which is the one
    remaining case the word unmeasured is honest about.
    """
    sonnet_tokens, opus_tokens = estimate_tokens(path_on_disk)
    if sonnet_tokens is not None:
        return sonnet_tokens, opus_tokens, None
    sonnet_tokens, opus_tokens = estimate_output(event.tool_response)
    if sonnet_tokens is None:
        return None, None, None
    return sonnet_tokens, opus_tokens, file_read_store.OUTPUT_ESTIMATE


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
    """
    event = HookPayload(payload)
    if event.tool_name == _BASH_TOOL_NAME:
        return _bash_read(event)
    named = _first_named_path(event.tool_input)
    if named is None:
        return None, None, None
    return named, _on_disk(named, event), _tool_range(event)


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


def estimate_output(response):
    """(sonnet tokens, opus tokens) for what a call handed back, or (None, None).

    Measured over the response's characters, which is the same figure
    token_estimate takes off a file — so a row costed this way is comparable
    with the rows beside it rather than being in units of its own. No size
    guard: the response is already in memory, having arrived on the hook's own
    stdin.

    A response of nothing is a real zero and not a gap. A grep that matched
    nothing put nothing in the context, which is a thing that was measured.
    """
    if token_estimate is None:
        return None, None
    text = tool_output.text(response)
    if text is None:
        return None, None
    estimate = token_estimate.estimate(len(text))
    return estimate["sonn"], estimate["opus"]


def _first_named_path(tool_input):
    """The path a Read, Grep or Glob call names, or None when it names none."""
    for key in _PATH_KEYS:
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _bash_read(event):
    """The first argument of a read-like word in the command that is a file.

    Every read-like word is tried, not only the first, so a line whose first
    read-like command names nothing on disk still answers with the file a later
    one names — and the window comes off the word that won rather than off the
    word that was tried first.
    """
    command = bash_read.BashRead(event.command)
    for candidate in command.candidates():
        path_on_disk = _on_disk(candidate.argument, event)
        if path_on_disk:
            return candidate.argument, path_on_disk, command.window(
                candidate.word)
    return None, None, None


def _tool_range(event):
    """The window a Read, Grep or Glob call asked for, or None for the whole file.

    Read is the only one that names a window: `offset` is the first line it
    wants and `limit` how many, and either can be given without the other. Grep
    prints what matched and nothing else, which is partial for a reason no
    argument states — so it gets the phrase rather than a range. Glob reads no
    contents at all and names nothing here; a Glob row's estimate is NULL far
    more often than not, which already says more than a window would.
    """
    if event.tool_name == _GREP_TOOL_NAME:
        return ReadWindow.matching_lines()
    offset = line_number(event.offset)
    limit = line_number(event.limit)
    if offset and limit:
        return ReadWindow.between(offset, offset + limit - 1)
    if offset:
        return ReadWindow.onwards(offset)
    if limit:
        return ReadWindow.first_lines(limit)
    return None


def _on_disk(named_path, event):
    """The named path as a readable regular file, or None if it is not one.

    A relative path is resolved against the directory the call ran in, which
    the payload carries; CLAUDE_PROJECT_DIR and this process's own cwd stand in
    when it does not, since a hook's cwd is not something this can assume. The
    first base that turns the name into a real file wins.
    """
    if os.path.isabs(named_path):
        return named_path if os.path.isfile(named_path) else None
    for base in _bases(event):
        candidate = os.path.join(base, named_path)
        if os.path.isfile(candidate):
            return candidate
    return None


def _bases(event):
    """The directories a relative path is tried against, most likely first."""
    for base in (event.cwd, os.environ.get(_PROJECT_DIR_ENV), os.getcwd()):
        if isinstance(base, str) and base:
            yield base
