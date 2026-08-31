"""Tests for agent_claims: one precedence rule over two tables.

Naming: G_<premise>_W_<action>_T_<assert>.

The rule is a predicate over rows — no session, no payload, no database — so it
is asserted directly on the rows rather than through a driven session. What it
decides is which of two disagreeing rows describes an agent, and the case that
matters is the asymmetric one: a row that answered beats a row that did not,
however late the silence arrived.

The parent tests are the reason this file exists. The two tables used to settle
that question differently — `logs` preferred a row that named a parent, and
`file_reads` took whichever group read last whether it named one or not — so an
agent whose claim resolved early and failed later read as placed from one table
and unresolved from the other. Both call `outranks` now, and these pin it.
"""

import agent_claims
from file_read_store import AgentTotals
from log_store import (AgentContext, AgentEffort, AgentMessage, AgentModel,
                       AgentName, AgentSeen)
from log_values import (MAIN_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                        UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT, UNKNOWN_MODEL,
                        UNKNOWN_SESSION_NAME)

DAY = "2026-08-30T"


def group(agent_id, parent, clock, files=1, sonnet=100, opus=130,
          unmeasured=0, first_id=1):
    """One `file_reads` group, as totals_by_agent hands it over."""
    return AgentTotals(agent_id=agent_id, parent_agent_id=parent, files=files,
                       sonnet_tokens=sonnet, opus_tokens=opus,
                       unmeasured=unmeasured, first_id=first_id,
                       last_read_at=None if clock is None else DAY + clock)


def G_an_agent_that_named_a_parent_then_carried_a_marker_W_its_groups_are_folded_T_the_named_parent_wins():
    # given - the divergence this module was made to close: the later group
    # says nothing about lineage, so it does not get to overwrite one that does
    rows = [group("kid", "sub", "14:02:00", first_id=1),
            group("kid", PARENT_CLAIM_NOT_FOUND, "14:03:00", first_id=2)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].parent_agent_id == "sub"


def G_an_agent_that_carried_a_marker_then_named_a_parent_W_its_groups_are_folded_T_the_named_parent_wins():
    # given - the same answer from the other direction: a claim unresolved
    # early and resolved later reads as resolved
    rows = [group("kid", PARENT_CLAIM_NOT_FOUND, "14:02:00", first_id=1),
            group("kid", "sub", "14:03:00", first_id=2)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].parent_agent_id == "sub"


def G_an_agent_that_named_two_real_parents_W_its_groups_are_folded_T_the_later_read_wins():
    # given - both rows answered, so the later one is the one that saw more
    rows = [group("kid", "first", "14:02:00", first_id=1),
            group("kid", "second", "14:03:00", first_id=2)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].parent_agent_id == "second"


def G_two_groups_for_one_agent_W_they_are_folded_T_every_count_sums_across_them():
    # given - every group is that agent's reads whatever it said about its
    # parent
    rows = [group("kid", "sub", "14:02:00", files=2, sonnet=100, opus=130,
                  unmeasured=1, first_id=7),
            group("kid", "sub", "14:03:00", files=3, sonnet=50, opus=65,
                  first_id=4)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].files == 5
    assert folded["kid"].sonnet_tokens == 150
    assert folded["kid"].unmeasured == 1
    assert folded["kid"].first_id == 4
    assert folded["kid"].last_read_at == DAY + "14:03:00"


def G_one_group_measured_and_one_not_W_they_are_folded_T_the_measured_half_survives():
    # given - None is "not measured", already counted in unmeasured, and it
    # must not swallow what was known
    rows = [group("kid", "sub", "14:02:00", sonnet=None, opus=None,
                  unmeasured=1, first_id=1),
            group("kid", "sub", "14:03:00", sonnet=90, opus=117, first_id=2)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].sonnet_tokens == 90
    assert folded["kid"].opus_tokens == 117


def G_two_groups_that_measured_nothing_W_they_are_folded_T_the_total_stays_unmeasured():
    # given
    rows = [group("kid", "sub", "14:02:00", sonnet=None, opus=None, first_id=1),
            group("kid", "sub", "14:03:00", sonnet=None, opus=None, first_id=2)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].sonnet_tokens is None


def G_two_groups_with_no_timestamp_W_they_are_folded_T_the_first_the_store_handed_over_stays():
    # given - neither group read at a knowable time, so nothing can order them;
    # the store's own order is what makes this deterministic
    rows = [group("kid", "early", None, first_id=1),
            group("kid", "late", None, first_id=2)]

    # when
    folded = agent_claims.read_totals(rows)

    # then
    assert folded["kid"].parent_agent_id == "early"


def G_a_logs_row_naming_a_parent_and_a_later_one_carrying_a_marker_W_the_parents_are_folded_T_the_named_one_wins():
    # given - the same rule over the other table
    rows = [AgentSeen("kid", "sub", 1, 1),
            AgentSeen("kid", PARENT_CLAIM_NOT_FOUND, 2, 2)]

    # when
    parents = agent_claims.parents_by_agent(rows)

    # then
    assert parents["kid"] == "sub"


def G_a_logs_row_with_a_null_parent_and_a_later_one_naming_it_W_the_parents_are_folded_T_the_named_one_wins():
    # given - a pre-migration NULL says nothing about lineage, the same as a
    # marker
    rows = [AgentSeen("kid", None, 1, 1), AgentSeen("kid", "sub", 2, 2)]

    # when
    parents = agent_claims.parents_by_agent(rows)

    # then
    assert parents["kid"] == "sub"


def G_a_row_naming_a_model_and_a_later_one_that_does_not_W_the_models_are_folded_T_the_named_one_wins():
    # given
    rows = [AgentModel("kid", "claude-opus-5", 1),
            AgentModel("kid", UNKNOWN_MODEL, 2)]

    # when
    models = agent_claims.models_by_agent(rows)

    # then
    assert models["kid"] == "claude-opus-5"


def G_two_rows_that_both_name_a_model_W_they_are_folded_T_the_later_row_wins():
    # given - a model does not change under an agent, so the later row saw more
    rows = [AgentModel("kid", "claude-sonnet-5", 1),
            AgentModel("kid", "claude-opus-5", 2)]

    # when
    models = agent_claims.models_by_agent(rows)

    # then
    assert models["kid"] == "claude-opus-5"


def G_a_row_carrying_the_effort_marker_and_a_later_one_naming_it_W_the_efforts_are_folded_T_the_named_one_wins():
    # given - the ordinary subagent: Subagent Start says nothing has observed
    # the child yet, and Subagent Work Done says what it actually ran at
    rows = [AgentEffort("kid", UNKNOWN_EFFORT, 1),
            AgentEffort("kid", "low", 2)]

    # when
    efforts = agent_claims.efforts_by_agent(rows)

    # then
    assert efforts["kid"] == "low"


def G_a_row_naming_an_effort_and_a_later_one_that_does_not_W_the_efforts_are_folded_T_the_named_one_wins():
    # given - the same asymmetry the models fold has: a silence that arrived
    # late is still a silence
    rows = [AgentEffort("kid", "high", 1), AgentEffort("kid", None, 2)]

    # when
    efforts = agent_claims.efforts_by_agent(rows)

    # then
    assert efforts["kid"] == "high"


def G_a_row_saying_the_model_takes_no_effort_W_the_efforts_are_folded_T_it_counts_as_an_answer():
    # given - `none` is haiku observed to have no effort parameter, which is a
    # fact and not the silence the marker stands for
    rows = [AgentEffort("kid", "none", 1),
            AgentEffort("kid", UNKNOWN_EFFORT, 2)]

    # when
    efforts = agent_claims.efforts_by_agent(rows)

    # then
    assert efforts["kid"] == "none"


def G_one_agent_nothing_named_and_one_marked_unnamed_W_the_names_are_folded_T_the_two_absences_stay_apart():
    # given - a NULL is nobody spoke and the marker is somebody looked and
    # found nothing; only the predicate that picks the winner treats them alike
    rows = [AgentName(MAIN_AGENT_ID, None, "a session", 1),
            AgentName("kid", UNKNOWN_AGENT_NAME, "a session", 2)]

    # when
    names = agent_claims.names_by_agent(rows)

    # then
    assert names[MAIN_AGENT_ID] is None
    assert names["kid"] == UNKNOWN_AGENT_NAME


def G_a_session_nameless_at_first_and_named_after_W_its_name_is_folded_T_the_name_wins():
    # given - the ordinary case: Claude Code writes a title a turn or two in
    rows = [AgentName(MAIN_AGENT_ID, None, UNKNOWN_SESSION_NAME, 1),
            AgentName("kid", None, "wave C, the net", 2)]

    # when
    name = agent_claims.session_name(rows)

    # then
    assert name == "wave C, the net"


def G_a_session_no_row_named_W_its_name_is_folded_T_it_is_none():
    # given
    rows = [AgentName(MAIN_AGENT_ID, None, UNKNOWN_SESSION_NAME, 1)]

    # when
    name = agent_claims.session_name(rows)

    # then
    assert name is None


def G_no_rows_at_all_W_the_session_name_is_folded_T_it_is_none():
    # when
    name = agent_claims.session_name([])

    # then
    assert name is None


def G_an_agent_that_reached_for_two_skills_W_they_are_collected_T_both_survive_in_first_use_order():
    # given - two skills are not two claims about one thing, so nothing is
    # settled here
    rows = [AgentMessage("kid", "notes", 1, 1), AgentMessage("kid", "todo", 2, 1)]

    # when
    skills = agent_claims.skills_by_agent(rows)

    # then
    assert skills["kid"] == ("notes", "todo")


def G_an_agent_nothing_measured_a_context_for_W_the_contexts_are_read_T_it_is_absent():
    # given - a measurement supersedes rather than disagrees, so this is a
    # lookup and not a fold
    rows = [AgentContext("kid", 12800, 2)]

    # when
    contexts = agent_claims.contexts_by_agent(rows)

    # then
    assert contexts == {"kid": 12800}
    assert MAIN_AGENT_ID not in contexts


def G_totals_holding_the_main_thread_and_two_subagents_W_they_are_split_T_the_main_thread_comes_out_alone():
    # given - the main thread is the root line rather than a node under one
    totals = agent_claims.read_totals([
        group(MAIN_AGENT_ID, None, "14:00:00", first_id=1),
        group("sub", MAIN_AGENT_ID, "14:01:00", first_id=2),
        group("kid", "sub", "14:02:00", first_id=3)])

    # when
    main, subagents = agent_claims.split_main_thread(totals)

    # then
    assert main.agent_id == MAIN_AGENT_ID
    assert sorted(subagents) == ["kid", "sub"]


def G_totals_where_the_main_thread_read_nothing_W_they_are_split_T_it_comes_out_as_none():
    # given
    totals = agent_claims.read_totals([group("sub", MAIN_AGENT_ID, "14:01:00")])

    # when
    main, subagents = agent_claims.split_main_thread(totals)

    # then
    assert main is None
    assert sorted(subagents) == ["sub"]

