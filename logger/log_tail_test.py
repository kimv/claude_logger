"""Tests for log_tail: printing rows as they arrive.

Naming: G_<premise>_W_<action>_T_<assert>.

One call to print_new_entries is one poll, which is what the loop makes every
second, so the tests drive that directly and never sleep. What a row prints as
belongs to log_format and is tested there; what matters here is which rows are
printed, in what order, and that none is printed twice.
"""

import io
import os

import log_format
import log_store
import log_tail
from logger import LogsConfig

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


def append(db_path, message, **fields):
    return log_store.append(db_path, logged_at=LOGGED_AT, tag="INFO",
                            message=message, **fields)


def poll(db_path, last_id):
    """One poll, as (what was printed, the new last id)."""
    out = io.StringIO()
    new_last_id = log_tail.print_new_entries(db_path, last_id, out)
    return out.getvalue(), new_last_id


def G_rows_written_after_the_last_seen_id_W_a_poll_runs_T_each_one_is_printed_in_order():
    # given
    db_path = create_test_db("order")
    append(db_path, "first")
    append(db_path, "second")

    # when
    printed, _ = poll(db_path, 0)

    # then
    lines = printed.splitlines()
    assert len(lines) == 2
    assert lines[0].endswith("first")
    assert lines[1].endswith("second")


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
    assert printed.splitlines()[0].endswith("new")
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
    assert printed.splitlines()[0].endswith("written before the tailer started")


def G_arguments_naming_a_database_W_they_are_parsed_T_the_defaults_are_a_one_second_poll_from_now_on():
    # when
    arguments = log_tail.parse_arguments(["--db", "somewhere/app.db"])

    # then
    assert arguments.db == "somewhere/app.db"
    assert arguments.interval == 1.0
    assert arguments.from_start is False


def G_no_env_argument_W_arguments_are_parsed_T_it_defaults_to_dev():
    # when
    arguments = log_tail.parse_arguments([])

    # then
    assert arguments.env == "dev"


def G_dev_env_W_the_db_path_is_resolved_T_it_matches_the_default_logs_config():
    # when
    resolved = log_tail.resolve_db_path("dev")

    # then
    assert resolved == LogsConfig().db_path


def G_test_env_W_the_db_path_is_resolved_T_it_points_under_the_test_logs_root():
    # when
    resolved = log_tail.resolve_db_path("test")

    # then
    assert resolved == os.path.join(TEST_LOGS_ROOT,
                                    LogsConfig().default_db_file_name)
