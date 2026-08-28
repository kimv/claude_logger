"""What the main thread is running as, read off its own transcript.

No hook payload says what model the main thread is running. `SessionStart` is
the only event Claude Code documents a `model` field for, it is "not guaranteed
to be present", and on 2.1.250 it is not: a captured `SessionStart` payload
carries `session_id`, `hook_event_name` and `source` and nothing else. There is
no `$CLAUDE_MODEL` either. A subagent's model comes from the lineage map, since
the `Agent` call that started it names one — the main thread was started by
nobody, so it has no spawn to read.

What every payload does carry is `transcript_path`, and each assistant record
in that file names both the model that wrote it and the effort it wrote at:

    {"type":"assistant","isSidechain":false,"effort":"xhigh",
     "message":{"role":"assistant","model":"claude-opus-5",...}, ...}

So the answer is the last assistant record. `transcript_path` is a documented
field pointing at a file whose format is not documented, which is why every
read here is best effort and answers None rather than raising: a changed
transcript format costs these two columns their value and costs a session
nothing.

The effort matters less than the model, since most payloads carry their own and
that one is more current than the last completed turn's. It answers the two
that do not: a session ending, and a session resuming.

Two things make this cheap enough to do on every main thread line rather than
caching it. Only the tail of the file is read, so cost does not grow with a
long session; and reading it fresh each time is what makes a `/model` or
`/effort` mid-session show up in the log, where a value cached at session start
would go quietly stale.

Sidechain records are skipped. A subagent's turns are written into the same
transcript with `isSidechain: true`, and a subagent may well be on another
model, so the last assistant record overall is not necessarily the main
thread's.

The first tool call of a session is the one line this cannot answer. The
assistant record for that turn is not on disk yet when the hook fires — it
lands a moment later — so a session whose transcript holds no completed turn
reads UNKNOWN_MODEL. Every line after it reads the model.
"""

import json
import os
from collections import namedtuple

# What the last turn was written as. Either field is None when the transcript
# does not say, which the caller spells out rather than fills in.
Turn = namedtuple("Turn", "model effort")

# Enough of the end of the file to hold the last assistant record with room to
# spare, and small enough that reading it is one seek and one read however long
# the session has run. A single record is far below this; the margin is for the
# tool results and user turns interleaved between them.
_TAIL_BYTES = 262144

# How far back to look for an assistant record before giving up. A transcript
# whose tail is entirely tool output has no answer worth digging for, and a
# bounded scan keeps a hook's cost bounded too.
_MAX_RECORDS_SCANNED = 400

_TYPE_KEY = "type"
_ASSISTANT_TYPE = "assistant"
_SIDECHAIN_KEY = "isSidechain"
_MESSAGE_KEY = "message"
_MODEL_KEY = "model"
_EFFORT_KEY = "effort"

_NOTHING = Turn(model=None, effort=None)


def resolve(transcript_path):
    """What the main thread last wrote as. Always a Turn, either field None.

    A Turn of two Nones covers every way this can fail to answer — no path, no
    file, no assistant record in the tail, an unreadable line, a changed format
    — since the caller spells an unobserved value out as its marker and there
    is nothing it could do differently with the reason.

    The record is picked on its model, because that is the field the caller
    most needs and the one that is always there on a real turn. An effort is
    read off the same record and stays None when it carries none, which is what
    a model that takes no effort parameter looks like.
    """
    try:
        for record in reversed(_tail_records(transcript_path)):
            turn = _turn_of(record)
            if turn.model:
                return turn
    except Exception:
        return _NOTHING
    return _NOTHING


def _tail_records(transcript_path):
    """The last records of the transcript, oldest first, ill formed ones dropped.

    The first line of the chunk is dropped whenever the file was longer than
    the chunk, because a read that starts at a byte offset almost always starts
    in the middle of a line and that half record would not parse anyway.
    """
    if not transcript_path or not os.path.isfile(transcript_path):
        return []

    with open(transcript_path, "rb") as transcript:
        size = os.fstat(transcript.fileno()).st_size
        transcript.seek(max(0, size - _TAIL_BYTES))
        chunk = transcript.read()

    lines = chunk.decode("utf-8", "replace").splitlines()
    if size > _TAIL_BYTES and lines:
        lines = lines[1:]

    records = []
    for line in lines[-_MAX_RECORDS_SCANNED:]:
        try:
            record = json.loads(line)
        except Exception:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _turn_of(record):
    """What an assistant record was written as, or two Nones for any other.

    A sidechain record is a subagent's turn written into the same file, so it
    answers for another agent and is passed over here. The model sits inside
    the message and the effort beside it, which is the shape a real transcript
    has rather than one taken from documentation.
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
