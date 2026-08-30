"""Tests for session_poll: which sessions a tick covers, and what it holds.

Naming: G_<premise>_W_<action>_T_<assert>.

The database half of the panel, and nothing about a terminal. Each test writes
a real database under ./test_logs, of its own, so the suite has no order.

The two questions these are really about are the ones the no-argument panel
introduced. Is a session drawn — the window, and both tables. And does a tick
compare equal to the last one, which is what lets the panel skip a redraw.
"""

import os
from datetime import datetime, timedelta

import file_read_store
import log_store
import session_poll
from log_values import MAIN_AGENT_ID

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")

SKILL_TITLE = "Skill Triggered"

# A fixed "now", so no test straddles a real second boundary. Every timestamp
# is an offset back from it, and `now` is handed to the poll explicitly.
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
    """An ISO timestamp `count` minutes before NOW, as the columns store it."""
    return (NOW - timedelta(minutes=count)).isoformat()


def read(db_path, session_id, when, agent_id=MAIN_AGENT_ID, parent=None,
         sonnet=100, opus=130):
    file_read_store.append(db_path, read_at=minutes_ago(when),
                           session_id=session_id, agent_id=agent_id,
                           parent_agent_id=parent, tool_name="Read",
                           file_path="some.py", sonnet_tokens=sonnet,
                           opus_tokens=opus)


def skill(db_path, session_id, when, name="notes", agent_id=MAIN_AGENT_ID):
    log_store.append(db_path, logged_at=minutes_ago(when), tag="INFO",
                     message=name, session_id=session_id, agent_id=agent_id,
                     title=SKILL_TITLE)


def ran(db_path, session_id, when, model="sonnet", agent_id=MAIN_AGENT_ID):
    """A `logs` row saying what an agent ran — where the panel reads the model.

    Any row will do. model describes the agent named in agent_id on every row
    it appears on, so this borrows the title of one rather than needing a
    particular event.
    """
    log_store.append(db_path, logged_at=minutes_ago(when), tag="INFO",
                     message="started", session_id=session_id,
                     agent_id=agent_id, model=model, title="Session Start")


def G_a_session_is_named_W_the_sessions_to_draw_are_asked_T_it_is_the_only_one():
    # given
    db_path = create_test_db("panel_named_session_only")
    read(db_path, "named", 1)
    read(db_path, "other", 1)

    # when
    sessions = session_poll.sessions_to_draw(db_path, "named", 15.0, NOW)

    # then
    assert sessions == ["named"]


def G_a_named_session_has_been_quiet_for_hours_W_the_sessions_to_draw_are_asked_T_it_is_still_drawn():
    # given - the window narrows the no-argument panel, never a panel that was
    # pointed at one session. Its totals are the reason it is open.
    db_path = create_test_db("panel_named_session_survives_window")
    read(db_path, "quiet", 300)

    # when
    sessions = session_poll.sessions_to_draw(db_path, "quiet", 15.0, NOW)

    # then
    assert sessions == ["quiet"]


def G_a_session_that_only_read_and_one_that_only_used_a_skill_W_the_active_ones_are_asked_T_both_are_drawn():
    # given - the panel folds two tables, and an agent that reached for a skill
    # without reading is still a node on the tree.
    db_path = create_test_db("panel_active_from_both_tables")
    read(db_path, "reader", 3)
    skill(db_path, "skiller", 3)

    # when
    sessions = session_poll.recently_active(db_path, 15.0, NOW)

    # then
    assert sessions == ["reader", "skiller"]


def G_a_session_in_both_tables_W_the_active_ones_are_asked_T_it_appears_once():
    # given
    db_path = create_test_db("panel_active_no_duplicates")
    read(db_path, "busy", 2)
    skill(db_path, "busy", 2)

    # when
    sessions = session_poll.recently_active(db_path, 15.0, NOW)

    # then
    assert sessions == ["busy"]


def G_sessions_from_both_tables_W_the_active_ones_are_asked_T_the_readers_come_first():
    # given - the two orders are MIN(id) over two different tables, and an id
    # from one says nothing about where it falls in the other. Reads first and
    # skill-only last is the same rule session_tree._order applies to a branch
    # it cannot place in time.
    db_path = create_test_db("panel_active_readers_first")
    skill(db_path, "skill_only", 10)
    read(db_path, "reader", 1)

    # when
    sessions = session_poll.recently_active(db_path, 15.0, NOW)

    # then
    assert sessions == ["reader", "skill_only"]


def G_a_session_that_went_quiet_before_the_window_W_the_active_ones_are_asked_T_it_is_not_drawn():
    # given
    db_path = create_test_db("panel_active_excludes_stale")
    read(db_path, "stale", 40)
    skill(db_path, "stale", 40)
    read(db_path, "fresh", 1)

    # when
    sessions = session_poll.recently_active(db_path, 15.0, NOW)

    # then
    assert sessions == ["fresh"]


def G_a_wider_window_W_the_active_ones_are_asked_T_the_older_session_comes_back_too():
    # given
    db_path = create_test_db("panel_active_wider_window")
    read(db_path, "older", 40)
    read(db_path, "newer", 1)

    # when
    sessions = session_poll.recently_active(db_path, 60.0, NOW)

    # then
    assert sessions == ["older", "newer"]


def G_a_session_that_starts_after_the_panel_did_W_the_active_ones_are_asked_again_T_it_has_appeared():
    # given - the set is resolved on every poll, not once at startup, which is
    # what lets a session that starts while the panel is running show up.
    db_path = create_test_db("panel_active_new_session_appears")
    read(db_path, "first", 5)
    before = session_poll.recently_active(db_path, 15.0, NOW)

    # when
    read(db_path, "second", 1)
    after = session_poll.recently_active(db_path, 15.0, NOW)

    # then
    assert before == ["first"]
    assert after == ["first", "second"]


def G_no_session_has_been_active_W_a_tick_is_polled_T_it_is_empty():
    # given
    db_path = create_test_db("panel_active_none")
    read(db_path, "long_gone", 200)

    # when
    polls = session_poll.poll_all(
        db_path, session_poll.sessions_to_draw(db_path, None, 15.0, NOW))

    # then
    assert polls == ()


def G_two_active_sessions_W_a_tick_is_polled_T_each_session_id_is_part_of_the_value():
    # given - a session entering or leaving the window has to redraw the frame
    # even when every remaining session's rows are unchanged, so the ids are
    # inside the value the loop compares.
    db_path = create_test_db("panel_poll_all_carries_ids")
    read(db_path, "first", 5)
    read(db_path, "second", 1)

    # when
    polls = session_poll.poll_all(db_path, ["first", "second"])

    # then
    assert [session_id for session_id, _ in polls] == ["first", "second"]
    assert polls != session_poll.poll_all(db_path, ["first"])


def G_the_same_rows_twice_W_two_ticks_are_polled_T_they_compare_equal():
    # given - equal ticks are what let the panel skip a redraw, so the value
    # has to be comparable rather than merely printable.
    db_path = create_test_db("panel_poll_all_is_comparable")
    read(db_path, "steady", 1)

    # when
    first = session_poll.poll_all(db_path, ["steady"])
    second = session_poll.poll_all(db_path, ["steady"])

    # then
    assert first == second


def G_a_window_of_fifteen_minutes_W_the_window_start_is_asked_T_it_is_fifteen_minutes_back():
    # when
    since = session_poll.window_start(15.0, NOW)

    # then
    assert since == (NOW - timedelta(minutes=15)).isoformat()


def G_an_agent_logged_a_model_W_a_tick_is_polled_T_the_poll_carries_it():
    # given - the third query, alongside the reads and the skills
    db_path = create_test_db("panel_poll_models")
    read(db_path, "aaaa1111", 1)
    ran(db_path, "aaaa1111", 1, model="claude-opus-5")

    # when
    poll = session_poll.poll(db_path, "aaaa1111")

    # then
    assert len(poll.read_totals) == 1
    assert poll.skills == []
    assert [row.model for row in poll.models] == ["claude-opus-5"]


def G_one_agent_read_three_files_W_a_tick_is_polled_T_the_two_read_lists_differ():
    # given - a poll carries reads twice, folded and unfolded, and both start
    # with an agent_id. Swapping them built a plausible tree and raised
    # nothing, which is what SessionPoll's names are for.
    db_path = create_test_db("panel_poll_two_read_lists")
    for minute in (1, 2, 3):
        read(db_path, "aaaa1111", minute)

    # when
    poll = session_poll.poll(db_path, "aaaa1111")

    # then
    assert len(poll.read_totals) == 1
    assert len(poll.reads) == 3


def G_an_agent_was_measured_W_a_tick_is_polled_T_the_poll_carries_its_context():
    # given
    db_path = create_test_db("panel_poll_context")
    read(db_path, "aaaa1111", 1)
    ran(db_path, "aaaa1111", 1, model="claude-opus-5")
    log_store.append(db_path, logged_at=minutes_ago(1), tag="INFO",
                     message="finished", session_id="aaaa1111",
                     agent_id=MAIN_AGENT_ID, title="Main Agent Work Done",
                     context_tokens=383412)

    # when
    poll = session_poll.poll(db_path, "aaaa1111")

    # then the context query is on the record the redraw check compares
    assert [(row.agent_id, row.context_tokens) for row in poll.contexts] == [
        (MAIN_AGENT_ID, 383412)]
