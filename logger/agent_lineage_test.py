"""Tests for agent_lineage: how deep a row is drawn, from its two id columns.

Naming: G_<premise>_W_<action>_T_<assert>.

A predicate over two columns, so it is asserted directly. The case worth pinning
is the one the three readers used to disagree about: a row whose parent column
is NULL. On the main thread's own row that means it genuinely has no parent; on
any other row it means the row was written before the column existed and says
nothing at all. Reading the parent alone cannot tell those apart, which is why
`log_format` drew such a subagent flush left while `session_tree` hung it under
the session with a `?` — the same row, two windows, two answers.

The rule that settles it is
notes/features/agentIds/adrs/nullParentReadsAsUnplaced.md.
"""

import agent_lineage
from log_values import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                        PARENT_CLAIM_NOT_FOUND, UNKNOWN_PARENT_AGENT_ID)


def G_the_main_thread_s_own_row_W_its_depth_is_asked_T_it_is_the_root():
    # when
    depth = agent_lineage.depth_of(MAIN_AGENT_ID, None)

    # then
    assert depth == agent_lineage.ROOT


def G_a_main_thread_row_that_somehow_names_a_parent_W_its_depth_is_asked_T_it_is_still_the_root():
    # given - the main thread is found by its id and by nothing else, so a
    # stray parent on its row does not move it
    depth = agent_lineage.depth_of(MAIN_AGENT_ID, "sub00001")

    # then
    assert depth == agent_lineage.ROOT


def G_a_subagent_the_main_thread_spawned_W_its_depth_is_asked_T_it_is_a_child():
    # when
    depth = agent_lineage.depth_of("sub00001", MAIN_AGENT_ID)

    # then
    assert depth == agent_lineage.CHILD


def G_a_subagent_of_a_subagent_W_its_depth_is_asked_T_it_is_a_grandchild():
    # when
    depth = agent_lineage.depth_of("grand001", "sub00001")

    # then
    assert depth == agent_lineage.GRANDCHILD


def G_a_subagent_with_a_null_parent_W_its_depth_is_asked_T_it_is_a_child_and_not_the_root():
    # given - the disagreement this module closed: a row written before the
    # column existed says nothing about lineage, exactly as a marker does
    depth = agent_lineage.depth_of("sub00001", None)

    # then
    assert depth == agent_lineage.CHILD


def G_a_subagent_whose_parent_is_each_marker_W_its_depth_is_asked_T_every_one_is_a_child():
    # given - the commonest cause is a subagent Claude Code started internally,
    # which is an ordinary child rather than a sign of extra depth
    markers = (UNKNOWN_PARENT_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
               PARENT_CLAIM_CONTRADICTED)

    # then
    assert all(agent_lineage.depth_of("sub00001", marker)
               == agent_lineage.CHILD for marker in markers)


def G_the_main_agent_marker_and_a_real_id_W_each_is_asked_whether_it_is_the_main_thread_T_only_the_marker_is():
    # then
    assert agent_lineage.is_main_thread(MAIN_AGENT_ID) is True
    assert agent_lineage.is_main_thread("sub00001") is False
    assert agent_lineage.is_main_thread(None) is False


def G_a_marker_a_null_and_a_real_id_W_each_is_asked_whether_it_places_an_agent_T_only_the_real_id_does():
    # then
    assert agent_lineage.is_unplaceable(None) is True
    assert agent_lineage.is_unplaceable(PARENT_CLAIM_NOT_FOUND) is True
    assert agent_lineage.is_unplaceable("sub00001") is False
    assert agent_lineage.is_unplaceable(MAIN_AGENT_ID) is False
