"""The `compactions` table: append one compaction, and read a session's back.

A compaction is one `compact_boundary` record in an agent's transcript, with
the context either side of it; which figure each side is, and why it is taken
off the transcript rather than off the `events` rows, per
notes/features/telemetry/adrs/compactionsInOwnTable.md.
"""

from collections import namedtuple

from panel.repository import sqlite
from panel.repository.schema import TableSchema

SCHEMA = TableSchema(
    table="compactions",
    columns=(("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
             ("at", "TEXT NOT NULL"),
             ("session_id", "TEXT NOT NULL"),
             ("agent_id", "TEXT NOT NULL"),
             ("boundary_uuid", "TEXT NOT NULL UNIQUE"),
             ("context_before", "INTEGER"),
             ("context_after", "INTEGER")),
    index=("compactions_by_session", "session_id"))

Entry = SCHEMA.row("Entry")

Compaction = namedtuple("Compaction",
                        "agent_id at context_before context_after")

_SELECT_BY_SESSION = """
SELECT agent_id,
       at,
       context_before,
       context_after
FROM compactions
WHERE session_id = ?
ORDER BY at, id
"""


def append(db_path, entry):
    """One Entry as a row; returns whether it was written.

    The NOT NULLs refuse a compaction that cannot say when it happened, whose
    it was, or which boundary it is, and the UNIQUE boundary refuses the same
    compaction a second time, so every hook that sees it can offer it.
    """
    return sqlite.insert(db_path, SCHEMA, tuple(entry))


def by_session(connection, session_id):
    """Every compaction one session's agents went through, oldest first."""
    return sqlite.run_read(connection, _SELECT_BY_SESSION, (session_id,),
                           _rows_as(Compaction), ())


def _rows_as(record):
    """An extractor reading every raw row back as one `record`."""
    def extract(rows):
        return tuple(record(*row) for row in rows)
    return extract
