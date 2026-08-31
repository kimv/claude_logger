"""The words one lineage record is written in, and the shapes it reads back as.

Kinds, precedence and the 1024-byte budget per
notes/features/agentIds/adrs/parentLineage.md; model, effort and name capture
per notes/features/hook/adrs/modelEffortFromSpawn.md.
"""

from collections import namedtuple

from panel import clock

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
_PAIRED_KEY = "paired"
_AT_KEY = "at"

_SPAWN_KIND = "spawn"
_EDGE_KIND = "edge"
_DETAIL_KIND = "detail"

SOURCE_CLAIM = "claim"
SOURCE_TOOL_RESULT = "tool_result"

NO_EFFORT = "none"

DROPPABLE_KEYS = (_NAME_KEY, _MODEL_KEY, _AGENT_TYPE_KEY)

Spawn = namedtuple("Spawn", "tool_use_id spawner agent_type model name")

Edge = namedtuple("Edge", "agent_id parent tool_use_id model source paired")

Detail = namedtuple("Detail", "agent_id effort")

Details = namedtuple("Details", "model effort name")

NOTHING_KNOWN = Details(model=None, effort=None, name=None)


def spawn(tool_use_id, spawner, agent_type=None, model=None, name=None):
    """A call to the Agent tool, as the record that says it happened."""
    record = {_KIND_KEY: _SPAWN_KIND, _TOOL_USE_ID_KEY: tool_use_id,
              _SPAWNER_KEY: spawner, _AT_KEY: clock.now_iso()}
    _put(record, _AGENT_TYPE_KEY, agent_type)
    _put(record, _MODEL_KEY, model)
    _put(record, _NAME_KEY, name)
    return record


def edge(agent_id, parent, tool_use_id, source, model=None, paired=True):
    """One child and its parent, as the record that says so.

    paired is written only when it is False, so the ordinary edge costs no
    bytes for it.
    """
    record = {_KIND_KEY: _EDGE_KIND, _AGENT_ID_KEY: agent_id,
              _PARENT_KEY: parent, _TOOL_USE_ID_KEY: tool_use_id,
              _SOURCE_KEY: source, _AT_KEY: clock.now_iso()}
    _put(record, _MODEL_KEY, model)
    if not paired:
        record[_PAIRED_KEY] = False
    return record


def detail(agent_id, effort):
    """An agent's own effort, as the record that says what it ran at."""
    return {_KIND_KEY: _DETAIL_KIND, _AGENT_ID_KEY: agent_id,
            _EFFORT_KEY: effort or NO_EFFORT, _AT_KEY: clock.now_iso()}


def as_spawn(record):
    """The record as a Spawn, or None when it is not a usable one.

    A spawn with no tool use id names nothing a claim could ever match.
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
