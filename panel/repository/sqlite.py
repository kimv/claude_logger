"""The one sqlite3 import in v2: WAL writer connections, read-only reader
connections, inserts that build the declared schema only on a fresh file,
and reads that always hand back something the panel can draw.
"""

import os
import sqlite3

BUSY_TIMEOUT_SECONDS = 5.0


def insert(db_path, schema, values):
    """Run one INSERT, building table and index first only if it fails.

    Returns whether the row was written; never raises.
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
    """The optimistic INSERT, and one retry behind the schema build."""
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
    """The declared table and its index, both IF NOT EXISTS."""
    connection.execute(schema.create_table)
    if schema.create_index:
        connection.execute(schema.create_index)


def run_read(connection, statement, parameters, extract, fallback):
    """Fetch rows or hand back the fallback; extract runs outside the except
    so a drifted row shape raises rather than reading as empty."""
    try:
        rows = connection.execute(statement, parameters).fetchall()
    except Exception:
        return fallback
    return extract(rows)


def connect_for_writing(db_path):
    """A writable connection: directory made, synchronous=NORMAL, WAL."""
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(db_path, timeout=BUSY_TIMEOUT_SECONDS)
    connection.execute("PRAGMA synchronous=NORMAL")
    _enable_wal(connection)
    return connection


def _enable_wal(connection):
    """Read the mode before switching: the switch skips the busy timeout, so
    the loser of a first-write race swallows the refusal and still writes."""
    try:
        mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        if str(mode).lower() != "wal":
            connection.execute("PRAGMA journal_mode=WAL")
    except Exception:
        return


def read_connection(db_path):
    """A read-only connection with the busy timeout, or None for a database
    nothing has written yet."""
    uri = "file:{}?mode=ro".format(_uri_path(db_path))
    try:
        return sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_SECONDS)
    except Exception:
        return None


def hold_snapshot(connection):
    """Every read on `connection` from here to its close sees one moment of
    the database: sqlite3 opens no transaction for a SELECT, so without this
    a row written between two queries of a tick is in one and not the other.
    A None connection, or a database that refuses, reads as it did before."""
    try:
        connection.execute("BEGIN")
    except Exception:
        return


def _uri_path(db_path):
    """Absolute, with % escaped before ? and # so it cannot eat their escapes."""
    absolute = os.path.abspath(db_path)
    for character, escaped in (("%", "%25"), ("?", "%3f"), ("#", "%23")):
        absolute = absolute.replace(character, escaped)
    return absolute
