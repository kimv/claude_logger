"""Whether a database predates a table's later columns, and how to say so.

A `later` column is added on the write path: sqlite_store._build ALTERs the
table the first time an insert fails against it. Until that write lands, every
SELECT naming one of those columns raises and comes back as the reader's
fallback — no rows, from a table that is full of them.

A reader may say so and may not fix it. PRAGMA table_info answers on a
read-only connection, where the ALTER that would migrate the file raises
`attempt to write a readonly database`; migrating from a reader was rejected
outright, because a reader taking a write lock on the file a live session
depends on is the one thing sqlite_store.py exists to prevent —
notes/features/telemetry/adrs/readInOwnTable.md.

So both readers say it instead of fixing it: log_tail.py before its first poll,
naming the columns this database actually lacks, and session_panel.py in the
frame it prints when a named session drew nothing, which names every later
column of both tables because it is guessing at a cause rather than reporting
one.
"""

import file_read_store
import log_store
import sqlite_store

# The two tables of the log database, for a message that has to name the
# columns a blank frame could be blank for without having asked the file.
LOG_DATABASE = (log_store.SCHEMA, file_read_store.SCHEMA)

_NOTICE = (
    "This database predates {}, so every read of that table comes back empty "
    "until a live session writes to it once, which migrates it.")


def missing_later_columns(db_path, schema):
    """Which of a schema's later columns this database's table has not got.

    A database that is not there, and a table that has not been created yet,
    are both missing nothing: a file nothing has written to is not an old one.
    """
    present = sqlite_store.read(db_path, schema.table_info, (),
                                _column_names, set())
    if not present:
        return ()
    return tuple(name for name in schema.later if name not in present)


def notice(db_path, schema):
    """The sentence for a database too old to read, or None when it is not."""
    missing = missing_later_columns(db_path, schema)
    if not missing:
        return None
    return _NOTICE.format(_columns_of(schema.table, missing))


def later_columns_phrase(schemas=LOG_DATABASE):
    """Every later column these tables hold, named table by table.

    What a database from before them lacks, for a message written where no
    read has happened to say which of them this one is actually missing.
    """
    return " or ".join(_columns_of(schema.table, schema.later)
                       for schema in schemas)


def _columns_of(table, columns):
    """One table's share of the sentence."""
    return "`{}`'s {}".format(table, ", ".join(columns))


def _column_names(rows):
    """The names in a table_info answer, whose second field is the name."""
    return {row[1] for row in rows}
