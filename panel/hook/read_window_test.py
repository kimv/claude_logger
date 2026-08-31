"""Tests for the phrases `file_reads.read_range` stores."""

from panel.hook.read_window import ReadWindow, line_number


def G_both_ends_named_W_a_window_is_phrased_T_it_reads_lines_range():
    assert ReadWindow.between(40, 99) == "lines 40-99"


def G_one_line_named_W_a_window_is_phrased_T_it_reads_line_alone():
    assert ReadWindow.at(7) == "line 7"


def G_an_open_end_W_a_window_is_phrased_T_only_the_start_is_named():
    assert ReadWindow.onwards(12) == "from line 12"


def G_a_head_count_W_a_window_is_phrased_T_it_reads_first_lines():
    assert ReadWindow.first_lines(20) == "first 20 lines"


def G_a_tail_count_W_a_window_is_phrased_T_it_reads_last_lines():
    assert ReadWindow.last_lines(5) == "last 5 lines"


def G_a_grep_W_a_window_is_phrased_T_it_reads_matching_lines_only():
    assert ReadWindow.matching_lines() == "matching lines only"


def G_a_window_W_it_is_handed_to_the_row_T_it_is_a_plain_string():
    assert isinstance(ReadWindow.at(1), str)


def G_a_numeric_string_W_read_as_a_line_number_T_it_counts():
    assert line_number("20") == 20


def G_an_int_W_read_as_a_line_number_T_it_counts():
    assert line_number(3) == 3


def G_zero_W_read_as_a_line_number_T_it_names_no_line():
    assert line_number(0) is None


def G_a_negative_W_read_as_a_line_number_T_it_names_no_line():
    assert line_number(-4) is None


def G_a_word_W_read_as_a_line_number_T_it_names_no_line():
    assert line_number("ten") is None


def G_nothing_W_read_as_a_line_number_T_it_names_no_line():
    assert line_number(None) is None
