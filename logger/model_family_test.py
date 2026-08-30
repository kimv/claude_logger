"""The word an agent's line prints is its model, not the column it billed on."""

import model_family
from log_values import UNKNOWN_MODEL


def G_a_haiku_id_W_the_column_and_the_word_are_asked_T_they_differ():
    # given - haiku shares sonnet's estimate column and must not share its name

    # then
    assert model_family.of("claude-haiku-4-5-20251001") == model_family.SONNET
    assert model_family.name("claude-haiku-4-5-20251001") == "haiku"


def G_an_alias_rather_than_a_full_id_W_the_word_is_asked_T_it_is_still_found():
    # given - an Agent call names `haiku`, the resolved id names the same word

    # then
    assert model_family.name("haiku") == "haiku"
    assert model_family.name("Claude-Fable-5") == "fable"


def G_an_opus_id_W_the_word_is_asked_T_it_is_the_family_it_is_billed_on():
    # given - opus is the one family whose column and word were never apart

    # then
    assert model_family.name("claude-opus-5") == model_family.OPUS


def G_a_sonnet_id_W_the_word_is_asked_T_it_is_sonnet():
    # then
    assert model_family.name("claude-sonnet-5") == model_family.SONNET


def G_an_id_naming_no_known_family_W_the_word_is_asked_T_it_falls_back_to_the_column():
    # given - the column is the most that can honestly be said about it

    # then
    assert model_family.name("<synthetic>") == model_family.SONNET


def G_a_row_that_never_said_what_it_ran_W_the_word_is_asked_T_it_is_unknown():
    # given - a NULL and the marker are both "the row never said", and the
    # caller marks the figure rather than printing a family it does not have

    # then
    assert model_family.name(None) == model_family.UNKNOWN
    assert model_family.name(UNKNOWN_MODEL) == model_family.UNKNOWN
