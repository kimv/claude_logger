"""Append-only storage for the agent lineage this project records itself.

No hook payload names a parent, so who spawned whom is worked out from what the
hooks did see and written down here. One file per session,
`<lineage root>/<session id>.jsonl`, holding the three kinds of record
lineage_record.py spells: a spawn, an edge and a detail.

A spawn is a call to the Agent tool, seen at PreToolUse from inside the agent
making it, and so recorded before the child it starts exists. An edge names a
child and its parent. A detail is an agent's own effort, read off a payload the
agent itself triggered — separate from the two above because it is the child
speaking rather than the spawner: the effort on a spawner's payload is the
spawner's, and a child on a different model does not run at it.

A spawn also carries the model the call asked for, because no payload about the
child itself does, and the child's name for the same reason: the `Agent` call
is the only place a name given to a subagent is ever written down. An edge from
a tool result adds the model the Agent tool resolved, which is a full model id
rather than the alias the call used.

A null spawner or parent means the main thread, which has no agent id of its
own.

This module stores. Which record to write is decided in agent_spawns.py, what a
record is made of in lineage_record.py, and which of an agent's records wins in
lineage_fold.py — so what is left here is the file, and the writing of it.

`read` hands back a SessionLineage rather than a list, because a caller wanting
one fact from a session's lineage was reaching for the file once per fact. One
open, one fold, and every question asked of the answer.

Two hooks can run at the same moment, so an append is a single os.write of a
single record to a file opened O_APPEND, and a record is capped at 1024 bytes,
well under PIPE_BUF. That is what makes the write indivisible: concurrent
appends interleave whole records rather than halves of two. Optional fields are
dropped to stay under the cap rather than the line being cut.

Nothing here may disrupt a session, so every function catches everything and
returns something the caller can carry on with: False for a failed append, an
empty lineage for a file that cannot be read. A record that will not parse is
skipped, so a half-written tail costs one edge instead of the whole map.

Every append also unlinks lineage files last written more than two days ago, so
a session's records do not accumulate forever.
"""

import json
import os
import time

import lineage_fold
import lineage_record

_FILE_EXTENSION = ".jsonl"
_MAX_RECORD_BYTES = 1024
_RETENTION_SECONDS = 2 * 24 * 60 * 60
_SAFE_NAME_CHARACTERS = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")


def record_spawn(root_path, session_id, tool_use_id, spawner, agent_type=None,
                 model=None, name=None):
    """A call to the Agent tool, before the agent it starts exists.

    spawner is the agent that made the call, or None for the main thread.

    model is what the call asked for, which is absent whenever the call let the
    agent definition or the parent decide. No effort is recorded here: the one
    on this payload belongs to the spawner, not to the child it is starting.

    name is what the call chose to call the child, and is absent from almost
    every spawn: a name is only given so a running agent can be addressed by
    it. There is nowhere else to read it from afterwards, which is why it is
    recorded here at the one moment it is visible.
    """
    return _append(root_path, session_id, lineage_record.spawn(
        tool_use_id=tool_use_id, spawner=spawner, agent_type=agent_type,
        model=model, name=name))


def record_edge(root_path, session_id, agent_id, parent, tool_use_id, source,
                guess=False, model=None, paired=True):
    """One child and its parent. parent is None when the main thread spawned it.

    tool_use_id ties the edge back to the spawn it came from, which is what
    lets a later tool result correct an earlier claim of the same spawn.

    paired is False when that spawn is one of several the claim could not tell
    apart. It is still accounted for — the pool has to shrink as children start
    — but the model and the name on it belong to no particular child, so
    lineage_fold declines to read them off it.

    model is the model the Agent tool says it resolved, so only a tool result
    edge has one. It is the full model id, and it is right even when the call
    named no model at all.
    """
    return _append(root_path, session_id, lineage_record.edge(
        agent_id=agent_id, parent=parent, tool_use_id=tool_use_id,
        source=source, guess=guess, model=model, paired=paired))


def record_detail(root_path, session_id, agent_id, effort):
    """An agent's own effort, read off a payload that agent itself triggered.

    effort is the level, or NO_EFFORT when the payload carried none because the
    agent's model takes no effort parameter. The two are different answers and
    are stored differently: no record at all is the third case, never observed.
    """
    return _append(root_path, session_id,
                   lineage_record.detail(agent_id=agent_id, effort=effort))


def read(root_path, session_id):
    """One session's lineage, folded and ready to be asked questions of.

    Empty rather than absent when there is no file, nothing that parses, or a
    read that failed: a hook asking who spawned an agent gets "nothing knows"
    from all three, which is the answer it would act on anyway.
    """
    return lineage_fold.SessionLineage(_records(root_path, session_id))


def _records(root_path, session_id):
    """Every well formed record for one session, in the order written."""
    path = _session_path(root_path, session_id)
    if path is None:
        return []
    try:
        with open(path) as lineage_file:
            lines = lineage_file.read().splitlines()
    except Exception:
        return []

    records = []
    for line in lines:
        try:
            record = json.loads(line)
        except Exception:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _append(root_path, session_id, record):
    """One record, written whole or not at all, then the old files swept."""
    try:
        path = _session_path(root_path, session_id)
        if path is None:
            return False
        line = _encode(record)
        if line is None:
            return False

        os.makedirs(os.path.dirname(path), exist_ok=True)
        descriptor = os.open(
            path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(descriptor, line)
        finally:
            os.close(descriptor)

        _prune(root_path)
        return True
    except Exception:
        return False


def _encode(record):
    """The record as one line of bytes within the cap, or None if it cannot be.

    Optional fields go one at a time until it fits. Truncating instead would
    leave a line that no longer parses, which is the one thing a reader of a
    concurrently written file must never see.
    """
    trimmed = dict(record)
    line = _line_bytes(trimmed)
    for key in lineage_record.DROPPABLE_KEYS:
        if len(line) <= _MAX_RECORD_BYTES:
            return line
        trimmed.pop(key, None)
        line = _line_bytes(trimmed)
    return line if len(line) <= _MAX_RECORD_BYTES else None


def _line_bytes(record):
    return (json.dumps(record, separators=(",", ":")) + "\n").encode("utf-8")


def _session_path(root_path, session_id):
    """The file holding one session's records, or None if it cannot be named.

    The session id comes from Claude Code and lands in a path, so anything that
    is not plainly a file name character is replaced rather than trusted.
    """
    if not root_path or not session_id:
        return None
    name = "".join(
        character if character in _SAFE_NAME_CHARACTERS else "_"
        for character in str(session_id))
    if not name:
        return None
    return os.path.join(root_path, name + _FILE_EXTENSION)


def _prune(root_path, now=None):
    """Unlink lineage files nothing has written to for two days."""
    try:
        cutoff = (time.time() if now is None else now) - _RETENTION_SECONDS
        for name in os.listdir(root_path):
            if not name.endswith(_FILE_EXTENSION):
                continue
            path = os.path.join(root_path, name)
            try:
                if os.path.getmtime(path) < cutoff:
                    os.unlink(path)
            except Exception:
                continue
    except Exception:
        return
