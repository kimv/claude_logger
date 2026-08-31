"""Tests for time_utils: the project's own timestamp format.

Naming: G_<premise>_W_<action>_T_<assert>.

format_time moved here with the function, which log_format.py owned while it
was the only reader; session_panel_format.py prints the same stamp.
"""

import time_utils


def G_an_iso_timestamp_W_it_is_formatted_T_it_reads_in_the_projects_own_format():
    # given
    logged_at = "2026-08-23T14:07:03.482516"

    # when
    formatted = time_utils.format_time(logged_at)

    # then
    assert formatted == "23Aug26-14:07:03:482516"


def G_a_timestamp_that_will_not_parse_W_it_is_formatted_T_it_is_printed_as_it_was_stored():
    # given
    logged_at = "not a time"

    # when
    formatted = time_utils.format_time(logged_at)

    # then
    assert formatted == "not a time"


def G_an_iso_timestamp_W_it_is_formatted_short_T_it_is_the_thirteen_the_panel_budgets():
    # given
    logged_at = "2026-08-23T14:07:03.482516"

    # when
    formatted = time_utils.format_time_short(logged_at)

    # then
    assert formatted == "23Aug26-14:07"
    assert len(formatted) == 13


def G_a_timestamp_that_will_not_parse_W_it_is_formatted_short_T_it_is_printed_as_stored():
    # given
    logged_at = "not a time"

    # when
    formatted = time_utils.format_time_short(logged_at)

    # then
    assert formatted == "not a time"
