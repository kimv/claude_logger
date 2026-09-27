"""JSONL lineage sidecar per session: one O_APPEND write per record, read back
folded, records capped whole at 1024 bytes, stale files pruned on append.

Why this file exists and what each record means per
notes/features/agentIds/adrs/parentLineage.md.
"""

import json
import os
import time

from panel import private_folder
from panel.hook import lineage_fold
from panel.hook import lineage_record

_FILE_EXTENSION = ".jsonl"
_MAX_RECORD_BYTES = 1024
_RETENTION_SECONDS = 2 * 24 * 60 * 60
_SAFE_NAME_CHARACTERS = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")


def record_spawn(root_path, session_id, tool_use_id, spawner, agent_type=None,
                 model=None, name=None):
    """A call to the Agent tool, before the agent it starts exists.

    spawner is the agent that made the call, or None for the main thread.
    What a spawn carries and why: notes/features/hook/adrs/modelEffortFromSpawn.md.
    """
    return _append(root_path, session_id, lineage_record.spawn(
        tool_use_id=tool_use_id, spawner=spawner, agent_type=agent_type,
        model=model, name=name))


def record_edge(root_path, session_id, agent_id, parent, tool_use_id, source,
                model=None, paired=True):
    """One child and its parent; parent is None when the main thread spawned it.

    paired False and the tool-result model per
    notes/features/agentIds/adrs/parentLineage.md.
    """
    return _append(root_path, session_id, lineage_record.edge(
        agent_id=agent_id, parent=parent, tool_use_id=tool_use_id,
        source=source, model=model, paired=paired))


def record_detail(root_path, session_id, agent_id, effort):
    """An agent's own effort; NO_EFFORT when its model takes no such parameter.

    No record at all stays the third case: never observed.
    """
    return _append(root_path, session_id,
                   lineage_record.detail(agent_id=agent_id, effort=effort))


def read(root_path, session_id):
    """One session's lineage, folded and ready to be asked questions of.

    Empty rather than absent for a missing file, nothing that parses, or a
    read that failed.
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
    return [record for record in map(_parsed, lines) if record is not None]


def _parsed(line):
    """The line as a dict record, or None for one that will not parse."""
    try:
        record = json.loads(line)
    except Exception:
        return None
    return record if isinstance(record, dict) else None


def _append(root_path, session_id, record):
    """One record, written whole or not at all, then the old files swept."""
    try:
        path = _session_path(root_path, session_id)
        line = _encode(record)
        if path is None or line is None:
            return False
        _write(path, line)
        _prune(root_path)
        return True
    except Exception:
        return False


def _write(path, line):
    """A single os.write to a file opened O_APPEND, so the record lands whole."""
    private_folder.make(os.path.dirname(path))
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(descriptor, line)
    finally:
        os.close(descriptor)


def _encode(record):
    """The record as one line of bytes within the cap, or None if it cannot be.

    Fields are shed whole in DROPPABLE_KEYS order; truncating would leave a
    line that no longer parses.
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

    The session id lands in a path, so anything that is not plainly a file
    name character is replaced rather than trusted.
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
