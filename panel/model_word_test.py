"""Tests for panel.model_word: the two letters and colour a family prints as."""

from panel import ansi, model_family, model_word


def G_each_family_the_panel_knows_W_its_word_is_asked_T_two_letters_of_its_own():
    assert model_word.of("haiku") == ("Ha", ansi.ORANGE)
    assert model_word.of("sonnet") == ("So", ansi.BLUE)
    assert model_word.of("opus") == ("Op", ansi.PURPLE)
    assert model_word.of("fable") == ("Fa", ansi.PINK)


def G_the_four_families_W_their_words_are_asked_T_no_two_share_a_colour():
    colors = [model_word.of(family)[1] for family in ("haiku", "sonnet",
                                                      "opus", "fable")]
    assert len(set(colors)) == len(colors)


def G_a_model_nothing_recorded_W_its_word_is_asked_T_two_red_question_marks():
    assert model_word.of(model_family.UNKNOWN) == ("??", ansi.RED)


def G_a_family_word_this_has_no_word_for_W_it_is_asked_T_the_unrecorded_mark():
    assert model_word.of("newmodel") == ("??", ansi.RED)
