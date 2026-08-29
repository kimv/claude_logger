"""The SQLite plumbing every table in this harness is written through.

Two tables live in the log database now — `logs`, the record of what happened,
and `file_reads`, the record of what reading cost — and both are written by the
same kind of caller under the same constraints, so the connection handling is
here rather than copied into each. What differs between them is their schema
and their statements, which stay in the module that owns the table.

Several hooks can run at the same moment, each its own short lived process, and
a tailer reads while they write. That is what WAL is for: it lets one writer
and any number of readers work at once, where the default rollback journal
would lock readers out. Writers also get a busy timeout, so a moment of
contention waits rather than failing. Readers open read-only, so a reader can
never take a write lock on the file the session depends on.

The schema is brought up to date on the same path that writes, because a
database written by an older version of a module is the ordinary case rather
than an error. `insert` tries the statement first and only builds the schema
when that fails, since the common case is a database that is already right and
a CREATE is a write where an INSERT alone is enough.

Nothing here may disrupt a session, so every function catches everything and
returns something the caller can carry on with: False for a failed insert, the
caller's own fallback for a read that could not run.
"""

import os
import sqlite3

# Long enough to outlast the contention two hooks firing together can cause,
# short enough that a genuinely stuck database does not hold up a session.
BUSY_TIMEOUT_SECONDS = 5.0


def insert(db_path, statement, values, create_schema):
    """Run one INSERT, building the schema first only if there turns out to be
    a need. Returns whether the row was written.

    A brand new database fails the first insert, gets its schema from
    create_schema, and succeeds on the retry; so does one made before a column
    was added, whose insert fails on the missing column and whose retry follows
    the ALTER that create_schema makes.
    """
    try:
        connection = connect_for_writing(db_path)
    except Exception:
        return False
    try:
        return _insert(connection, statement, values, create_schema)
    finally:
        connection.close()


def _insert(connection, statement, values, create_schema):
    try:
        with connection:
            connection.execute(statement, values)
        return True
    except sqlite3.OperationalError:
        pass
    except Exception:
        return False
    try:
        create_schema(connection)
        with connection:
            connection.execute(statement, values)
        return True
    except Exception:
        return False


def read(db_path, statement, parameters, extract, fallback):
    """Run a read-only query, or hand back the fallback if anything stops it.

    A database that does not exist yet is not an error: it is a table nothing
    has written to, which reads as the fallback the caller named.
    """
    try:
        connection = connect_for_reading(db_path)
    except Exception:
        return fallback
    try:
        return extract(connection.execute(statement, parameters).fetchall())
    except Exception:
        return fallback
    finally:
        connection.close()


def connect_for_writing(db_path):
    """A writable connection, creating the file and its directory if need be."""
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=BUSY_TIMEOUT_SECONDS)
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


def connect_for_reading(db_path):
    """A read-only connection. Raises if the file is not there yet."""
    uri = "file:{}?mode=ro".format(_uri_path(db_path))
    return sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_SECONDS)


def _uri_path(db_path):
    """The path as a SQLite URI needs it: absolute, and ? and # escaped.

    A relative path is resolved here rather than left to the connection,
    because a URI path is read against the process's cwd in a way a plain path
    is not, and the caller's cwd is not something this module gets to assume.
    """
    absolute = os.path.abspath(db_path)
    return absolute.replace("?", "%3f").replace("#", "%23")


def missing_columns(connection, table_info_statement, wanted):
    """Whichever of `wanted` the table does not have a column for yet.

    SQLite has no ADD COLUMN IF NOT EXISTS, so the table is asked what it holds
    first. Rows written before a column existed keep NULL for it, which reads
    as "the writer never said", and is the right answer for a row written by a
    version that could not have known.
    """
    present = {row[1] for row in connection.execute(table_info_statement)}
    return [column for column in wanted if column not in present]
