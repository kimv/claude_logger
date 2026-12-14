"""Tests for panel.group_list_format: the list of one stats group's
subagents, its back line, the lines over it, the order, the context column
and the link each id carries.

No database; every Tree is built directly from panel.tree's named types, and
every width decision is asserted on plain text.
"""

import re

from panel import ansi, group_list_format, stats_format, tree
from panel.group_list_format import ASCII_BACK_LINE, BACK_LINE
from panel.values import UNKNOWN_AGENT_NAME

OPUS = "claude-opus-5"
SONNET = "claude-sonnet-5"
OP_MAX = ("opus", "max")
PAGE = "/tmp/session-5f1e0ccf.html"
ESCAPE = re.compile("\033\\[[0-9;]*m")
LINK = re.compile("\033\\]8;id=[^;]*;[^\033]*\033\\\\")
WIDTHS = (0, 1, 2, 4, 8, 12, 16, 20, 24, 30, 40, 60, 100)


def node(agent_id, model=OPUS, effort="max", context=None, name=None,
         children=(), compactions=0, unresolved=False):
    return tree.Node(agent_id=agent_id, totals=None, children=list(children),
                     unresolved=unresolved, synthetic=True, skills=(),
                     model=model, effort=effort, name=name, context=context,
                     claimed_parent=None, worktree=None,
                     compactions=compactions)


def session(*children):
    return tree.Tree(session_id="5f1e0ccf", main=None, children=list(children),
                     totals=None, main_skills=(), main_model=OPUS,
                     main_effort="xhigh", session_name="notes",
                     main_context=383412, compactions=0, project=None)


def a_group():
    """Op/max of four, one nested, one unmeasured, one compacted twice and
    one unnamed, beside a sonnet that is not in it."""
    return session(
        node("agent-a91c", context=88000, name="explore-auth-flow",
             children=[node("agent-77de", context=213000,
                            name="review-panel-format")]),
        node("agent-0e13", context=None, name="write-tests"),
        node("agent-5b2f", context=160100, compactions=2),
        node("agent-9999", SONNET, None, 999999, name="not-in-it"))


def listed(session_tree=None, key=OP_MAX, width=80, unicode_safe=True,
           decorated=False, page_path=None):
    return group_list_format.lines(session_tree or a_group(), key, width,
                                   unicode_safe, decorated, page_path)


def stripped(lines):
    return [ESCAPE.sub("", LINK.sub("", line)).replace("\033]8;;\033\\", "")
            for line in lines]


def every_drawing():
    for session_tree in (a_group(), session(node("x", name="y" * 80,
                                                 compactions=12,
                                                 unresolved=True))):
        for width in WIDTHS:
            for unicode_safe in (True, False):
                yield width, unicode_safe, listed(
                    session_tree, width=width, unicode_safe=unicode_safe,
                    decorated=True, page_path=PAGE)


def G_a_group_W_listed_T_the_back_line_session_line_heading_and_a_blank_over_its_subagents():
    lines = listed()
    assert lines[:4] == [BACK_LINE, "0ccf/notes  383.4k ctx",
                         "Op/max  4 subagents, largest context first", ""]
    assert len(lines) == 8


def G_a_group_W_listed_T_largest_context_first_nested_included_unmeasured_last_in_grey_null():
    lines = listed()[4:]
    assert [line[:4] for line in lines] == ["77de", "5b2f", "a91c", "0e13"]
    assert lines[-1].endswith("null ctx")
    assert "not-in-it" not in "".join(listed())
    assert ansi.paint("null", ansi.GRAY) in listed(decorated=True)[-1]


def G_a_group_W_listed_T_each_context_and_its_unit_right_aligned_in_one_column():
    lines = listed()[4:]
    assert len({len(line) for line in lines}) == 1
    assert [line.split()[-2:] for line in lines] == [
        ["213.0k", "ctx"], ["160.1k", "ctx"], ["88.0k", "ctx"],
        ["null", "ctx"]]


def G_names_W_listed_T_the_id_and_name_as_the_frame_draws_a_subagents():
    lines = listed(session(node("agent-1111", context=5, name="n" * 40),
                           node("agent-2222", context=4,
                                name=UNKNOWN_AGENT_NAME),
                           node("agent-3333", context=3)))[4:]
    assert lines[0].startswith("1111/" + "n" * 29 + "…  ")
    assert lines[1].split() == ["2222", "4", "ctx"]
    assert lines[2].split() == ["3333", "3", "ctx"]


def G_a_compacted_subagent_W_listed_T_grey_compacted_n_times_after_its_name_as_the_frame_writes_it():
    plain = listed()[5]
    assert plain.startswith("5b2f compacted 2×  ")
    painted = listed(decorated=True)[5]
    assert " " + ansi.paint("compacted", ansi.GRAY) + " 2×" in painted
    assert listed(unicode_safe=False)[5].startswith("5b2f compacted 2x  ")


def G_a_page_W_listed_T_each_id_links_to_its_own_section_of_it_by_its_full_id():
    lines = listed(decorated=True, page_path=PAGE)[4:]
    found = [LINK.findall(line) for line in lines]
    assert found == [["\033]8;id={0};file://{1}#{0}\033\\".format(
        agent_id, PAGE)] for agent_id in ("agent-77de", "agent-5b2f",
                                          "agent-a91c", "agent-0e13")]


def G_a_page_W_listed_T_only_the_id_is_linked_and_the_link_closed_after_it():
    line = listed(decorated=True, page_path=PAGE)[4]
    after = line[line.index("\033\\") + 2:]
    assert ESCAPE.sub("", after[:after.index("\033]8;;\033\\")]) == "77de"


def G_no_page_W_listed_T_no_id_carries_a_link():
    assert not any("\033]8" in line for line in listed(decorated=True))


def G_the_session_line_and_the_label_W_listed_T_as_the_stats_view_draws_them():
    for decorated in (False, True):
        stats = stats_format.lines(a_group(), 120, 40, decorated=decorated)
        lines = listed(width=120, decorated=decorated)
        assert lines[1] == stats[1]
        row = next(line for line in stripped(stats) if line.startswith("Op/"))
        assert stripped(lines)[2].startswith(row[:len("Op/max")] + "  4 ")


def G_one_subagent_W_listed_T_the_heading_says_subagent():
    lines = listed(session(node("a", context=1)))
    assert lines[2] == "Op/max  1 subagent, largest context first"


def G_a_narrow_pane_W_listed_T_the_name_cut_before_the_context_column_goes():
    lines = listed(width=24)[4:]
    assert [line.split()[-2:] for line in lines][0] == ["213.0k", "ctx"]
    assert lines[0].startswith("77de/review…  ")
    assert all(len(line) <= 24 for line in lines)


def G_a_pane_too_narrow_for_an_id_beside_the_column_W_listed_T_the_label_alone_cut_to_it():
    lines = listed(width=15)[4:]
    assert "ctx" not in "".join(lines)
    assert lines[0] == "77de/review-pa…"


def G_a_sweep_of_widths_W_listed_T_never_wider_than_the_pane():
    for width, _, lines in every_drawing():
        assert all(len(line) <= width for line in stripped(lines))


def G_the_ascii_set_W_listed_T_no_character_past_ascii():
    for _, unicode_safe, lines in every_drawing():
        if not unicode_safe:
            assert all(ord(char) < 128 for line in lines for char in line)
    assert listed(unicode_safe=False)[0] == ASCII_BACK_LINE


def G_undecorated_W_listed_T_no_escape_at_all():
    for width in WIDTHS:
        assert not any("\033" in line for line in listed(width=width))


def G_a_key_no_subagent_ran_under_W_listed_T_the_heading_counts_none_and_no_line_follows():
    lines = listed(key=("haiku", None))
    assert lines[2] == "Ha  0 subagents, largest context first"
    assert len(lines) == 4
