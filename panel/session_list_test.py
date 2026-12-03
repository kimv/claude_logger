"""Tests for panel.session_list: what each row says, how the figures line up,
what a narrow pane drops, and which part is painted what."""

import re

import pytest

from panel import clock, session_list
from panel.ansi import DARK_BROWN, DARK_GREEN, GRAY, GREEN, paint
from panel.recent_sessions import RecentSession

NEWER = "2026-08-30T14:07:03+00:00"
OLDER = "2026-08-29T09:30:00+00:00"
SESSIONS = (RecentSession("sess-0ccf", "notes", NEWER, 383_400, 2, 12),
            RecentSession("sess-9b71", None, OLDER, None, 0, 1),
            RecentSession("sess-3f2a", "old refactor", OLDER, 9_900, 11, 0))


def unpainted(line):
    return re.sub("\033\\[[0-9;]*m", "", line)


def G_a_named_and_an_unnamed_session_W_lines_T_number_clock_label_and_figures():
    newer, older = clock.footer_clock(NEWER), clock.footer_clock(OLDER)
    assert session_list.lines(SESSIONS, 100) == [
        "  1  " + newer
        + "  0ccf/notes         383.4k ctx   compacted 2×  12 subagents",
        "  2  " + older
        + "  9b71                 null ctx   compacted 0×   1 subagent",
        "  3  " + older
        + "  3f2a/old refactor    9.9k ctx  compacted 11×   0 subagents"]


def G_a_stream_without_the_marks_W_lines_T_ascii():
    assert session_list.lines(SESSIONS, 100, False)[0].endswith(
        "compacted 2x  12 subagents")


@pytest.mark.parametrize("width, last_word", (
    (74, "subagents"), (60, "compacted 2×"), (45, "ctx"), (43, "0ccf/notes")))
def G_a_narrowing_pane_W_lines_T_figures_go_from_the_right(width, last_word):
    assert session_list.lines(SESSIONS, width)[0].endswith(last_word)


def G_a_narrow_pane_W_lines_T_cut_to_its_width_in_marks_that_encode():
    long = (RecentSession("sess-0ccf", "a name past the pane", NEWER),)
    assert session_list.lines(long, 30)[0].endswith("  0ccf/a na…")
    assert session_list.lines(long, 30, False)[0].endswith("  0ccf/a ...")


def G_a_screen_W_lines_T_painted_as_the_frame_paints_a_session():
    busy, quiet = session_list.lines(SESSIONS, 100, decorated=True)[:2]
    for part in (paint("0ccf", GREEN) + paint("/", DARK_BROWN)
                 + paint("notes", GREEN),
                 "383.4k " + paint("ctx", GRAY),
                 paint("compacted", GRAY) + " 2×",
                 paint("12", DARK_GREEN) + " " + paint("subagents", GRAY)):
        assert part in busy
    assert paint("null", GRAY) in quiet
    assert paint("0×", GRAY) in quiet


@pytest.mark.parametrize("width", range(1, 101))
def G_any_width_W_lines_T_painted_text_is_the_plain_text_and_fits(width):
    plain = session_list.lines(SESSIONS, width)
    painted = session_list.lines(SESSIONS, width, decorated=True)
    assert [unpainted(line).rstrip() for line in painted] == plain
    assert max(map(len, plain)) <= width
