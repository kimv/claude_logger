"""Tests for panel.tree: where each agent hangs, in what order, and how many."""

from panel import tree
from panel.poll import SessionPoll as Poll
from panel.repository.event_repository import (AgentCompactions,
                                               AgentContext, AgentEffort,
                                               AgentModel, AgentName,
                                               AgentSeen, AgentSkill)
from panel.repository.file_read_repository import AgentTotals
from panel.values import MAIN_AGENT_ID, UNRESOLVED_PARENT_MARKERS

DAY = "2026-08-30T"


def group(agent_id, parent, first_id=1, files=1, chars=400, unmeasured=0,
          clock="14:01:00"):
    return AgentTotals(agent_id=agent_id, parent_agent_id=parent, files=files,
                       chars=chars, unmeasured=unmeasured, first_id=first_id,
                       last_read_at=DAY + clock)


def poll(read_totals=(), skills=(), models=(), efforts=(), names=(),
         contexts=(), agents=()):
    return Poll(read_totals, skills, models, efforts, names, contexts, agents)


def built(**lists):
    return tree.build("s1", poll(**lists))


def ids(nodes):
    return [node.agent_id for node in nodes]


def node_for(built_tree, agent_id):
    return next(node for _, node in tree.flatten(built_tree)
                if node.agent_id == agent_id)


def G_subagent_claiming_the_main_thread_W_build_T_hangs_under_the_session_resolved():
    shape = built(read_totals=[group("kid", MAIN_AGENT_ID)])
    assert ids(shape.children) == ["kid"]
    assert not shape.children[0].unresolved
    assert not shape.children[0].synthetic


def G_subagent_carrying_a_parent_marker_W_build_T_under_the_session_and_unresolved():
    for marker in UNRESOLVED_PARENT_MARKERS:
        shape = built(read_totals=[group("kid", marker)])
        assert ids(shape.children) == ["kid"]
        assert shape.children[0].unresolved


def G_subagent_with_a_null_parent_W_build_T_under_the_session_and_unresolved():
    shape = built(read_totals=[group("kid", None)])
    assert ids(shape.children) == ["kid"]
    assert shape.children[0].unresolved


def G_main_thread_with_a_null_parent_W_build_T_is_the_root_and_never_a_node():
    shape = built(read_totals=[group(MAIN_AGENT_ID, None, chars=900)])
    assert shape.main.chars == 900
    assert shape.children == []


def G_subagent_naming_a_parent_that_read_W_build_T_hangs_under_it():
    shape = built(read_totals=[group("p", MAIN_AGENT_ID, first_id=1),
                               group("kid", "p", first_id=2)])
    assert [(depth, node.agent_id) for depth, node in tree.flatten(shape)] \
        == [(0, "p"), (1, "kid")]
    assert not node_for(shape, "kid").unresolved


def G_three_generations_W_build_T_depth_follows_the_chain():
    shape = built(read_totals=[group("a", MAIN_AGENT_ID, first_id=1),
                               group("b", "a", first_id=2),
                               group("c", "b", first_id=3)])
    assert [depth for depth, _ in tree.flatten(shape)] == [0, 1, 2]


def G_two_agents_naming_each_other_W_build_T_both_under_the_session_unresolved():
    shape = built(read_totals=[group("a", "b", first_id=1),
                               group("b", "a", first_id=2)])
    assert ids(shape.children) == ["a", "b"]
    assert all(node.unresolved for node in shape.children)
    assert all(node.children == [] for node in shape.children)


def G_agent_naming_itself_W_build_T_under_the_session_unresolved():
    shape = built(read_totals=[group("a", "a")])
    assert ids(shape.children) == ["a"]
    assert shape.children[0].unresolved


def G_chain_ending_in_a_cycle_W_build_T_every_agent_on_it_flagged():
    shape = built(read_totals=[group("a", "b", first_id=1),
                               group("b", "c", first_id=2),
                               group("c", "b", first_id=3)])
    assert ids(shape.children) == ["a", "b", "c"]
    assert all(node.unresolved for node in shape.children)


def G_cycle_among_agents_known_only_from_events_W_build_T_terminates_and_flags():
    shape = built(agents=[AgentSeen("a", "b", 1), AgentSeen("b", "a", 1)])
    assert ids(shape.children) == ["a", "b"]
    assert all(node.unresolved for node in shape.children)


def G_cycle_spanning_both_sources_W_build_T_the_walk_sees_both():
    shape = built(read_totals=[group("a", "b")], agents=[AgentSeen("b", "a", 1)])
    assert ids(shape.children) == ["a", "b"]
    assert all(node.unresolved for node in shape.children)


def G_parent_named_by_a_read_but_rowless_W_build_T_synthetic_node_under_the_session():
    shape = built(read_totals=[group("kid", "ghost")])
    assert ids(shape.children) == ["ghost"]
    ghost = shape.children[0]
    assert ghost.synthetic
    assert not ghost.unresolved
    assert ghost.totals is None
    assert (ghost.model, ghost.effort, ghost.name, ghost.context) \
        == (None, None, None, None)
    assert ghost.skills == ()
    assert ids(ghost.children) == ["kid"]
    assert not ghost.children[0].unresolved


def G_synthetic_parent_W_build_T_sorts_by_its_childs_first_read():
    shape = built(read_totals=[group("late", MAIN_AGENT_ID, first_id=9),
                               group("kid", "ghost", first_id=5),
                               group("early", MAIN_AGENT_ID, first_id=3)])
    assert ids(shape.children) == ["early", "ghost", "late"]


def G_agent_on_a_skill_row_alone_W_build_T_drawn_as_a_session_level_node():
    shape = built(skills=[AgentSkill("k", "notes"), AgentSkill("k", "todo")])
    assert ids(shape.children) == ["k"]
    node = shape.children[0]
    assert node.synthetic
    assert node.totals is None
    assert node.skills == ("notes", "todo")
    assert isinstance(node.skills, tuple)


def G_agent_that_logged_and_read_nothing_W_build_T_hangs_where_its_events_row_says():
    shape = built(read_totals=[group("p", MAIN_AGENT_ID)],
                  agents=[AgentSeen("p", MAIN_AGENT_ID, 1), AgentSeen("k", "p", 1)])
    assert [(depth, node.agent_id) for depth, node in tree.flatten(shape)] \
        == [(0, "p"), (1, "k")]
    assert node_for(shape, "k").synthetic


def G_agent_with_reads_and_a_differing_events_parent_W_build_T_the_reads_place_it():
    shape = built(read_totals=[group("p1", MAIN_AGENT_ID, first_id=1),
                               group("p2", MAIN_AGENT_ID, first_id=2),
                               group("k", "p1", first_id=3)],
                  agents=[AgentSeen("k", "p2", 1)])
    assert ids(node_for(shape, "p1").children) == ["k"]
    assert node_for(shape, "p2").children == []


def G_events_parent_for_an_agent_with_a_marker_read_W_build_T_reads_still_win():
    shape = built(read_totals=[group("p", MAIN_AGENT_ID, first_id=1),
                               group("k", UNRESOLVED_PARENT_MARKERS[0],
                                     first_id=2)],
                  agents=[AgentSeen("k", "p", 1)])
    assert ids(shape.children) == ["p", "k"]
    assert node_for(shape, "k").unresolved


def G_no_reads_branch_W_build_T_sorts_after_every_reading_branch():
    shape = built(read_totals=[group("a", MAIN_AGENT_ID, first_id=7),
                               group("b", MAIN_AGENT_ID, first_id=2)],
                  agents=[AgentSeen("e", MAIN_AGENT_ID, 1),
                          AgentSeen("a", MAIN_AGENT_ID, 1),
                          AgentSeen("b", MAIN_AGENT_ID, 1)])
    assert ids(shape.children) == ["b", "a", "e"]


def G_several_no_reads_branches_W_build_T_events_then_skill_only_in_insertion_order():
    shape = built(agents=[AgentSeen("e2", MAIN_AGENT_ID, 1),
                          AgentSeen("e1", MAIN_AGENT_ID, 1)],
                  skills=[AgentSkill("s", "notes")])
    assert ids(shape.children) == ["e2", "e1", "s"]


def G_main_thread_that_read_W_build_T_agent_count_is_the_lines_drawn_plus_the_session():
    shape = built(read_totals=[group(MAIN_AGENT_ID, None, first_id=1),
                               group("a", MAIN_AGENT_ID, first_id=2),
                               group("b", "a", first_id=3)])
    assert shape.totals.agents == len(tree.flatten(shape)) + 1 == 3


def G_main_thread_that_only_logged_W_build_T_session_line_counted():
    shape = built(agents=[AgentSeen(MAIN_AGENT_ID, None, 1),
                          AgentSeen("a", MAIN_AGENT_ID, 1)])
    assert shape.main is None
    assert shape.totals.agents == len(tree.flatten(shape)) + 1 == 2


def G_main_thread_never_heard_from_W_build_T_only_node_lines_counted():
    shape = built(read_totals=[group("a", MAIN_AGENT_ID)])
    assert shape.totals.agents == len(tree.flatten(shape)) == 1


def G_synthetic_and_skill_only_nodes_W_build_T_counted_as_drawn_lines():
    shape = built(read_totals=[group("kid", "ghost")],
                  skills=[AgentSkill("s", "notes")])
    assert shape.totals.agents == len(tree.flatten(shape)) == 3


def G_same_rows_twice_W_build_T_equal_trees():
    lists = dict(read_totals=[group("a", MAIN_AGENT_ID, first_id=1),
                              group("k", "ghost", first_id=2)],
                 skills=[AgentSkill("k", "notes"), AgentSkill("s", "todo")],
                 agents=[AgentSeen("e", MAIN_AGENT_ID, 1)])
    assert built(**lists) == built(**lists)


def G_agent_without_skills_W_build_T_skills_is_the_empty_tuple():
    shape = built(read_totals=[group("a", MAIN_AGENT_ID)])
    assert shape.children[0].skills == ()


def G_facts_beside_an_agent_W_build_T_land_on_its_node():
    shape = built(read_totals=[group("a", MAIN_AGENT_ID)],
                  models=[AgentModel("a", "claude-opus-5", 1)],
                  efforts=[AgentEffort("a", "low", 1)],
                  names=[AgentName("a", "reviewer", None, 1)],
                  contexts=[AgentContext("a", 12800, 1)])
    node = shape.children[0]
    assert (node.model, node.effort, node.name, node.context) \
        == ("claude-opus-5", "low", "reviewer", 12800)


def G_main_thread_facts_W_build_T_land_on_the_tree_and_never_on_a_node():
    shape = built(read_totals=[group(MAIN_AGENT_ID, None)],
                  skills=[AgentSkill(MAIN_AGENT_ID, "notes")],
                  models=[AgentModel(MAIN_AGENT_ID, "claude-opus-5", 1)],
                  efforts=[AgentEffort(MAIN_AGENT_ID, "high", 1)],
                  names=[AgentName(MAIN_AGENT_ID, None, "wave C", 1)],
                  contexts=[AgentContext(MAIN_AGENT_ID, 64000, 1)],
                  agents=[AgentSeen(MAIN_AGENT_ID, None, 1)])
    assert shape.children == []
    assert shape.session_id == "s1"
    assert shape.main_skills == ("notes",)
    assert (shape.main_model, shape.main_effort, shape.main_context) \
        == ("claude-opus-5", "high", 64000)
    assert shape.session_name == "wave C"


def G_nested_tree_W_flatten_T_depth_first_in_drawing_order():
    shape = built(read_totals=[group("a", MAIN_AGENT_ID, first_id=1),
                               group("a1", "a", first_id=2),
                               group("b", MAIN_AGENT_ID, first_id=3),
                               group("a2", "a", first_id=4)])
    assert [(depth, node.agent_id) for depth, node in tree.flatten(shape)] \
        == [(0, "a"), (1, "a1"), (1, "a2"), (0, "b")]


def G_empty_tick_W_build_T_empty_tree():
    shape = built()
    assert shape.main is None
    assert shape.children == []
    assert shape.totals.agents == 0
    assert shape.main_skills == ()
    assert shape.session_name is None
    assert shape.compactions == 0


def G_a_session_that_compacted_W_build_T_the_tree_carries_the_count():
    assert tree.build("s1", Poll((), compactions=(
        AgentCompactions(MAIN_AGENT_ID, 3),))).compactions == 3


def G_a_subagent_that_compacted_twice_W_build_T_its_node_carries_its_own_count():
    shape = tree.build("s1", Poll(
        [group("kid", MAIN_AGENT_ID, first_id=1),
         group("calm", MAIN_AGENT_ID, first_id=2)],
        compactions=(AgentCompactions("kid", 2),)))
    assert node_for(shape, "kid").compactions == 2
    assert node_for(shape, "calm").compactions == 0


def G_only_a_subagent_compacted_W_build_T_the_session_counts_none_of_it():
    shape = tree.build("s1", Poll(
        [group("kid", MAIN_AGENT_ID)],
        compactions=(AgentCompactions("kid", 3),)))
    assert shape.compactions == 0
    assert node_for(shape, "kid").compactions == 3


def G_agent_whose_only_row_is_a_typeless_stop_W_build_T_it_gets_no_line_and_is_not_counted():
    marker = UNRESOLVED_PARENT_MARKERS[1]
    shape = built(read_totals=[group(MAIN_AGENT_ID, None)],
                  agents=[AgentSeen("ghost", marker, 1)],
                  models=[AgentModel("ghost", "UNKNOWN_MODEL", 1)],
                  names=[AgentName("ghost", "UNKNOWN_AGENT_NAME", None, 1)],
                  efforts=[AgentEffort("ghost", "xhigh", 1)])
    assert shape.children == []
    assert shape.totals.agents == 1


def G_unplaced_events_only_agent_that_said_one_thing_W_build_T_it_keeps_its_line():
    marker = UNRESOLVED_PARENT_MARKERS[1]
    seen = [AgentSeen(agent_id, marker, 1)
            for agent_id in ("named", "modelled", "measured")]
    shape = built(agents=seen,
                  names=[AgentName("named", "workflow-subagent", None, 1)],
                  models=[AgentModel("modelled", "claude-opus-5", 1)],
                  contexts=[AgentContext("measured", 900, 1)])
    assert ids(shape.children) == ["named", "modelled", "measured"]


def G_silent_agent_another_names_as_its_parent_W_build_T_it_is_still_synthesised():
    marker = UNRESOLVED_PARENT_MARKERS[1]
    shape = built(read_totals=[group("kid", "ghost")],
                  agents=[AgentSeen("ghost", marker, 1)])
    assert ids(shape.children) == ["ghost"]
    assert ids(shape.children[0].children) == ["kid"]


def G_a_session_and_an_agent_in_two_worktrees_W_build_T_the_tree_and_the_node_say_where():
    built_tree = built(
        read_totals=[group("kid", MAIN_AGENT_ID), group("near", MAIN_AGENT_ID)],
        names=[AgentName(MAIN_AGENT_ID, None, None, 1, "harness", 1),
               AgentName("kid", None, None, 2, "harness/agent-1", 2),
               AgentName("near", None, None, 3, "harness", 3)])
    assert built_tree.project == "harness"
    assert node_for(built_tree, "kid").worktree == "agent-1"
    assert node_for(built_tree, "near").worktree is None
