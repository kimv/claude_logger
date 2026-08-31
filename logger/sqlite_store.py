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

What the schema *is* comes from table_schema.py as a declaration, and this is
the only place it is ever run. It used to arrive as a callback the store handed
its live connection to, which had the store's caller executing statements on a
connection the store owned and was about to close — an inversion that made the
lifetime of that connection two modules' business instead of one's.

Nothing here may disrupt a session, so every function catches everything and
returns something the caller can carry on with: False for a failed insert, the
caller's own fallback for a read that could not run.
"""

import os
import sqlite3

# Long enough to outlast the contention two hooks firing together can cause,
# short enough that a genuinely stuck database does not hold up a session.
BUSY_TIMEOUT_SECONDS = 5.0


def insert(db_path, schema, values):
    """Run one INSERT, building the schema first only if there turns out to be
    a need. Returns whether the row was written.

    A brand new database fails the first insert, gets the declared schema, and
    succeeds on the retry; so does one made before a column was added, whose
    insert fails on the missing column and whose retry follows the ALTER.
    """
    try:
        connection = connect_for_writing(db_path)
    except Exception:
        return False
    try:
        return _insert(connection, schema, values)
    finally:
        connection.close()


def _insert(connection, schema, values):
    try:
        with connection:
            connection.execute(schema.insert, values)
        return True
    except sqlite3.OperationalError:
        pass
    except Exception:
        return False
    try:
        _build(connection, schema)
        with connection:
            connection.execute(schema.insert, values)
        return True
    except Exception:
        return False


def _build(connection, schema):
    """The table, its index, and any column added since the file was made.

    BEGIN IMMEDIATE rather than `with connection:`, which holds nothing
    together here: sqlite3 opens a transaction of its own only before an
    INSERT, UPDATE, DELETE or REPLACE, so a PRAGMA and the ALTERs it decides
    autocommit one at a time. A rival migrating in between then makes an ALTER
    raise `duplicate column name` and every writer but the first loses its row.
    Taking the write lock before the read makes that rival wait for an answer
    still true when it reads it; the busy timeout covers the wait.
    """
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute(schema.create_table)
        if schema.create_index:
            connection.execute(schema.create_index)
        present = {row[1] for row in connection.execute(schema.table_info)}
        for statement in schema.add_columns_missing_from(present):
            connection.execute(statement)
    except Exception:
        connection.rollback()
        raise
    connection.commit()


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
    """The path as a SQLite URI needs it: absolute, and % ? # escaped.

    A relative path is resolved here rather than left to the connection,
    because a URI path is read against the process's cwd in a way a plain path
    is not, and the caller's cwd is not something this module gets to assume.

    % is escaped first, and has to be: SQLite percent-decodes the path, so a %
    escaped after the others would eat the escapes they just wrote.
    """
    absolute = os.path.abspath(db_path)
    for character, escaped in (("%", "%25"), ("?", "%3f"), ("#", "%23")):
        absolute = absolute.replace(character, escaped)
    return absolute
