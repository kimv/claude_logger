"""Tests for panel.scroll: which lines of a frame taller than the pane are on
screen, what each key does to them, and the line counting those out of
sight."""

import pytest

from panel import keys, scroll

FOOTER = "9 agents · 9 files"


def frame(count):
    """A frame of `count` body lines, then the blank and the footer every
    frame drawn whole ends in."""
    return ["line {}".format(index) for index in range(count)] + ["", FOOTER]


def shown(count, height, *pressed, width=80, unicode_safe=True):
    """The lines a pane `height` tall shows of frame(count) after `pressed`."""
    view = scroll.Scroll(unicode_safe=unicode_safe, decorated=False)
    view.show(frame(count), (width, height))
    view.press(pressed)
    return view.lines()


def G_a_frame_that_fits_W_show_T_drawn_as_it_is():
    view = scroll.Scroll(decorated=False)
    assert view.show(frame(3), (80, 5)) == frame(3)
    assert not view.press([keys.DOWN, keys.END])


def G_a_frame_taller_than_the_pane_W_show_T_its_top_the_count_below_and_the_footer():
    assert shown(10, 6) == ["line 0", "line 1", "line 2", "line 3",
                            "↓ 6 lines", FOOTER]


def G_down_pressed_W_lines_T_one_further_and_counted_both_ways():
    assert shown(10, 6, keys.DOWN) == ["line 1", "line 2", "line 3",
                                       "line 4", "↑ 1 line · ↓ 5 lines",
                                       FOOTER]


def G_end_pressed_W_lines_T_the_last_lines_over_the_footer():
    assert shown(10, 6, keys.END)[:5] == ["line 6", "line 7", "line 8",
                                         "line 9", "↑ 6 lines"]


@pytest.mark.parametrize("pressed, first", (
    ((keys.UP,), "line 0"),
    ((keys.END, keys.DOWN), "line 6"),
    ((keys.PAGE_DOWN,), "line 4"),
    ((keys.PAGE_DOWN, keys.PAGE_DOWN, keys.PAGE_UP), "line 2"),
    ((keys.END, keys.HOME), "line 0")))
def G_keys_pressed_W_lines_T_never_past_either_end(pressed, first):
    assert shown(10, 6, *pressed)[0] == first


def G_a_key_that_moves_nothing_W_press_T_says_so():
    view = scroll.Scroll(decorated=False)
    view.show(frame(10), (80, 6))
    assert not view.press([keys.UP, keys.HOME])
    assert view.press([keys.DOWN])


def G_scrolled_to_the_end_W_a_shorter_frame_T_held_at_its_new_end():
    view = scroll.Scroll(decorated=False)
    view.show(frame(10), (80, 6))
    view.press([keys.END])
    assert view.show(frame(7), (80, 6))[0] == "line 3"


def G_scrolled_W_a_new_frame_of_the_same_height_T_left_where_it_was():
    view = scroll.Scroll(decorated=False)
    view.show(frame(10), (80, 6))
    view.press([keys.DOWN, keys.DOWN])
    assert view.show(frame(10), (80, 6))[0] == "line 2"


def G_a_stream_without_arrows_W_lines_T_the_count_drawn_in_ascii():
    assert shown(10, 6, keys.DOWN, unicode_safe=False)[4] == (
        "^ 1 line | v 5 lines")


def G_a_narrow_pane_W_lines_T_the_count_cut_to_it():
    assert len(shown(10, 6, keys.DOWN, width=10)[4]) == 10


def G_a_pane_too_short_for_a_line_of_body_W_lines_T_the_footer_alone():
    assert shown(10, 2) == [FOOTER]
    assert shown(10, 0) == []


def G_a_screen_W_lines_T_the_count_painted_grey():
    view = scroll.Scroll()
    assert "\033[" in view.show(frame(10), (80, 6))[4]


def G_a_frame_that_fits_W_line_at_T_the_row_itself_and_none_past_it():
    view = scroll.Scroll(decorated=False)
    view.show(frame(3), (80, 8))
    assert [view.line_at(row) for row in (0, 4, 5, -1)] == [0, 4, None, None]


def G_a_scrolled_window_W_line_at_T_the_line_on_that_row_and_none_for_the_count_or_footer():
    view = scroll.Scroll(decorated=False)
    view.show(frame(10), (80, 6))
    view.press([keys.DOWN, keys.DOWN])
    assert [view.line_at(row) for row in range(6)] == [2, 3, 4, 5, None,
                                                       None]


def headed(count, height, *pressed):
    """A Scroll of a heading line over `count` lines and no footer, as the
    group list hands it over, in a pane `height` tall after `pressed`."""
    view = scroll.Scroll(decorated=False, head=1, foot=0)
    view.show(["back"] + ["line {}".format(index) for index in range(count)],
              (80, height))
    view.press(pressed)
    return view


def G_a_heading_and_no_footer_W_taller_than_the_pane_T_the_heading_over_the_window_and_the_count_last():
    assert headed(10, 5).lines() == ["back", "line 0", "line 1", "line 2",
                                     "↓ 7 lines"]


@pytest.mark.parametrize("pressed, window", (
    ((keys.DOWN,), ["line 1", "line 2", "line 3"]),
    ((keys.PAGE_DOWN,), ["line 3", "line 4", "line 5"]),
    ((keys.END,), ["line 7", "line 8", "line 9"]),
    ((keys.END, keys.HOME), ["line 0", "line 1", "line 2"])))
def G_a_heading_W_scrolled_T_it_stays_on_top_and_every_line_is_reachable(
        pressed, window):
    lines = headed(10, 5, *pressed).lines()
    assert lines[0] == "back" and lines[1:4] == window


def G_a_heading_W_scrolled_to_the_end_T_counted_above_alone():
    assert headed(10, 5, keys.END).lines()[-1] == "↑ 7 lines"


def G_a_heading_and_no_footer_that_fit_W_lines_T_drawn_as_they_are():
    view = headed(3, 4)
    assert view.lines() == ["back", "line 0", "line 1", "line 2"]
    assert not view.press([keys.DOWN, keys.END])


def G_a_heading_W_line_at_T_its_own_row_then_the_window_and_none_for_the_count():
    view = headed(10, 5, keys.DOWN, keys.DOWN)
    assert [view.line_at(row) for row in range(6)] == [0, 3, 4, 5, None,
                                                       None]


def G_a_heading_in_a_pane_too_short_for_the_window_W_lines_T_the_heading_alone():
    for height in (1, 2):
        view = headed(10, height)
        assert view.lines() == ["back"]
        assert view.line_at(0) == 0
    assert headed(10, 0).lines() == []
