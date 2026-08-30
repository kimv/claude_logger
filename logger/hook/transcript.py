"""What a session is called, and what its main thread is running as.

Three of the five things a row says about the agent that logged it are written
down nowhere a hook payload can reach: the main thread's model, the session's
own name, and the name of the agent a session was started as. All three are in
the transcript, which `transcript_path` names on every payload, so all three
are read here.

## The main thread's model and effort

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

So the answer is the last assistant record.

## The session's name, and the session agent's

Claude Code keeps three names for a session and writes each as a metadata
record of its own, re-appended to the transcript as the session runs rather
than written once at the top:

    {"type":"ai-title","aiTitle":"Git worktrees summary", ...}
    {"type":"custom-title","customTitle":"the one /rename set", ...}
    {"type":"agent-name","agentName":"what an --agent session runs as", ...}

The re-appending is what makes reading them cheap: measured on a 649 kB
transcript, the `ai-title` record appeared fourteen times and the last one sat
99% of the way through the file, so the same tail this module already reads for
the model reaches it too, however long the session has run.

A custom title beats the generated one, which is the order Claude Code itself
displays them in. Only the two titles answer for the session; `agent-name` is
the name of the agent the *session* is running as, so it answers for the main
thread and never for a subagent — a subagent's name comes from the `Agent` call
that spawned it, in the lineage map.

The one name that never arrives this way is the generated title of a session
that has not earned one yet. Claude Code writes `ai-title` after a turn or two,
and a headless run usually finishes without ever getting one, so a transcript
naming no title at all is the ordinary case rather than a failure — see
[[Neither name is on the payload]].

## Everything here is best effort

`transcript_path` is a documented field pointing at a file whose format is not
documented, which is why every read here is best effort and answers None rather
than raising: a changed transcript format costs these columns their value and
costs a session nothing.

The effort matters less than the model, since most payloads carry their own and
that one is more current than the last completed turn's. It answers the two
that do not: a session ending, and a session resuming.

Two things make this cheap enough to do on every line rather than caching it
across sessions. Only the tail of the file is read, so cost does not grow with
a long session; and reading it fresh each time is what makes a `/model` or
`/effort` mid-session show up in the log, where a value cached at session start
would go quietly stale. Within one hook process the tail is memoised, because a
row now asks two questions of the same file and one process only ever handles
one payload — see `_tail_records`.

Sidechain records are skipped. A subagent's turns are written into the same
transcript with `isSidechain: true`, and a subagent may well be on another
model, so the last assistant record overall is not necessarily the main
thread's. The metadata records carry no sidechain flag: there is one session
name however many agents are running under it, which is the same thing the
`session_id` column already says.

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

# What the session is called, and what the agent it runs as is called. Either
# field is None when the transcript names it nowhere, and the two are answered
# together because they come out of the same read.
Names = namedtuple("Names", "session agent")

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

# The three metadata records that name a session, as {record type: the key its
# name sits under}. Claude Code re-appends all three as the session runs, so
# the tail holds the current value of each.
_CUSTOM_TITLE_TYPE = "custom-title"
_AI_TITLE_TYPE = "ai-title"
_AGENT_NAME_TYPE = "agent-name"
_NAME_KEYS = {
    _CUSTOM_TITLE_TYPE: "customTitle",
    _AI_TITLE_TYPE: "aiTitle",
    _AGENT_NAME_TYPE: "agentName",
}

# Which record answers for the session's name, best first. A title someone set
# by hand beats the one a model generated, which is the order Claude Code
# itself falls back in when it displays a session.
_SESSION_NAME_TYPES = (_CUSTOM_TITLE_TYPE, _AI_TITLE_TYPE)

_NOTHING = Turn(model=None, effort=None)
_NAMELESS = Names(session=None, agent=None)

# The tail of the one transcript this process has already read, as
# {(path, size): records}. A hook process handles a single payload and then
# exits, so this is a within-one-row memo and never a cache that can go stale:
# it exists because a row asks this module two questions — what the agent ran
# as, and what it and its session are called — and both come out of the same
# read. Keyed by size as well as path so a file that grew between the two
# questions is read again rather than answered from the shorter tail.
_TAIL_MEMO = {}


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


def resolve_names(transcript_path):
    """What the session and its agent are called. Always Names, fields None-able.

    Both are answered from the last metadata record of each kind in the tail,
    since Claude Code re-appends them as the session runs and the later one is
    the current one. A custom title beats a generated one whatever the order
    they appear in, because it is the one a person chose.

    A None means the transcript names it nowhere in the tail read, which for a
    title is the ordinary state of a session too young to have earned one and
    for an agent name is the ordinary state of every session not started with
    `--agent`. Neither is filled in with a guess; the caller decides which
    absences are worth a marker.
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
    """The last records of the transcript, oldest first, ill formed ones dropped.

    The first line of the chunk is dropped whenever the file was longer than
    the chunk, because a read that starts at a byte offset almost always starts
    in the middle of a line and that half record would not parse anyway.

    Memoised on the path and the size it was read at, so the two questions one
    row asks of a transcript cost one read — see _TAIL_MEMO.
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
    _TAIL_MEMO[(transcript_path, size)] = records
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
