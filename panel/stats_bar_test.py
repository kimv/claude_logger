"""Tests for panel.stats_bar: one group's bar on the stats view's shared
scale, its box plot and its window ticks, and the labels over it.

Every Group is built directly; on a scale of 400k over 21 cells each cell is
20k, so 200k falls in cell 10.
"""

from panel import ansi
from panel.stats_bar import (ASCII_GLYPHS, bar, box_plot, cell_of,
                             scale_labels)
from panel.subagent_stats import Group


def group(family, *figures, unmeasured=0):
    return Group(family, None, 5, unmeasured, 0, *figures)


BEFORE = group("opus", 20000, 40000, 60000, 80000, 100000)
ACROSS = group("sonnet", 180000, 220000, 260000, 300000, 400000)
AFTER = group("haiku", 300000, 320000, 340000, 360000, 400000)
NOTHING = group("fable", None, None, None, None, None, unmeasured=5)


def G_scale_max_100_over_a_20_cell_bar_W_a_group_spans_50_to_100_T_its_box_plot_starts_mid_bar():
    plotted = Group("sonnet", None, 3, 0, 0, 50, 60, 75, 90, 100)
    assert box_plot(plotted, 100, 20).plain == " " * 10 + "├███┃███─┤"
    assert box_plot(plotted, 100, 20, ASCII_GLYPHS).plain \
        == " " * 10 + "|===#===-|"


def G_a_quartile_in_the_cell_of_an_extreme_W_its_box_plot_is_drawn_T_the_box_covers_that_whisker_end():
    plotted = Group("sonnet", None, 3, 0, 0, 50, 50, 75, 90, 100)
    assert box_plot(plotted, 100, 20).plain == " " * 10 + "████┃███─┤"
    plotted = Group("sonnet", None, 3, 0, 0, 50, 60, 75, 100, 100)
    assert box_plot(plotted, 100, 20).plain == " " * 10 + "├███┃█████"


def G_a_scale_over_200k_W_bars_are_drawn_T_a_tick_in_the_200k_cell_wherever_the_box_plot_leaves_it_blank():
    assert cell_of(200000, 400000, 21) == 10
    assert bar(BEFORE, 400000, 21).plain == " ├█┃█┤    ┊"
    assert bar(ACROSS, 400000, 21).plain == " " * 9 + "├─██┃██────┤"
    assert bar(AFTER, 400000, 21).plain == " " * 10 + "┊    ├█┃█─┤"
    assert bar(BEFORE, 400000, 21, ASCII_GLYPHS).plain == " |=#=|    :"
    assert bar(AFTER, 400000, 21, ASCII_GLYPHS).plain \
        == " " * 10 + ":    |=#=-|"


def G_a_tick_W_painted_T_grey_beside_the_box_plot_in_the_familys_colour():
    painted = bar(BEFORE, 400000, 21, style=ansi.PAINTED).painted
    assert painted == (" " + ansi.paint("├█┃█┤", ansi.PURPLE) + "    "
                       + ansi.paint("┊", ansi.GRAY))
    assert "\033" not in bar(BEFORE, 400000, 21).painted


def G_a_scale_under_200k_W_a_bar_is_drawn_T_the_box_plot_alone():
    for drawn in (BEFORE, ACROSS._replace(largest=199999)):
        for scale in (100000, 199999):
            assert bar(drawn, scale, 21) == box_plot(drawn, scale, 21)
            assert "┊" not in bar(drawn, scale, 21).plain


def G_a_scale_over_1m_W_a_bar_is_drawn_T_ticks_at_200k_and_1m():
    between = group("opus", 400000, 500000, 500000, 500000, 600000)
    assert bar(between, 1200000, 13).plain == "  ┊ ├┃┤   ┊"
    assert bar(BEFORE, 1200000, 13).plain == "█┃┊       ┊"


def G_nothing_measured_W_a_bar_is_drawn_past_a_window_T_grey_null_and_no_tick():
    assert bar(NOTHING, 400000, 21).plain == "null"
    assert bar(NOTHING, 400000, 21, style=ansi.PAINTED).painted \
        == ansi.paint("null", ansi.GRAY)


def G_a_window_on_the_last_cell_W_a_bar_is_drawn_T_the_tick_still_draws_and_its_label_goes_without():
    assert bar(BEFORE, 200000, 11).plain == " ├█┃█┤    ┊"
    reaching = group("opus", 20000, 40000, 60000, 80000, 200000)
    assert bar(reaching, 200000, 11).plain == " ├█┃█─────┤"
    assert scale_labels(200000, 11) == "0    200.0k"


def G_a_window_inside_the_scale_W_labelled_T_its_figure_centred_over_its_tick():
    text = scale_labels(1200000, 61)
    assert text == ("0" + " " * 6 + "200.0k" + " " * 14 + "600.0k"
                    + " " * 15 + "1.0M" + " " * 5 + "1.2M")
    ticks = bar(group("opus", 400000, 500000, 600000, 700000, 800000),
                1200000, 61).plain
    for label in ("200.0k", "1.0M"):
        assert ticks[text.index(label) + len(label) // 2] == "┊"


def G_a_window_label_and_the_midpoint_colliding_W_labelled_T_the_window_wins():
    """The midpoint's `150.0k` would take cells 12 to 17 and the window's
    `200.0k` takes 17 to 22."""
    assert (cell_of(150000, 300000, 31), cell_of(200000, 300000, 31)) \
        == (15, 20)
    assert scale_labels(300000, 31) \
        == "0" + " " * 16 + "200.0k" + " " * 2 + "300.0k"
