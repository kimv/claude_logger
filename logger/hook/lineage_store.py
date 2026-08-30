"""Append-only storage for the agent lineage this project records itself.

No hook payload names a parent, so who spawned whom is worked out from what the
hooks did see and written down here. One file per session,
`<lineage root>/<session id>.jsonl`, holding two kinds of record:

    {"k":"spawn","tool_use_id":...,"spawner":...,"agent_type":...,"model":...,
     "name":...}
    {"k":"edge","agent_id":...,"parent":...,"tool_use_id":...,"src":...,
     "model":...}
    {"k":"detail","agent_id":...,"effort":...}

A spawn is a call to the Agent tool, seen at PreToolUse from inside the agent
making it, and so recorded before the child it starts exists. An edge names a
child and its parent.

A spawn also carries the model the call asked for, because no payload about the
child itself does. An edge from a tool result adds the model the Agent tool
resolved, which is a full model id rather than the alias the call used.

A spawn carries the child's name for the same reason: the `Agent` call is the
only place a name given to a subagent is ever written down, and the child's own
`SubagentStart` carries an id and an agent type and nothing else. Most calls
name no name, since a name is only needed to address a running agent with
SendMessage, and then the child is known by its type instead.

A detail is an agent's own effort, read off a payload the agent itself
triggered. It is separate from the two above because it is the child speaking
rather than the spawner: the effort on a spawner's payload is the spawner's,
and a child on a different model does not run at it.

A null spawner or parent means the main thread, which has no agent id of its
own.

This module stores and folds. Which record to write is decided in agent_ids.py.

Two hooks can run at the same moment, so an append is a single os.write of a
single record to a file opened O_APPEND, and a record is capped at 1024 bytes,
well under PIPE_BUF. That is what makes the write indivisible: concurrent
appends interleave whole records rather than halves of two. Optional fields are
dropped to stay under the cap rather than the line being cut.

Nothing here may disrupt a session, so every function catches everything and
returns something the caller can carry on with: False for a failed append, an
empty list for a file that cannot be read. A record that will not parse is
skipped, so a half-written tail costs one edge instead of the whole map.

Every append also unlinks lineage files last written more than two days ago, so
a session's records do not accumulate forever.
"""

import json
import os
import time
from collections import namedtuple

import time_utils

# Record keys, kept short because they are repeated on every line and the line
# has a byte budget.
_KIND_KEY = "k"
_TOOL_USE_ID_KEY = "tool_use_id"
_SPAWNER_KEY = "spawner"
_AGENT_TYPE_KEY = "agent_type"
_NAME_KEY = "name"
_MODEL_KEY = "model"
_EFFORT_KEY = "effort"
_AGENT_ID_KEY = "agent_id"
_PARENT_KEY = "parent"
_SOURCE_KEY = "src"
_GUESS_KEY = "guess"
_AT_KEY = "at"

_SPAWN_KIND = "spawn"
_EDGE_KIND = "edge"
_DETAIL_KIND = "detail"

# Where an edge came from. A claim is SubagentStart matching itself to a spawn
# nobody else has claimed; a tool result is the Agent tool handing back the id
# of the child it started, which needs no matching and cannot be wrong.
SOURCE_CLAIM = "claim"
SOURCE_TOOL_RESULT = "tool_result"

# Recorded as the effort of an agent whose model takes no effort parameter, so
# that "observed, and there is none" stays distinct from "never observed",
# which is what a missing detail record means.
NO_EFFORT = "none"

# Everything a caller needs from a spawn record, so the key strings above stay
# inside this module.
Spawn = namedtuple("Spawn", "tool_use_id spawner agent_type model name")

# What an agent was started with, as fold_details reports it. Any field is
# None when nothing observed it, which the caller spells out rather than fills.
# `name` is None for the ordinary spawn that named none, and the caller falls
# back to the agent type its own payload carries.
Details = namedtuple("Details", "model effort name")

# One folded edge, before it is reduced to just a parent or just the details.
_Edge = namedtuple("_Edge", "parent tool_use_id model")

_FILE_EXTENSION = ".jsonl"
_MAX_RECORD_BYTES = 1024
# Dropped in this order when a record would otherwise exceed the cap, least
# missed first: a name is what a child would have been called, a model what it
# would have been logged as, and an agent type is only needed while a claim is
# still looking for its spawn. None of the three is needed to resolve a parent
# that is already known.
_DROPPABLE_KEYS = (_NAME_KEY, _MODEL_KEY, _AGENT_TYPE_KEY)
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
    record = {
        _KIND_KEY: _SPAWN_KIND,
        _TOOL_USE_ID_KEY: tool_use_id,
        _SPAWNER_KEY: spawner,
        _AT_KEY: _now(),
    }
    if agent_type is not None:
        record[_AGENT_TYPE_KEY] = agent_type
    if model is not None:
        record[_MODEL_KEY] = model
    if name is not None:
        record[_NAME_KEY] = name
    return _append(root_path, session_id, record)


def record_edge(root_path, session_id, agent_id, parent, tool_use_id, source,
                guess=False, model=None):
    """One child and its parent. parent is None when the main thread spawned it.

    tool_use_id ties the edge back to the spawn it came from, which is what
    lets a later tool result correct an earlier claim of the same spawn.

    model is the model the Agent tool says it resolved, so only a tool result
    edge has one. It is the full model id, and it is right even when the call
    named no model at all.
    """
    record = {
        _KIND_KEY: _EDGE_KIND,
        _AGENT_ID_KEY: agent_id,
        _PARENT_KEY: parent,
        _TOOL_USE_ID_KEY: tool_use_id,
        _SOURCE_KEY: source,
        _GUESS_KEY: bool(guess),
        _AT_KEY: _now(),
    }
    if model is not None:
        record[_MODEL_KEY] = model
    return _append(root_path, session_id, record)


def record_detail(root_path, session_id, agent_id, effort):
    """An agent's own effort, read off a payload that agent itself triggered.

    effort is the level, or NO_EFFORT when the payload carried none because the
    agent's model takes no effort parameter. The two are different answers and
    are stored differently: no record at all is the third case, never observed.
    """
    record = {
        _KIND_KEY: _DETAIL_KIND,
        _AGENT_ID_KEY: agent_id,
        _EFFORT_KEY: effort or NO_EFFORT,
        _AT_KEY: _now(),
    }
    return _append(root_path, session_id, record)


def read(root_path, session_id):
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


def spawns(records):
    """The spawn records, oldest first."""
    found = []
    for record in records:
        if record.get(_KIND_KEY) != _SPAWN_KIND:
            continue
        tool_use_id = record.get(_TOOL_USE_ID_KEY)
        if not tool_use_id:
            continue
        found.append(Spawn(
            tool_use_id=tool_use_id,
            spawner=record.get(_SPAWNER_KEY),
            agent_type=record.get(_AGENT_TYPE_KEY),
            model=record.get(_MODEL_KEY),
            name=record.get(_NAME_KEY),
        ))
    return found


def claimed_tool_use_ids(records):
    """The spawns some edge already accounts for, so no two agents claim one."""
    claimed = set()
    for record in records:
        if record.get(_KIND_KEY) != _EDGE_KIND:
            continue
        tool_use_id = record.get(_TOOL_USE_ID_KEY)
        if tool_use_id:
            claimed.add(tool_use_id)
    return claimed


def fold_edges(records):
    """The records collapsed to {agent id: parent}, where None is the main thread.

    A later edge beats an earlier one, and an edge from a tool result beats a
    claim whatever the order, because the tool result is the Agent tool naming
    its own child rather than a match made on agent type. A claim the tool
    results contradict — it took a spawn that turned out to belong to another
    agent — is dropped rather than kept, so that agent reads as unresolved
    instead of wrongly parented.
    """
    try:
        return {agent_id: edge.parent
                for agent_id, edge in _fold(records).items()}
    except Exception:
        return {}


def fold_details(records):
    """The records collapsed to {agent id: Details}.

    The model comes from the spawn that started the agent, preferring what the
    Agent tool resolved over what the call asked for. The resolved one is a
    full model id and is present even when the call named no model, but it only
    arrives with the tool result, which for an ordinary spawn lands after the
    child has already started.

    The effort comes from the agent's own detail record and from nowhere else,
    so it is absent until something the agent itself triggered has been seen.
    An agent with a detail but no edge still appears here: its effort is known
    even though its spawn was not.

    The name comes from the spawn alone. Nothing corrects it later the way a
    tool result corrects the model, because the `Agent` tool hands back the
    child's id and type and never the name the call chose for it.

    Any field is None when nothing observed it, and is left that way rather
    than guessed at.
    """
    try:
        spawn_of = {spawn.tool_use_id: spawn for spawn in spawns(records)}
        efforts = _fold_efforts(records)
        details = {}
        for agent_id, edge in _fold(records).items():
            spawn = spawn_of.get(edge.tool_use_id)
            details[agent_id] = Details(
                model=edge.model or (spawn.model if spawn else None),
                effort=efforts.get(agent_id),
                name=spawn.name if spawn else None)
        for agent_id, effort in efforts.items():
            if agent_id not in details:
                details[agent_id] = Details(
                    model=None, effort=effort, name=None)
        return details
    except Exception:
        return {}


def _fold_efforts(records):
    """{agent id: effort} over the detail records, the last one written winning."""
    efforts = {}
    for record in records:
        if record.get(_KIND_KEY) != _DETAIL_KIND:
            continue
        agent_id = record.get(_AGENT_ID_KEY)
        effort = record.get(_EFFORT_KEY)
        if agent_id and effort:
            efforts[agent_id] = effort
    return efforts


def contradicted_agents(records):
    """Agent ids whose SubagentStart claim a later tool result gave to someone else.

    Distinct from an agent with no claim at all: this one happened and is
    provably wrong, rather than there being nothing to fold in the first
    place. A caller that only needs the surviving parents wants fold_edges;
    this is for one that also wants to say why a dropped claim is missing.
    """
    try:
        claims, _, owner_of_spawn = _fold_parts(records)
        return {agent_id for agent_id, edge in claims.items()
                if owner_of_spawn.get(edge.tool_use_id, agent_id) != agent_id}
    except Exception:
        return set()


def _fold_parts(records):
    """One walk over the edge records: claims, confirmed edges, and which
    agent a tool result gave each spawn to.

    Shared by _fold and contradicted_agents so the two can never disagree
    about which claim a tool result proved wrong.
    """
    claims = {}
    confirmed = {}
    owner_of_spawn = {}
    for record in records:
        if record.get(_KIND_KEY) != _EDGE_KIND:
            continue
        agent_id = record.get(_AGENT_ID_KEY)
        if not agent_id:
            continue
        edge = _Edge(parent=record.get(_PARENT_KEY),
                     tool_use_id=record.get(_TOOL_USE_ID_KEY),
                     model=record.get(_MODEL_KEY))
        if record.get(_SOURCE_KEY) == SOURCE_TOOL_RESULT:
            confirmed[agent_id] = edge
            if edge.tool_use_id:
                owner_of_spawn[edge.tool_use_id] = agent_id
        else:
            claims[agent_id] = edge
    return claims, confirmed, owner_of_spawn


def _fold(records):
    """The edge records collapsed to {agent id: _Edge}, tool results winning.

    The one walk behind both fold_edges and fold_details, so the two can never
    disagree about which edge an agent ended up with.
    """
    claims, confirmed, owner_of_spawn = _fold_parts(records)
    folded = {}
    for agent_id, edge in claims.items():
        if owner_of_spawn.get(edge.tool_use_id, agent_id) != agent_id:
            continue
        folded[agent_id] = edge
    folded.update(confirmed)
    return folded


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
    for key in _DROPPABLE_KEYS:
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


def _now():
    return time_utils.current_time_pretty()
