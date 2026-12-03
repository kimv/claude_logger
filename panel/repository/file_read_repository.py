"""The `file_reads` table: append, per-agent totals, and activity.

`chars` counts what the read put into the context, per
notes/features/telemetry/adrs/measureWhatReachedContext.md — NULL is "not
measured", never zero. Judgement between an agent's groups lives in
panel/claims.py, per notes/features/telemetry/adrs/panelCountsEverySecond.md.
"""

from collections import namedtuple

from panel.repository import sqlite
from panel.repository.event_repository import SessionSeen
from panel.repository.schema import TableSchema

OUTPUT_ESTIMATE = "output"

SCHEMA = TableSchema(
    table="file_reads",
    columns=(("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
             ("at", "TEXT NOT NULL"),
             ("session_id", "TEXT NOT NULL"),
             ("agent_id", "TEXT NOT NULL"),
             ("parent_agent_id", "TEXT"),
             ("tool_name", "TEXT"),
             ("file_path", "TEXT"),
             ("chars", "INTEGER"),
             ("read_range", "TEXT"),
             ("estimate_of", "TEXT")),
    index=("file_reads_by_session", "session_id"))

Entry = SCHEMA.row("Entry")

AgentTotals = namedtuple(
    "AgentTotals",
    "agent_id parent_agent_id files chars unmeasured first_id last_read_at")

Read = namedtuple("Read", "agent_id tool_name file_path chars read_range "
                          "estimate_of at")

_SELECT_TOTALS_BY_AGENT = """
SELECT agent_id,
       parent_agent_id,
       COUNT(*),
       SUM(chars),
       SUM(CASE WHEN chars IS NULL THEN 1 ELSE 0 END),
       MIN(id),
       MAX(at)
FROM file_reads
WHERE session_id = ? AND agent_id <> '' AND at >= ?
GROUP BY agent_id, parent_agent_id
ORDER BY MIN(id)
"""

_SELECT_READS_BY_AGENT = """
SELECT agent_id, tool_name, file_path, chars, read_range, estimate_of, at
FROM file_reads
WHERE session_id = ? AND agent_id <> ''
ORDER BY id
"""

_SELECT_SESSIONS_ACTIVE_SINCE = """
SELECT session_id
FROM file_reads
WHERE session_id <> '' AND agent_id <> ''
GROUP BY session_id
HAVING MAX(at) >= ?
ORDER BY MIN(id)
"""

_SELECT_SESSIONS_LAST_SEEN = """
SELECT session_id,
       MAX(at)
FROM file_reads
WHERE session_id <> '' AND agent_id <> ''
GROUP BY session_id
ORDER BY MAX(at) DESC, MAX(id) DESC
"""


def append(db_path, entry):
    """One Entry as a row; `at` filled by the caller from panel.clock.now_iso().

    Returns whether it was written. `chars` stays NULL when nothing measured;
    `read_range` is NULL for a whole-file read; `estimate_of` is NULL when what
    was counted is a file's own content and OUTPUT_ESTIMATE when it is what a
    command printed
    (notes/features/telemetry/adrs/measureWhatReachedContext.md).
    """
    return sqlite.insert(db_path, SCHEMA, tuple(entry))


def totals_by_agent(connection, session_id, kept_from=None):
    """One AgentTotals per (agent, claimed parent), oldest group first.

    Only reads made at or after `kept_from`, so a compaction takes what it
    dropped off the figure
    (notes/features/telemetry/adrs/cutAtTheCompaction.md). SUM(chars) skips
    NULLs and over nothing but NULLs stays None — unmeasured reads are
    counted, never billed as zero. Groups are settled in panel/claims.py.
    """
    return sqlite.run_read(connection, _SELECT_TOTALS_BY_AGENT,
                           (session_id, kept_from or ""),
                           _rows_as(AgentTotals), ())


def reads_by_agent(connection, session_id):
    """Every read of a session as a Read, oldest first: the rows panel/page.py
    ranks by cost under each agent, where totals_by_agent gives only their sum."""
    return sqlite.run_read(connection, _SELECT_READS_BY_AGENT,
                           (session_id,), _rows_as(Read), ())


def sessions_active_since(connection, cutoff_iso):
    """Sessions naming session and agent with MAX(at) >= cutoff_iso; HAVING
    over the group keeps the MIN(id) order stable as the window slides."""
    return sqlite.run_read(connection, _SELECT_SESSIONS_ACTIVE_SINCE,
                           (cutoff_iso,), _first_values, ())


def sessions_last_seen(connection):
    """Every session that read with its newest stamp, newest first."""
    return sqlite.run_read(connection, _SELECT_SESSIONS_LAST_SEEN, (),
                           _rows_as(SessionSeen), ())


def _rows_as(record):
    """An extractor reading every raw row back as one `record`."""
    def extract(rows):
        return tuple(record(*row) for row in rows)
    return extract


def _first_values(rows):
    return tuple(row[0] for row in rows)
