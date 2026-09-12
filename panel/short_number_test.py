"""Tests for panel.short_number: the figure the panel prints for a count."""

from panel.short_number import short


def G_a_figure_under_a_thousand_W_it_is_shortened_T_it_is_printed_whole():
    assert short(0) == "0"
    assert short(942) == "942"
    assert short(999) == "999"


def G_a_figure_of_thousands_W_it_is_shortened_T_one_decimal_and_a_k():
    assert short(1000) == "1.0k"
    assert short(1100) == "1.1k"
    assert short(87500) == "87.5k"
    assert short(383412) == "383.4k"


def G_a_figure_of_millions_W_it_is_shortened_T_one_decimal_and_an_M():
    assert short(1000000) == "1.0M"
    assert short(1605758) == "1.6M"
    assert short(2025000) == "2.0M"


def G_a_figure_that_rounds_up_past_a_thousand_k_W_it_is_shortened_T_it_carries_into_M():
    assert short(999999) == "1.0M"
    assert short(999999999) == "1.0B"


def G_any_figure_W_it_is_shortened_T_it_is_never_wider_than_six():
    assert all(len(short(value)) <= 6
               for value in (0, 999, 1000, 999999, 12345678, 999999999))
