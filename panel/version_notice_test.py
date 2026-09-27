"""Tests for panel.version_notice: what each line tells the reader to do, and
how it is cut and painted."""

from panel import version_notice
from panel.ansi import YELLOW, paint
from panel.other_versions import OtherVersion

NEWER = OtherVersion("panel-v2.db", True)
OLDER = OtherVersion("panel.db", False)
WIDE = 120

NEWER_LINE = ("Restart this panel: sessions on a newer release write "
              "panel-v2.db instead")
OLDER_LINE = ("Run /reload-plugins in sessions from before the update: they "
              "write panel.db")


def _plain(others, width=WIDE, unicode_safe=True):
    return version_notice.lines(others, width, unicode_safe, decorated=False)


def G_no_other_version_W_lines_T_none():
    assert _plain(()) == []


def G_a_newer_versions_database_W_lines_T_restart_the_panel_and_the_file():
    assert _plain((NEWER,)) == [NEWER_LINE]


def G_an_older_versions_database_W_lines_T_reload_the_sessions_and_the_file():
    assert _plain((OLDER,)) == [OLDER_LINE]


def G_one_of_each_W_lines_T_a_line_each_in_the_order_given():
    assert _plain((OLDER, NEWER)) == [OLDER_LINE, NEWER_LINE]


def G_a_frame_for_a_screen_W_lines_T_painted_as_a_warning():
    assert version_notice.lines((NEWER,), WIDE) == [paint(NEWER_LINE, YELLOW)]


def G_a_line_exactly_as_wide_as_the_pane_W_lines_T_whole():
    assert _plain((NEWER,), width=len(NEWER_LINE)) == [NEWER_LINE]


def G_a_pane_narrower_than_the_line_W_lines_T_cut_with_what_to_do_kept():
    assert _plain((NEWER,), width=30) == ["Restart this panel: sessions …"]
    assert _plain((OLDER,), width=30) == ["Run /reload-plugins in sessio…"]


def G_a_cut_line_for_a_screen_W_lines_T_not_painted():
    assert version_notice.lines((NEWER,), 30) == _plain((NEWER,), width=30)


def G_a_stream_that_cannot_encode_W_lines_T_cut_with_ascii_dots():
    assert _plain((NEWER,), width=30, unicode_safe=False) == [
        "Restart this panel: session..."]


def G_a_pane_eighty_wide_W_lines_T_either_line_fits_whole():
    assert _plain((NEWER, OLDER), width=80) == [NEWER_LINE, OLDER_LINE]
