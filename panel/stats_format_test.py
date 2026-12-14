"""Tests for panel.stats_format: the stats view of one session, its back line,
its session line and its table of box plots on one shared scale.

No database; every Tree is built directly from panel.tree's named types, and
every width decision is asserted on plain text.
"""

import re

from panel import ansi, stats_bar, stats_format, tree
from panel.panel_format import Cell, Marks, fit
from panel.repository.file_read_repository import Read
from panel.stats_bar import box_plot
from panel.stats_format import ASCII_BACK_LINE, BACK_LINE
from panel.subagent_stats import Group
from panel.values import MAIN_AGENT_ID, UNKNOWN_EFFORT

OPUS = "claude-opus-5"
SONNET = "claude-sonnet-5"
HAIKU = "claude-haiku-4"
FABLE = "claude-fable-1"
ESCAPE = re.compile("\033\\[[0-9;]*m")
WIDTHS = (0, 1, 2, 3, 5, 8, 12, 16, 20, 21, 25, 30, 40, 52, 53, 60, 80,
          100, 140, 250)
HEIGHTS = (1, 2, 3, 4, 5, 8, 12, 40)


def node(agent_id, model=None, effort=None, context=None, children=(),
         compactions=0):
    return tree.Node(agent_id=agent_id, totals=None, children=list(children),
                     unresolved=False, synthetic=True, skills=(), model=model,
                     effort=effort, name=None, context=context,
                     claimed_parent=None, worktree=None,
                     compactions=compactions)


def session(*children, name="notes", main_context=383412):
    return tree.Tree(session_id="5f1e0ccf", main=None, children=list(children),
                     totals=None, main_skills=(), main_model=OPUS,
                     main_effort="xhigh", session_name=name,
                     main_context=main_context, compactions=0, project=None)


def every_kind():
    """Four families at three efforts, one subagent nested, one unmeasured
    beside measured ones and one group measured not at all."""
    return session(
        node("a1", OPUS, "xhigh", 41200, [node("a2", HAIKU, None, 9800)]),
        node("a3", OPUS, "xhigh", 152300), node("a4", OPUS, "xhigh", 88000),
        node("a5", SONNET, "low", 23100), node("a6", SONNET, "low", None),
        node("a7", SONNET, "low", 61900),
        node("a8", HAIKU, UNKNOWN_EFFORT, 12400),
        node("a9", None, None, None), node("b1", FABLE, "high", 120500))


def on_a_hundred_scale():
    """Opus at 10..20 and sonnet at 50..100: a scale of 100 that a pane 52
    wide draws over a bar of 20 cells."""
    return session(node("a", OPUS, None, 10), node("b", OPUS, None, 20),
                   node("c", SONNET, None, 50), node("d", SONNET, None, 100))


def with_a_context_at_half():
    """A scale of 200 whose half, 100, is a haiku's one context, drawn as its
    median mark alone."""
    return session(node("a", OPUS, None, 10), node("b", OPUS, None, 20),
                   node("c", SONNET, None, 50), node("d", SONNET, None, 200),
                   node("e", HAIKU, None, 100))


def with_compactions():
    """Op/max with one unmeasured and two compacted, Op/hig with every
    context measured and one compacted, sonnet with ten unmeasured and none
    compacted, and haiku with nothing measured and one compacted."""
    return session(
        node("a", OPUS, "max", 100000, compactions=1),
        node("b", OPUS, "max", 150000, compactions=3),
        node("c", OPUS, "max", None),
        node("d", OPUS, "high", 60000, compactions=1),
        node("e", OPUS, "high", 80000),
        node("f", SONNET, None, 50000),
        *[node("s" + str(index), SONNET) for index in range(10)],
        node("g", HAIKU, None, None, compactions=2))


def past_a_window():
    """A scale of 250k: opus at 10k..100k ends before the cell of 200k at
    every bar width, sonnet at 180k..250k spans it, haiku at 230k..240k
    starts after it, and fable is measured not at all."""
    return session(node("a", OPUS, None, 10000),
                   node("b", OPUS, None, 100000),
                   node("c", SONNET, None, 180000),
                   node("d", SONNET, None, 250000),
                   node("e", HAIKU, None, 230000),
                   node("f", HAIKU, None, 240000), node("g", FABLE, None, None))


def past_both_windows():
    """A scale of 1.2M: opus at 20k..60k ends before 200k, sonnet at
    400k..600k falls between the windows, haiku at 1.15M..1.2M starts after
    1M and fable at 100k..1.2M spans both, at every bar width."""
    return session(node("a", OPUS, None, 20000), node("b", OPUS, None, 60000),
                   node("c", SONNET, None, 400000),
                   node("d", SONNET, None, 600000),
                   node("e", HAIKU, None, 1150000),
                   node("f", HAIKU, None, 1200000),
                   node("g", FABLE, None, 100000),
                   node("h", FABLE, None, 1200000))


def read(agent_id, chars):
    return Read(agent_id=agent_id, tool_name="Read", file_path="/a.py",
                chars=chars, read_range=None, estimate_of=None,
                at="2026-12-14T10:00:00.000000+00:00")


def reads_of_compactions():
    """10,000 characters read beside with_compactions: the main thread's
    1,000, Op/max 41%, Op/hig 0.4%, sonnet 48.6% and haiku's one read
    unmeasured."""
    return [read(MAIN_AGENT_ID, 1000), read("a", 3000), read("b", 1100),
            read("d", 40), read("f", 4860), read("g", None)]


def drawn(session_tree, width=100, height=40, decorated=False,
          unicode_safe=True, reads=()):
    return stats_format.lines(session_tree, width, height,
                              unicode_safe=unicode_safe, decorated=decorated,
                              reads=reads)


def stripped(lines):
    return [ESCAPE.sub("", line) for line in lines]


def bar_span(header, top):
    """(first cell, one past the last) of the bar, read off the header's grey
    `0` and the scale's maximum."""
    start = len(header) - len(header.lstrip())
    return start, header.index(top, start + 1) + len(top)


def every_drawing():
    for session_tree, reads in (
            (every_kind(), ()), (session(), ()), (on_a_hundred_scale(), ()),
            (with_compactions(), ()),
            (with_compactions(), reads_of_compactions()),
            (session(node("a", OPUS, "max", 5), name="x" * 80), ()),
            (past_a_window(), ()), (past_both_windows(), ())):
        for width in WIDTHS:
            for height in HEIGHTS:
                for unicode_safe in (True, False):
                    yield (width, height, unicode_safe, stats_format.lines(
                        session_tree, width, height,
                        unicode_safe=unicode_safe, decorated=True,
                        reads=reads))


def G_any_size_W_the_view_is_drawn_T_line_zero_is_the_back_line():
    for width in WIDTHS:
        for height in HEIGHTS:
            for unicode_safe, text in ((True, BACK_LINE),
                                       (False, ASCII_BACK_LINE)):
                lines = drawn(every_kind(), width, height,
                              unicode_safe=unicode_safe, decorated=True)
                assert stripped(lines)[0] == fit(
                    Cell(text, text), width, Marks(unicode_safe)).plain


def G_a_height_of_one_W_the_view_is_drawn_T_only_the_back_line():
    assert drawn(every_kind(), height=1) == [BACK_LINE]
    assert drawn(session(), height=1, unicode_safe=False) \
        == [ASCII_BACK_LINE]
    assert stripped(drawn(every_kind(), height=1, decorated=True)) \
        == [BACK_LINE]


def G_a_sweep_of_sizes_W_the_view_is_drawn_T_never_wider_or_taller_than_the_pane():
    for width, height, _, lines in every_drawing():
        assert len(lines) <= height
        assert all(len(line) <= width for line in stripped(lines))


def G_a_short_pane_W_the_view_is_drawn_T_it_is_cut_from_the_bottom():
    whole = drawn(every_kind())
    assert drawn(every_kind(), height=4) == whole[:4]
    assert len(whole) == 10


def G_undecorated_W_the_view_is_drawn_T_no_escape_at_all():
    for session_tree in (every_kind(), session(), past_a_window(),
                         past_both_windows()):
        for width in WIDTHS:
            assert not any("\033" in line
                           for line in drawn(session_tree, width))


def G_the_ascii_set_W_the_view_is_drawn_T_no_character_past_ascii():
    for _, _, unicode_safe, lines in every_drawing():
        if not unicode_safe:
            assert all(ord(char) < 128 for line in lines for char in line)
    assert drawn(every_kind(), unicode_safe=False)[0] == ASCII_BACK_LINE


def G_a_session_W_the_view_is_drawn_T_line_one_is_its_id_name_and_main_context():
    assert drawn(every_kind())[1] == "0ccf/notes  383.4k ctx"
    assert drawn(session(name=None, main_context=None))[1] \
        == "0ccf  null ctx"
    painted = drawn(every_kind(), decorated=True)[1]
    assert ansi.paint("0ccf", ansi.GREEN) in painted
    assert ansi.paint("notes", ansi.GREEN) in painted
    assert ansi.paint("ctx", ansi.GRAY) in painted


def G_no_subagents_W_the_view_is_drawn_T_a_grey_no_subagents_line_follows_the_session_line():
    assert drawn(session(main_context=5000)) \
        == [BACK_LINE, "0ccf/notes  5.0k ctx", "no subagents"]
    assert drawn(session(), decorated=True)[2] \
        == ansi.paint("no subagents", ansi.GRAY)


def G_subagents_W_the_view_is_drawn_T_their_count_follows_the_session_line_then_a_blank():
    assert drawn(every_kind())[2:4] == ["10 subagents", ""]
    assert drawn(session(node("a", OPUS, None, 5)))[2] == "1 subagent"


def G_every_kind_of_group_W_the_view_is_drawn_T_one_row_each_labelled_by_model_and_cut_effort():
    rows = drawn(every_kind())[5:]
    assert [row.split()[:2] for row in rows] == [
        ["Op/xhi", "3"], ["So/low", "3"], ["Ha", "2"], ["Fa/hig", "1"],
        ["??", "1"]]


def G_a_group_W_its_row_is_painted_T_the_model_word_in_its_colour_and_the_effort_grey():
    rows = drawn(every_kind(), decorated=True)[5:]
    assert rows[0].startswith(ansi.paint("Op", ansi.PURPLE)
                              + ansi.paint("/xhi", ansi.GRAY))
    assert rows[1].startswith(ansi.paint("So", ansi.BLUE))
    assert rows[4].startswith(ansi.paint("??", ansi.RED))


def G_a_roomy_pane_W_the_view_is_drawn_T_the_header_names_the_scale_and_the_figure_columns():
    header = drawn(every_kind())[4]
    assert header.split() == ["0", "76.2k", "152.3k", "min", "q1", "med",
                              "q3", "max"]
    painted = drawn(every_kind(), decorated=True)[4]
    assert ansi.paint("min", ansi.GRAY) in painted


def G_a_measured_group_W_its_row_is_drawn_T_its_five_figures_line_up_under_their_heads():
    lines = drawn(every_kind())
    header, opus = lines[4], lines[5]
    assert opus.split()[-5:] == ["41.2k", "64.6k", "88.0k", "120.2k",
                                 "152.3k"]
    for head, figure in zip(("min", "q1", "med", "q3"), opus.split()[-5:]):
        assert header.index(" " + head + " ") + len(head) + 1 \
            == opus.index(figure) + len(figure)
    assert opus.endswith("152.3k")
    assert header.index("max") + len("max") == len(opus)


def column_end(header, head):
    """One past the last cell of a figure column, read off its head."""
    return header.index(" " + head) + len(head) + 1


def G_a_group_of_one_measured_context_W_its_row_is_drawn_T_the_figure_once_under_med_the_other_four_blank():
    lines = drawn(every_kind())
    header, fable = lines[4], lines[8]
    assert fable.split() == ["Fa/hig", "1", "┃", "120.5k"]
    assert fable.index("120.5k") + len("120.5k") == column_end(header, "med")
    assert fable.endswith("120.5k")


def G_one_measured_context_beside_unmeasured_ones_W_its_row_is_drawn_T_the_figure_once_and_the_rest_in_their_columns():
    lines = drawn(session(node("a", OPUS, "high", 40000),
                          node("b", OPUS, "high", None),
                          node("c", OPUS, "high", None),
                          node("d", SONNET, None, 50000),
                          node("e", SONNET, None, 100000)))
    header, opus, sonnet = lines[4], lines[5], lines[6]
    assert opus.split()[-4:] == ["┃", "40.0k", "2", "null"]
    assert opus.index("40.0k") + len("40.0k") == column_end(header, "med")
    assert opus.index("2 null") == column_end(header, "max") + 2
    assert sonnet.split()[-5:] == ["50.0k", "62.5k", "75.0k", "87.5k",
                                   "100.0k"]
    for head, figure in zip(("min", "q1", "med", "q3", "max"),
                            sonnet.split()[-5:]):
        assert sonnet.index(figure) + len(figure) == column_end(header, head)


def G_the_narrowest_pane_with_figures_W_a_group_of_one_is_drawn_T_once_under_med_and_dropped_a_cell_narrower():
    narrowest = min(width for width in range(200)
                    if "med" in drawn(every_kind(), width)[4])
    lines = drawn(every_kind(), narrowest)
    header, fable = lines[4], lines[8]
    assert len(fable) <= narrowest
    assert fable.count("120.5k") == 1
    assert fable.index("120.5k") + len("120.5k") == column_end(header, "med")
    tighter = drawn(every_kind(), narrowest - 1)[8]
    assert tighter.split() == ["Fa/hig", "1", "┃"]


def G_some_contexts_unmeasured_W_the_view_is_drawn_T_the_row_ends_with_a_grey_null_count():
    rows = drawn(every_kind())[5:]
    assert rows[1].endswith("61.9k  1 null")
    assert not rows[0].endswith("null")
    painted = drawn(every_kind(), decorated=True)[6]
    assert painted.endswith(ansi.paint("1 null", ansi.GRAY))


def G_a_group_with_nothing_measured_W_the_view_is_drawn_T_grey_null_fills_the_bar_and_no_figures():
    lines = drawn(every_kind())
    start, _ = bar_span(lines[4], "152.3k")
    unknown = lines[9]
    assert unknown[start:start + 4] == "null"
    assert unknown.split() == ["??", "1", "null", "1", "null"]
    assert ansi.paint("null", ansi.GRAY) in drawn(every_kind(),
                                                  decorated=True)[9]


def G_two_groups_on_one_scale_W_the_view_is_drawn_T_each_box_plot_spans_its_own_cells_of_the_shared_bar():
    lines = drawn(on_a_hundred_scale(), width=52)
    start, end = bar_span(lines[4], "100")
    opus, sonnet = lines[5], lines[6]
    assert end - start == 20
    assert opus[start:end] == "  █┃┤" + " " * 15
    assert sonnet[start:end] == " " * 10 + "├─██┃███─┤"


def G_a_single_subagent_W_its_box_plot_is_drawn_T_only_the_median_mark():
    assert box_plot(Group("opus", "high", 1, 0, 0, *(40,) * 5), 100,
                    20).plain == " " * 8 + "┃"
    row = drawn(session(node("a", OPUS, "high", 40),
                        node("b", SONNET, None, 100)))[5]
    assert "┃" in row
    assert not set("├┤█") & set(row)


def G_a_family_W_its_box_plot_is_painted_T_whiskers_box_and_median_wear_the_family_colour():
    group = Group("opus", None, 3, 0, 0, 50, 60, 75, 90, 100)
    painted = box_plot(group, 100, 20, style=ansi.PAINTED).painted
    assert painted == " " * 10 + ansi.paint("├███┃███─┤", ansi.PURPLE)
    row = drawn(on_a_hundred_scale(), width=52, decorated=True)[6]
    assert ansi.paint("├─██┃███─┤", ansi.BLUE) in row


def G_every_context_zero_W_the_view_is_drawn_T_a_zero_scale_puts_the_marker_at_the_left():
    lines = drawn(session(node("a", OPUS, None, 0), node("b", OPUS, None, 0)))
    start, _ = bar_span(lines[4], "0")
    assert lines[5].index("┃") == start
    assert box_plot(Group("opus", None, 2, 0, 0, *(0,) * 5), 0, 20).plain \
        == "┃"


def G_a_narrow_pane_W_the_view_is_drawn_T_the_figures_drop_before_the_bar():
    lines = drawn(every_kind(), width=40)
    assert lines[4].split() == ["0", "76.2k", "152.3k"]
    assert "┃" in lines[5]
    assert "41.2k" not in lines[5]
    assert "null" not in lines[6]


def G_a_pane_too_narrow_for_a_ten_cell_bar_W_the_view_is_drawn_T_the_bar_drops_too():
    lines = drawn(every_kind(), width=20)
    assert lines[3:] == ["", "Op/xhi  3", "So/low  3", "Ha      2",
                         "Fa/hig  1", "??      1"]
    assert "┃" in drawn(every_kind(), width=21)[6]


def G_a_sweep_of_sizes_W_a_bar_is_drawn_T_it_is_never_narrower_than_ten_cells():
    for width in WIDTHS:
        lines = drawn(every_kind(), width)
        headers = [line for line in lines if line.lstrip().startswith("0 ")]
        for header in headers:
            start, end = bar_span(header, "152.3k")
            assert end - start >= 10


def G_a_bar_with_room_for_the_midpoint_W_the_view_is_drawn_T_half_the_scale_centred_over_a_context_of_half():
    for width in (36, 52, 80, 140):
        for unicode_safe, median in ((True, "┃"), (False, "#")):
            lines = stripped(drawn(with_a_context_at_half(), width,
                                   unicode_safe=unicode_safe, decorated=True))
            header, haiku = lines[4], lines[7]
            start, end = bar_span(header, "200")
            assert header[start:end].split() == ["0", "100", "200"]
            assert header.index("100") + len("100") // 2 \
                == haiku.index(median)
            assert lines[4] == drawn(with_a_context_at_half(), width)[4]


def G_the_midpoint_labelled_W_the_header_is_painted_T_all_three_labels_grey():
    header = drawn(with_a_context_at_half(), 52)[4]
    start, end = bar_span(header, "200")
    painted = drawn(with_a_context_at_half(), 52, decorated=True)[4]
    assert ansi.paint(header[start:end], ansi.GRAY) in painted


def G_the_narrowest_bar_with_a_midpoint_W_a_cell_narrower_T_the_header_as_before():
    roomy = min(width for width in range(200)
                if {"med", "76.2k"} <= set(drawn(every_kind(), width)[4]
                                           .split()))
    header = drawn(every_kind(), roomy)[4]
    start, end = bar_span(header, "152.3k")
    cells = end - start
    assert header.index("76.2k") + len("76.2k") + 1 \
        == header.index("152.3k")
    for unicode_safe in (True, False):
        tighter = stripped(drawn(every_kind(), roomy - 1, decorated=True,
                                 unicode_safe=unicode_safe))[4]
        assert tighter.split()[:3] == ["0", "152.3k", "min"]
        start, end = bar_span(tighter, "152.3k")
        assert end - start == cells - 1
        assert tighter[start:end] == "0" + "152.3k".rjust(cells - 2)


def G_a_sweep_of_widths_W_the_header_is_drawn_T_the_midpoint_a_blank_clear_of_both_ends_or_absent():
    shown = set()
    for width in range(200):
        header = drawn(every_kind(), width)[4]
        if not header.lstrip().startswith("0 "):
            continue
        start, end = bar_span(header, "152.3k")
        bar = header[start:end]
        if "76.2k" in bar:
            shown.add(width)
            assert bar.split() == ["0", "76.2k", "152.3k"]
        else:
            assert bar == "0" + "152.3k".rjust(len(bar) - 1)
    assert shown and shown != set(range(200))


def G_a_scale_of_zero_W_the_header_is_drawn_T_zero_at_both_ends_and_no_midpoint():
    for session_tree in (session(node("a", OPUS, None, 0)),
                         session(node("a", OPUS, None, None))):
        header = drawn(session_tree)[4]
        assert header.split() == ["0", "0", "min", "q1", "med", "q3", "max"]


def G_a_group_with_compacted_subagents_W_its_row_is_drawn_T_it_ends_with_a_grey_count_of_them_after_its_nulls():
    lines = drawn(with_compactions(), 140)
    opus_max, haiku = lines[5], lines[8]
    assert opus_max.split()[-4:] == ["1", "null", "2", "compacted"]
    assert opus_max.endswith("1 null   2 compacted")
    assert haiku.split() == ["Ha", "1", "null", "1", "null", "1",
                             "compacted"]
    painted = drawn(with_compactions(), 140, decorated=True)[5]
    assert painted.endswith(ansi.paint("2 compacted", ansi.GRAY))


def G_no_subagent_in_a_group_compacted_W_its_row_is_drawn_T_nothing_after_its_figures_and_nulls():
    sonnet = drawn(with_compactions(), 140)[7]
    assert sonnet.split()[-3:] == ["50.0k", "10", "null"]
    assert sonnet.endswith("10 null")
    for width in WIDTHS:
        assert not any("compacted" in line
                       for line in drawn(every_kind(), width))


def G_compacted_groups_with_and_without_nulls_W_the_view_is_drawn_T_every_count_starts_in_one_column():
    lines = drawn(with_compactions(), 140)
    header, rows = lines[4], lines[5:]
    nulls = column_end(header, "max") + len("  ")
    compacted = nulls + len("10 null  ")
    assert [row[nulls:] for row in rows] == [
        "1 null   2 compacted", " " * len("10 null  ") + "1 compacted",
        "10 null", "1 null   1 compacted"]
    assert [row[compacted:] for row in rows] \
        == ["2 compacted", "1 compacted", "", "1 compacted"]


def G_a_pane_too_narrow_for_the_figures_W_compacted_groups_are_drawn_T_the_count_drops_with_them():
    def narrowest(session_tree):
        return min(width for width in range(200)
                   if "med" in drawn(session_tree, width)[4])
    width = narrowest(with_compactions())
    lines = drawn(with_compactions(), width)
    assert all(len(line) <= width for line in lines)
    assert [line.endswith("compacted") for line in lines[5:]] \
        == [True, True, False, True]
    tighter = drawn(with_compactions(), width - 1)
    assert not any("compacted" in line or "150.0k" in line
                   for line in tighter[5:])
    assert "┃" in tighter[5]
    without = session(*[one._replace(compactions=0)
                        for one in with_compactions().children])
    assert width - narrowest(without) == len("  1 compacted")


def G_reads_measured_W_the_view_is_drawn_T_read_heads_a_column_after_max_each_share_right_aligned_under_it():
    lines = drawn(with_compactions(), 140, reads=reads_of_compactions())
    header, rows = lines[4], lines[5:]
    assert header.split()[-6:] == ["min", "q1", "med", "q3", "max", "read"]
    read_end = column_end(header, "read")
    assert read_end == column_end(header, "max") + len("  read")
    assert [row[read_end - 4:read_end] for row in rows] \
        == [" 41%", " <1%", " 49%", "null"]
    assert rows[0].endswith("150.0k   41%  1 null   2 compacted")


def G_a_read_column_W_the_view_is_drawn_T_the_nulls_and_compacted_counts_follow_in_their_own_columns():
    lines = drawn(with_compactions(), 140, reads=reads_of_compactions())
    header, rows = lines[4], lines[5:]
    nulls = column_end(header, "read") + len("  ")
    compacted = nulls + len("10 null  ")
    assert [row[nulls:] for row in rows] == [
        "1 null   2 compacted", " " * len("10 null  ") + "1 compacted",
        "10 null", "1 null   1 compacted"]
    assert [row[compacted:] for row in rows] \
        == ["2 compacted", "1 compacted", "", "1 compacted"]


def G_a_read_column_W_painted_T_its_head_and_null_grey_and_each_share_plain():
    painted = drawn(with_compactions(), 140, decorated=True,
                    reads=reads_of_compactions())
    assert ansi.paint("read", ansi.GRAY) in painted[4]
    assert "150.0k   41%  " + ansi.paint("1 null", ansi.GRAY) in painted[5]
    assert painted[8].count(ansi.paint("null", ansi.GRAY)) == 2


def G_shares_at_the_edges_W_the_view_is_drawn_T_lt_1_gt_99_0_and_100_say_which():
    two = session(node("a", OPUS, None, 10), node("b", SONNET, None, 20))
    for reads, shown in (
            ([read(MAIN_AGENT_ID, 4), read("a", 9996)], [">99%", "0%"]),
            ([read(MAIN_AGENT_ID, 5), read("a", 9950), read("b", 45)],
             [">99%", "<1%"]),
            ([read("a", 10000)], ["100%", "0%"]),
            ([read(MAIN_AGENT_ID, 585), read("a", 4160), read("b", 5255)],
             ["42%", "53%"])):
        rows = drawn(two, 140, reads=reads)[5:]
        assert [row.split()[-1] for row in rows] == shown


def G_a_session_with_no_measured_characters_W_the_view_is_drawn_T_no_read_column():
    without = drawn(with_compactions(), 140)
    for reads in ([read(MAIN_AGENT_ID, None), read("a", None)],
                  [read(MAIN_AGENT_ID, 0), read("a", 0)]):
        lines = drawn(with_compactions(), 140, reads=reads)
        assert lines == without
        assert "read" not in lines[4].split()


def G_a_pane_too_narrow_for_the_figures_W_shares_are_drawn_T_the_read_column_drops_with_them():
    def narrowest(reads):
        return min(width for width in range(200)
                   if "med" in drawn(with_compactions(), width,
                                     reads=reads)[4])
    width = narrowest(reads_of_compactions())
    lines = drawn(with_compactions(), width, reads=reads_of_compactions())
    assert all(len(line) <= width for line in lines)
    assert lines[4].split()[-1] == "read"
    assert "41%" in lines[5]
    tighter = drawn(with_compactions(), width - 1,
                    reads=reads_of_compactions())
    assert "read" not in tighter[4].split()
    assert not any("%" in line or "compacted" in line or "150.0k" in line
                   for line in tighter[5:])
    assert "┃" in tighter[5]
    assert width - narrowest(()) == len("  read")


def window_columns(header, top, scale):
    """The column each window inside `scale` is drawn in, read off the bar
    the header spans."""
    start, end = bar_span(header, top)
    return [start + stats_bar.cell_of(window, scale, end - start)
            for window in stats_bar.WINDOWS if window <= scale]


def ticked_drawings(session_tree, top):
    """Every drawing of `session_tree` that keeps the bar, in Unicode and
    ASCII, as plain text with the tick its glyph set draws."""
    for width in range(200):
        for glyphs in (stats_bar.GLYPHS, stats_bar.ASCII_GLYPHS):
            lines = stripped(drawn(session_tree, width, decorated=True,
                                   unicode_safe=glyphs is stats_bar.GLYPHS))
            if top in lines[4]:
                yield width, glyphs.tick, lines


def G_a_largest_context_over_200k_W_the_view_is_drawn_T_every_bar_ticks_200k_where_its_box_plot_leaves_it_blank():
    widths = set()
    for width, tick, lines in ticked_drawings(past_a_window(), "250.0k"):
        widths.add(width)
        assert lines == drawn(past_a_window(), width,
                              unicode_safe=tick == "┊")
        [column] = window_columns(lines[4], "250.0k", 250000)
        opus, sonnet, haiku, fable = lines[5:9]
        assert opus[column] == haiku[column] == tick
        assert sonnet[column] not in (tick, " ")
        assert [row.count(tick) for row in (opus, sonnet, haiku)] \
            == [1, 0, 1]
        assert "null" in fable and tick not in fable
    assert min(widths) == min(width for width in range(200)
                              if "250.0k" in drawn(past_a_window(), width)[4])


def G_a_largest_context_over_200k_W_the_view_is_painted_T_each_tick_grey():
    rows = drawn(past_a_window(), 100, decorated=True)[5:9]
    tick = ansi.paint("┊", ansi.GRAY)
    assert [row.count(tick) for row in rows] == [1, 0, 1, 0]
    assert [row.count("┊") for row in rows] == [1, 0, 1, 0]
    assert ansi.PURPLE + "├" in rows[0] and ansi.ORANGE + "├" in rows[2]


def G_the_200k_tick_W_the_header_is_drawn_T_200k_centred_over_it_or_absent():
    shown = set()
    for width, tick, lines in ticked_drawings(past_a_window(), "250.0k"):
        header = lines[4]
        [column] = window_columns(header, "250.0k", 250000)
        start, end = bar_span(header, "250.0k")
        if "200.0k" in header:
            shown.add(width)
            assert header.index("200.0k") + len("200.0k") // 2 == column
            assert header[start:end].split()[-2:] == ["200.0k", "250.0k"]
    assert shown and min(shown) > min(width for width, _, _ in
                                      ticked_drawings(past_a_window(),
                                                      "250.0k"))
    header = drawn(past_a_window(), 100)[4]
    start, end = bar_span(header, "250.0k")
    assert header[start:end].split() == ["0", "125.0k", "200.0k", "250.0k"]
    painted = drawn(past_a_window(), 100, decorated=True)[4]
    assert ansi.paint(header[start:end], ansi.GRAY) in painted


def G_every_context_under_200k_W_the_view_is_drawn_T_no_tick_and_no_window_label():
    just_under = session(node("a", OPUS, None, 10000),
                         node("b", SONNET, None, 199000))
    for session_tree in (every_kind(), with_compactions(), just_under):
        for width in WIDTHS:
            for unicode_safe, tick in ((True, "┊"), (False, ":")):
                lines = drawn(session_tree, width, unicode_safe=unicode_safe)
                assert not any(tick in line for line in lines[2:])
                assert not any("200.0k" in line for line in lines)


def G_a_largest_context_over_1m_W_the_view_is_drawn_T_both_windows_ticked_where_blank_and_labelled():
    for _, tick, lines in ticked_drawings(past_both_windows(), "1.2M"):
        columns = window_columns(lines[4], "1.2M", 1200000)
        opus, sonnet, haiku, fable = lines[5:9]
        for row in (opus, sonnet, haiku):
            assert [row[column] for column in columns] == [tick, tick]
            assert row.count(tick) == 2
        assert tick not in fable
        start, end = bar_span(lines[4], "1.2M")
        plotted = [index for index in range(start, min(end, len(sonnet)))
                   if sonnet[index] not in (tick, " ")]
        assert columns[0] < plotted[0] <= plotted[-1] < columns[1]
    header = drawn(past_both_windows(), 140)[4]
    start, end = bar_span(header, "1.2M")
    assert header[start:end].split() == ["0", "200.0k", "600.0k", "1.0M",
                                         "1.2M"]
    columns = window_columns(header, "1.2M", 1200000)
    for label, column in zip(("200.0k", "1.0M"), columns):
        assert header.index(label) + len(label) // 2 == column


def G_a_largest_context_of_exactly_200k_W_the_view_is_drawn_T_a_tick_on_the_last_cell_and_no_label_of_its_own():
    at_the_window = session(node("a", OPUS, None, 10000),
                            node("b", OPUS, None, 100000),
                            node("c", SONNET, None, 150000),
                            node("d", SONNET, None, 200000))
    for width in (40, 52, 100, 140):
        lines = drawn(at_the_window, width)
        header, opus, sonnet = lines[4], lines[5], lines[6]
        start, end = bar_span(header, "200.0k")
        assert opus[start:end].endswith("┊")
        assert sonnet[start:end].endswith("┤")
        assert "┊" not in sonnet
        assert header.count("200.0k") == 1


def laid_out(session_tree, width=100, height=40, unicode_safe=True,
             decorated=False):
    return stats_format.laid_out(session_tree, width, height,
                                 unicode_safe=unicode_safe,
                                 decorated=decorated)


def G_every_kind_of_group_W_laid_out_T_one_target_per_row_from_its_label_to_its_end():
    frame = laid_out(every_kind())
    rows = frame.lines[5:]
    assert [target.line for target in frame.targets] == list(range(5, 10))
    assert [(frame.lines[target.line][target.start:target.end],
             frame.lines[target.line][target.end:])
            for target in frame.targets] == [(row, "") for row in rows]
    assert all(target.start == 0 for target in frame.targets)


def G_every_kind_of_group_W_laid_out_T_each_target_names_its_rows_group():
    frame = laid_out(every_kind())
    assert [target.key for target in frame.targets] == [
        ("opus", "xhigh"), ("sonnet", "low"), ("haiku", None),
        ("fable", "high"), ("unknown", None)]
    assert [frame.lines[target.line].split()[0]
            for target in frame.targets] == ["Op/xhi", "So/low", "Ha",
                                             "Fa/hig", "??"]


def G_the_back_session_count_blank_and_header_lines_W_laid_out_T_no_target_on_them():
    frame = laid_out(every_kind())
    assert frame.lines[4].split()[0] == "0"
    assert not {0, 1, 2, 3, 4} & {target.line for target in frame.targets}


def G_a_short_pane_W_laid_out_T_no_target_for_a_row_it_cut():
    frame = laid_out(every_kind(), height=7)
    assert [target.line for target in frame.targets] == [5, 6]
    assert laid_out(every_kind(), height=5).targets == []


def G_no_subagents_W_laid_out_T_no_target():
    assert laid_out(session()).targets == []


def G_a_sweep_of_sizes_W_laid_out_T_every_target_spans_a_drawn_row_and_no_more():
    for session_tree in (every_kind(), with_compactions(), past_a_window()):
        for width in WIDTHS:
            for height in HEIGHTS:
                for unicode_safe in (True, False):
                    frame = laid_out(session_tree, width, height,
                                     unicode_safe, decorated=True)
                    plain = stripped(frame.lines)
                    for target in frame.targets:
                        assert target.line < height
                        assert target.end == len(plain[target.line])
                    assert frame.lines == stats_format.lines(
                        session_tree, width, height,
                        unicode_safe=unicode_safe, decorated=True)
