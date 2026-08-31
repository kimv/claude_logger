"""What the transcript says: main-thread model and effort, session and agent
names, context sums, subagent transcript paths. Every reader answers None
rather than raising. Why the transcript, and why a bounded tail, per
notes/features/hook/adrs/mainThreadReadsTranscript.md.
"""

import glob
import json
import os
from collections import namedtuple

Turn = namedtuple("Turn", "model effort")

Names = namedtuple("Names", "session agent")

_TAIL_BYTES = 262144

_MAX_RECORDS_SCANNED = 400

_TYPE_KEY = "type"
_ASSISTANT_TYPE = "assistant"
_SIDECHAIN_KEY = "isSidechain"
_MESSAGE_KEY = "message"
_MODEL_KEY = "model"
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
        for record in reversed(_tail_records(transcript_path)):
            turn = _turn_of(record)
            if turn.model:
                return turn
    except Exception:
        return _NOTHING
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
    if record.get(_TYPE_KEY) != _ASSISTANT_TYPE:
        return None
    if main_thread and record.get(_SIDECHAIN_KEY):
        return None
    message = record.get(_MESSAGE_KEY)
    if not isinstance(message, dict):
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
        value = usage.get(field)
        if isinstance(value, int) and not isinstance(value, bool):
            total = value if total is None else total + value
    return total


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
        transcript.seek(max(0, size - _TAIL_BYTES))
        chunk = transcript.read()
    records = _parse_records(_tail_lines(chunk, size))
    _TAIL_MEMO[(transcript_path, size)] = records
    return records


def _tail_lines(chunk, size):
    """The chunk's last lines, the first dropped when it is a partial one."""
    lines = chunk.decode("utf-8", "replace").splitlines()
    if size > _TAIL_BYTES and lines:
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


def _turn_of(record):
    """What an assistant record was written as, or two Nones for any other.

    A sidechain record answers for another agent and is passed over here.
    """
    if record.get(_TYPE_KEY) != _ASSISTANT_TYPE:
        return _NOTHING
    if record.get(_SIDECHAIN_KEY):
        return _NOTHING
    message = record.get(_MESSAGE_KEY)
    if not isinstance(message, dict):
        return _NOTHING
    return Turn(model=_text(message.get(_MODEL_KEY)),
                effort=_text(record.get(_EFFORT_KEY)))


def _text(value):
    """The value if it is a non empty string, or None if it is anything else."""
    return value if isinstance(value, str) and value else None
