"""Tests for panel.claims: one precedence rule over two tables."""

from panel import claims
from panel.poll import SessionPoll as Poll
from panel.repository.event_repository import (AgentContext, AgentEffort,
                                               AgentModel, AgentName,
                                               AgentSeen, AgentSkill)
from panel.repository.file_read_repository import AgentTotals
from panel.values import (MAIN_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                          UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT, UNKNOWN_MODEL,
                          UNKNOWN_SESSION_NAME)

DAY = "2026-08-30T"


def group(agent_id, parent, clock, files=1, chars=400, unmeasured=0,
          first_id=1):
    return AgentTotals(agent_id=agent_id, parent_agent_id=parent, files=files,
                       chars=chars, unmeasured=unmeasured, first_id=first_id,
                       last_read_at=None if clock is None else DAY + clock)


def placed(agent_id, project, last_id, first_id=None):
    """An agent's rows in one `project`, a single row unless `first_id` says
    where an earlier one was."""
    return AgentName(agent_id, None, None, last_id, project,
                     last_id if first_id is None else first_id)


def G_answered_row_then_silent_one_W_outranks_by_event_order_T_silence_never_replaces():
    named = AgentModel("kid", "claude-opus-5", 1)
    silent = AgentModel("kid", None, 2)
    assert not claims.outranks(silent, named, claims.names_a_model,
                               claims.later_event_row)


def G_silent_row_then_answered_one_W_outranks_by_event_order_T_answer_replaces():
    silent = AgentModel("kid", None, 1)
    named = AgentModel("kid", "claude-opus-5", 2)
    assert claims.outranks(named, silent, claims.names_a_model,
                           claims.later_event_row)


def G_two_answered_rows_W_outranks_by_event_order_T_higher_last_id_wins():
    first = AgentModel("kid", "claude-sonnet-5", 1)
    second = AgentModel("kid", "claude-opus-5", 2)
    assert claims.outranks(second, first, claims.names_a_model,
                           claims.later_event_row)
    assert not claims.outranks(first, second, claims.names_a_model,
                               claims.later_event_row)


def G_two_answered_groups_W_outranks_by_read_order_T_later_read_wins():
    first = group("kid", "a", "14:02:00", first_id=1)
    second = group("kid", "b", "14:03:00", first_id=2)
    assert claims.outranks(second, first, claims.names_a_parent,
                           claims.later_read_group)
    assert not claims.outranks(first, second, claims.names_a_parent,
                               claims.later_read_group)


def G_two_groups_read_at_one_instant_W_outranks_by_read_order_T_higher_first_id_wins():
    low = group("kid", "a", "14:02:00", first_id=3)
    high = group("kid", "b", "14:02:00", first_id=9)
    assert claims.outranks(high, low, claims.names_a_parent,
                           claims.later_read_group)
    assert not claims.outranks(low, high, claims.names_a_parent,
                               claims.later_read_group)


def G_answered_group_then_silent_later_one_W_outranks_by_read_order_T_silence_never_replaces():
    named = group("kid", "sub", "14:02:00", first_id=1)
    silent = group("kid", PARENT_CLAIM_NOT_FOUND, "14:03:00", first_id=2)
    assert not claims.outranks(silent, named, claims.names_a_parent,
                               claims.later_read_group)


def G_agent_naming_a_parent_then_carrying_a_marker_W_read_totals_T_named_parent_wins():
    rows = [group("kid", "sub", "14:02:00", first_id=1),
            group("kid", PARENT_CLAIM_NOT_FOUND, "14:03:00", first_id=2)]
    assert claims.read_totals(rows)["kid"].parent_agent_id == "sub"


def G_agent_carrying_a_marker_then_naming_a_parent_W_read_totals_T_named_parent_wins():
    rows = [group("kid", PARENT_CLAIM_NOT_FOUND, "14:02:00", first_id=1),
            group("kid", "sub", "14:03:00", first_id=2)]
    assert claims.read_totals(rows)["kid"].parent_agent_id == "sub"


def G_agent_naming_two_real_parents_W_read_totals_T_later_read_wins():
    rows = [group("kid", "first", "14:02:00", first_id=1),
            group("kid", "second", "14:03:00", first_id=2)]
    assert claims.read_totals(rows)["kid"].parent_agent_id == "second"


def G_two_groups_split_by_parent_W_read_totals_T_every_count_merges_into_one_row():
    rows = [group("kid", "sub", "14:02:00", files=2, chars=400, unmeasured=1,
                  first_id=7),
            group("kid", PARENT_CLAIM_NOT_FOUND, "14:03:00", files=3,
                  chars=200, first_id=4)]
    folded = claims.read_totals(rows)
    assert list(folded) == ["kid"]
    assert folded["kid"].files == 5
    assert folded["kid"].chars == 600
    assert folded["kid"].unmeasured == 1
    assert folded["kid"].first_id == 4
    assert folded["kid"].last_read_at == DAY + "14:03:00"
    assert folded["kid"].parent_agent_id == "sub"


def G_one_group_measured_and_one_not_W_read_totals_T_measured_chars_survive():
    rows = [group("kid", "sub", "14:02:00", chars=None, unmeasured=1,
                  first_id=1),
            group("kid", "sub", "14:03:00", chars=360, first_id=2)]
    folded = claims.read_totals(rows)
    assert folded["kid"].chars == 360
    assert folded["kid"].unmeasured == 1


def G_two_groups_that_measured_nothing_W_read_totals_T_chars_stay_none_and_unmeasured_counts():
    rows = [group("kid", "sub", "14:02:00", chars=None, unmeasured=2,
                  first_id=1),
            group("kid", "sub", "14:03:00", chars=None, unmeasured=1,
                  first_id=2)]
    folded = claims.read_totals(rows)
    assert folded["kid"].chars is None
    assert folded["kid"].unmeasured == 3


def G_two_groups_with_no_timestamp_W_read_totals_T_first_handed_over_stays():
    rows = [group("kid", "early", None, first_id=1),
            group("kid", "late", None, first_id=2)]
    assert claims.read_totals(rows)["kid"].parent_agent_id == "early"


def G_groups_for_two_agents_W_read_totals_T_insertion_order_is_first_read():
    rows = [group("b", "sub", "14:02:00", first_id=1),
            group("a", "sub", "14:03:00", first_id=2),
            group("b", "sub", "14:04:00", first_id=3)]
    assert list(claims.read_totals(rows)) == ["b", "a"]


def G_seen_row_naming_a_parent_then_one_carrying_a_marker_W_parents_by_agent_T_named_one_wins():
    rows = [AgentSeen("kid", "sub", 1),
            AgentSeen("kid", PARENT_CLAIM_NOT_FOUND, 2)]
    assert claims.parents_by_agent(rows)["kid"] == "sub"


def G_seen_row_with_null_parent_then_one_naming_it_W_parents_by_agent_T_named_one_wins():
    rows = [AgentSeen("kid", None, 1), AgentSeen("kid", "sub", 2)]
    assert claims.parents_by_agent(rows)["kid"] == "sub"


def G_seen_rows_naming_two_real_parents_W_parents_by_agent_T_later_last_id_wins_whatever_the_order():
    rows = [AgentSeen("kid", "first", 3), AgentSeen("kid", "second", 2)]
    assert claims.parents_by_agent(rows)["kid"] == "first"
    assert claims.parents_by_agent(reversed(rows))["kid"] == "first"


def G_row_naming_a_model_then_one_that_does_not_W_models_by_agent_T_named_one_wins():
    rows = [AgentModel("kid", "claude-opus-5", 1),
            AgentModel("kid", UNKNOWN_MODEL, 2)]
    assert claims.models_by_agent(rows)["kid"] == "claude-opus-5"


def G_two_rows_naming_a_model_W_models_by_agent_T_later_row_wins():
    rows = [AgentModel("kid", "claude-sonnet-5", 1),
            AgentModel("kid", "claude-opus-5", 2)]
    assert claims.models_by_agent(rows)["kid"] == "claude-opus-5"


def G_effort_marker_then_a_named_effort_W_efforts_by_agent_T_named_one_wins():
    rows = [AgentEffort("kid", UNKNOWN_EFFORT, 1),
            AgentEffort("kid", "low", 2)]
    assert claims.efforts_by_agent(rows)["kid"] == "low"


def G_named_effort_then_a_null_W_efforts_by_agent_T_named_one_wins():
    rows = [AgentEffort("kid", "high", 1), AgentEffort("kid", None, 2)]
    assert claims.efforts_by_agent(rows)["kid"] == "high"


def G_no_effort_then_the_marker_W_efforts_by_agent_T_no_effort_counts_as_an_answer():
    rows = [AgentEffort("kid", "none", 1),
            AgentEffort("kid", UNKNOWN_EFFORT, 2)]
    assert claims.efforts_by_agent(rows)["kid"] == "none"


def G_one_agent_unnamed_and_one_marked_unnamed_W_names_by_agent_T_the_two_absences_stay_apart():
    rows = [AgentName(MAIN_AGENT_ID, None, "a session", 1),
            AgentName("kid", UNKNOWN_AGENT_NAME, "a session", 2)]
    names = claims.names_by_agent(rows)
    assert names[MAIN_AGENT_ID] is None
    assert names["kid"] == UNKNOWN_AGENT_NAME


def G_agent_named_then_marked_unnamed_W_names_by_agent_T_the_name_wins():
    rows = [AgentName("kid", "reviewer", None, 1),
            AgentName("kid", UNKNOWN_AGENT_NAME, None, 2)]
    assert claims.names_by_agent(rows)["kid"] == "reviewer"


def G_session_nameless_at_first_and_named_after_W_session_name_T_the_name_wins():
    rows = [AgentName(MAIN_AGENT_ID, None, UNKNOWN_SESSION_NAME, 1),
            AgentName("kid", None, "wave C, the net", 2)]
    assert claims.session_name(rows) == "wave C, the net"


def G_session_named_then_a_later_marker_W_session_name_T_the_name_survives():
    rows = [AgentName(MAIN_AGENT_ID, None, "wave C", 1),
            AgentName("kid", None, UNKNOWN_SESSION_NAME, 2)]
    assert claims.session_name(rows) == "wave C"


def G_session_no_row_named_W_session_name_T_none():
    rows = [AgentName(MAIN_AGENT_ID, None, UNKNOWN_SESSION_NAME, 1)]
    assert claims.session_name(rows) is None


def G_no_rows_at_all_W_session_name_T_none():
    assert claims.session_name([]) is None


def G_session_that_entered_a_worktree_W_session_project_T_the_worktree_follows_the_newest():
    rows = [placed(MAIN_AGENT_ID, "harness", 1),
            placed(MAIN_AGENT_ID, "harness/search", 2)]
    assert claims.session_project(rows) == "harness/search"


def G_session_that_left_its_worktree_W_session_project_T_the_project_alone_again():
    rows = [placed(MAIN_AGENT_ID, "harness/search", 2),
            placed(MAIN_AGENT_ID, "harness", 3, first_id=1)]
    assert claims.session_project(rows) == "harness"


def G_session_that_moved_to_another_project_W_session_project_T_the_one_it_started_in():
    rows = [placed(MAIN_AGENT_ID, "harness", 1),
            placed(MAIN_AGENT_ID, "trading", 2)]
    assert claims.session_project(rows) == "harness"


def G_session_in_another_projects_worktree_W_session_project_T_never_paired_with_its_own():
    rows = [placed(MAIN_AGENT_ID, "harness/search", 1),
            placed(MAIN_AGENT_ID, "trading/spike", 2)]
    assert claims.session_project(rows) == "harness"


def G_session_that_moved_away_and_came_back_W_session_project_T_the_worktree_it_is_in():
    rows = [placed(MAIN_AGENT_ID, "harness", 1),
            placed(MAIN_AGENT_ID, "trading", 2),
            placed(MAIN_AGENT_ID, "harness/search", 3)]
    assert claims.session_project(rows) == "harness/search"


def G_subagent_in_a_worktree_of_its_own_W_session_project_T_its_session_is_not_renamed():
    rows = [placed(MAIN_AGENT_ID, "harness", 1),
            placed("kid", "harness/agent-1", 2)]
    assert claims.session_project(rows) == "harness"


def G_session_heard_from_through_a_subagent_alone_W_session_project_T_the_project_and_no_worktree():
    assert claims.session_project(
        [placed("kid", "harness/agent-1", 1)]) == "harness"


def G_later_row_with_no_cwd_W_session_project_T_the_last_one_seen_stands():
    rows = [placed(MAIN_AGENT_ID, None, 3, first_id=1),
            placed(MAIN_AGENT_ID, "harness/search", 2)]
    assert claims.session_project(rows) == "harness/search"


def G_session_no_row_placed_W_session_project_T_none():
    assert claims.session_project([placed(MAIN_AGENT_ID, None, 1)]) is None
    assert claims.session_project([]) is None


def G_subagents_in_and_out_of_the_sessions_worktree_W_own_worktrees_T_only_the_differing_one():
    rows = [placed(MAIN_AGENT_ID, "harness/search", 1),
            placed("shares", "harness/search", 2),
            placed("isolated", "harness/agent-1", 3),
            placed("outside", "harness", 4), placed("silent", None, 5)]
    assert claims.own_worktrees(rows) == {"isolated": "agent-1"}


def G_subagent_whose_session_left_the_worktree_W_own_worktrees_T_it_is_named_from_then_on():
    rows = [placed(MAIN_AGENT_ID, "harness/search", 1),
            placed("kid", "harness/search", 2)]
    assert claims.own_worktrees(rows) == {}
    assert claims.own_worktrees(
        rows + [placed(MAIN_AGENT_ID, "harness", 3)]) == {"kid": "search"}


def G_subagent_that_moved_worktree_W_own_worktrees_T_the_newest_one():
    rows = [placed("kid", "harness/first", 1),
            placed("kid", "harness/second", 2)]
    assert claims.own_worktrees(rows) == {"kid": "second"}


def G_agent_that_reached_for_two_skills_W_skills_by_agent_T_both_kept_in_first_use_order():
    rows = [AgentSkill("kid", "notes"), AgentSkill("kid", "todo")]
    assert claims.skills_by_agent(rows) == {"kid": ("notes", "todo")}


def G_measured_context_rows_W_contexts_by_agent_T_plain_lookup_with_unmeasured_agents_absent():
    contexts = claims.contexts_by_agent([AgentContext("kid", 12800, 2)])
    assert contexts == {"kid": 12800}
    assert MAIN_AGENT_ID not in contexts


def G_later_measurement_W_contexts_by_agent_T_it_supersedes():
    rows = [AgentContext("kid", 100, 1), AgentContext("kid", 200, 2)]
    assert claims.contexts_by_agent(rows) == {"kid": 200}


def G_null_context_row_W_contexts_by_agent_T_ignored_so_it_never_blanks_a_figure():
    rows = [AgentContext("kid", 12800, 2), AgentContext("kid", None, 3),
            AgentContext("other", None, 4)]
    assert claims.contexts_by_agent(rows) == {"kid": 12800}


def G_totals_holding_the_main_thread_and_two_subagents_W_split_main_thread_T_main_comes_out_alone():
    totals = claims.read_totals([
        group(MAIN_AGENT_ID, None, "14:00:00", first_id=1),
        group("sub", MAIN_AGENT_ID, "14:01:00", first_id=2),
        group("kid", "sub", "14:02:00", first_id=3)])
    main, subagents = claims.split_main_thread(totals)
    assert main.agent_id == MAIN_AGENT_ID
    assert sorted(subagents) == ["kid", "sub"]


def G_totals_where_the_main_thread_read_nothing_W_split_main_thread_T_main_is_none():
    totals = claims.read_totals([group("sub", MAIN_AGENT_ID, "14:01:00")])
    main, subagents = claims.split_main_thread(totals)
    assert main is None
    assert sorted(subagents) == ["sub"]


def G_one_tick_of_rows_W_settled_T_every_question_answered_in_one_record():
    poll = Poll(
        read_totals=[group("kid", MAIN_AGENT_ID, "14:01:00")],
        skills=[AgentSkill("kid", "notes")],
        models=[AgentModel("kid", "claude-opus-5", 1)],
        efforts=[AgentEffort("kid", "low", 1)],
        names=[AgentName("kid", "reviewer", "wave C", 1, "harness/agent-1",
                         1)],
        contexts=[AgentContext("kid", 12800, 1)],
        agents=[AgentSeen("kid", MAIN_AGENT_ID, 1)])
    assert claims.settled(poll) == claims.AgentFacts(
        totals={"kid": poll.read_totals[0]}, skills={"kid": ("notes",)},
        models={"kid": "claude-opus-5"}, efforts={"kid": "low"},
        names={"kid": "reviewer"}, contexts={"kid": 12800},
        parents={"kid": MAIN_AGENT_ID}, session_name="wave C",
        session_project="harness", worktrees={"kid": "agent-1"})


def G_empty_tick_W_settled_T_every_lookup_empty_and_no_session_name():
    facts = claims.settled(Poll((), (), (), (), (), (), ()))
    assert facts == claims.AgentFacts({}, {}, {}, {}, {}, {}, {}, None,
                                       None, {})
