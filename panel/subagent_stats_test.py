"""Tests for panel.subagent_stats: a session's subagents grouped by model
family and effort, and the figures each group's measured contexts give.

No database; every Tree is built directly from panel.tree's named types.
"""

import statistics

from panel import subagent_stats, tree
from panel.subagent_stats import Group
from panel.values import UNKNOWN_EFFORT, UNKNOWN_MODEL

OPUS = "claude-opus-5"
SONNET = "claude-sonnet-5"
HAIKU = "claude-haiku-4"
FABLE = "claude-fable-1"


def node(agent_id, model=None, effort=None, context=None, children=(),
         compactions=0):
    return tree.Node(agent_id=agent_id, totals=None, children=list(children),
                     unresolved=False, synthetic=True, skills=(), model=model,
                     effort=effort, name=None, context=context,
                     claimed_parent=None, worktree=None,
                     compactions=compactions)


def session(*children, main_context=None):
    return tree.Tree(session_id="aaaa0ccf", main=None, children=list(children),
                     totals=None, main_skills=(), main_model=OPUS,
                     main_effort="xhigh", session_name=None,
                     main_context=main_context, compactions=0, project=None)


def keys(found):
    return [(group.family, group.effort) for group in found]


def G_subagents_of_every_family_W_grouped_T_opus_sonnet_haiku_fable_then_unknown():
    found = subagent_stats.groups(session(
        node("a", UNKNOWN_MODEL), node("b", FABLE), node("c", HAIKU),
        node("d", SONNET), node("e", OPUS)))
    assert keys(found) == [("opus", None), ("sonnet", None),
                           ("haiku", None), ("fable", None),
                           ("unknown", None)]


def G_one_family_at_every_effort_W_grouped_T_highest_first_then_others_alphabetically_then_none_last():
    efforts = [None, "zesty", "low", "none", "max", "high", "brisk",
               "medium", "xhigh"]
    found = subagent_stats.groups(session(
        *[node(str(index), OPUS, effort)
          for index, effort in enumerate(efforts)]))
    assert [group.effort for group in found] == [
        "max", "xhigh", "high", "medium", "low", "none", "brisk", "zesty",
        None]


def G_families_and_efforts_mixed_W_grouped_T_family_orders_before_effort():
    found = subagent_stats.groups(session(
        node("a", SONNET, "max"), node("b", OPUS, "low"),
        node("c", SONNET, "low"), node("d", OPUS, "max")))
    assert keys(found) == [("opus", "max"), ("opus", "low"),
                           ("sonnet", "max"), ("sonnet", "low")]


def G_an_unknown_effort_marker_and_no_effort_W_grouped_T_they_share_one_group():
    found = subagent_stats.groups(session(
        node("a", HAIKU, UNKNOWN_EFFORT, 10), node("b", HAIKU, None, 30)))
    assert found == [Group("haiku", None, 2, 0, 0, 10, 15, 20, 25, 30)]


def G_three_measured_contexts_W_grouped_T_smallest_quartiles_median_and_largest():
    found = subagent_stats.groups(session(
        node("a", OPUS, "high", 400), node("b", OPUS, "high", 100),
        node("c", OPUS, "high", 200)))
    assert found == [Group("opus", "high", 3, 0, 0, 100, 150, 200, 300, 400)]


def G_four_measured_contexts_W_grouped_T_figures_read_between_them_and_rounded_to_whole_tokens():
    found = subagent_stats.groups(session(
        node("a", OPUS, None, 10), node("b", OPUS, None, 11),
        node("c", OPUS, None, 13), node("d", OPUS, None, 20)))
    assert subagent_stats.figures(found[0]) == (10, 11, 12, 15, 20)


def G_any_measured_contexts_W_grouped_T_quartiles_are_the_inclusive_method():
    for contexts in ([5, 9], [3, 8, 1], [41200, 152300, 88000, 9800],
                     [7, 7, 7, 90, 120, 4000, 4001]):
        found = subagent_stats.groups(session(
            *[node(str(index), SONNET, "low", context)
              for index, context in enumerate(contexts)]))
        lower, median, upper = statistics.quantiles(
            contexts, n=4, method="inclusive")
        assert subagent_stats.figures(found[0]) == (
            min(contexts), round(lower), round(median), round(upper),
            max(contexts))


def G_one_measured_context_W_grouped_T_all_five_figures_are_that_context():
    found = subagent_stats.groups(session(node("a", HAIKU, None, 4321)))
    assert subagent_stats.figures(found[0]) == (4321,) * 5


def G_an_unmeasured_subagent_W_grouped_T_it_is_counted_but_left_out_of_every_figure():
    found = subagent_stats.groups(session(
        node("a", SONNET, "low", 40), node("b", SONNET, "low", None),
        node("c", SONNET, "low", 60)))
    assert found == [Group("sonnet", "low", 3, 1, 0, 40, 45, 50, 55, 60)]


def G_every_subagent_in_a_group_unmeasured_W_grouped_T_its_figures_are_none_never_zero():
    found = subagent_stats.groups(session(
        node("a", FABLE, "max"), node("b", FABLE, "max")))
    assert found == [Group("fable", "max", 2, 2, 0, *(None,) * 5)]


def G_a_context_of_zero_W_grouped_T_it_is_measured_and_counts_toward_the_figures():
    found = subagent_stats.groups(session(
        node("a", OPUS, None, 0), node("b", OPUS, None, 20)))
    assert found == [Group("opus", None, 2, 0, 0, 0, 5, 10, 15, 20)]


def G_nested_subagents_W_counted_T_every_level_counts_and_the_main_thread_does_not():
    nested = session(
        node("a", OPUS, "high", 10,
             [node("b", OPUS, "high", 20, [node("c", HAIKU, None, 5)])]),
        node("d", SONNET, "low", 7), main_context=999999)
    assert subagent_stats.total(nested) == 4
    assert [group.count for group in subagent_stats.groups(nested)] \
        == [2, 1, 1]
    assert sum(group.count for group in subagent_stats.groups(nested)) \
        == subagent_stats.total(nested)


def G_no_subagents_W_grouped_T_no_groups_and_a_total_of_zero():
    empty = session(main_context=5000)
    assert subagent_stats.groups(empty) == []
    assert subagent_stats.total(empty) == 0


def G_a_node_W_keyed_T_the_family_word_its_model_names_and_its_effort():
    assert subagent_stats.key(node("a", HAIKU, "xhigh")) == ("haiku", "xhigh")
    assert subagent_stats.key(node("a", None, "")) == ("unknown", None)


def G_subagents_compacted_once_twice_and_never_W_grouped_T_each_that_compacted_counts_once_and_the_main_thread_not():
    compacted = session(
        node("a", OPUS, "max", 90000, compactions=1),
        node("b", OPUS, "max", 40000, compactions=2),
        node("c", OPUS, "max", 120000),
        node("d", OPUS, "max", None, compactions=3),
        node("e", SONNET, None, 50000,
             [node("f", OPUS, "max", 70000, compactions=1)]))
    found = subagent_stats.groups(compacted._replace(compactions=5))
    assert [(group.family, group.compacted) for group in found] \
        == [("opus", 4), ("sonnet", 0)]
    assert found[0] == Group("opus", "max", 5, 1, 4, 40000, 62500, 80000,
                             97500, 120000)
