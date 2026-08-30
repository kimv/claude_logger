"""Tests for file_read_store: the table every file read is written to.

Naming: G_<premise>_W_<action>_T_<assert>.

Every test writes a real database under ./test_logs and asserts on what is read
back out of it, in the style the rest of the suite uses. Each gets a database
of its own, named after the test, so a row from one never turns up in
another's read and the order of the suite does not matter.

These cover sessions_active_since, which is what the session panel asks when it
is run with no session named. The ordering assertions are the point of most of
them: the panel redraws once a second, so a session that changed place between
two frames would move under the eye of whoever was reading it.
"""

import os
from datetime import datetime, timedelta

import file_read_store
from log_values import MAIN_AGENT_ID

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")

# A fixed "now" so a test never straddles a real second boundary. Every
# timestamp below is written as an offset back from it, the same way the panel
# computes its own cutoff.
NOW = datetime(2026, 8, 30, 14, 7, 3, 482516)


def create_test_db(name):
    """A fresh database path of this test's own, with nothing in it."""
    os.makedirs(TEST_LOGS_ROOT, exist_ok=True)
    db_path = os.path.join(TEST_LOGS_ROOT, "{}.db".format(name))
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.remove(db_path + suffix)
    return db_path


def minutes_ago(count):
    """An ISO timestamp `count` minutes before NOW, as the column stores it."""
    return (NOW - timedelta(minutes=count)).isoformat()


def append(db_path, session_id, read_at, agent_id=MAIN_AGENT_ID, **fields):
    return file_read_store.append(db_path, read_at=read_at,
                                  session_id=session_id, agent_id=agent_id,
                                  **fields)


def G_two_sessions_read_inside_the_window_W_the_active_ones_are_asked_T_both_come_back():
    # given
    db_path = create_test_db("active_two_sessions")
    append(db_path, "first", minutes_ago(10))
    append(db_path, "second", minutes_ago(2))

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["first", "second"]


def G_a_session_last_read_before_the_window_W_the_active_ones_are_asked_T_it_is_left_out():
    # given
    db_path = create_test_db("active_excludes_stale")
    append(db_path, "stale", minutes_ago(40))
    append(db_path, "fresh", minutes_ago(1))

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["fresh"]


def G_a_session_that_read_long_ago_and_again_just_now_W_the_active_ones_are_asked_T_it_is_included():
    # given — the window is tested against the session's most recent read, not
    # its first, so a long-running session does not age out while it is busy.
    db_path = create_test_db("active_by_last_read")
    append(db_path, "long_running", minutes_ago(120))
    append(db_path, "long_running", minutes_ago(1))

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["long_running"]


def G_an_old_session_still_reading_and_a_new_one_W_the_active_ones_are_asked_T_the_older_session_is_first():
    # given — ordered by each session's first read ever, so the one that
    # started earlier stays above the one that started later however the window
    # slides. A new session appears below, not in the middle of the frame.
    db_path = create_test_db("active_order_is_by_first_read")
    append(db_path, "started_first", minutes_ago(90))
    append(db_path, "started_second", minutes_ago(5))
    append(db_path, "started_first", minutes_ago(1))

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["started_first", "started_second"]


def G_a_row_with_no_session_id_W_the_active_ones_are_asked_T_it_is_dropped():
    # given — a read that cannot say which session it belongs to is one the
    # panel has nowhere to draw, the same rule totals_by_agent applies to a
    # missing agent id.
    db_path = create_test_db("active_drops_null_session")
    append(db_path, None, minutes_ago(1))
    append(db_path, "", minutes_ago(1))
    append(db_path, "real", minutes_ago(1))

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == ["real"]


def G_a_table_with_nothing_in_the_window_W_the_active_ones_are_asked_T_nothing_comes_back():
    # given
    db_path = create_test_db("active_none_recent")
    append(db_path, "quiet", minutes_ago(60))

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == []


def G_a_database_that_does_not_exist_W_the_active_ones_are_asked_T_it_is_no_sessions_and_nothing_raises():
    # given — the panel must not be able to die on a database that is missing
    # or momentarily busy; it draws an empty frame and polls again.
    db_path = create_test_db("active_missing_database")

    # when
    sessions = file_read_store.sessions_active_since(db_path, minutes_ago(15))

    # then
    assert sessions == []
    assert not os.path.exists(db_path)
