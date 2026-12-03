"""Tests for panel.session_picker: what the list says and what each answer to
the question does."""

import io

import pytest

from panel import clock, session_picker
from panel.recent_sessions import RecentSession
from panel.repository import event_repository
from panel.values import MAIN_AGENT_ID

NEWER = "2026-08-30T14:07:03+00:00"
OLDER = "2026-08-29T09:30:00+00:00"
SESSIONS = (RecentSession("sess-0ccf", "notes", NEWER),
            RecentSession("sess-9b71", None, OLDER))


class Person(io.StringIO):
    """A terminal someone typed the given lines into; an exception class among
    them is raised where it stands."""

    def __init__(self, *typed, is_a_terminal=True):
        super().__init__()
        self._typed = list(typed)
        self._is_a_terminal = is_a_terminal

    def isatty(self):
        return self._is_a_terminal

    def readline(self):
        answer = self._typed.pop(0) if self._typed else ""
        if isinstance(answer, str):
            return answer
        raise answer


def two_sessions(tmp_path):
    db_path = str(tmp_path / "panel.db")
    for session in reversed(SESSIONS):
        assert event_repository.append(db_path, event_repository.Entry(
            at=session.last_at, session_id=session.session_id,
            agent_id=MAIN_AGENT_ID, session_name=session.name))
    return db_path


def one_over_a_page(tmp_path):
    """A database of one session more than a page, sess-0000 the oldest."""
    db_path = str(tmp_path / "panel.db")
    for index in range(session_picker.PAGE + 1):
        assert event_repository.append(db_path, event_repository.Entry(
            at="2026-08-30T14:{:02d}:00+00:00".format(index),
            session_id="sess-{:04d}".format(index), agent_id=MAIN_AGENT_ID))
    return db_path


def picked(db_path, *typed):
    """(the session picked, everything the person was shown)."""
    out = io.StringIO()
    return session_picker.pick(db_path, Person(*typed), out, 100), \
        out.getvalue()


def G_a_named_and_an_unnamed_session_W_lines_T_number_clock_and_the_frames_label():
    assert session_picker.lines(SESSIONS, 100) == [
        "  1  {}  0ccf/notes".format(clock.footer_clock(NEWER)),
        "  2  {}  9b71".format(clock.footer_clock(OLDER))]


def G_a_narrow_pane_W_lines_T_cut_to_its_width_in_marks_that_encode():
    long = (RecentSession("sess-0ccf", "a name past the pane", NEWER),)
    assert session_picker.lines(long, 30)[0].endswith("  0ccf/a na…")
    assert session_picker.lines(long, 30, False)[0].endswith("  0ccf/a ...")


def G_a_number_on_the_list_W_pick_T_that_session_after_the_whole_list(
        tmp_path):
    session_id, shown = picked(two_sessions(tmp_path), "2\n")
    assert session_id == "sess-9b71"
    assert shown.splitlines()[:2] == session_picker.lines(SESSIONS, 100)
    assert shown.endswith("Session to draw, 1 to 2 (Ctrl+C leaves): ")


@pytest.mark.parametrize("typed", (
    "0\n", "3\n", "-1\n", "notes\n", "1.5\n", "\n",
    UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")))
def G_an_answer_not_on_the_list_W_pick_T_asked_again(tmp_path, typed):
    session_id, shown = picked(two_sessions(tmp_path), typed, "1\n")
    assert session_id == "sess-0ccf"
    assert shown.count("That is not a number from 1 to 2.") == 1
    assert shown.count("Session to draw") == 2


def G_more_sessions_than_a_page_W_an_empty_line_T_the_older_ones_are_listed(
        tmp_path):
    db_path = one_over_a_page(tmp_path)
    last = str(session_picker.PAGE + 1)
    session_id, shown = picked(db_path, last + "\n", "\n", last + "\n")
    first, older = shown.split("Enter lists older ones, Ctrl+C leaves): ")[::2]
    assert session_id == "sess-0000"
    assert len(first.splitlines()) == session_picker.PAGE + 1
    assert "That is not a number from 1 to 20." in shown
    assert older.splitlines()[0].endswith("  0000")
    assert older.endswith("1 to {} (Ctrl+C leaves): ".format(last))


@pytest.mark.parametrize("left", ("", KeyboardInterrupt()))
def G_the_person_leaves_W_pick_T_none_and_the_line_is_ended(tmp_path, left):
    session_id, shown = picked(two_sessions(tmp_path), left)
    assert session_id is None
    assert shown.endswith("(Ctrl+C leaves): \n")


@pytest.mark.parametrize("answers", (None, Person("1\n",
                                                  is_a_terminal=False)))
def G_nobody_to_ask_W_pick_T_exits_saying_so_and_lists_nothing(
        tmp_path, answers):
    out = io.StringIO()
    with pytest.raises(SystemExit) as raised:
        session_picker.pick(two_sessions(tmp_path), answers, out, 100)
    assert "stdin is not a terminal" in raised.value.code
    assert out.getvalue() == ""


def G_nothing_recorded_W_pick_T_exits_naming_the_database(tmp_path):
    db_path = str(tmp_path / "panel.db")
    with pytest.raises(SystemExit) as raised:
        picked(db_path, "1\n")
    assert raised.value.code.endswith("recorded in {} yet.".format(db_path))
