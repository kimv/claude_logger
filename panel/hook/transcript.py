"""What the transcript says: main-thread and subagent model and effort,
session and agent names, context sums, the compactions either went through,
subagent transcript paths. Every reader answers None, or no compactions,
rather than raising. Why the transcript, and why a bounded tail that grows
only while it holds no turn, per
notes/features/hook/adrs/mainThreadReadsTranscript.md; why a compaction is
searched for further back than that tail, per
notes/features/telemetry/adrs/compactionsInOwnTable.md.
"""

import glob
import json
import os
from collections import namedtuple

Turn = namedtuple("Turn", "model effort")

Names = namedtuple("Names", "session agent")

Boundary = namedtuple("Boundary", "uuid at pre_tokens context_after")

_TAIL_BYTES = 262144
_MAX_TAIL_BYTES = 8 * 1024 * 1024

_MAX_RECORDS_SCANNED = 400

_TYPE_KEY = "type"
_ASSISTANT_TYPE = "assistant"
_SIDECHAIN_KEY = "isSidechain"
_MESSAGE_KEY = "message"
_MODEL_KEY = "model"
_SYNTHETIC_MODEL = "<synthetic>"
_EFFORT_KEY = "effort"

_CUSTOM_TITLE_TYPE = "custom-title"
_AI_TITLE_TYPE = "ai-title"
_AGENT_NAME_TYPE = "agent-name"
_NAME_KEYS = {
    _CUSTOM_TITLE_TYPE: "customTitle",
    _AI_TITLE_TYPE: "aiTitle",
    _AGENT_NAME_TYPE: "agentName",
}

_SESSION_NAME_TYPES = (_CUSTOM_TITLE_TYPE, _AI_TITLE_TYPE)

_USAGE_KEY = "usage"
_CONTEXT_FIELDS = ("input_tokens", "cache_creation_input_tokens",
                   "cache_read_input_tokens")

_SUBTYPE_KEY = "subtype"
_COMPACT_BOUNDARY = "compact_boundary"
_BOUNDARY_MARK = b'"compact_boundary"'
_UUID_KEY = "uuid"
_TIMESTAMP_KEY = "timestamp"
_COMPACT_METADATA_KEY = "compactMetadata"
_PRE_TOKENS_KEY = "preTokens"

_SUBAGENT_DIR = "subagents"
_WORKFLOW_DIR = "workflows"
_ANY_RUN = "*"
_SUBAGENT_FILE = "agent-{}.jsonl"

_NOTHING = Turn(model=None, effort=None)
_NAMELESS = Names(session=None, agent=None)

_TAIL_MEMO = {}


def resolve(transcript_path):
    """What the main thread last wrote as. Always a Turn, either field None.

    Two Nones cover every way this can fail to answer. The record is picked on
    its model; the effort is read off the same record and stays None when it
    carries none.
    """
    try:
        return _last_turn(_tail_records(transcript_path), main_thread=True)
    except Exception:
        return _NOTHING


def resolve_subagent(transcript_path, agent_id):
    """What this subagent last wrote as, off its own transcript. Always a Turn.

    The answer for an agent no spawn named a model for: a workflow's agents
    and every other the lineage holds no `resolvedModel` of. Sidechain records
    are kept, as in `resolve_subagent_context`.
    """
    try:
        path = subagent_transcript_path(transcript_path, agent_id)
        if path is None:
            return _NOTHING
        return _last_turn(_tail_records(path), main_thread=False)
    except Exception:
        return _NOTHING


def _last_turn(records, main_thread):
    """The newest record that names a model, as a Turn, or two Nones."""
    for record in reversed(records):
        turn = _turn_of(record, main_thread)
        if turn.model:
            return turn
    return _NOTHING


def resolve_names(transcript_path):
    """What the session and its agent are called. Always Names, fields None-able.

    A custom title beats a generated one whatever the order they appear in.
    A None means the transcript names it nowhere in the tail read — the
    ordinary case, per notes/features/hook/adrs/namesNotOnPayload.md.
    """
    try:
        latest = _latest_names(_tail_records(transcript_path))
    except Exception:
        return _NAMELESS
    session = None
    for record_type in _SESSION_NAME_TYPES:
        session = latest.get(record_type)
        if session:
            break
    return Names(session=session, agent=latest.get(_AGENT_NAME_TYPE))


def resolve_context(transcript_path):
    """How full the main thread's context was on its last call, or None.

    A sidechain record is a subagent's turn written into the session's file,
    so it answers for another agent's window and is skipped.
    """
    try:
        return _last_context(_tail_records(transcript_path), main_thread=True)
    except Exception:
        return None


def resolve_subagent_context(transcript_path, agent_id):
    """How full this subagent's context was on its last call, or None.

    `transcript_path` is the session's; the subagent's own file is derived
    from it. Sidechain records are kept rather than skipped here: every record
    in a subagent's own transcript carries the flag, so the test that is right
    for the session's file would answer None for every subagent there is.
    """
    try:
        path = subagent_transcript_path(transcript_path, agent_id)
        if path is None:
            return None
        return _last_context(_tail_records(path), main_thread=False)
    except Exception:
        return None


def resolve_compactions(transcript_path):
    """Every compaction in the main thread's last _MAX_TAIL_BYTES that a call
    has followed, oldest first, as Boundary tuples.

    Searched further back than the shared tail: the summary and the files a
    compaction re-attaches, with the first calls after them, can fill it
    before any hook that records one fires. A sidechain boundary in the
    session's file is another agent's, and is skipped for the reason a
    sidechain turn is.
    """
    try:
        return _boundaries(_boundary_lines(transcript_path), main_thread=True)
    except Exception:
        return ()


def resolve_subagent_compactions(transcript_path, agent_id):
    """Every compaction in this subagent's own file that a call has followed,
    searched as far back as the main thread's and its sidechain records kept
    as for its context."""
    try:
        path = subagent_transcript_path(transcript_path, agent_id)
        if path is None:
            return ()
        return _boundaries(_boundary_lines(path), main_thread=False)
    except Exception:
        return ()


def subagent_transcript_path(transcript_path, agent_id):
    """Where this subagent's own transcript sits, or None if there is none.

    The `Agent` tool's layout is built outright; a workflow's is searched for,
    since nothing names its run id. Layouts verified per
    notes/features/telemetry/adrs/contextMeasuredReadsEstimated.md.
    """
    if not transcript_path or not agent_id:
        return None
    subagents = os.path.join(os.path.splitext(transcript_path)[0],
                             _SUBAGENT_DIR)
    name = _SUBAGENT_FILE.format(agent_id)
    spawned = os.path.join(subagents, name)
    if os.path.isfile(spawned):
        return spawned
    return _newest(glob.glob(os.path.join(subagents, _WORKFLOW_DIR,
                                          _ANY_RUN, name)))


def _newest(paths):
    """The most recently written of some candidate paths, or None if empty."""
    return max(paths, key=os.path.getmtime) if paths else None


def _last_context(records, main_thread):
    """The context on the newest assistant record that carries a usage block.

    A record whose usage names none of the three fields is passed over rather
    than counted as zero.
    """
    for record in reversed(records):
        usage = _usage_of(record, main_thread)
        if usage is None:
            continue
        context = _context_of(usage)
        if context is not None:
            return context
    return None


def _usage_of(record, main_thread):
    """An assistant record's usage block, or None for any other record.

    `main_thread` is the whole difference between the two readers: the
    session's transcript skips sidechain records, a subagent's own keeps them.
    """
    message = _spoken_message(record, main_thread)
    if message is None:
        return None
    usage = message.get(_USAGE_KEY)
    return usage if isinstance(usage, dict) else None


def _context_of(usage):
    """The three input figures summed, or None when none of them is a number.

    A missing field counts as nothing; output_tokens is deliberately excluded,
    per notes/features/telemetry/adrs/contextMeasuredReadsEstimated.md.
    """
    total = None
    for field in _CONTEXT_FIELDS:
        value = _count(usage.get(field))
        if value is not None:
            total = value if total is None else total + value
    return total


def _count(value):
    """The value if it is a whole number, or None; a bool is not one."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _boundary_lines(transcript_path):
    """The raw lines of the file's last _MAX_TAIL_BYTES from the first that
    names a boundary, or none: one search of the bytes, so a transcript with
    no compaction in reach is never parsed. A first line the window cut into
    fails to parse and is passed over."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return []
    with open(transcript_path, "rb") as transcript:
        size = os.fstat(transcript.fileno()).st_size
        transcript.seek(max(0, size - _MAX_TAIL_BYTES))
        chunk = transcript.read()
    first = chunk.find(_BOUNDARY_MARK)
    if first < 0:
        return []
    return chunk[chunk.rfind(b"\n", 0, first) + 1:].split(b"\n")


def _boundaries(lines, main_thread):
    """Each boundary with the prompt of the first call after it, parsing only
    the lines naming one and those up to that call; one no call has followed
    yet is left for a later hook."""
    found = []
    for index, line in enumerate(lines):
        if _BOUNDARY_MARK not in line:
            continue
        record = _parsed(line)
        if record is None or not _is_boundary(record, main_thread):
            continue
        after = _first_context(_each_parsed(lines[index + 1:]), main_thread)
        if after is not None:
            found.append(_boundary(record, after))
    return tuple(found)


def _boundary(record, after):
    """A boundary record and the context after it, as one Boundary."""
    return Boundary(uuid=_text(record.get(_UUID_KEY)),
                    at=_text(record.get(_TIMESTAMP_KEY)),
                    pre_tokens=_pre_tokens(record),
                    context_after=after)


def _each_parsed(lines):
    """Each raw line that is a JSON object, parsed only once it is reached."""
    for line in lines:
        record = _parsed(line)
        if record is not None:
            yield record


def _parsed(line):
    """One raw line as a dict, or None; decoded as the tail is, so a stray
    byte costs that character rather than the record."""
    try:
        record = json.loads(line.decode("utf-8", "replace"))
    except Exception:
        return None
    return record if isinstance(record, dict) else None


def _is_boundary(record, main_thread):
    """Whether a record is a compaction this thread went through."""
    if record.get(_SUBTYPE_KEY) != _COMPACT_BOUNDARY:
        return False
    return not (main_thread and record.get(_SIDECHAIN_KEY))


def _first_context(records, main_thread):
    """The context on the first call in `records`, or None when the next
    boundary or the end of the tail comes before any call does."""
    for record in records:
        if _is_boundary(record, main_thread):
            return None
        usage = _usage_of(record, main_thread)
        context = None if usage is None else _context_of(usage)
        if context is not None:
            return context
    return None


def _pre_tokens(record):
    """What Claude Code counted in the context a boundary compacted, or
    None for a boundary that does not say."""
    metadata = record.get(_COMPACT_METADATA_KEY)
    if not isinstance(metadata, dict):
        return None
    return _count(metadata.get(_PRE_TOKENS_KEY))


def _latest_names(records):
    """{record type: the name it last held}, over the naming records only."""
    latest = {}
    for record in records:
        record_type = record.get(_TYPE_KEY)
        key = _NAME_KEYS.get(record_type)
        if key is None:
            continue
        name = _text(record.get(key))
        if name:
            latest[record_type] = name
    return latest


def _tail_records(transcript_path):
    """The last records of the transcript, oldest first, ill-formed ones dropped.

    Memoised on the path and the size it was read at, so the questions one row
    asks of a transcript cost one read and a file that grew between them is
    read again.
    """
    if not transcript_path or not os.path.isfile(transcript_path):
        return []
    with open(transcript_path, "rb") as transcript:
        size = os.fstat(transcript.fileno()).st_size
        memoised = _TAIL_MEMO.get((transcript_path, size))
        if memoised is not None:
            return memoised
        records = _grown_tail(transcript, size)
    _TAIL_MEMO[(transcript_path, size)] = records
    return records


def _grown_tail(transcript, size):
    """The tail's records, the window doubled while it holds no turn.

    One tool result longer than the window would otherwise leave a tail with
    no assistant record in it, and every reader answering None for a session
    that has a model; the cap bounds what a transcript with no turn costs.
    """
    window = _TAIL_BYTES
    while True:
        transcript.seek(max(0, size - window))
        records = _parse_records(_tail_lines(transcript.read(), size, window))
        if window >= min(size, _MAX_TAIL_BYTES) or _holds_a_turn(records):
            return records
        window *= 2


def _holds_a_turn(records):
    return any(_spoken_message(record, main_thread=False) is not None
               for record in records)


def _tail_lines(chunk, size, window):
    """The chunk's last lines, the first dropped when it is a partial one.

    Split on the newline alone: a record may carry a raw U+2028 or U+0085,
    which `splitlines` would break it in two at.
    """
    lines = chunk.decode("utf-8", "replace").split("\n")
    if size > window and lines:
        lines = lines[1:]
    return lines[-_MAX_RECORDS_SCANNED:]


def _parse_records(lines):
    """Each line as a dict, any line that is not a JSON dict skipped."""
    records = []
    for line in lines:
        try:
            record = json.loads(line)
        except Exception:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _turn_of(record, main_thread=True):
    """What an assistant record was written as, or two Nones for any other."""
    message = _spoken_message(record, main_thread)
    if message is None:
        return _NOTHING
    return Turn(model=_text(message.get(_MODEL_KEY)),
                effort=_text(record.get(_EFFORT_KEY)))


def _spoken_message(record, main_thread):
    """The message of a record a model wrote, or None for any other.

    A sidechain record in the session's file answers for another agent, and a
    `<synthetic>` one is Claude Code's own notice — a usage limit, an API
    error — carrying no model and a usage of zeros, so neither answers.
    """
    if record.get(_TYPE_KEY) != _ASSISTANT_TYPE:
        return None
    if main_thread and record.get(_SIDECHAIN_KEY):
        return None
    message = record.get(_MESSAGE_KEY)
    if not isinstance(message, dict):
        return None
    if message.get(_MODEL_KEY) == _SYNTHETIC_MODEL:
        return None
    return message


def _text(value):
    """The value if it is a non empty string, or None if it is anything else."""
    return value if isinstance(value, str) and value else None
