"""Characterization tests for sqlite_store: the insert-retry path and the reads.

Naming: G_<premise>_W_<action>_T_<assert>.

Written before the wave C moves as a net under them, and step 19 is the step
they were pinned for: the schema arrives as a declaration now rather than as a
callback the store handed its live connection to. Every assertion here is what
the module did before that change and does after it — an insert is tried first,
a failure builds the schema, and the retry is what lands the row. Nothing else
in the harness exercises the failure half, because by the time any other test
runs the database already has its schema.

One test did not survive the change and could not: it drove a create_schema
that built a different table from the one the statement named. Under a declared
schema the INSERT and the CREATE come out of the same column list, so the two
cannot disagree — which was the point of declaring it. What stands in its place
is the failure that is still reachable, a retry that fails on the row itself.

Each test gets a database of its own under ./test_logs, named after the test, so
the order of the suite does not matter. sqlite3 is imported here, which the code
standards allow a test suite and allow nowhere else: the assertions are about
what reached the file, and asking the file is the only way to know.
"""

import os
import sqlite3
import subprocess
import sys

import sqlite_store
from table_schema import TableSchema

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")

COLUMNS = (("id", "INTEGER PRIMARY KEY AUTOINCREMENT"), ("name", "TEXT"))
INDEX = ("rows_by_name", "name")


class CountingSchema(TableSchema):
    """A schema that records how many times it was asked to be built."""

    def __init__(self, *arguments, **keywords):
        TableSchema.__init__(self, *arguments, **keywords)
        self.builds = 0

    @property
    def create_table(self):
        self.builds += 1
        return TableSchema.create_table.fget(self)


def rows_schema():
    """The two column table these tests insert into."""
    return CountingSchema(table="rows", columns=COLUMNS, index=INDEX)


def rows_schema_with_note():
    """The same table one column later — what an older database is missing."""
    return CountingSchema(table="rows", columns=COLUMNS + (("note", "TEXT"),),
                          index=INDEX, later=("note",))


LATER_COLUMNS = ("note", "colour", "shape", "size", "weight")


def rows_schema_five_columns_later():
    """The same table five columns later — the shape `logs` migrates through.

    Five rather than one because `_build` stops at the first ALTER that raises,
    so a single later column hides whatever a half-finished migration leaves
    behind it.
    """
    return CountingSchema(
        table="rows",
        columns=COLUMNS + tuple((name, "TEXT") for name in LATER_COLUMNS),
        index=INDEX, later=LATER_COLUMNS)


def create_test_db(name):
    """A fresh database path of this test's own, with nothing at it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def rows_in(db_path, statement="SELECT id, name FROM rows ORDER BY id"):
    """Whatever is in the database now, read with a connection of our own."""
    connection = sqlite3.connect(db_path)
    try:
        return connection.execute(statement).fetchall()
    finally:
        connection.close()


def G_a_database_that_does_not_exist_yet_W_a_row_is_inserted_T_the_schema_is_built_and_the_row_lands():
    # given - the first insert must fail for the schema to be built at all
    db_path = create_test_db("sqlite_first_insert")
    schema = rows_schema()

    # when
    landed = sqlite_store.insert(db_path, schema, ("first",))

    # then
    assert landed is True
    assert schema.builds == 1
    assert rows_in(db_path) == [(1, "first")]


def G_a_database_that_already_has_its_schema_W_a_row_is_inserted_T_the_schema_is_not_built_again():
    # given
    db_path = create_test_db("sqlite_second_insert")
    schema = rows_schema()
    sqlite_store.insert(db_path, schema, ("first",))

    # when
    landed = sqlite_store.insert(db_path, schema, ("second",))

    # then
    assert landed is True
    assert schema.builds == 1
    assert rows_in(db_path) == [(1, "first"), (2, "second")]


def G_a_table_written_before_a_column_existed_W_a_row_naming_it_is_inserted_T_the_alter_runs_and_the_retry_lands():
    # given - the ordinary migration: an old database, and a schema that has
    # since gained a column it has never had
    db_path = create_test_db("sqlite_added_column")
    sqlite_store.insert(db_path, rows_schema(), ("first",))

    # when
    landed = sqlite_store.insert(
        db_path, rows_schema_with_note(), ("second", "hello"))

    # then
    assert landed is True
    assert rows_in(db_path, "SELECT note FROM rows ORDER BY id") == [
        (None,), ("hello",)]


def G_the_column_is_already_there_W_a_row_is_inserted_T_no_alter_is_attempted():
    # given - a second ALTER for the same column is an error, so the schema
    # step has to ask the table what it holds rather than assume
    db_path = create_test_db("sqlite_column_present")
    sqlite_store.insert(db_path, rows_schema_with_note(), ("first", "one"))

    # when
    landed = sqlite_store.insert(
        db_path, rows_schema_with_note(), ("second", "two"))

    # then
    assert landed is True
    assert rows_in(db_path, "SELECT note FROM rows ORDER BY id") == [
        ("one",), ("two",)]


def G_a_pre_migration_database_W_five_processes_migrate_it_at_once_T_every_row_lands():
    # given - the fixture carries the table's index, because without one every
    # writer takes the write lock at create_index instead and serialises there,
    # ahead of the ALTER, which all but hides the race this pins
    db_path = create_test_db("sqlite_concurrent_migration")
    sqlite_store.insert(db_path, rows_schema(), ("before",))
    writers = [_migrate_in_subprocess(db_path, str(n)) for n in range(5)]

    # when - all five are connected and waiting, so releasing them together
    # puts every table_info read before any ALTER, which is the losing order
    for writer in writers:
        writer.stdin.write("go\n")
        writer.stdin.flush()

    # then
    for writer in writers:
        assert writer.wait(timeout=60) == 0, writer.stderr.read()
    assert len(rows_in(db_path)) == 6


def _migrate_in_subprocess(db_path, name):
    """A writer connected and poised on the migration, released by a line in.

    It connects before the gate so the release leaves only `_insert` to run:
    two writers that have both read `table_info` before either ALTERs is the
    interleaving that loses a row, and launching them cold would leave whether
    that happens to interpreter startup jitter.
    """
    script = (
        "import sys; sys.path.insert(0, {logger!r})\n"
        "import sqlite_store\n"
        "from sqlite_store_test import rows_schema_five_columns_later\n"
        "schema = rows_schema_five_columns_later()\n"
        "connection = sqlite_store.connect_for_writing({db!r})\n"
        "sys.stdin.readline()\n"
        "assert sqlite_store._insert(connection, schema, ({name!r},) + ('x',) * 5)\n"
    ).format(logger=os.path.dirname(os.path.abspath(__file__)), db=db_path,
             name=name)
    return subprocess.Popen([sys.executable, "-c", script],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def G_a_schema_that_will_not_build_W_a_row_is_inserted_T_nothing_lands_and_false_comes_back():
    # given - a column type SQLite refuses, so the CREATE itself fails
    db_path = create_test_db("sqlite_schema_raises")
    schema = TableSchema(table="rows",
                         columns=(("id", "INTEGER PRIMARY KEY"),
                                  ("name", "TEXT DEFAULT")))

    # when
    landed = sqlite_store.insert(db_path, schema, ("first",))

    # then
    assert landed is False


def G_a_row_the_table_refuses_W_it_is_inserted_T_the_retry_fails_and_false_comes_back():
    # given - the schema builds, and the row still does not fit it; the retry
    # is not tried a third time
    db_path = create_test_db("sqlite_row_refused")
    schema = CountingSchema(
        table="rows",
        columns=(("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
                 ("name", "TEXT NOT NULL")),
        index=INDEX)

    # when
    landed = sqlite_store.insert(db_path, schema, (None,))

    # then
    assert landed is False
    assert schema.builds == 1


def G_a_database_that_does_not_exist_W_it_is_read_T_the_fallback_comes_back():
    # given - a table nothing has written to is not an error
    db_path = create_test_db("sqlite_read_missing")

    # when
    answer = sqlite_store.read(db_path, "SELECT 1", (), list, "nothing yet")

    # then
    assert answer == "nothing yet"


def G_a_database_with_rows_W_a_read_names_a_table_that_is_not_there_T_the_fallback_comes_back():
    # given
    db_path = create_test_db("sqlite_read_no_table")
    sqlite_store.insert(db_path, rows_schema(), ("first",))

    # when
    answer = sqlite_store.read(db_path, "SELECT * FROM absent", (), list, ())

    # then
    assert answer == ()


def G_a_database_with_rows_W_a_read_runs_T_extract_is_handed_every_row():
    # given
    db_path = create_test_db("sqlite_read_extract")
    schema = rows_schema()
    sqlite_store.insert(db_path, schema, ("first",))
    sqlite_store.insert(db_path, schema, ("second",))

    # when
    names = sqlite_store.read(db_path, "SELECT name FROM rows ORDER BY id", (),
                              lambda rows: [row[0] for row in rows], None)

    # then
    assert names == ["first", "second"]


def G_a_read_whose_extract_raises_W_it_runs_T_the_fallback_comes_back():
    # given - a reader may not disrupt a session either
    db_path = create_test_db("sqlite_read_extract_raises")
    sqlite_store.insert(db_path, rows_schema(), ("first",))

    def extract(rows):
        raise ValueError("no")

    # when
    answer = sqlite_store.read(db_path, "SELECT 1", (), extract, "fallback")

    # then
    assert answer == "fallback"


def G_a_written_database_W_a_reading_connection_tries_to_write_T_it_is_refused():
    # given - read-only is what stops a tailer taking a write lock
    db_path = create_test_db("sqlite_read_only")
    schema = rows_schema()
    sqlite_store.insert(db_path, schema, ("first",))
    connection = sqlite_store.connect_for_reading(db_path)

    # when
    try:
        connection.execute(schema.insert, ("second",))
        refused = False
    except sqlite3.OperationalError:
        refused = True
    finally:
        connection.close()

    # then
    assert refused is True


def G_a_fresh_database_W_it_is_opened_for_writing_T_the_journal_mode_is_wal():
    # given
    db_path = create_test_db("sqlite_wal")

    # when
    connection = sqlite_store.connect_for_writing(db_path)
    try:
        mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
    finally:
        connection.close()

    # then
    assert str(mode).lower() == "wal"


def G_a_path_holding_a_question_mark_W_it_is_read_T_the_row_comes_back():
    # given - a URI path reads ? as the start of its query string, which is
    # what _uri_path escapes
    db_path = create_test_db("sqlite uri?awkward#name")
    sqlite_store.insert(db_path, rows_schema(), ("first",))

    # when
    names = sqlite_store.read(db_path, "SELECT name FROM rows", (),
                              lambda rows: [row[0] for row in rows], None)

    # then
    assert names == ["first"]


def G_a_path_holding_a_percent_W_it_is_read_T_the_row_comes_back():
    # given - SQLite percent-decodes a URI path, so an unescaped % turns the
    # two characters after it into something else and opens another file
    db_path = create_test_db("sqlite uri%20percent")
    sqlite_store.insert(db_path, rows_schema(), ("first",))

    # when
    names = sqlite_store.read(db_path, "SELECT name FROM rows", (),
                              lambda rows: [row[0] for row in rows], None)

    # then
    assert names == ["first"]


def G_a_path_holding_a_percent_and_a_question_mark_W_it_is_escaped_T_the_percent_went_first():
    # given - escaping % after ? would rewrite the %3f that ? just produced
    db_path = os.path.join(TEST_LOGS_ROOT, "100% sure?.db")

    # when
    uri = sqlite_store._uri_path(db_path)

    # then
    assert uri.endswith("100%25 sure%3f.db")
