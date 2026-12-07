"""The `events` table: append, plus the panel's per-agent and activity reads.

Marker semantics per notes/unknownLogValues.md; disagreements between one
agent's rows are settled in panel/claims.py, never here.
"""

from collections import namedtuple

from panel.repository import sqlite
from panel.repository.schema import TableSchema

SCHEMA = TableSchema(
    table="events",
    columns=(("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
             ("at", "TEXT NOT NULL"),
             ("session_id", "TEXT NOT NULL"),
             ("session_name", "TEXT"),
             ("agent_id", "TEXT NOT NULL"),
             ("agent_name", "TEXT"),
             ("parent_agent_id", "TEXT"),
             ("model", "TEXT"),
             ("effort", "TEXT"),
             ("skill", "TEXT"),
             ("context_tokens", "INTEGER"),
             ("start_source", "TEXT"),
             ("project", "TEXT")),
    index=("events_by_session", "session_id"))

COMPACT_SOURCE = "compact"

Entry = SCHEMA.row("Entry")

AgentSkill = namedtuple("AgentSkill", "agent_id skill")
AgentModel = namedtuple("AgentModel", "agent_id model last_id")
AgentEffort = namedtuple("AgentEffort", "agent_id effort last_id")
AgentName = namedtuple(
    "AgentName", "agent_id agent_name session_name last_id project first_id",
    defaults=(None, None))
AgentContext = namedtuple("AgentContext", "agent_id context_tokens last_id")
AgentSeen = namedtuple("AgentSeen", "agent_id parent_agent_id last_id")
AgentCompactions = namedtuple("AgentCompactions", "agent_id count")
SessionSeen = namedtuple("SessionSeen", "session_id last_at")

_SELECT_SKILLS_BY_AGENT = """
SELECT agent_id,
       skill
FROM events
WHERE session_id = ? AND agent_id <> '' AND skill IS NOT NULL AND at >= ?
GROUP BY agent_id, skill
ORDER BY MIN(id)
"""

_SELECT_COMPACTION_BOUNDARY = """
SELECT MAX(at)
FROM events
WHERE session_id = ? AND start_source = ?
"""

_SELECT_COMPACTIONS_BY_AGENT = """
SELECT agent_id,
       COUNT(*)
FROM events
WHERE session_id = ? AND start_source = ?
GROUP BY agent_id
ORDER BY MIN(id)
"""

_SELECT_MODELS_BY_AGENT = """
SELECT agent_id,
       model,
       MAX(id)
FROM events
WHERE session_id = ? AND agent_id <> ''
GROUP BY agent_id, model
ORDER BY MAX(id)
"""

_SELECT_EFFORTS_BY_AGENT = """
SELECT agent_id,
       effort,
       MAX(id)
FROM events
WHERE session_id = ? AND agent_id <> ''
GROUP BY agent_id, effort
ORDER BY MAX(id)
"""

_SELECT_NAMES_BY_AGENT = """
SELECT agent_id,
       agent_name,
       session_name,
       MAX(id),
       project,
       MIN(id)
FROM events
WHERE session_id = ? AND agent_id <> ''
GROUP BY agent_id, agent_name, session_name, project
ORDER BY MAX(id)
"""

_SELECT_CONTEXT_BY_AGENT = """
SELECT events.agent_id,
       events.context_tokens,
       events.id
FROM events
JOIN (SELECT agent_id, MAX(id) AS last_id
      FROM events
      WHERE session_id = ? AND agent_id <> ''
        AND context_tokens IS NOT NULL
      GROUP BY agent_id) newest
  ON events.agent_id = newest.agent_id AND events.id = newest.last_id
ORDER BY events.id
"""

_SELECT_AGENTS_BY_SESSION = """
SELECT agent_id,
       parent_agent_id,
       MAX(id)
FROM events
WHERE session_id = ? AND agent_id <> ''
GROUP BY agent_id, parent_agent_id
ORDER BY MIN(id)
"""

_SELECT_SESSIONS_ACTIVE_SINCE = """
SELECT session_id
FROM events
WHERE session_id <> '' AND agent_id <> ''
GROUP BY session_id
HAVING MAX(at) >= ?
ORDER BY MIN(id)
"""

_SELECT_SESSIONS_LAST_SEEN = """
SELECT session_id,
       MAX(at)
FROM events
WHERE session_id <> '' AND agent_id <> ''
GROUP BY session_id
ORDER BY MAX(at) DESC, MAX(id) DESC
"""


def append(db_path, entry):
    """One Entry as a row; `at` filled by the caller from panel.clock.now_iso().

    Returns whether it was written. The three NOT NULLs refuse a row that
    cannot say when it happened, which session, or which agent.
    """
    return sqlite.insert(db_path, SCHEMA, tuple(entry))


def skills_by_agent(connection, session_id, kept_from=None):
    """Each skill an agent reached for, once, in first-use order; only those
    named at or after `kept_from`, which the loader's own fresh row restores
    (notes/features/telemetry/adrs/cutAtTheCompaction.md)."""
    return sqlite.run_read(connection, _SELECT_SKILLS_BY_AGENT,
                           (session_id, kept_from or ""),
                           _rows_as(AgentSkill), ())


def compaction_boundary(connection, session_id):
    """When this session last compacted, as the stamp its rows store, or None
    for a session that never has."""
    return sqlite.run_read(connection, _SELECT_COMPACTION_BOUNDARY,
                           (session_id, COMPACT_SOURCE), _one_value, None)


def compactions_by_agent(connection, session_id):
    """One AgentCompactions per agent of this session that compacted: one
    `compact` row per compaction, since the loader's rows never carry the
    source, filed under the agent whose context it was."""
    return sqlite.run_read(connection, _SELECT_COMPACTIONS_BY_AGENT,
                           (session_id, COMPACT_SOURCE),
                           _rows_as(AgentCompactions), ())


def models_by_agent(connection, session_id):
    """One AgentModel per (agent, distinct model), a NULL an answer too;
    panel/claims.py settles disagreements by last_id."""
    return sqlite.run_read(connection, _SELECT_MODELS_BY_AGENT,
                           (session_id,), _rows_as(AgentModel), ())


def efforts_by_agent(connection, session_id):
    """One AgentEffort per (agent, distinct effort), settled like models —
    its own query so a late-observed effort never rides a model fold."""
    return sqlite.run_read(connection, _SELECT_EFFORTS_BY_AGENT,
                           (session_id,), _rows_as(AgentEffort), ())


def names_by_agent(connection, session_id):
    """One AgentName per (agent, distinct names and project), session_name and
    project riding along; panel/claims.py settles disagreements by last_id, and
    the project a session started in by first_id."""
    return sqlite.run_read(connection, _SELECT_NAMES_BY_AGENT,
                           (session_id,), _rows_as(AgentName), ())


def context_by_agent(connection, session_id):
    """Each agent's newest measured context; a row that measured nothing
    never blanks the figure, and an agent never measured is absent."""
    return sqlite.run_read(connection, _SELECT_CONTEXT_BY_AGENT,
                           (session_id,), _rows_as(AgentContext), ())


def agents_by_session(connection, session_id):
    """Every agent heard from in one session, with each parent it claimed,
    oldest agent first; panel/claims.py settles disagreements by last_id."""
    return sqlite.run_read(connection, _SELECT_AGENTS_BY_SESSION,
                           (session_id,), _rows_as(AgentSeen), ())


def sessions_active_since(connection, cutoff_iso):
    """Sessions naming session and agent with MAX(at) >= cutoff_iso; HAVING
    over the group keeps the MIN(id) order stable as the window slides."""
    return sqlite.run_read(connection, _SELECT_SESSIONS_ACTIVE_SINCE,
                           (cutoff_iso,), _first_values, ())


def sessions_last_seen(connection):
    """Every session heard from with its newest stamp, newest first."""
    return sqlite.run_read(connection, _SELECT_SESSIONS_LAST_SEEN, (),
                           _rows_as(SessionSeen), ())


def _rows_as(record):
    """An extractor reading every raw row back as one `record`."""
    def extract(rows):
        return tuple(record(*row) for row in rows)
    return extract


def _first_values(rows):
    return tuple(row[0] for row in rows)


def _one_value(rows):
    """The single cell an aggregate selects, or None when it aggregated
    nothing — MAX over no rows is a row holding NULL, not no row."""
    return rows[0][0] if rows else None
