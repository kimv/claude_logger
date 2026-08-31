"""Tests for session_panel: what one tick of rows is drawn as.

Naming: G_<premise>_W_<action>_T_<assert>.

The panel's own loop is not tested here — it polls forever and its teardown
belongs to a terminal. What is tested is what the loop draws: how a tick
renders into a frame, and how the command line resolves into one. Which
sessions a tick covers, and what each one holds, is session_poll_test.py's.
Each test writes a real database under ./test_logs, of its own, so the suite
has no order.

A frame must hold still: a session must not change place between two frames a
second apart, because a person is reading it while it redraws.
"""

import io
import os
from datetime import datetime, timedelta

import file_read_store
import log_store
import session_panel
import session_poll
from log_values import MAIN_AGENT_ID

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")


# A fixed "now", so no test straddles a real second boundary. Every timestamp
# is an offset back from it, and `now` is handed to the panel explicitly.
NOW = datetime(2026, 8, 30, 14, 7, 3, 482516)

# Wide and tall enough that nothing is cut, so a test asserting on content is
# never really asserting on the fitting rules — those are tested where they
# live, in session_panel_format_test.py.
ROOMY = (110, 40)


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
    file_read_store.append(db_path, file_read_store.Read(
        read_at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        parent_agent_id=parent, tool_name="Read", file_path="some.py",
        sonnet_tokens=sonnet, opus_tokens=opus))


def ran(db_path, session_id, when, model="sonnet", agent_id=MAIN_AGENT_ID):
    """A `logs` row saying what an agent ran — where the panel reads the model.

    Any row will do. model describes the agent named in agent_id on every row
    it appears on, so this borrows the title of one rather than needing a
    particular event.
    """
    log_store.append(db_path, log_store.LogRow(
        logged_at=minutes_ago(when), tag="INFO", message="started",
        session_id=session_id, agent_id=agent_id, model=model,
        title="Session Start"))


def plain_frame(db_path, session_id, window=15.0, size=ROOMY):
    """One frame of the panel, undecorated, the way a pipe would receive it."""
    sessions = session_poll.sessions_to_draw(db_path, session_id, window, NOW)
    return session_panel.render(session_poll.poll_all(db_path, sessions),
                                size, window, decorated=False)


def G_two_active_sessions_W_a_frame_is_rendered_T_each_gets_its_own_root_line():
    # given
    db_path = create_test_db("panel_render_two_sessions")
    read(db_path, "aaaa1111", 5)
    read(db_path, "bbbb2222", 1)

    # when
    lines = plain_frame(db_path, None)

    # then
    roots = [line for line in lines if line.startswith("session ")]
    assert len(roots) == 2
    assert roots[0].startswith("session 1111")
    assert roots[1].startswith("session 2222")


def G_two_active_sessions_W_a_frame_is_rendered_T_a_blank_line_separates_them():
    # given
    db_path = create_test_db("panel_render_blank_between")
    read(db_path, "aaaa1111", 5)
    read(db_path, "bbbb2222", 1)

    # when
    lines = plain_frame(db_path, None)

    # then
    first_root = lines.index([line for line in lines
                              if line.startswith("session 1111")][0])
    second_root = lines.index([line for line in lines
                               if line.startswith("session 2222")][0])
    assert lines[second_root - 1] == ""
    assert second_root > first_root


def G_two_active_sessions_W_a_frame_is_rendered_T_the_footer_counts_them():
    # given
    db_path = create_test_db("panel_render_footer_counts_sessions")
    read(db_path, "aaaa1111", 5)
    read(db_path, "bbbb2222", 1)

    # when
    footer = plain_frame(db_path, None)[-1]

    # then
    assert footer.startswith("2 sessions · ")


def G_one_session_is_named_W_a_frame_is_rendered_T_the_footer_names_no_session_count():
    # given - the single-session panel keeps exactly the footer it always had;
    # the count is what says a number covers more than one session.
    db_path = create_test_db("panel_render_footer_single_session")
    read(db_path, "aaaa1111", 5)

    # when
    footer = plain_frame(db_path, "aaaa1111")[-1]

    # then
    assert "session" not in footer
    assert footer.startswith("1 agent · ")


def G_two_active_sessions_W_a_frame_is_rendered_T_the_footer_sums_both_of_them():
    # given
    db_path = create_test_db("panel_render_footer_sums")
    read(db_path, "aaaa1111", 5, sonnet=1000, opus=1300)
    ran(db_path, "aaaa1111", 5)
    read(db_path, "bbbb2222", 1, sonnet=200, opus=260)
    ran(db_path, "bbbb2222", 1)

    # when
    footer = plain_frame(db_path, None)[-1]

    # then - one figure, because both sessions ran the same family
    assert "1,200 sonnet" in footer
    assert "opus" not in footer
    assert "2 files" in footer


def G_nothing_has_been_active_W_a_frame_is_rendered_T_it_says_so_and_names_the_window():
    # given - an empty frame would read like a panel that had lost the
    # database, so it says why it is empty instead.
    db_path = create_test_db("panel_render_idle")
    read(db_path, "long_gone", 200)

    # when
    lines = plain_frame(db_path, None)

    # then
    assert lines[0] == "No session has logged anything in the last 15 minutes."
    assert lines[1] == "Watching for one that does."


def G_a_window_that_is_not_whole_minutes_W_an_idle_frame_is_rendered_T_it_prints_without_a_trailing_zero():
    # given
    db_path = create_test_db("panel_render_idle_window_text")

    # when
    lines = plain_frame(db_path, None, window=2.5)

    # then
    assert "in the last 2.5 minutes" in lines[0]


def G_a_window_of_one_minute_W_an_idle_frame_is_rendered_T_it_says_minute_rather_than_1_minutes():
    # given - one is the default window, so the singular is the sentence this
    # message prints most of the time.
    db_path = create_test_db("panel_render_idle_window_singular")

    # when
    lines = plain_frame(db_path, None, window=1.0)

    # then
    assert lines[0] == "No session has logged anything in the last minute."


def G_no_session_is_given_on_the_command_line_W_the_arguments_are_parsed_T_the_session_id_is_none():
    # when
    arguments = session_panel.parse_arguments([])

    # then
    assert arguments.session_id is None
    assert arguments.window == 1.0


def G_a_session_is_given_on_the_command_line_W_the_arguments_are_parsed_T_it_is_kept():
    # when
    arguments = session_panel.parse_arguments(["abc123", "--window", "45"])

    # then
    assert arguments.session_id == "abc123"
    assert arguments.window == 45.0


def G_a_window_of_zero_W_the_arguments_are_parsed_T_it_is_refused():
    # given - a window of nothing would draw nothing whatever was running,
    # which is a silent wrong answer rather than a narrow one.
    refused = False

    # when
    try:
        session_panel.parse_arguments(["--window", "0"])
    except SystemExit:
        refused = True

    # then
    assert refused


def G_a_main_thread_on_opus_and_a_subagent_on_sonnet_W_a_frame_is_rendered_T_each_line_carries_its_own():
    # given - the shape of this repo's own sessions, and the one the two
    # columns used to cost twice over
    db_path = create_test_db("panel_render_two_models")
    read(db_path, "aaaa1111", 1, sonnet=1000, opus=1300)
    ran(db_path, "aaaa1111", 1, model="claude-opus-5")
    read(db_path, "aaaa1111", 1, agent_id="child", parent=MAIN_AGENT_ID,
         sonnet=200, opus=260)
    ran(db_path, "aaaa1111", 1, model="sonnet", agent_id="child")

    # when
    lines = plain_frame(db_path, "aaaa1111")

    # then
    assert "1,300 opus" in lines[0]
    assert "1,000" not in lines[0]
    assert "200 sonnet" in lines[1]
    assert "260" not in lines[1]


def G_an_agent_that_only_read_W_a_frame_is_rendered_T_its_unit_says_the_model_is_unrecorded():
    # given - reads write a `logs` row too, so this is the pre-migration case
    # rather than an ordinary one; the figure is still what was measured.
    db_path = create_test_db("panel_render_no_model")
    read(db_path, "aaaa1111", 1, sonnet=1000, opus=1300)

    # when
    line = plain_frame(db_path, "aaaa1111")[0]

    # then
    assert "1,000 sonnet?" in line
    assert "1,300" not in line


def G_an_agent_that_logged_before_the_column_existed_and_after_W_a_frame_is_rendered_T_the_named_model_wins():
    # given - a row that names a model answers the question a NULL leaves
    # open, whichever of the two came later.
    db_path = create_test_db("panel_render_null_then_model")
    read(db_path, "aaaa1111", 1, sonnet=1000, opus=1300)
    ran(db_path, "aaaa1111", 2, model="opus")
    ran(db_path, "aaaa1111", 1, model=None)

    # when
    line = plain_frame(db_path, "aaaa1111")[0]

    # then
    assert "1,300 opus" in line


def G_a_named_session_with_no_rows_W_the_last_frame_is_printed_T_it_names_every_column_a_blank_frame_can_be_blank_for():
    # given - a database from before any later column reads as empty in both
    # tables, and this message named one of the eight before it was widened
    db_path = create_test_db("panel_nothing_yet")
    out = io.StringIO()

    # when
    session_panel._print_last_frame(db_path, "aaaa1111", 1, out)

    # then
    for column in log_store.SCHEMA.later + file_read_store.SCHEMA.later:
        assert column in out.getvalue()
