"""Tests for schema_age: telling an old database apart from an empty one.

Naming: G_<premise>_W_<action>_T_<assert>.

The old tables are spelled out rather than built from the schemas under test,
for the reason log_store_test.py spells its one out: a `later` tuple that named
the wrong column would build itself a matching table and pass. A live app.db
from before those columns is exactly what is written here.

Each test writes a real database of its own under ./test_logs, so the suite has
no order.
"""

import os
import sqlite3

import file_read_store
import log_store
import schema_age

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")
LOGGED_AT = "2026-08-23T14:07:03.482516"

_OLDER_LOGS = """
    CREATE TABLE logs (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        logged_at       TEXT NOT NULL,
        session_id      TEXT,
        agent_id        TEXT,
        parent_agent_id TEXT,
        tag             TEXT NOT NULL,
        message         TEXT NOT NULL,
        title           TEXT,
        subtitle        TEXT
    )
"""

_OLDER_FILE_READS = """
    CREATE TABLE file_reads (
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


def create_test_db(name):
    """A fresh database path of this test's own, with nothing in it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "age_{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.isfile(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def write_older_schema(db_path, *statements):
    """A database as an earlier version of these modules left it."""
    connection = sqlite3.connect(db_path)
    try:
        with connection:
            for statement in statements:
                connection.execute(statement)
    finally:
        connection.close()


def G_a_logs_table_from_before_the_later_columns_W_it_is_asked_what_it_lacks_T_all_five_are_named():
    # given
    db_path = create_test_db("old_logs")
    write_older_schema(db_path, _OLDER_LOGS)

    # when
    missing = schema_age.missing_later_columns(db_path, log_store.SCHEMA)

    # then
    assert missing == ("model", "effort", "session_name", "agent_name",
                       "context_tokens")


def G_a_file_reads_table_from_before_the_later_columns_W_it_is_asked_what_it_lacks_T_all_three_are_named():
    # given
    db_path = create_test_db("old_file_reads")
    write_older_schema(db_path, _OLDER_FILE_READS)

    # when
    missing = schema_age.missing_later_columns(db_path, file_read_store.SCHEMA)

    # then
    assert missing == ("parent_agent_id", "read_range", "estimate_of")


def G_a_table_the_current_schema_wrote_W_it_is_asked_what_it_lacks_T_nothing_is_missing():
    # given
    db_path = create_test_db("current")
    log_store.append(db_path, log_store.LogRow(
        logged_at=LOGGED_AT, tag="INFO", message="Some message"))

    # when
    missing = schema_age.missing_later_columns(db_path, log_store.SCHEMA)

    # then
    assert missing == ()


def G_a_database_that_does_not_exist_yet_W_it_is_asked_what_it_lacks_T_nothing_is_missing():
    # given - a file nothing has written to is not an old file
    db_path = create_test_db("absent")

    # when
    missing = schema_age.missing_later_columns(db_path, log_store.SCHEMA)

    # then
    assert missing == ()


def G_a_database_holding_only_the_other_table_W_logs_is_asked_what_it_lacks_T_nothing_is_missing():
    # given - an absent table is one nobody has written yet, not an old one
    db_path = create_test_db("other_table_only")
    write_older_schema(db_path, _OLDER_FILE_READS)

    # when
    missing = schema_age.missing_later_columns(db_path, log_store.SCHEMA)

    # then
    assert missing == ()


def G_a_table_from_before_the_later_columns_W_a_notice_is_asked_for_T_it_names_the_table_and_what_it_lacks():
    # given
    db_path = create_test_db("notice_old")
    write_older_schema(db_path, _OLDER_LOGS)

    # when
    notice = schema_age.notice(db_path, log_store.SCHEMA)

    # then
    assert "logs" in notice
    assert "model" in notice and "context_tokens" in notice
    assert "writes to it once" in notice


def G_a_table_the_current_schema_wrote_W_a_notice_is_asked_for_T_there_is_none():
    # given
    db_path = create_test_db("notice_current")
    log_store.append(db_path, log_store.LogRow(
        logged_at=LOGGED_AT, tag="INFO", message="Some message"))

    # when
    notice = schema_age.notice(db_path, log_store.SCHEMA)

    # then
    assert notice is None


def G_the_two_tables_of_the_log_database_W_the_phrase_is_asked_for_T_it_names_the_later_columns_of_both():
    # when
    phrase = schema_age.later_columns_phrase()

    # then every later column of both tables, so no reader names one of eight
    for column in log_store.SCHEMA.later + file_read_store.SCHEMA.later:
        assert column in phrase
    assert "logs" in phrase and "file_reads" in phrase
