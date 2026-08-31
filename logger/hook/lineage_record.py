"""The words one lineage record is written in, and the shapes it reads back as.

A lineage file is JSON, one record per line, and until now the key strings that
name its fields were spelled in the module that writes them and read back by
the module that folds them — which was the same module only because nothing had
separated the two. Once they are apart, whichever half held the strings would
have to be imported by the other for no reason but the vocabulary. So the
vocabulary lives here and neither half imports the other.

Three kinds, all of them written by lineage_store and read by lineage_fold:

    spawn    a call to the Agent tool, seen from inside the agent making it and
             so recorded before the child it starts exists.
    edge     a child and its parent, from a claim or from a tool result.
    detail   an agent's own effort, off a payload that agent itself triggered.

The keys are short because every record carries them and the line has a byte
budget — 1024 bytes, which is what keeps a concurrent append indivisible.
DROPPABLE_KEYS is the order they are given up in when a record would otherwise
exceed it, least missed first.

Reading is total: a record that is not the kind asked for, or that is missing
what makes it that kind, reads back as None rather than raising. A lineage file
is written by concurrent processes and read by a hook that must not fail, so a
line that makes no sense costs that line and nothing else.
"""

from collections import namedtuple

import time_utils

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
_PAIRED_KEY = "paired"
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

# Dropped in this order when a record would otherwise exceed the cap, least
# missed first: a name is what a child would have been called, a model what it
# would have been logged as, and an agent type is only needed while a claim is
# still looking for its spawn. None of the three is needed to resolve a parent
# that is already known.
DROPPABLE_KEYS = (_NAME_KEY, _MODEL_KEY, _AGENT_TYPE_KEY)

# Everything a caller needs from a spawn record, so the key strings above stay
# inside this module.
Spawn = namedtuple("Spawn", "tool_use_id spawner agent_type model name")

# One edge as written, before the folding decides which of an agent's edges
# wins. `source` is what that decision turns on. `paired` is whether the spawn
# this edge names is the one that started the agent, or merely one of several
# it accounted for without being able to tell them apart.
Edge = namedtuple("Edge", "agent_id parent tool_use_id model source paired")

# One agent's own effort, as its stop recorded it.
Detail = namedtuple("Detail", "agent_id effort")

# What an agent was started with, as the fold reports it. Any field is None
# when nothing observed it, which the caller spells out rather than fills.
# `name` is None for the ordinary spawn that named none, and the caller falls
# back to the agent type its own payload carries.
Details = namedtuple("Details", "model effort name")

# The answer for an agent the lineage has never heard of, and for a read that
# failed. Spelled once so the two cases cannot drift apart.
NOTHING_KNOWN = Details(model=None, effort=None, name=None)


def spawn(tool_use_id, spawner, agent_type=None, model=None, name=None):
    """A call to the Agent tool, as the record that says it happened."""
    record = {_KIND_KEY: _SPAWN_KIND, _TOOL_USE_ID_KEY: tool_use_id,
              _SPAWNER_KEY: spawner, _AT_KEY: _now()}
    _put(record, _AGENT_TYPE_KEY, agent_type)
    _put(record, _MODEL_KEY, model)
    _put(record, _NAME_KEY, name)
    return record


def edge(agent_id, parent, tool_use_id, source, guess=False, model=None,
         paired=True):
    """One child and its parent, as the record that says so.

    paired is written only when it is False, so the ordinary edge costs no
    bytes for it and a record written before the field existed reads as the
    pairing it was.
    """
    record = {_KIND_KEY: _EDGE_KIND, _AGENT_ID_KEY: agent_id,
              _PARENT_KEY: parent, _TOOL_USE_ID_KEY: tool_use_id,
              _SOURCE_KEY: source, _GUESS_KEY: bool(guess), _AT_KEY: _now()}
    _put(record, _MODEL_KEY, model)
    if not paired:
        record[_PAIRED_KEY] = False
    return record


def detail(agent_id, effort):
    """An agent's own effort, as the record that says what it ran at."""
    return {_KIND_KEY: _DETAIL_KIND, _AGENT_ID_KEY: agent_id,
            _EFFORT_KEY: effort or NO_EFFORT, _AT_KEY: _now()}


def as_spawn(record):
    """The record as a Spawn, or None when it is not a usable one.

    A spawn with no tool use id names nothing a claim could ever match, so it
    is no more a spawn than a record of another kind is.
    """
    if record.get(_KIND_KEY) != _SPAWN_KIND or not record.get(
            _TOOL_USE_ID_KEY):
        return None
    return Spawn(tool_use_id=record.get(_TOOL_USE_ID_KEY),
                 spawner=record.get(_SPAWNER_KEY),
                 agent_type=record.get(_AGENT_TYPE_KEY),
                 model=record.get(_MODEL_KEY),
                 name=record.get(_NAME_KEY))


def as_edge(record):
    """The record as an Edge, or None when it is not a usable one."""
    if record.get(_KIND_KEY) != _EDGE_KIND or not record.get(_AGENT_ID_KEY):
        return None
    return Edge(agent_id=record.get(_AGENT_ID_KEY),
                parent=record.get(_PARENT_KEY),
                tool_use_id=record.get(_TOOL_USE_ID_KEY),
                model=record.get(_MODEL_KEY),
                source=record.get(_SOURCE_KEY),
                paired=record.get(_PAIRED_KEY, True))


def as_detail(record):
    """The record as a Detail, or None when it is not a usable one."""
    if record.get(_KIND_KEY) != _DETAIL_KIND:
        return None
    agent_id, effort = record.get(_AGENT_ID_KEY), record.get(_EFFORT_KEY)
    if not agent_id or not effort:
        return None
    return Detail(agent_id=agent_id, effort=effort)


def _put(record, key, value):
    """Set an optional field, leaving it out entirely when nothing named it."""
    if value is not None:
        record[key] = value


def _now():
    return time_utils.current_time_pretty()
