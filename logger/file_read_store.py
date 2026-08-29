"""The SQLite table every file read is written to, with what it cost to read.

One table, `file_reads`, in the same database the `logs` table lives in. They
are separate because they answer separate questions: `logs` records what
happened in a session, and this records what reading cost it — which is
telemetry rather than logging, and belongs to the feature that measures a
session rather than to the one that narrates it. Keeping them apart is also
what lets a read be counted without the DEBUG rows in `logs` having to be kept
forever, and what keeps a token estimate out of a table that stores only facts
the harness observed directly.

A read still writes its `logs` row as well. That line is part of the shape of a
session and reads in order beside the events around it; this row is the same
event measured, and is read on its own by file_read_tail.py.

session_id and agent_id are on every row, so a read is traceable to the session
it happened in and to the exact agent — main thread or a subagent at any depth
— that made it, without a lookup. They are the two columns file_read_tail
filters on.

sonnet_tokens and opus_tokens are an estimate of what the file costs to read,
from vault_doctor/token_estimate.py, and they are INTEGER because that is what
an estimate rounds to. Both are NULL together when no file could be measured —
a Glob that read no file's contents, a Grep over a whole directory, a Bash
command whose file this could not pick out, or a file that could not be opened
as text. NULL there means "not measured", never "measured as nothing", which is
the same distinction the `logs` table draws between a NULL and a marker.

Rows are never deleted, for the same reason `logs` rows are not: the point of a
table is that a question can span days.

The connection handling, the WAL settings and the schema-on-demand retry are
sqlite_store.py's, shared with `log_store.py`. Nothing here may disrupt a
session, so a failed append is a False and an unreadable database is no rows.
"""

from collections import namedtuple

import sqlite_store

# One row, in the order the columns are declared. A namedtuple rather than
# sqlite3.Row so a caller reads entry.file_path without knowing it came from
# SQL — the same shape log_store.Entry has, for the same reason.
Entry = namedtuple(
    "Entry",
    "id read_at session_id agent_id tool_name file_path sonnet_tokens "
    "opus_tokens")

_COLUMNS = ("id, read_at, session_id, agent_id, tool_name, file_path, "
            "sonnet_tokens, opus_tokens")

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS file_reads (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    read_at       TEXT NOT NULL,
    session_id    TEXT,
    agent_id      TEXT,
    tool_name     TEXT,
    file_path     TEXT,
    sonnet_tokens INTEGER,
    opus_tokens   INTEGER
)
"""

# Every question asked of this table is about one session — file_read_tail
# takes a session id as its one required argument — so that is the one index
# worth its write cost. Ordering is the primary key's job.
_CREATE_INDEX = ("CREATE INDEX IF NOT EXISTS file_reads_by_session "
                 "ON file_reads(session_id)")

_INSERT = """
INSERT INTO file_reads (read_at, session_id, agent_id, tool_name, file_path,
                        sonnet_tokens, opus_tokens)
VALUES (?, ?, ?, ?, ?, ?, ?)
"""

_SELECT_SINCE = ("SELECT {} FROM file_reads WHERE id > ? ORDER BY id".format(
    _COLUMNS))
_SELECT_LATEST_ID = "SELECT MAX(id) FROM file_reads"


def append(db_path, read_at, session_id=None, agent_id=None, tool_name=None,
           file_path=None, sonnet_tokens=None, opus_tokens=None):
    """One read, as a row. Returns whether it was written.

    read_at is the only field a row cannot do without. Everything else is
    stored as NULL when absent, because a read this could say less about is
    still a read that happened, and a row saying which agent read something
    unnameable is worth more than no row at all.
    """
    values = (read_at, session_id, agent_id, tool_name, file_path,
              sonnet_tokens, opus_tokens)
    return sqlite_store.insert(db_path, _INSERT, values, _create_schema)


def read_since(db_path, last_id):
    """Every read recorded after last_id, oldest first.

    Unfiltered by session on purpose: file_read_tail advances its cursor over
    every row it sees and drops the ones belonging to other sessions itself,
    the same way log_tail drops rows below its level floor. A cursor that
    skipped rows would re-read them on every poll.
    """
    return sqlite_store.read(db_path, _SELECT_SINCE, (last_id,),
                             _rows_to_entries, [])


def latest_id(db_path):
    """The id of the last read recorded, or 0 when there are none.

    Where the tailer starts, so that it prints what happens next rather than
    replaying everything that already has.
    """
    return sqlite_store.read(db_path, _SELECT_LATEST_ID, (),
                             _first_value_or_zero, 0)


def _rows_to_entries(rows):
    return [Entry(*row) for row in rows]


def _first_value_or_zero(rows):
    """MAX(id) over an empty table is a single row holding NULL, not no rows."""
    if not rows or rows[0][0] is None:
        return 0
    return rows[0][0]


def _create_schema(connection):
    with connection:
        connection.execute(_CREATE_TABLE)
        connection.execute(_CREATE_INDEX)
