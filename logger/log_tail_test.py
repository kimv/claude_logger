"""Tests for log_tail: printing rows as they arrive.

Naming: G_<premise>_W_<action>_T_<assert>.

One call to print_new_entries is one poll, which is what the loop makes every
second, so the tests drive that directly and never sleep. What a row prints as
belongs to log_format and is tested there; what matters here is which rows are
printed, in what order, that none is printed twice, and which ones --level
holds back.
"""

import io
import os
import sqlite3

import log_format
import log_store
import log_tail

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")
LOGGED_AT = "2026-08-23T14:07:03.482516"


def create_test_db(name):
    """A fresh database path of this test's own, with nothing in it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "tail_{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.isfile(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def write_older_schema(db_path, message="An older message"):
    """A `logs` table as an earlier version left it, holding one row.

    Spelled out rather than built by calling log_store, because the point is
    the schema it no longer writes: none of the five columns added since. A
    live app.db that no session has written to lately is exactly this.
    """
    connection = sqlite3.connect(db_path)
    try:
        with connection:
            connection.execute("""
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
            """)
            connection.execute(
                "INSERT INTO logs (logged_at, tag, message) VALUES (?, ?, ?)",
                (LOGGED_AT, "INFO", message))
    finally:
        connection.close()


def append(db_path, message, tag="INFO", **fields):
    return log_store.append(db_path, log_store.LogRow(
        logged_at=LOGGED_AT, tag=tag, message=message, **fields))


def poll(db_path, last_id, level=None):
    """One poll, as (what was printed, the new last id)."""
    out = io.StringIO()
    new_last_id = log_tail.print_new_entries(db_path, last_id, out, level)
    return out.getvalue(), new_last_id


def G_rows_written_after_the_last_seen_id_W_a_poll_runs_T_each_one_is_printed_in_order():
    # given
    db_path = create_test_db("order")
    append(db_path, "first")
    append(db_path, "second")

    # when
    printed, _ = poll(db_path, 0)

    # then
    assert printed.index("first") < printed.index("second")


def G_a_row_has_already_been_printed_W_a_second_poll_runs_T_it_is_not_printed_again():
    # given
    db_path = create_test_db("no_repeat")
    append(db_path, "first")
    _, last_id = poll(db_path, 0)

    # when
    printed, _ = poll(db_path, last_id)

    # then
    assert printed == ""


def G_a_row_arrives_between_polls_W_the_next_poll_runs_T_only_that_row_is_printed():
    # given
    db_path = create_test_db("only_new")
    append(db_path, "old")
    _, last_id = poll(db_path, 0)

    # when
    append(db_path, "new")
    printed, _ = poll(db_path, last_id)

    # then
    assert printed.splitlines()[-1].endswith("new")
    assert "old" not in printed


def G_a_poll_printed_some_rows_W_it_returns_T_the_new_last_id_is_the_last_row_printed():
    # given
    db_path = create_test_db("last_id")
    append(db_path, "first")
    append(db_path, "second")

    # when
    _, last_id = poll(db_path, 0)

    # then
    assert last_id == log_store.read_since(db_path, 0)[-1].id


def G_nothing_was_printed_W_the_poll_returns_T_the_last_id_is_unchanged():
    # given
    db_path = create_test_db("unchanged_id")
    append(db_path, "first")
    _, last_id = poll(db_path, 0)

    # when
    _, after = poll(db_path, last_id)

    # then
    assert after == last_id


def G_a_database_that_does_not_exist_yet_W_a_poll_runs_T_nothing_is_printed_and_nothing_raises():
    # given
    db_path = create_test_db("missing")

    # when
    printed, last_id = poll(db_path, 0)

    # then
    assert printed == ""
    assert last_id == 0


def G_a_log_from_before_the_later_columns_W_the_tailer_starts_T_it_says_why_no_row_prints():
    # given - the reported symptom: rows in the table and every read of it
    # empty, because a SELECT naming a column the file has not got raises
    db_path = create_test_db("older_schema")
    write_older_schema(db_path)

    # when
    out = io.StringIO()
    log_tail.print_schema_notice(db_path, out)
    printed, _ = poll(db_path, 0)

    # then
    assert "predates" in out.getvalue()
    assert "model" in out.getvalue()
    assert printed == ""


def G_a_log_the_current_schema_wrote_W_the_tailer_starts_T_it_says_nothing_first():
    # given
    db_path = create_test_db("current_schema")
    append(db_path, "first")

    # when
    out = io.StringIO()
    log_tail.print_schema_notice(db_path, out)

    # then the notice is for an old file, not a quiet one
    assert out.getvalue() == ""


def G_a_row_with_a_title_and_a_subtitle_W_a_poll_runs_T_it_prints_exactly_what_log_format_renders():
    # given
    db_path = create_test_db("formatting")
    append(db_path, "Some message", session_id="session-7", agent_id="agent-42",
           title="Session Start", subtitle="A subtitle")
    row = log_store.read_since(db_path, 0)[0]

    # when
    printed, _ = poll(db_path, 0)

    # then
    assert printed.splitlines() == log_format.format_entry(row)


def G_a_log_that_already_holds_rows_W_the_tailer_starts_without_from_start_T_it_begins_after_the_last_of_them():
    # given
    db_path = create_test_db("start_point")
    append(db_path, "written before the tailer started")

    # when
    starting_id = log_store.latest_id(db_path)
    printed, _ = poll(db_path, starting_id)

    # then
    assert printed == ""


def G_a_log_that_already_holds_rows_W_the_tailer_starts_from_the_beginning_T_all_of_them_are_printed():
    # given
    db_path = create_test_db("from_start")
    append(db_path, "written before the tailer started")

    # when
    printed, _ = poll(db_path, 0)

    # then
    assert printed.splitlines()[-1].endswith("written before the tailer started")


def G_rows_at_several_levels_W_a_poll_runs_with_a_floor_T_only_that_level_and_worse_are_printed():
    # given
    db_path = create_test_db("level_floor")
    append(db_path, "a read", tag="DEBUG")
    append(db_path, "a session start", tag="INFO")
    append(db_path, "a violation", tag="WARN")

    # when
    printed, _ = poll(db_path, 0, level="INFO")

    # then
    assert "a read" not in printed
    assert "a session start" in printed
    assert "a violation" in printed


def G_a_row_below_the_floor_W_a_poll_runs_T_it_is_still_counted_as_seen():
    # given a log holding nothing but rows the floor hides
    db_path = create_test_db("level_last_id")
    append(db_path, "a read", tag="DEBUG")
    append(db_path, "another read", tag="DEBUG")

    # when
    printed, last_id = poll(db_path, 0, level="WARN")

    # then nothing prints, but raising the floor later must not replay them
    assert printed == ""
    assert last_id == log_store.read_since(db_path, 0)[-1].id


def G_a_row_tagged_outside_the_four_levels_W_a_poll_runs_with_a_floor_T_it_still_prints():
    # given a tag the scale cannot rank, which is never hidden
    db_path = create_test_db("level_unknown_tag")
    append(db_path, "something else", tag="AUDIT")

    # when
    printed, _ = poll(db_path, 0, level="ERROR")

    # then
    assert "something else" in printed


def G_arguments_naming_a_database_W_they_are_parsed_T_the_defaults_are_a_one_second_poll_from_now_on():
    # when
    arguments = log_tail.parse_arguments(["--db", "somewhere/app.db"])

    # then
    assert arguments.db == "somewhere/app.db"
    assert arguments.interval == 1.0
    assert arguments.from_start is False


def G_no_level_argument_W_arguments_are_parsed_T_the_floor_is_the_quietest_level():
    # when
    arguments = log_tail.parse_arguments([])

    # then the default prints the whole log, debug rows included
    assert arguments.level == "DEBUG"


def G_a_level_named_in_lower_case_W_arguments_are_parsed_T_it_is_read_as_the_stored_spelling():
    # when
    arguments = log_tail.parse_arguments(["--level", "warn"])

    # then
    assert arguments.level == "WARN"


def G_no_env_argument_W_arguments_are_parsed_T_it_defaults_to_dev():
    # when
    arguments = log_tail.parse_arguments([])

    # then
    assert arguments.env == "dev"
