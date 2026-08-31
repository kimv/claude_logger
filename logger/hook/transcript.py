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
[[namesNotOnPayload]].

## How full the context is

Each assistant record also carries what that API call actually cost, and the
three input figures on it are the size of the context that was sent:

    "usage": {"input_tokens": 2, "cache_creation_input_tokens": 195,
              "cache_read_input_tokens": 383215, "output_tokens": 1405}

Their sum — 383,412 above — is the whole prompt, however it was cached, and so
is the only observed answer to how full the window is. `output_tokens` is left
out: it is what came back, not what was sent, and it is already inside the next
call's input. Nothing has to notice a compaction, either. The figure is not a
running total, so a compacted window simply reports a smaller prompt on the
next call.

Everything else in the harness that counts tokens estimates them from
characters. This does not: it is the number the API was billed for.

A subagent's context is in another file. `transcript_path` names the session's
transcript at every depth, and a subagent's own turns are not in it — they are
written under `<session transcript without .jsonl>/subagents/`, in a file named
after the same `agent_id` the payload carries. So the subagent path is derived
rather than given, and `subagent_transcript_path` answers None when no such
file exists, which is the ordinary state of the internal agents Claude Code
starts without a hook ever seeing them.

Two layouts sit under that directory, and a reader that knows only the first
answers None for most of the agents a session runs. An agent started by the
`Agent` tool writes `subagents/agent-<agent id>.jsonl`; one started by the
`Workflow` tool writes `subagents/workflows/<run id>/agent-<agent id>.jsonl`,
a directory deeper, because a workflow keeps its run's agents together beside
that run's `journal.jsonl`. The run id cannot be derived — no payload names it
— so the workflow layout is searched for rather than constructed. Measured on
380 transcripts written by Claude Code 2.1.250, those two are the only shapes
there are, and workflow agents are 256 of them — see
[[contextMeasuredReadsEstimated]].

The one trap is the sidechain flag. Every record in a subagent's own file
carries `isSidechain: true`, so the filter that is right for the session
transcript — where a sidechain record belongs to somebody else — would reject
every record in the file it is pointed at. The two readers therefore differ in
exactly that one test.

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

import glob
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

# The usage block on an assistant record, and the three fields of it that are
# the prompt. Everything sent on that call is one of the three, whether it was
# cached, being cached, or neither, so their sum is the context. output_tokens
# is deliberately not among them — see the module docstring.
_USAGE_KEY = "usage"
_CONTEXT_FIELDS = ("input_tokens", "cache_creation_input_tokens",
                   "cache_read_input_tokens")

# Where a subagent's own transcript sits, relative to the session transcript
# with its extension dropped. Verified against Claude Code 2.1.250 on 380
# transcripts: the id in the file name is byte for byte the `agent_id` on the
# payload, and a workflow's agents sit one run directory deeper.
_SUBAGENT_DIR = "subagents"
_WORKFLOW_DIR = "workflows"
_ANY_RUN = "*"
_SUBAGENT_FILE = "agent-{}.jsonl"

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


def resolve_context(transcript_path):
    """How full the main thread's context was on its last call, or None.

    The same backwards walk `resolve` makes over the same memoised tail, and
    the same sidechain rule: a sidechain record is a subagent's turn written
    into the session's file, so it answers for another agent's window.

    None covers every way this can fail to answer, exactly as `resolve`'s two
    Nones do — no path, no file, no assistant record in the tail, a record
    carrying no usage, a changed format. The caller stores the absence; it has
    nothing it could do differently with the reason.
    """
    try:
        return _last_context(_tail_records(transcript_path), main_thread=True)
    except Exception:
        return None


def resolve_subagent_context(transcript_path, agent_id):
    """How full this subagent's context was on its last call, or None.

    `transcript_path` is the session's, which is what the payload carries at
    every depth; the subagent's own file is derived from it and the agent id.
    None when no such file exists, which is the ordinary state of an agent
    Claude Code started internally rather than a failure — see the module
    docstring.

    Sidechain records are kept rather than skipped here. Every record in a
    subagent's own transcript carries the flag, so the test that is right for
    the session's file would answer None for every subagent there is.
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

    Derived rather than given: no payload names it except `SubagentStop`, and
    a figure that only appeared on one event would leave every line before it
    blank. The `Agent` tool's layout is tried first because it can be built
    outright; a workflow's is searched for, since nothing names its run id.
    The existence check is what keeps both honest — a layout that stopped
    holding would answer None rather than a wrong file.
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
    """The most recently written of some candidate paths, or None if empty.

    One agent id matches at most one workflow run in practice, so this is
    picking from a list of one. It reads the newest rather than the first
    because glob order is the filesystem's, and a reused id would otherwise
    answer with whichever run happened to be listed first.
    """
    return max(paths, key=os.path.getmtime) if paths else None


def _last_context(records, main_thread):
    """The context on the newest assistant record that carries a usage block.

    Newest first, so a session that has been running for hours reads its
    current window rather than its first one. A record whose usage names none
    of the three fields is passed over rather than counted as zero: a prompt of
    no tokens was never sent, and the next record down is the last one that
    really was.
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

    `main_thread` is the whole difference between the two readers. Reading the
    session's transcript, a sidechain record is some subagent's turn and must
    be skipped; reading a subagent's own transcript, every record is one and
    skipping them would leave nothing at all.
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

    A missing field counts as nothing, because the three are alternatives —
    a call with everything cached genuinely sends no uncached input — but a
    usage block naming none of them is not a call of size zero, it is a block
    this does not understand, and answers None.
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
