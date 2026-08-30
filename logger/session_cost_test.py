"""Tests for session_cost: the three-branch family rule, answered once.

Naming: G_<premise>_W_<action>_T_<assert>.

A predicate over rows again — no database, no terminal — so it is asserted
directly. What it decides is which of the two estimates in `file_reads` is a
given agent's bill, whether the reads behind that figure were all measured, and
whether the family itself is a fallback because nothing said what the agent ran.

The unmeasured tests are the reason this file exists. That rule was written out
in four places and two of them had drifted: the panel's footer gave each family
its own count and the page's total dropped it. Both read these answers now, and
a count that belongs to one family must never appear on the other's figure — a
`+` on a total nothing was missing from is worse than no `+` at all.
"""

import model_family
import session_cost
from file_read_store import AgentTotals
from log_values import MAIN_AGENT_ID, UNKNOWN_MODEL

DAY = "2026-08-30T"


def totals(agent_id, files=2, sonnet=100, opus=130, unmeasured=0, clock="14:01:00"):
    """One agent's folded reads, as agent_claims.read_totals hands them over."""
    return AgentTotals(agent_id=agent_id, parent_agent_id=MAIN_AGENT_ID,
                       files=files, sonnet_tokens=sonnet, opus_tokens=opus,
                       unmeasured=unmeasured, first_id=1,
                       last_read_at=DAY + clock)


def G_an_agent_that_ran_opus_W_its_cost_is_asked_T_it_is_billed_on_the_opus_column():
    # when
    cost = session_cost.of_agent(totals("kid"), "claude-opus-5")

    # then
    assert cost.family == model_family.OPUS
    assert cost.tokens == 130
    assert cost.unrecorded is False


def G_an_agent_that_ran_haiku_W_its_cost_is_asked_T_it_is_billed_on_the_sonnet_column():
    # given - everything that is not opus reads the same estimate, so haiku is
    # billed on the sonnet column, but the word beside the figure is its own
    cost = session_cost.of_agent(totals("kid"), "claude-haiku-4-5-20251001")

    # then
    assert cost.family == "haiku"
    assert cost.tokens == 100
    assert cost.unrecorded is False


def G_an_agent_on_a_model_naming_no_family_W_its_cost_is_asked_T_the_word_is_its_column():
    # given - the column is the most that can honestly be said about an id
    # this has never seen, and it is still billed as a non-opus one
    cost = session_cost.of_agent(totals("kid"), "<synthetic>")

    # then
    assert cost.family == model_family.SONNET
    assert cost.tokens == 100
    assert cost.unrecorded is False


def G_an_agent_that_never_said_what_it_ran_W_its_cost_is_asked_T_the_sonnet_figure_is_marked_a_fallback():
    # given - the figure is real; what is unknown is which of the two it should
    # have been, so the family is never printed as UNKNOWN
    cost = session_cost.of_agent(totals("kid"), UNKNOWN_MODEL)

    # then
    assert cost.family == model_family.SONNET
    assert cost.tokens == 100
    assert cost.unrecorded is True


def G_an_agent_with_no_totals_at_all_W_its_cost_is_asked_T_there_is_none():
    # given - synthesised, or seen only in `logs`; different from an agent
    # whose reads were all unmeasured, and the caller tells them apart by this
    # when
    cost = session_cost.of_agent(None, "claude-opus-5")

    # then
    assert cost is None


def G_an_agent_whose_reads_were_not_all_estimated_W_its_cost_is_asked_T_the_count_comes_with_the_figure():
    # when
    cost = session_cost.of_agent(totals("kid", files=5, unmeasured=2),
                                 "claude-sonnet-5")

    # then
    assert cost.unmeasured == 2


def G_a_session_whose_agents_all_ran_one_family_W_its_figures_are_asked_T_there_is_one():
    # given - the same reads are never costed twice
    summed = session_cost.of_agents(
        totals(MAIN_AGENT_ID), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-opus-5"}, agents=2)

    # when
    figures = session_cost.of_session(summed)

    # then
    assert [cost.family for cost in figures] == [model_family.OPUS]
    assert figures[0].tokens == 260


def G_a_session_running_two_families_W_its_figures_are_asked_T_the_two_sums_are_over_disjoint_agents():
    # given - two sums over two sets of agents, not one set costed twice
    summed = session_cost.of_agents(
        totals(MAIN_AGENT_ID), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-sonnet-5"}, agents=2)

    # when
    figures = session_cost.of_session(summed)

    # then
    assert [cost.family for cost in figures] == [model_family.SONNET,
                                                 model_family.OPUS]
    assert [cost.tokens for cost in figures] == [100, 130]


def G_a_session_with_an_agent_that_never_said_what_it_ran_W_its_figures_are_asked_T_the_sonnet_one_is_marked():
    # given
    summed = session_cost.of_agents(
        totals(MAIN_AGENT_ID), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-opus-5"}, agents=2)

    # when
    figures = session_cost.of_session(summed)

    # then
    assert [(cost.family, cost.unrecorded) for cost in figures] == [
        (model_family.SONNET, True), (model_family.OPUS, False)]


def G_one_family_with_an_unmeasured_read_and_one_without_W_the_figures_are_asked_T_only_its_own_carries_the_count():
    # given - the drift this module closed: a `+` on a total nothing was
    # missing from is worse than no `+` at all
    summed = session_cost.of_agents(
        totals(MAIN_AGENT_ID, files=3, unmeasured=1), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-sonnet-5", "kid": "claude-opus-5"}, agents=2)

    # when
    figures = session_cost.of_session(summed)

    # then
    assert [(cost.family, cost.unmeasured) for cost in figures] == [
        (model_family.SONNET, 1), (model_family.OPUS, 0)]


def G_a_frame_with_no_sessions_on_it_W_its_figures_are_asked_T_there_are_none():
    # given - `0 agents · 0 files` says everything a `null sonnet` would have
    summed = session_cost.of_agents(None, {}, {}, agents=0)

    # when
    figures = session_cost.of_session(summed)

    # then
    assert figures == []
    assert summed.families == ()


def G_a_session_where_one_family_measured_nothing_W_its_reads_are_summed_T_the_total_stays_null():
    # given - a total nothing was measured for is not a total of nothing
    summed = session_cost.of_agents(
        None, {"kid": totals("kid", sonnet=None, opus=None, unmeasured=2)},
        {"kid": "claude-sonnet-5"}, agents=1)

    # when
    figures = session_cost.of_session(summed)

    # then
    assert figures[0].tokens is None
    assert figures[0].unmeasured == 2


def G_two_sessions_on_one_frame_W_their_totals_are_combined_T_the_two_families_stay_apart():
    # given - adding a sonnet sum to an opus one puts back the double count the
    # split exists to remove
    first = session_cost.of_agents(totals(MAIN_AGENT_ID), {},
                                   {MAIN_AGENT_ID: "claude-opus-5"}, agents=1)
    second = session_cost.of_agents(totals(MAIN_AGENT_ID), {},
                                    {MAIN_AGENT_ID: "claude-sonnet-5"},
                                    agents=1)

    # when
    both = session_cost.combined([first, second])

    # then
    assert both.agents == 2
    assert both.files == 4
    assert both.sonnet.tokens == 100
    assert both.opus.tokens == 130
    assert both.families == (model_family.SONNET, model_family.OPUS)


def G_two_sessions_that_read_at_different_times_W_their_totals_are_combined_T_the_clock_is_the_later_one():
    # given
    first = session_cost.of_agents(totals(MAIN_AGENT_ID, clock="14:01:00"), {},
                                   {MAIN_AGENT_ID: "claude-opus-5"}, agents=1)
    second = session_cost.of_agents(totals(MAIN_AGENT_ID, clock="14:09:00"),
                                    {}, {MAIN_AGENT_ID: "claude-opus-5"},
                                    agents=1)

    # when
    both = session_cost.combined([first, second])

    # then
    assert both.last_read_at == DAY + "14:09:00"


def G_a_mixed_session_W_its_reads_are_summed_T_each_family_s_unmeasured_counts_add_up_to_the_session_s():
    # given - the invariant the assertion in of_session rests on
    summed = session_cost.of_agents(
        totals(MAIN_AGENT_ID, files=4, unmeasured=1),
        {"kid": totals("kid", files=3, unmeasured=2)},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-sonnet-5"}, agents=2)

    # then
    assert summed.unmeasured == 3
    assert summed.sonnet.unmeasured + summed.opus.unmeasured == 3
    assert summed.files == 7
