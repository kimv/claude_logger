"""Tests for panel.cost: the family rule over chars, answered once."""

from panel import cost, model_family
from panel.repository.file_read_repository import AgentTotals
from panel.values import MAIN_AGENT_ID, UNKNOWN_MODEL

DAY = "2026-08-30T"


def totals(agent_id, files=2, chars=400, unmeasured=0, clock="14:01:00"):
    return AgentTotals(agent_id=agent_id, parent_agent_id=MAIN_AGENT_ID,
                       files=files, chars=chars, unmeasured=unmeasured,
                       first_id=1, last_read_at=DAY + clock)


def G_agent_that_ran_opus_W_of_agent_T_billed_at_the_opus_rate():
    figure = cost.of_agent(totals("kid"), "claude-opus-5")
    assert figure == cost.FamilyCost(model_family.OPUS, 135, 0, False)


def G_agent_that_ran_haiku_W_of_agent_T_sonnet_figure_under_the_haiku_word():
    figure = cost.of_agent(totals("kid"), "claude-haiku-4-5-20251001")
    assert figure == cost.FamilyCost("haiku", 100, 0, False)


def G_agent_on_a_model_naming_no_family_W_of_agent_T_word_is_its_figure_family():
    figure = cost.of_agent(totals("kid"), "<synthetic>")
    assert figure == cost.FamilyCost(model_family.SONNET, 100, 0, False)


def G_agent_that_never_said_what_it_ran_W_of_agent_T_sonnet_figure_marked_unrecorded():
    for model in (UNKNOWN_MODEL, None):
        figure = cost.of_agent(totals("kid"), model)
        assert figure == cost.FamilyCost(model_family.SONNET, 100, 0, True)


def G_agent_with_no_totals_W_of_agent_T_none():
    assert cost.of_agent(None, "claude-opus-5") is None


def G_agent_whose_reads_were_not_all_measured_W_of_agent_T_count_rides_with_the_figure():
    figure = cost.of_agent(totals("kid", files=5, unmeasured=2),
                           "claude-sonnet-5")
    assert figure.unmeasured == 2


def G_agent_whose_reads_measured_nothing_W_of_agent_T_tokens_none_not_zero():
    figure = cost.of_agent(totals("kid", chars=None, unmeasured=2),
                           "claude-opus-5")
    assert figure.tokens is None
    assert figure.unmeasured == 2


def G_session_whose_agents_all_ran_one_family_W_of_session_T_one_figure():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-opus-5"}, agents=2)
    figures = cost.of_session(summed)
    assert figures == [cost.FamilyCost(model_family.OPUS, 270, 0, False)]


def G_session_running_two_families_W_of_agents_T_two_disjoint_chars_sums_never_added():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID, chars=400), {"kid": totals("kid", chars=1000)},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-sonnet-5"}, agents=2)
    assert summed.sonnet == cost.Cost(1000, 0)
    assert summed.opus == cost.Cost(400, 0)
    assert summed.families == (model_family.SONNET, model_family.OPUS)
    assert "total" not in summed._fields and "chars" not in summed._fields


def G_session_running_two_families_W_of_session_T_sonnet_then_opus_each_over_its_own_agents():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-sonnet-5"}, agents=2)
    figures = cost.of_session(summed)
    assert [(figure.family, figure.tokens) for figure in figures] == [
        (model_family.SONNET, 100), (model_family.OPUS, 135)]


def G_session_with_an_agent_that_never_said_what_it_ran_W_of_session_T_sonnet_figure_marked():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-opus-5"}, agents=2)
    figures = cost.of_session(summed)
    assert [(figure.family, figure.unrecorded) for figure in figures] == [
        (model_family.SONNET, True), (model_family.OPUS, False)]
    assert summed.families == (model_family.OPUS, model_family.UNKNOWN)


def G_only_unrecorded_agents_W_of_session_T_one_sonnet_figure_marked():
    summed = cost.of_agents(None, {"kid": totals("kid")}, {}, agents=1)
    assert cost.of_session(summed) == [
        cost.FamilyCost(model_family.SONNET, 100, 0, True)]


def G_one_family_with_an_unmeasured_read_and_one_without_W_of_session_T_only_its_own_carries_the_count():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID, files=3, unmeasured=1), {"kid": totals("kid")},
        {MAIN_AGENT_ID: "claude-sonnet-5", "kid": "claude-opus-5"}, agents=2)
    figures = cost.of_session(summed)
    assert [(figure.family, figure.unmeasured) for figure in figures] == [
        (model_family.SONNET, 1), (model_family.OPUS, 0)]


def G_frame_with_no_agents_W_of_session_T_no_figures():
    summed = cost.of_agents(None, {}, {}, agents=0)
    assert cost.of_session(summed) == []
    assert summed.families == ()
    assert summed.last_read_at is None


def G_family_that_measured_nothing_W_of_session_T_tokens_stay_none():
    summed = cost.of_agents(
        None, {"kid": totals("kid", chars=None, unmeasured=2)},
        {"kid": "claude-sonnet-5"}, agents=1)
    figures = cost.of_session(summed)
    assert figures[0].tokens is None
    assert figures[0].unmeasured == 2


def G_two_agents_with_uneven_chars_W_of_session_T_converted_once_over_the_summed_chars():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID, chars=402), {"kid": totals("kid", chars=402)},
        {MAIN_AGENT_ID: "claude-sonnet-5", "kid": "claude-sonnet-5"}, agents=2)
    assert summed.sonnet.chars == 804
    assert cost.of_session(summed)[0].tokens == 201


def G_two_sessions_on_one_frame_W_combined_T_the_two_families_stay_apart():
    first = cost.of_agents(totals(MAIN_AGENT_ID), {},
                           {MAIN_AGENT_ID: "claude-opus-5"}, agents=1)
    second = cost.of_agents(totals(MAIN_AGENT_ID), {},
                            {MAIN_AGENT_ID: "claude-sonnet-5"}, agents=1)
    both = cost.combined(iter([first, second]))
    assert both.agents == 2
    assert both.files == 4
    assert both.sonnet == cost.Cost(400, 0)
    assert both.opus == cost.Cost(400, 0)
    assert both.families == (model_family.SONNET, model_family.OPUS)


def G_two_sessions_that_read_at_different_times_W_combined_T_clock_is_the_later_one():
    first = cost.of_agents(totals(MAIN_AGENT_ID, clock="14:01:00"), {},
                           {MAIN_AGENT_ID: "claude-opus-5"}, agents=1)
    second = cost.of_agents(totals(MAIN_AGENT_ID, clock="14:09:00"), {},
                            {MAIN_AGENT_ID: "claude-opus-5"}, agents=1)
    assert cost.combined([first, second]).last_read_at == DAY + "14:09:00"


def G_no_sessions_W_combined_T_empty_totals():
    both = cost.combined([])
    assert both == cost.SessionTotals(0, 0, 0, None, (), cost.Cost(None, 0),
                                      cost.Cost(None, 0))


def G_mixed_session_W_of_agents_T_per_family_unmeasured_counts_add_up_to_the_session_s():
    summed = cost.of_agents(
        totals(MAIN_AGENT_ID, files=4, unmeasured=1),
        {"kid": totals("kid", files=3, unmeasured=2)},
        {MAIN_AGENT_ID: "claude-opus-5", "kid": "claude-sonnet-5"}, agents=2)
    assert summed.unmeasured == 3
    assert summed.sonnet.unmeasured + summed.opus.unmeasured == 3
    assert summed.files == 7
