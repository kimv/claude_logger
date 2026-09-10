"""Which file a finished tool call read, what it cost, and the row that says so.

Read, Grep and Glob name their file in a field; Bash is read the way the shell
would run it, and each candidate is tested against the disk here because only
the disk can tell. The cost is what the call handed back — the text that
actually reached the context, not the size of the file it came out of, per
notes/features/telemetry/adrs/measureWhatReachedContext.md. The file on disk
is the fallback for a call that handed nothing back. NULL chars is
"not measured", never "measured as nothing".
"""

import os

from panel import clock
from panel import config
from panel.hook import bash_read
from panel.hook import identity
from panel.hook import tool_output
from panel.hook.payload import HookPayload
from panel.hook.read_window import ReadWindow, line_number
from panel.repository import file_read_repository

_PROJECT_DIR_ENV = "CLAUDE_PROJECT_DIR"

_BASH_TOOL_NAME = "Bash"

_PATH_KEYS = ("file_path", "path")

_GREP_TOOL_NAME = "Grep"

_FILE = "file"
_START_LINE = "startLine"
_NUM_LINES = "numLines"
_TOTAL_LINES = "totalLines"

_MEASURABLE_BYTES_LIMIT = 8 * 1024 * 1024


def is_read_like_bash(tool_input):
    """Whether a Bash call's command looks like it read a file.

    claude_hook asks this to decide whether a finished Bash call is a read at
    all. It is the same reading of the command that later finds the file,
    which is why one module answers both.
    """
    return bash_read.BashRead(
        HookPayload({"tool_input": tool_input}).command).is_read_like()


def record(payload):
    """One finished read, as a row in `file_reads`. Returns whether it landed.

    Called by claude_hook for the events it has already decided are reads, so
    the tool name is not re-checked here. Everything is caught: a measurement
    that could not be taken must not break the hook it runs inside.
    """
    try:
        return file_read_repository.append(config.db_path(),
                                           _entry(HookPayload(payload)))
    except Exception:
        return False


def _entry(event):
    """The `file_reads` row one finished read becomes, a column at a time.

    The parent is re-resolved here rather than handed in, so this stands on
    its own; spawns.observe has already run by the time either row resolves
    it, so the two cannot disagree about what the lineage map says.
    """
    named_path, path_on_disk, window = resolve_read(event)
    chars, estimate_of = measure(event, path_on_disk)
    return file_read_repository.Entry(
        at=clock.now_iso(),
        session_id=event.session_id,
        agent_id=identity.resolve_agent_id(event),
        parent_agent_id=identity.resolve_parent_agent_id(
            event, config.lineage_root_path()),
        tool_name=event.tool_name,
        file_path=named_path,
        chars=chars,
        read_range=window,
        estimate_of=estimate_of)


def measure(event, path_on_disk):
    """(chars, what they are of) for one finished read.

    What reached the context is what the call handed back, so the response is
    the measurement and the file on disk is only the fallback for a call that
    handed nothing back. estimate_of names which text was counted: None for a
    file's own content, OUTPUT_ESTIMATE for what a command printed. A response
    of nothing is a real zero; both None only when neither could be measured.
    """
    reached = tool_output.chars(event.tool_response)
    if reached is None:
        return file_chars(path_on_disk), None
    if tool_output.is_file_content(event.tool_response):
        return reached, None
    return reached, file_read_repository.OUTPUT_ESTIMATE


def file_chars(path_on_disk):
    """The file's character count, or None when it cannot be measured.

    The fallback measurement, for a call whose response said nothing. Past the
    cap the file is not opened at all: a read that size is not the ordinary
    case, and opening it inside a hook sharing a ten second budget with the
    session is worse than leaving the row unmeasured.
    """
    if not path_on_disk:
        return None
    try:
        if os.path.getsize(path_on_disk) > _MEASURABLE_BYTES_LIMIT:
            return None
        with open(path_on_disk, encoding="utf-8") as measured:
            return len(measured.read())
    except Exception:
        return None


def resolve_read(payload):
    """(the path the call named, the file on disk, the window it asked for).

    The named path is what the row stores, as the call wrote it; the path on
    disk is what the measurement opens, None whenever the named one is not a
    readable regular file. Both None when the call named nothing this could
    find. The window is None for the whole file, which is what most calls ask.
    """
    event = HookPayload(payload)
    if event.tool_name == _BASH_TOOL_NAME:
        return _bash_read(event)
    named = _first_named_path(event.tool_input)
    if named is None:
        return None, None, None
    return named, _on_disk(named, event), _tool_range(event)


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
    read-like command names nothing on disk still answers with the file a
    later one names — and the window comes off the word that won.
    """
    command = bash_read.BashRead(event.command)
    for candidate in command.candidates():
        path_on_disk = _on_disk(candidate.argument, event)
        if path_on_disk:
            return candidate.argument, path_on_disk, command.window(
                candidate.word)
    return None, None, None


def _tool_range(event):
    """The window a Read, Grep or Glob call came back with, or None for the whole.

    A response that counted its own lines settles it either way: it names what
    was handed back, so a file Claude Code truncated of its own accord names
    its window and a file that came back whole names none — neither of which
    the call's arguments could say, since an offset past the end or a limit
    longer than the file would both lie. Grep prints what matched, partial for
    a reason no argument states, so it gets the phrase; Glob reads no contents
    and names nothing here.
    """
    if event.tool_name == _GREP_TOOL_NAME:
        return ReadWindow.matching_lines()
    counted = _counted_lines(event.tool_response)
    if counted:
        return _returned_range(*counted)
    return _asked_range(event)


def _counted_lines(response):
    """(first line, lines handed back, lines in the file) off a Read response.

    None when nothing counted them — a call that failed, an image, a shape
    from another tool — which is when the request is all there is to go on.
    """
    block = response.get(_FILE) if isinstance(response, dict) else None
    if not isinstance(block, dict):
        return None
    count = line_number(block.get(_NUM_LINES))
    total = line_number(block.get(_TOTAL_LINES))
    if not count or not total:
        return None
    return line_number(block.get(_START_LINE)) or 1, count, total


def _returned_range(first, count, total):
    """The lines a Read handed back, or None when they were the whole file."""
    if count >= total:
        return None
    return ReadWindow.between(first, first + count - 1)


def _asked_range(event):
    """The window a Read call asked for, for a response that named none.

    `offset` is the first line it wants and `limit` how many, either given
    without the other.
    """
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
    the payload carries; CLAUDE_PROJECT_DIR and this process's own cwd stand
    in when it does not. The first base that turns the name into a real file
    wins.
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
