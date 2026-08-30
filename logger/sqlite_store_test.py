"""Characterization tests for sqlite_store: the insert-retry path and the reads.

Naming: G_<premise>_W_<action>_T_<assert>.

Written before the wave C moves as a net under them, not to specify anything
new — every assertion below is what the module already does, pinned so that a
later step which cuts into it has to say so out loud. The path worth pinning is
the one the module's own docstring is about: an insert is tried first, a failure
builds the schema, and the retry is what lands the row. Nothing else in the
harness exercises the failure half, because by the time any other test runs the
database already has its schema.

Each test gets a database of its own under ./test_logs, named after the test, so
the order of the suite does not matter. sqlite3 is imported here, which the code
standards allow a test suite and allow nowhere else: the assertions are about
what reached the file, and asking the file is the only way to know.
"""

import os
import sqlite3

import sqlite_store

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")

CREATE = "CREATE TABLE rows (id INTEGER PRIMARY KEY, name TEXT)"
INSERT = "INSERT INTO rows (id, name) VALUES (?, ?)"
TABLE_INFO = "PRAGMA table_info(rows)"


def create_test_db(name):
    """A fresh database path of this test's own, with nothing at it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def schema_builder(statement=CREATE):
    """A create_schema callable that records how many times it was asked."""
    calls = []

    def create_schema(connection):
        calls.append(True)
        connection.execute(statement)

    create_schema.calls = calls
    return create_schema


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
    create_schema = schema_builder()

    # when
    landed = sqlite_store.insert(db_path, INSERT, (1, "first"), create_schema)

    # then
    assert landed is True
    assert len(create_schema.calls) == 1
    assert rows_in(db_path) == [(1, "first")]


def G_a_database_that_already_has_its_schema_W_a_row_is_inserted_T_the_schema_is_not_built_again():
    # given
    db_path = create_test_db("sqlite_second_insert")
    create_schema = schema_builder()
    sqlite_store.insert(db_path, INSERT, (1, "first"), create_schema)

    # when
    landed = sqlite_store.insert(db_path, INSERT, (2, "second"), create_schema)

    # then
    assert landed is True
    assert len(create_schema.calls) == 1
    assert rows_in(db_path) == [(1, "first"), (2, "second")]


def G_a_table_written_before_a_column_existed_W_a_row_naming_it_is_inserted_T_the_alter_runs_and_the_retry_lands():
    # given - the ordinary migration: an old database, a statement naming a
    # column it has never had
    db_path = create_test_db("sqlite_added_column")
    sqlite_store.insert(db_path, INSERT, (1, "first"), schema_builder())

    def add_column(connection):
        connection.execute("ALTER TABLE rows ADD COLUMN note TEXT")

    # when
    landed = sqlite_store.insert(
        db_path, "INSERT INTO rows (id, name, note) VALUES (?, ?, ?)",
        (2, "second", "hello"), add_column)

    # then
    assert landed is True
    assert rows_in(db_path, "SELECT note FROM rows ORDER BY id") == [
        (None,), ("hello",)]


def G_a_create_schema_that_raises_W_a_row_is_inserted_T_nothing_lands_and_false_comes_back():
    # given
    db_path = create_test_db("sqlite_schema_raises")

    def create_schema(connection):
        raise RuntimeError("no schema for you")

    # when
    landed = sqlite_store.insert(db_path, INSERT, (1, "first"), create_schema)

    # then
    assert landed is False


def G_a_schema_that_does_not_answer_the_statement_W_a_row_is_inserted_T_the_retry_fails_and_false_comes_back():
    # given - create_schema runs, and the insert still names a table it did
    # not make; the retry is not tried a third time
    db_path = create_test_db("sqlite_wrong_schema")
    create_schema = schema_builder("CREATE TABLE other (id INTEGER)")

    # when
    landed = sqlite_store.insert(db_path, INSERT, (1, "first"), create_schema)

    # then
    assert landed is False
    assert len(create_schema.calls) == 1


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
    sqlite_store.insert(db_path, INSERT, (1, "first"), schema_builder())

    # when
    answer = sqlite_store.read(db_path, "SELECT * FROM absent", (), list, ())

    # then
    assert answer == ()


def G_a_database_with_rows_W_a_read_runs_T_extract_is_handed_every_row():
    # given
    db_path = create_test_db("sqlite_read_extract")
    create_schema = schema_builder()
    sqlite_store.insert(db_path, INSERT, (1, "first"), create_schema)
    sqlite_store.insert(db_path, INSERT, (2, "second"), create_schema)

    # when
    names = sqlite_store.read(db_path, "SELECT name FROM rows ORDER BY id", (),
                              lambda rows: [row[0] for row in rows], None)

    # then
    assert names == ["first", "second"]


def G_a_read_whose_extract_raises_W_it_runs_T_the_fallback_comes_back():
    # given - a reader may not disrupt a session either
    db_path = create_test_db("sqlite_read_extract_raises")
    sqlite_store.insert(db_path, INSERT, (1, "first"), schema_builder())

    def extract(rows):
        raise ValueError("no")

    # when
    answer = sqlite_store.read(db_path, "SELECT 1", (), extract, "fallback")

    # then
    assert answer == "fallback"


def G_a_written_database_W_a_reading_connection_tries_to_write_T_it_is_refused():
    # given - read-only is what stops a tailer taking a write lock
    db_path = create_test_db("sqlite_read_only")
    sqlite_store.insert(db_path, INSERT, (1, "first"), schema_builder())
    connection = sqlite_store.connect_for_reading(db_path)

    # when
    try:
        connection.execute(INSERT, (2, "second"))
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
    sqlite_store.insert(db_path, INSERT, (1, "first"), schema_builder())

    # when
    names = sqlite_store.read(db_path, "SELECT name FROM rows", (),
                              lambda rows: [row[0] for row in rows], None)

    # then
    assert names == ["first"]


def G_a_table_with_two_columns_W_four_are_wanted_T_only_the_absent_two_come_back():
    # given
    db_path = create_test_db("sqlite_missing_columns")
    sqlite_store.insert(db_path, INSERT, (1, "first"), schema_builder())
    connection = sqlite_store.connect_for_writing(db_path)

    # when
    try:
        missing = sqlite_store.missing_columns(
            connection, TABLE_INFO, ["id", "note", "name", "model"])
    finally:
        connection.close()

    # then
    assert missing == ["note", "model"]
