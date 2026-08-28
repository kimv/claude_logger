"""The SQLite table every log entry is written to.

One table, `logs`, in one database file — `<logs root>/app.db` by default.
Every field a line is made of gets a column of its own, and no formatting is
stored: no ANSI escapes, no separators, no dashed title banner. What a reader
does with those fields is log_format.py's business, and log_tail.py's.

A missing value is a NULL rather than a marker. session_id and agent_id are
mandatory to a caller and NULL only when one was not passed; parent_agent_id is
NULL for an agent that has no parent, and holds one of UNRESOLVED_PARENT_MARKERS
for one whose parent should exist but could not be worked out. Those three
cases print differently and are read back apart, which is why the distinction
lives in the data rather than in a rendered string.

model and effort say what the agent named in agent_id was running as, on every
row rather than only on the subagent ones — that is what makes "which model
wrote this" a question the table can answer instead of a substring search
through messages. They follow the same three way distinction: NULL when the
caller said nothing about them at all, UNKNOWN_MODEL or UNKNOWN_EFFORT when a
session event should have had one and nothing observed it.

Rows are never deleted. A log file rotated daily; this does not, because the
point of a table is that a question can span days.

The schema is brought up to date on the same path that creates it, because a
database written by an older version of this module is the ordinary case rather
than an error: columns added since are ALTERed in, and the rows already there
keep NULL for them.

Several hooks can run at the same moment, each its own short lived process, and
the tailer reads while they write. That is what WAL is for: it lets one writer
and any number of readers work at once, where the default rollback journal
would lock readers out. Writers also get a busy timeout, so a moment of
contention waits rather than failing. Readers open read-only, so a reader can
never take a write lock on the file the session depends on.

Nothing here may disrupt a session, so every function catches everything and
returns something the caller can carry on with: False for a failed append, an
empty list for a database that cannot be read.
"""

import os
import sqlite3
from collections import namedtuple

# One row, in the order the columns are declared. A namedtuple rather than
# sqlite3.Row so a caller reads entry.title without knowing it came from SQL.
Entry = namedtuple(
    "Entry",
    "id logged_at session_id agent_id parent_agent_id model effort tag "
    "message title subtitle")

# What a column holds for a fact a session event should have carried and
# nothing observed, as opposed to the NULL that means the caller never spoke
# about it. Public and defined here because they are values that go into
# columns: callers store them rather than inventing their own markers, and
# log_format prints all three in red. Every reason each one can appear is
# catalogued in notes/Unknown log values.md.
#
# parent_agent_id gets one of three, depending on why the lineage map has no
# edge for the agent, rather than one marker standing in for every cause:
# PARENT_CLAIM_NOT_FOUND when SubagentStart had nothing unclaimed to match
# itself to, PARENT_CLAIM_CONTRADICTED when it did claim a spawn but a later
# tool result proved the claim wrong, and UNKNOWN_PARENT_AGENT_ID as the
# fallback for a genuinely unexpected failure while resolving either.
UNKNOWN_PARENT_AGENT_ID = "UNKNOWN_PARENT_AGENT_ID"
PARENT_CLAIM_NOT_FOUND = "The claim found no match"
PARENT_CLAIM_CONTRADICTED = "The claim was contradicted"
UNKNOWN_MODEL = "UNKNOWN_MODEL"
UNKNOWN_EFFORT = "UNKNOWN_EFFORT"

# Every value parent_agent_id can hold when the lineage map could not name a
# parent, as opposed to NULL for a genuine root. log_format checks membership
# in this rather than equality to one literal, so each cause paints red
# without every caller having to enumerate them by hand.
UNRESOLVED_PARENT_MARKERS = (UNKNOWN_PARENT_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                             PARENT_CLAIM_CONTRADICTED)

# What agent_id holds for the main thread, and what parent_agent_id holds for
# a subagent the main thread spawned directly. Defined here rather than in the
# hook that resolves it, because it is a value stored in a column, like the
# markers above, and log_format reads it too — to tell a direct child of the
# main agent apart from a grandchild when indenting. Three dashes each side, so
# the main thread is unmistakable in the agent id column next to the hex ids of
# the subagents under it.
MAIN_AGENT_ID = "---MAIN AGENT---"

_COLUMNS = ("id, logged_at, session_id, agent_id, parent_agent_id, model, "
            "effort, tag, message, title, subtitle")

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS logs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    logged_at       TEXT NOT NULL,
    session_id      TEXT,
    agent_id        TEXT,
    parent_agent_id TEXT,
    model           TEXT,
    effort          TEXT,
    tag             TEXT NOT NULL,
    message         TEXT NOT NULL,
    title           TEXT,
    subtitle        TEXT
)
"""

# Every question asked of the log so far is about one session, so that is the
# one index worth its write cost. Ordering is the primary key's job.
_CREATE_INDEX = "CREATE INDEX IF NOT EXISTS logs_by_session ON logs(session_id)"

# Columns added after the table already existed in the wild. A database made
# before they did has every other column and none of these, so the schema step
# adds whichever are missing rather than assuming a fresh file. Names are
# module constants and never come from a caller, so interpolating them into the
# statement is safe where a value never would be.
_LATER_COLUMNS = ("model", "effort")
_TABLE_INFO = "PRAGMA table_info(logs)"
_ADD_COLUMN = "ALTER TABLE logs ADD COLUMN {} TEXT"

_INSERT = """
INSERT INTO logs (logged_at, session_id, agent_id, parent_agent_id, model,
                  effort, tag, message, title, subtitle)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

_SELECT_SINCE = ("SELECT {} FROM logs WHERE id > ? ORDER BY id".format(
    _COLUMNS))
_SELECT_LATEST_ID = "SELECT MAX(id) FROM logs"

# Long enough to outlast the contention two hooks firing together can cause,
# short enough that a genuinely stuck database does not hold up a session.
_BUSY_TIMEOUT_SECONDS = 5.0


def append(db_path, logged_at, tag, message, session_id=None, agent_id=None,
           parent_agent_id=None, model=None, effort=None, title=None,
           subtitle=None):
    """One entry, as a row. Returns whether it was written.

    logged_at, tag and message are the three a row cannot do without. The rest
    are optional and are stored as NULL when absent, because absent is a fact
    the reader renders rather than a gap to fill in here.
    """
    values = (logged_at, session_id, agent_id, parent_agent_id, model, effort,
              tag, message, title, subtitle)
    try:
        connection = _connect_for_writing(db_path)
    except Exception:
        return False
    try:
        return _insert(connection, values)
    finally:
        connection.close()


def _insert(connection, values):
    """The row, fixing the schema first only if there turns out to be a need.

    The schema is seen to on demand rather than on every connection because the
    common case is a database that is already right, and a CREATE or an ALTER
    is a write where an INSERT alone is enough. A brand new database fails the
    first insert, gets its schema, and succeeds on the retry; so does one made
    before a column was added, whose insert fails on the missing column and
    whose retry follows the ALTER.
    """
    try:
        with connection:
            connection.execute(_INSERT, values)
        return True
    except sqlite3.OperationalError:
        pass
    except Exception:
        return False
    try:
        _create_schema(connection)
        with connection:
            connection.execute(_INSERT, values)
        return True
    except Exception:
        return False


def read_since(db_path, last_id):
    """Every entry written after last_id, oldest first.

    last_id of 0 reads the whole table. A database that does not exist yet is
    not an error: it is a log nothing has written to, which reads as no rows.
    """
    return _read(db_path, _SELECT_SINCE, (last_id,), _rows_to_entries, [])


def latest_id(db_path):
    """The id of the last entry written, or 0 when there are none.

    Where the tailer starts, so that it prints what happens next rather than
    replaying everything that already has.
    """
    return _read(db_path, _SELECT_LATEST_ID, (), _first_value_or_zero, 0)


def _read(db_path, statement, parameters, extract, fallback):
    """Run a read-only query, or hand back the fallback if anything stops it."""
    try:
        connection = _connect_for_reading(db_path)
    except Exception:
        return fallback
    try:
        return extract(connection.execute(statement, parameters).fetchall())
    except Exception:
        return fallback
    finally:
        connection.close()


def _rows_to_entries(rows):
    return [Entry(*row) for row in rows]


def _first_value_or_zero(rows):
    """MAX(id) over an empty table is a single row holding NULL, not no rows."""
    if not rows or rows[0][0] is None:
        return 0
    return rows[0][0]


def _connect_for_writing(db_path):
    """A writable connection, creating the file and its directory if need be."""
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=_BUSY_TIMEOUT_SECONDS)
    # synchronous=NORMAL is the pairing WAL is designed for: a crash can cost
    # the last transaction, which for a log is cheaper than an fsync on every
    # line a session writes.
    connection.execute("PRAGMA synchronous=NORMAL")
    _enable_wal(connection)
    return connection


def _enable_wal(connection):
    """Put the database in WAL mode, unless another process is already doing it.

    Switching journal mode needs an exclusive lock and, unlike an ordinary
    statement, does not wait for the busy timeout — two hooks starting at the
    same moment on a fresh database will have one of them refused outright.
    That is worth neither a retry nor a failed append: the mode is a property
    of the file, so whoever wins sets it for good, and a connection that missed
    its turn still writes correctly, just with less concurrency than WAL gives.

    Reading the mode first keeps that race to the first write a database ever
    sees, rather than repeating it on every connection.
    """
    try:
        mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        if str(mode).lower() != "wal":
            connection.execute("PRAGMA journal_mode=WAL")
    except Exception:
        return


def _create_schema(connection):
    """The table, its index, and any column added since this file was made."""
    with connection:
        connection.execute(_CREATE_TABLE)
        connection.execute(_CREATE_INDEX)
        _add_missing_columns(connection)


def _add_missing_columns(connection):
    """ALTER in whichever of the later columns this table does not have yet.

    SQLite has no ADD COLUMN IF NOT EXISTS, so the table is asked what it holds
    first. Rows written before the column existed keep NULL for it, which reads
    as "the writer never said", and is the right answer for a row written by a
    version that could not have known.
    """
    present = {row[1] for row in connection.execute(_TABLE_INFO).fetchall()}
    for column in _LATER_COLUMNS:
        if column not in present:
            connection.execute(_ADD_COLUMN.format(column))


def _connect_for_reading(db_path):
    """A read-only connection. Raises if the file is not there yet."""
    uri = "file:{}?mode=ro".format(_uri_path(db_path))
    return sqlite3.connect(uri, uri=True, timeout=_BUSY_TIMEOUT_SECONDS)


def _uri_path(db_path):
    """The path as a SQLite URI needs it: absolute, and ? and # escaped.

    A relative path is resolved here rather than left to the connection,
    because a URI path is read against the process's cwd in a way a plain path
    is not, and the caller's cwd is not something this module gets to assume.
    """
    absolute = os.path.abspath(db_path)
    return absolute.replace("?", "%3f").replace("#", "%23")
