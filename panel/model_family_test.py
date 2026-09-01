"""Tests for panel.model_family: the figure family, the word, and chars to
tokens."""

from panel import model_family
from panel.values import UNKNOWN_MODEL


def G_haiku_id_W_of_and_name_asked_T_sonnet_figure_but_haiku_word():
    assert model_family.of("claude-haiku-4-5-20251001") == model_family.SONNET
    assert model_family.name("claude-haiku-4-5-20251001") == "haiku"


def G_alias_rather_than_full_id_W_name_asked_T_word_still_found():
    assert model_family.name("haiku") == "haiku"
    assert model_family.name("Claude-Fable-5") == "fable"


def G_opus_id_W_of_and_name_asked_T_both_opus():
    assert model_family.of("claude-opus-5") == model_family.OPUS
    assert model_family.name("claude-opus-5") == model_family.OPUS


def G_sonnet_id_W_name_asked_T_sonnet():
    assert model_family.name("claude-sonnet-5") == model_family.SONNET


def G_id_naming_no_known_family_W_name_asked_T_falls_back_to_figure_family():
    assert model_family.of("<synthetic>") == model_family.SONNET
    assert model_family.name("<synthetic>") == model_family.SONNET


def G_null_or_marker_model_W_of_and_name_asked_T_unknown():
    for model in (None, "", UNKNOWN_MODEL):
        assert model_family.of(model) == model_family.UNKNOWN
        assert model_family.name(model) == model_family.UNKNOWN


def G_chars_W_tokens_for_sonnet_T_chars_over_four():
    assert model_family.tokens(2000, model_family.SONNET) == 500


def G_chars_W_tokens_for_opus_T_scaled_by_the_opus_factor():
    assert model_family.tokens(2000, model_family.OPUS) == 675


def G_chars_W_tokens_for_unknown_T_reads_the_sonnet_figure():
    assert model_family.tokens(2000, model_family.UNKNOWN) == 500


def G_uneven_chars_W_tokens_T_rounded_to_a_whole_token():
    assert model_family.tokens(11, model_family.SONNET) == 3
    assert model_family.tokens(11, model_family.OPUS) == 4


def G_zero_chars_W_tokens_T_zero_not_none():
    assert model_family.tokens(0, model_family.OPUS) == 0


def G_unmeasured_chars_W_tokens_for_each_family_T_none():
    for family in (model_family.SONNET, model_family.OPUS,
                   model_family.UNKNOWN):
        assert model_family.tokens(None, family) is None
