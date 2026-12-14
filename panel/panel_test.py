"""Tests for panel.panel: what a tick is drawn as, the bytes a frame is
written in, when the loop repaints, the pane's teardown, the plain mode and
the command line. The database half is poll_test.py's."""

import io
import os
import pty
import re
import select
import subprocess
import sys
import time
from collections import namedtuple
from datetime import datetime, timedelta, timezone

import pytest

from panel import (ansi, config, group_list_format, hyperlink, mouse, page,
                   panel, poll, session_picker, stats_format, top_agents,
                   tree)
from panel.other_versions import OtherVersion
from panel.repository import event_repository, file_read_repository
from panel.repository.usage_limit_repository import LimitReading
from panel.values import MAIN_AGENT_ID

NOW = datetime(2026, 8, 30, 14, 7, 3, 482516, tzinfo=timezone.utc)
ROOMY = (110, 40)
SESSION = "sess-0001"
CHILD = "agent-kid1"
ESCAPE = "\033"
NEWER = OtherVersion("panel-v2.db", True)
RESTART = ("Restart this panel: sessions on a newer release write "
           "panel-v2.db instead")
_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(panel.__file__)),
                       "panel.py")

FakeSize = namedtuple("FakeSize", "columns lines")


class FakeStdin:
    def fileno(self):
        return 7

_FOOTER = re.compile(r"\d\S* (agent|session)s? ")


def minutes_ago(count):
    return (NOW - timedelta(minutes=count)).isoformat()


def read(db_path, session_id, when, agent_id=MAIN_AGENT_ID, parent=None,
         chars=400):
    assert file_read_repository.append(db_path, file_read_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        parent_agent_id=parent, tool_name="Read", file_path="some.py",
        chars=chars))


def ran(db_path, session_id, when, model, agent_id=MAIN_AGENT_ID,
        parent=None):
    assert event_repository.append(db_path, event_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        parent_agent_id=parent, model=model))


def seeded(tmp_path):
    """A database holding one session: a sonnet main thread that read 4,000
    chars and one opus child that read 800."""
    db_path = str(tmp_path / "panel.db")
    read(db_path, SESSION, 2, chars=4000)
    ran(db_path, SESSION, 2, "claude-sonnet-4-5")
    read(db_path, SESSION, 1, agent_id=CHILD, parent=MAIN_AGENT_ID, chars=800)
    ran(db_path, SESSION, 1, "claude-opus-4-1", agent_id=CHILD,
        parent=MAIN_AGENT_ID)
    return db_path


def eight_agents(tmp_path):
    """A database holding one session, quiet for hours, of eight subagents."""
    db_path = str(tmp_path / "panel.db")
    ran(db_path, SESSION, 300, "claude-sonnet-4-5")
    for index in range(8):
        read(db_path, SESSION, 290 - index, parent=MAIN_AGENT_ID,
             agent_id="agent-sub{}".format(index))
    return db_path


def agents_drawn(text):
    """How many of eight_agents' subagents have a line in `text`."""
    return sum("sub{}".format(index) in text for index in range(8))


def two_sessions(tmp_path):
    db_path = str(tmp_path / "panel.db")
    read(db_path, "aaaa1111", 5)
    read(db_path, "bbbb2222", 1)
    return db_path


def pressed_after_the_first_frame(monkeypatch, person, typed):
    """`typed` into the terminal once the first frame is painted, as a person
    would once they see it, and not before, when taking the terminal throws
    away whatever is waiting."""
    painted, waiting = panel.paint_frame, [typed]

    def paint_then_press(lines):
        frame = painted(lines)
        if waiting:
            os.write(person, waiting.pop())
        return frame

    monkeypatch.setattr(panel, "paint_frame", paint_then_press)


def pressed_after_each_frame(monkeypatch, person, *typed):
    """Each of `typed` written into the terminal after the frame before it
    is painted, the first after the first frame."""
    painted, waiting = panel.paint_frame, list(typed)

    def paint_then_press(lines):
        frame = painted(lines)
        if waiting:
            os.write(person, waiting.pop(0))
        return frame

    monkeypatch.setattr(panel, "paint_frame", paint_then_press)


def clicked(column, row):
    """The SGR report a plain left press on this zero-based cell sends."""
    return "\033[<0;{};{}M".format(column + 1, row + 1).encode()


def painted_frames(text):
    """The frames a live run painted, each as its plain lines."""
    return [[re.sub("\033\\[[0-9;?]*[A-Za-z]", "", line)
             for line in frame.split("\r\n")]
            for frame in text.split("\033[?2026h")[1:]]


def plain_frame(db_path, session_id, window=15.0, size=ROOMY):
    polls = poll.poll_all(db_path, session_id, window, now=NOW)
    return panel.render(polls, size, window, decorated=False)


def script(monkeypatch, ticks):
    """poll_all answering each tick in turn, an exception class raised in
    place, and Ctrl-C once the script runs out; sleep costs nothing."""
    remaining = list(ticks)

    def fake(db_path, session_id, window_minutes, shown=None, now=None):
        if not remaining:
            raise KeyboardInterrupt
        tick = remaining.pop(0)
        if isinstance(tick, type) and issubclass(tick, BaseException):
            raise tick
        return tick

    monkeypatch.setattr(panel.poll, "poll_all", fake)
    monkeypatch.setattr(panel.time, "sleep", lambda seconds: None)


def in_order(text, *marks):
    positions = [text.index(mark) for mark in marks]
    return positions == sorted(positions) and len(set(positions)) == len(marks)


def G_two_active_sessions_W_render_T_each_has_a_root_line_and_a_blank_between(
        tmp_path):
    lines = plain_frame(two_sessions(tmp_path), None)
    roots = [index for index, line in enumerate(lines)
             if line.startswith(("1111", "2222"))]
    assert lines[roots[0]].startswith("1111")
    assert lines[roots[1]].startswith("2222")
    assert lines[roots[1] - 1] == ""
    assert lines[-1].startswith("2 sessions · 2 agents · 2 files")


def G_one_session_named_W_render_T_the_footer_carries_no_session_count(
        tmp_path):
    footer = plain_frame(two_sessions(tmp_path), "aaaa1111")[-1]
    assert "session" not in footer
    assert footer.startswith("1 agent · 1 files")


def G_nothing_active_W_render_T_the_idle_lines_name_the_window(tmp_path):
    db_path = str(tmp_path / "panel.db")
    read(db_path, "long_gone", 200)
    assert plain_frame(db_path, None) == [
        "No session has logged anything in the last 15 minutes.",
        "Watching for one that does."]


@pytest.mark.parametrize("window, phrase", (
    (1.0, "in the last minute."),
    (2.5, "in the last 2.5 minutes."),
    (60.0, "in the last 60 minutes."),
))
def G_a_window_W_idle_lines_T_the_minutes_read_as_a_sentence(window, phrase):
    lines = panel.render((), ROOMY, window)
    assert lines[0].endswith(phrase)
    assert lines[1] == "Watching for one that does."


def G_a_narrow_pane_W_idle_lines_T_cut_to_its_width():
    assert panel.render((), (20, 5), 1.0) == ["No session has logge",
                                              "Watching for one tha"]


def G_two_lines_W_paint_frame_T_sync_home_line_erase_line_erase_below_unsync():
    painted = panel.paint_frame(["first", "second"])
    assert painted == ("\033[?2026h\033[H"
                       "first\033[K\r\n"
                       "second\033[K"
                       "\033[J\033[?2026l")
    assert "\033[2J" not in painted and "\033[3J" not in painted


def G_no_lines_W_paint_frame_T_home_and_erase_below_still_sent():
    assert panel.paint_frame([]) == "\033[?2026h\033[H\033[J\033[?2026l"


def G_one_tick_W_follow_T_the_stream_holds_exactly_one_painted_frame(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out)
    lines = panel.render(polls, ROOMY, 15.0, usage=())
    written = out.getvalue()
    assert written == panel.paint_frame(lines)
    assert in_order(written, "\033[?2026h", "\033[H", lines[0], "\033[K\r\n",
                    lines[-1], "\033[J", "\033[?2026l")
    assert "0001" in written and "kid1" in written


def G_unchanged_polls_and_size_W_follow_ticks_T_no_repaint_until_one_moves(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    read(db_path, SESSION, 0, chars=100)
    changed = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, polls, polls, changed, changed])
    sizes = [ROOMY, ROOMY, (100, 30), (100, 30), (100, 30)]
    monkeypatch.setattr(panel, "_terminal_size", lambda: sizes.pop(0))
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out)
    assert out.getvalue().count("\033[?2026h") == 3


def G_a_run_interrupted_W_run_T_alt_screen_then_teardown_then_a_plain_frame(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    panel.run(db_path, SESSION, 15.0, 0, out)
    written = out.getvalue()
    assert in_order(written, "\033[?1049h", "\033[?25l", "\033[?2026h",
                    "\033[?2026l", "\033[?25h", "\033[?1049l")
    after = written[written.index("\033[?1049l") + len("\033[?1049l"):]
    assert ESCAPE not in after
    assert after.splitlines()[0] == "session null · week null · Fable null"
    assert after.splitlines()[1].startswith("0001")
    assert after.splitlines()[-1].startswith("2 agents · 2 files")


def G_a_linked_run_interrupted_W_run_T_the_last_frame_keeps_its_links(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    out.isatty = lambda: True
    panel.run(db_path, SESSION, 15.0, 0, out, page_dir=str(tmp_path))
    written = out.getvalue()
    after = written[written.index("\033[?1049l") + len("\033[?1049l"):]
    assert "\033]8;id={};file://".format(SESSION) in after


def G_a_sigterm_W_run_T_the_teardown_still_happens(tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, SystemExit, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    with pytest.raises(SystemExit):
        panel.run(db_path, SESSION, 15.0, 0, out)
    written = out.getvalue()
    assert in_order(written, "\033[?25h", "\033[?1049l")
    after = written[written.index("\033[?1049l") + len("\033[?1049l"):]
    assert after.splitlines()[1].startswith("0001")


def G_a_signal_W_on_terminate_T_system_exit_zero():
    with pytest.raises(SystemExit) as raised:
        panel._on_terminate(15, None)
    assert raised.value.code == 0


def G_two_differing_ticks_W_follow_undecorated_T_two_frames_no_escapes_blank_between(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    read(db_path, SESSION, 0, chars=100)
    changed = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, polls, changed])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out, decorated=False)
    written = out.getvalue()
    assert ESCAPE not in written
    first = panel.render(polls, ROOMY, 15.0, decorated=False, usage=())
    second = panel.render(changed, ROOMY, 15.0, decorated=False, usage=())
    assert written == "\n".join(first + [""] + second + ["", ""])


def G_a_named_session_with_no_rows_W_last_frame_T_it_says_nothing_recorded(
        tmp_path):
    out = io.StringIO()
    panel._print_last_frame(str(tmp_path / "panel.db"), "abc123", 1.0, out)
    assert out.getvalue() == (
        "Nothing has been recorded for session abc123 yet.\n")


def G_no_session_named_and_none_active_W_last_frame_T_it_names_the_window(
        tmp_path):
    out = io.StringIO()
    panel._print_last_frame(str(tmp_path / "panel.db"), None, 2.5, out)
    assert out.getvalue() == (
        "No session has logged anything in the last 2.5 minutes.\n")


def G_a_shown_record_W_last_frame_T_the_quiet_session_is_still_printed(
        tmp_path):
    db_path = two_sessions(tmp_path)
    shown = poll.ShownSessions()
    shown.update(["aaaa1111", "bbbb2222"])
    out = io.StringIO()
    panel._print_last_frame(db_path, None, 15.0, out, shown)
    assert "1111" in out.getvalue()
    assert "2222" in out.getvalue()


def G_a_terminal_answering_zero_W_terminal_size_T_the_fallback(monkeypatch):
    monkeypatch.setattr(panel.shutil, "get_terminal_size",
                        lambda fallback: FakeSize(0, 0))
    assert panel._terminal_size() == (80, 24)


def G_a_terminal_answering_W_terminal_size_T_its_answer(monkeypatch):
    monkeypatch.setattr(panel.shutil, "get_terminal_size",
                        lambda fallback: FakeSize(132, 43))
    assert panel._terminal_size() == (132, 43)


def G_an_ascii_stream_W_box_drawing_probe_T_false_and_utf8_true():
    assert panel._can_encode_box_drawing(io.TextIOWrapper(
        io.BytesIO(), encoding="ascii")) is False
    assert panel._can_encode_box_drawing(io.TextIOWrapper(
        io.BytesIO(), encoding="utf-8")) is True
    assert panel._can_encode_box_drawing(io.StringIO()) is True


def G_an_ascii_stream_W_follow_undecorated_T_the_tree_is_drawn_in_ascii_marks(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    script(monkeypatch, [poll.poll_all(db_path, SESSION, 15.0)])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out, decorated=False)
    out.seek(0)
    written = out.read()
    assert "\\- kid1" in written
    assert "|" in written.splitlines()[-2]


def G_no_arguments_W_parse_arguments_T_the_defaults(monkeypatch):
    monkeypatch.delenv(config.LOGS_ROOT_ENV, raising=False)
    arguments = panel.parse_arguments([])
    assert arguments.session_id is None
    assert arguments.window == 1.0
    assert arguments.interval == 1.0
    assert arguments.db == config.db_path()


def G_every_argument_given_W_parse_arguments_T_each_is_kept():
    arguments = panel.parse_arguments(
        ["abc123", "--window", "45", "--interval", "0.5", "--db", "x.db"])
    assert arguments.session_id == "abc123"
    assert arguments.window == 45.0
    assert arguments.interval == 0.5
    assert arguments.db == "x.db"


@pytest.mark.parametrize("window", ("0", "-1"))
def G_a_window_of_nothing_or_less_W_parse_arguments_T_refused(window):
    with pytest.raises(SystemExit):
        panel.parse_arguments(["--window", window])


@pytest.mark.parametrize("interval", ("0", "-1"))
def G_an_interval_of_nothing_or_less_W_parse_arguments_T_refused(interval):
    with pytest.raises(SystemExit):
        panel.parse_arguments(["--interval", interval])


def G_search_given_W_parse_arguments_T_kept_and_off_by_default():
    assert panel.parse_arguments(["--search"]).search is True
    assert panel.parse_arguments([]).search is False


def G_a_session_named_beside_search_W_parse_arguments_T_refused(capsys):
    with pytest.raises(SystemExit):
        panel.parse_arguments(["abc123", "--search"])
    assert "name none with it" in capsys.readouterr().err


def G_more_agents_than_the_cap_W_follow_T_the_default_caps_and_no_cap_draws_all(
        tmp_path, monkeypatch):
    db_path = eight_agents(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 1.0)
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    drawn = []
    for given in ({}, {"cap": None}):
        script(monkeypatch, [polls])
        out = io.StringIO()
        with pytest.raises(KeyboardInterrupt):
            panel.follow(db_path, SESSION, 1.0, 0, out, **given)
        drawn.append(agents_drawn(out.getvalue()))
    assert drawn == [top_agents.CAP, 8]


def G_every_agent_asked_for_in_a_short_pane_W_end_is_pressed_T_scrolled_to_the_last_and_none_cut(
        tmp_path, monkeypatch):
    db_path = eight_agents(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 1.0)
    script(monkeypatch, [polls, KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: (110, 8))
    person, keyboard = pty.openpty()
    pressed_after_the_first_frame(monkeypatch, person, b"\033[F")
    out = io.StringIO()
    try:
        panel.run(db_path, SESSION, 1.0, 0.2, out, cap=None,
                  keyboard=keyboard)
    finally:
        os.close(person)
        os.close(keyboard)
    live, last = out.getvalue().split("\033[?1049l")
    first, scrolled = live.split("\033[?2026h")[1:]
    assert agents_drawn(first) == 4 and "↓ 4 lines" in first
    assert "sub7" in scrolled and "↑ 4 lines" in scrolled
    assert all(_FOOTER.search(painted.splitlines()[-1])
               for painted in (first, scrolled))
    assert "more agent" not in live
    assert agents_drawn(last) == 8


def G_a_short_pane_and_no_keyboard_W_run_T_the_pane_cuts_and_counts_the_rest(
        tmp_path, monkeypatch):
    db_path = eight_agents(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 1.0)
    script(monkeypatch, [polls, KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: (110, 8))
    out = io.StringIO()
    panel.run(db_path, SESSION, 1.0, 0, out)
    live, _ = out.getvalue().split("\033[?1049l")
    assert agents_drawn(live) == 3
    assert "5 more agents" in live


@pytest.mark.parametrize("argv, painted_on, keyboard", (
    (["--search"], False, 7), ([], True, 7), ([], False, None)))
def G_a_run_W_keyboard_T_stdin_for_a_search_or_the_terminal_painted_on(
        argv, painted_on, keyboard, monkeypatch):
    monkeypatch.setattr(panel.sys, "stdin", FakeStdin())
    monkeypatch.setattr(panel, "_painted_on", lambda *streams: painted_on)
    assert panel._keyboard(panel.parse_arguments(argv)) == keyboard


def G_every_agent_asked_for_in_a_pipe_W_follow_T_no_height_cuts_the_frame(
        tmp_path, monkeypatch):
    db_path = eight_agents(tmp_path)
    script(monkeypatch, [poll.poll_all(db_path, SESSION, 1.0)])
    monkeypatch.setattr(panel, "_terminal_size", lambda: (110, 8))
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 1.0, 0, out, decorated=False, cap=None)
    assert agents_drawn(out.getvalue()) == 8


def G_nothing_picked_W_main_searches_T_no_panel_is_drawn(monkeypatch):
    monkeypatch.setattr(session_picker, "pick", lambda *asked: None)
    monkeypatch.setattr(panel.signal, "signal", lambda *handled: None)
    monkeypatch.setattr(panel, "follow", lambda *given, **named: pytest.fail())
    assert panel.main(["--search", "--db", "x.db"]) is None


def G_a_session_searched_for_in_a_terminal_W_the_script_runs_T_it_is_drawn_whole(
        tmp_path):
    db_path = eight_agents(tmp_path)
    ran(db_path, "sess-9999", 400, "claude-sonnet-4-5")
    person, terminal = pty.openpty()
    os.write(person, b"1\n")
    try:
        lines = _first_piped_frame(
            [sys.executable, _SCRIPT, "--search", "--db", db_path,
             "--interval", "0.05"], stdin=terminal, asked=b"1 to 2")
    finally:
        os.close(person)
        os.close(terminal)
    assert lines[1].startswith("0001")
    assert agents_drawn("\n".join(lines)) == 8
    assert lines[-1].startswith("9 agents")


def G_stdin_is_not_a_terminal_W_the_script_searches_T_it_says_so_and_stops(
        tmp_path):
    ended = subprocess.run(
        [sys.executable, _SCRIPT, "--search", "--db", eight_agents(tmp_path)],
        input=b"1\n", capture_output=True, timeout=20)
    assert ended.returncode == 1
    assert ended.stdout == b""
    assert ended.stderr.count(b"\n") == 1
    assert b"stdin is not a terminal" in ended.stderr


def G_usage_readings_W_render_T_the_usage_row_over_a_frame_one_line_shorter(
        tmp_path):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0, now=NOW)
    usage = (LimitReading("five_hour", 23.0, int(NOW.timestamp()) + 3_600),)
    lines = panel.render(polls, (110, 4), 15.0, decorated=False, usage=usage)
    assert lines[0].startswith("session 23% ")
    assert lines[0].endswith(" · week null · Fable null")
    assert lines[1:] == panel.render(polls, (110, 3), 15.0, decorated=False)


def G_nothing_active_W_render_with_usage_T_the_usage_row_over_the_idle_lines():
    assert panel.render((), ROOMY, 1.0, decorated=False, usage=()) == [
        "session null · week null · Fable null",
        "No session has logged anything in the last minute.",
        "Watching for one that does."]


def G_only_the_usage_readings_move_W_follow_ticks_T_one_repaint_for_the_move(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, polls, polls])
    readings = [(), (), (LimitReading("five_hour", 5.0, 4_000_000_000),)]
    monkeypatch.setattr(panel.poll, "usage_readings",
                        lambda db_path: readings.pop(0))
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out)
    assert out.getvalue().count("\033[?2026h") == 2


def G_another_versions_database_W_render_T_what_to_do_under_the_usage_row(
        tmp_path):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0, now=NOW)
    lines = panel.render(polls, (110, 5), 15.0, decorated=False, usage=(),
                         others=(NEWER,))
    assert lines[:2] == ["session null · week null · Fable null", RESTART]
    assert lines[2:] == panel.render(polls, (110, 3), 15.0, decorated=False)


def G_another_versions_database_and_nothing_active_W_render_T_over_the_idle_lines():
    assert panel.render((), ROOMY, 1.0, decorated=False, others=(NEWER,)) == [
        RESTART,
        "No session has logged anything in the last minute.",
        "Watching for one that does."]


def G_another_versions_database_W_render_for_a_screen_T_never_wider_than_the_pane(
        tmp_path):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0, now=NOW)
    lines = panel.render(polls, (40, 12), 15.0, usage=(), others=(NEWER,))
    assert lines[1] == RESTART[:39] + "…"
    assert len(lines) <= 12


def G_only_the_other_versions_move_W_follow_ticks_T_one_repaint_for_the_move(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0)
    script(monkeypatch, [polls, polls, polls])
    written = [(), (), (NEWER,)]
    monkeypatch.setattr(panel.other_versions, "being_written",
                        lambda db_path, window_minutes: written.pop(0))
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out)
    assert out.getvalue().count("\033[?2026h") == 2
    assert out.getvalue().count(RESTART) == 1


def G_a_later_versions_database_just_written_W_follow_T_the_frame_says_to_restart(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    (tmp_path / "panel-v2.db").write_bytes(b"")
    script(monkeypatch, [poll.poll_all(db_path, SESSION, 15.0)])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    with pytest.raises(KeyboardInterrupt):
        panel.follow(db_path, SESSION, 15.0, 0, out, decorated=False)
    assert out.getvalue().splitlines()[:2] == [
        "session null · week null · Fable null", RESTART]


def G_nothing_drawn_and_another_version_written_W_last_frame_T_what_to_do_then_why(
        tmp_path):
    (tmp_path / "panel-v2.db").write_bytes(b"")
    out = io.StringIO()
    panel._print_last_frame(str(tmp_path / "panel.db"), None, 1.0, out)
    assert out.getvalue().splitlines() == [
        RESTART, "No session has logged anything in the last minute."]


def G_a_session_drawn_and_another_version_written_W_last_frame_T_the_frame_says_so(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    (tmp_path / "panel-v2.db").write_bytes(b"")
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    panel._print_last_frame(db_path, SESSION, 15.0, out)
    assert out.getvalue().splitlines()[1] == RESTART
    assert out.getvalue().splitlines()[2].startswith("0001")


def G_a_seeded_database_W_the_script_runs_into_a_pipe_T_a_plain_frame_shows_the_tree(
        tmp_path):
    db_path = seeded(tmp_path)
    lines = _first_piped_frame(
        [sys.executable, _SCRIPT, SESSION, "--db", db_path,
         "--interval", "0.05"])
    assert lines[0] == "session null · week null · Fable null"
    assert lines[1].startswith("0001")
    assert "1 files->1.0k So" in lines[1]
    assert lines[2].startswith("└─ kid1")
    assert "1 files->270 Op" in lines[2]
    assert lines[3] == ""
    assert lines[4].startswith("2 agents · 2 files · 1.0k So · 270 Op")
    assert all(ESCAPE not in line for line in lines)


def _first_piped_frame(command, deadline_seconds=20.0, stdin=None, asked=b""):
    """The lines of the first frame a non-tty run prints, read up to the
    footer, the process terminated afterwards; `asked` is what it has to have
    put on stderr, which is nothing for a run that asks nothing."""
    environment = dict(os.environ, PYTHONIOENCODING="utf-8")
    process = subprocess.Popen(command, stdin=stdin, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, bufsize=0,
                               env=environment)
    try:
        lines = _lines_until_footer(process.stdout, deadline_seconds)
    finally:
        process.terminate()
        _, errors = process.communicate(timeout=10)
    assert asked in errors
    assert asked or errors == b""
    return lines


def _lines_until_footer(stream, deadline_seconds):
    """Lines read while data keeps arriving, up to the footer, the line
    that opens with a count of agents or sessions."""
    lines = []
    deadline = time.monotonic() + deadline_seconds
    while time.monotonic() < deadline:
        ready, _, _ = select.select([stream], [], [],
                                    deadline - time.monotonic())
        line = stream.readline() if ready else b""
        if not line:
            break
        lines.append(line.decode("utf-8").rstrip("\n"))
        if _FOOTER.match(lines[-1]):
            break
    return lines


def G_a_run_with_a_keyboard_W_run_T_clicks_reported_inside_the_pane_and_off_before_it_is_given_back(
        tmp_path, monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0, now=NOW)
    script(monkeypatch, [polls, KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    person, keyboard = pty.openpty()
    out = io.StringIO()
    try:
        panel.run(db_path, SESSION, 15.0, 0, out, keyboard=keyboard)
    finally:
        os.close(person)
        os.close(keyboard)
    text = out.getvalue()
    assert in_order(text, "\033[?1049h", mouse.ON, "\033[?2026h", mouse.OFF,
                    "\033[?1049l")
    assert text.count(mouse.ON) == text.count(mouse.OFF) == 1


def G_a_run_with_no_keyboard_W_run_T_no_click_reported(tmp_path,
                                                       monkeypatch):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0, now=NOW)
    script(monkeypatch, [polls, KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    out = io.StringIO()
    panel.run(db_path, SESSION, 15.0, 0, out)
    assert mouse.ON not in out.getvalue()
    assert mouse.OFF not in out.getvalue()


def clicked_through(tmp_path, monkeypatch, *presses):
    """The frames eight_agents' panel paints on a pseudo-terminal when each
    of `presses`, a function of the session's ctx Target to the click it
    makes, lands after the frame before it."""
    db_path = eight_agents(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 1.0)
    script(monkeypatch, [polls] * 3 + [KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: ROOMY)
    [target] = panel.drawn(polls, ROOMY, 1.0,
                           usage=poll.usage_readings(db_path)).targets
    return painted_frames(painted_while_typed(
        monkeypatch, db_path, [press(target) for press in presses]))


def painted_while_typed(monkeypatch, db_path, presses, page_dir=None):
    """Everything a run of SESSION's panel on `db_path` paints on a
    pseudo-terminal, its pages written into `page_dir`, while each of
    `presses` is typed after the frame before it."""
    person, keyboard = pty.openpty()
    pressed_after_each_frame(monkeypatch, person, *presses)
    out = io.StringIO()
    try:
        panel.run(db_path, SESSION, 1.0, 0.3, out, page_dir=page_dir,
                  keyboard=keyboard)
    finally:
        os.close(person)
        os.close(keyboard)
    return out.getvalue().split("\033[?1049l")[0]


def G_the_session_ctx_clicked_then_the_back_line_W_run_T_the_stats_then_the_panel_again(
        tmp_path, monkeypatch):
    first, stats, back = clicked_through(
        tmp_path, monkeypatch,
        lambda target: clicked(target.start, target.line),
        lambda target: clicked(0, 0))[:3]
    assert stats[0] == stats_format.BACK_LINE
    assert any("8 subagents" in line for line in stats)
    assert stats_format.BACK_LINE not in first + back
    assert agents_drawn("\n".join(back)) == agents_drawn("\n".join(first))


def G_a_click_off_the_ctx_figure_W_run_T_the_panel_stays(tmp_path,
                                                        monkeypatch):
    frames = clicked_through(
        tmp_path, monkeypatch,
        lambda target: clicked(target.start - 2, target.line))
    assert all(stats_format.BACK_LINE not in frame for frame in frames)


def grouped(tmp_path):
    """A database holding one session, quiet for hours: a sonnet main
    thread, ten named opus max subagents measured at 10k up to 100k, and two
    that never said what they ran."""
    db_path = str(tmp_path / "panel.db")
    ran(db_path, SESSION, 300, "claude-sonnet-4-5")
    for index in range(12):
        agent_id = ("agent-op{:02}".format(index) if index < 10
                    else "agent-un{}".format(index))
        read(db_path, SESSION, 290 - index, agent_id=agent_id,
             parent=MAIN_AGENT_ID)
        if index < 10:
            assert event_repository.append(db_path, event_repository.Entry(
                at=minutes_ago(290 - index), session_id=SESSION,
                agent_id=agent_id, model="claude-opus-4-1", effort="max",
                context_tokens=10000 * (index + 1),
                agent_name="task {}".format(index)))
    return db_path


def wheeled_down(column, row):
    """The SGR report a wheel notch down over this zero-based cell sends."""
    return "\033[<65;{};{}M".format(column + 1, row + 1).encode()


def listed_through(tmp_path, monkeypatch, size):
    """Everything grouped's panel paints on a pseudo-terminal of `size`, its
    pages written, as its session's ctx is clicked, then its opus row, the
    list scrolled by an arrow, a wheel notch and End, and the back line
    clicked twice, a click on another line before each of the two."""
    db_path = grouped(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 1.0)
    script(monkeypatch, [polls] * 5 + [KeyboardInterrupt, polls])
    monkeypatch.setattr(panel, "_terminal_size", lambda: size)
    [ctx] = panel.drawn(polls, size, 1.0,
                        usage=poll.usage_readings(db_path)).targets
    [row, _] = stats_format.laid_out(tree.build(*polls[0]), *size).targets
    return painted_while_typed(
        monkeypatch, db_path,
        [clicked(ctx.start, ctx.line), clicked(row.start, row.line),
         b"\033[B", wheeled_down(9, 4), b"\033[F",
         clicked(0, 3) + clicked(5, 1) + clicked(0, 0),
         clicked(0, 4) + clicked(0, 0)], str(tmp_path))


def scrolled_under_the_back_line(listed, down, wheeled, end):
    """The four screens of grouped's list: largest context first, then a
    line down, two and the last window, each under the back line."""
    assert [frame[0] for frame in (listed, down, wheeled, end)] \
        == [group_list_format.BACK_LINE] * 4
    assert listed[2] == "Op/max  10 subagents, largest context first"
    assert [line[:4] for line in listed[4:7]] == ["op09", "op08", "op07"]
    assert [frame[-1] for frame in (listed, down, wheeled, end)] == [
        "↓ 7 lines", "↑ 1 line · ↓ 6 lines", "↑ 2 lines · ↓ 5 lines",
        "↑ 7 lines"]
    assert end[-2].startswith("op00/task 0") and end[-2].endswith(
        "10.0k ctx")


def G_a_group_row_clicked_scrolled_and_backed_out_of_W_run_T_its_linked_list_under_its_back_line_then_the_stats_then_the_panel(
        tmp_path, monkeypatch):
    live = listed_through(tmp_path, monkeypatch, (110, 8))
    screens = painted_frames(re.sub("\033\\]8;[^\033]*\033\\\\", "", live))
    first, stats, *listed, stats_again, back = screens[:8]
    assert stats[0] == stats_again[0] == stats_format.BACK_LINE
    scrolled_under_the_back_line(*listed)
    assert all(len(frame) <= 8 and all(len(line) <= 110 for line in frame)
               for frame in screens)
    assert stats_format.BACK_LINE not in first + back
    assert agents_drawn_of(back) == agents_drawn_of(first)
    path = page.path_for(str(tmp_path), SESSION)
    assert hyperlink.wrap(ansi.paint("op09", ansi.DARK_GREEN),
                          hyperlink.uri_for(path, "agent-op09"),
                          "agent-op09") in live
    assert '<section id="agent-op09">' in open(path).read()


def G_a_page_dir_W_drawn_T_the_frame_carries_the_page_each_session_links_into(
        tmp_path):
    db_path = seeded(tmp_path)
    polls = poll.poll_all(db_path, SESSION, 15.0, now=NOW)
    frame = panel.drawn(polls, ROOMY, 15.0, page_dir=str(tmp_path))
    assert frame.pages == {SESSION: page.path_for(str(tmp_path), SESSION)}
    assert panel.drawn(polls, ROOMY, 15.0).pages is None


def agents_drawn_of(frame):
    """How many of grouped's subagents have a line in a painted frame."""
    return sum(("op{:02}".format(index) in line) for line in frame
               for index in range(10))


class FakeStdout:
    def __init__(self, fd):
        self.fd = fd

    def fileno(self):
        return self.fd


def G_stdin_closed_a_pipe_or_another_terminal_W_painted_on_T_false():
    person, terminal = pty.openpty()
    other_person, other = pty.openpty()
    read_end, write_end = os.pipe()
    try:
        assert not panel._painted_on(None, FakeStdout(terminal))
        assert not panel._painted_on(FakeStdout(read_end), FakeStdout(terminal))
        assert not panel._painted_on(FakeStdout(terminal), FakeStdout(other))
    finally:
        for fd in (person, terminal, other_person, other, read_end, write_end):
            os.close(fd)


@pytest.mark.parametrize("foreground", (True, False))
def G_the_terminal_painted_on_W_painted_on_T_true_in_the_foreground_alone(
        foreground, monkeypatch):
    person, terminal = pty.openpty()
    monkeypatch.setattr(panel.os, "tcgetpgrp", lambda fd: os.getpgrp()
                        if foreground else os.getpgrp() + 1)
    try:
        assert panel._painted_on(FakeStdout(terminal),
                                 FakeStdout(terminal)) == foreground
    finally:
        os.close(person)
        os.close(terminal)
