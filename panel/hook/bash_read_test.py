"""Tests for the shell-read predicate, its candidates and its windows.

The predicate half pins the v2 fixes: only a simple command's first word can
be read-like, and a sed told to edit in place never is. The window half pins
the v1 phrases and that one command's span never answers for another's.
"""

from panel.hook.bash_read import BashRead
from panel.hook.read_window import ReadWindow


def _arguments(command):
    """The candidate arguments a command offers, in command order."""
    return [candidate.argument
            for candidate in BashRead(command).candidates()]


def G_a_cat_W_judged_T_it_is_read_like():
    assert BashRead("cat notes.txt").is_read_like()


def G_a_head_W_judged_T_it_is_read_like():
    assert BashRead("head -20 notes.txt").is_read_like()


def G_a_tail_W_judged_T_it_is_read_like():
    assert BashRead("tail build.log").is_read_like()


def G_a_grep_W_judged_T_it_is_read_like():
    assert BashRead("grep pattern src.py").is_read_like()


def G_a_sed_without_in_place_W_judged_T_it_is_read_like():
    assert BashRead("sed -n '1,5p' config.yaml").is_read_like()


def G_an_awk_W_judged_T_it_is_read_like():
    assert BashRead("awk '{print $1}' data.csv").is_read_like()


def G_a_wc_W_judged_T_it_is_read_like():
    assert BashRead("wc -l src.py").is_read_like()


def G_a_pathed_cat_W_judged_T_it_is_read_like():
    assert BashRead("/bin/cat notes.txt").is_read_like()


def G_a_read_after_a_pipe_W_judged_T_it_is_read_like():
    assert BashRead("ps aux | grep ssh").is_read_like()


def G_a_leading_assignment_W_judged_T_the_next_word_answers():
    assert BashRead("LC_ALL=C grep pattern src.py").is_read_like()


def G_an_unbalanced_quote_W_judged_T_the_rough_split_still_answers():
    assert BashRead('cat "unterminated.txt').is_read_like()


def G_a_delete_naming_a_file_W_judged_T_it_is_not_read_like():
    assert not BashRead("rm -rf build/file").is_read_like()


def G_a_chmod_W_judged_T_it_is_not_read_like():
    assert not BashRead("chmod 700 /etc/x").is_read_like()


def G_a_chmod_of_a_read_like_basename_W_judged_T_it_is_not_read_like():
    assert not BashRead("chmod 700 /etc/od").is_read_like()


def G_an_echo_of_a_read_word_W_judged_T_it_is_not_read_like():
    assert not BashRead("echo cat > /tmp/x").is_read_like()


def G_a_redirect_target_with_a_read_basename_W_judged_T_it_is_not_read_like():
    assert not BashRead("echo hi > /tmp/cat").is_read_like()


def G_a_read_word_as_an_argument_W_judged_T_it_is_not_read_like():
    assert not BashRead("echo cat file.txt").is_read_like()


def G_no_command_W_judged_T_it_is_not_read_like():
    assert not BashRead(None).is_read_like()
    assert not BashRead("").is_read_like()


def G_a_sed_dash_i_W_judged_T_it_is_not_read_like():
    assert not BashRead("sed -i 's/alpha/beta/' config.yaml").is_read_like()


def G_a_sed_with_a_suffix_W_judged_T_it_is_not_read_like():
    assert not BashRead("sed -i.bak 's/a/b/' config.yaml").is_read_like()


def G_a_sed_long_in_place_W_judged_T_it_is_not_read_like():
    assert not BashRead("sed --in-place 's/a/b/' config.yaml").is_read_like()


def G_a_sed_long_in_place_with_suffix_W_judged_T_it_is_not_read_like():
    assert not BashRead(
        "sed --in-place=.bk 's/a/b/' config.yaml").is_read_like()


def G_an_in_place_flag_after_end_of_options_W_judged_T_the_sed_still_reads():
    assert BashRead("sed -- -i.bak config.yaml").is_read_like()


def G_an_in_place_sed_beside_a_cat_W_candidates_are_asked_T_only_the_cat_offers():
    command = BashRead("sed -i 's/a/b/' one.txt && cat two.txt")
    assert command.is_read_like()
    assert [c.argument for c in command.candidates()] == ["two.txt"]


def G_a_pipe_W_candidates_are_asked_T_each_span_ends_at_it():
    assert _arguments("cat a.txt | head -3") == ["a.txt"]


def G_two_reads_piped_W_candidates_are_asked_T_they_arrive_in_command_order():
    assert _arguments("cat a.txt | grep x b.txt") == ["a.txt", "x", "b.txt"]


def G_a_read_after_a_pipe_W_candidates_are_asked_T_the_earlier_words_stay_out():
    assert _arguments("ps aux | grep ssh") == ["ssh"]


def G_two_reads_piped_W_windows_are_asked_T_each_word_answers_for_itself():
    command = BashRead("sed -n '1,5p' a.py | cat b.py")
    windows = {candidate.argument: command.window(candidate.word)
               for candidate in command.candidates()}
    assert windows["a.py"] == "lines 1-5"
    assert windows["b.py"] is None


def G_a_head_with_a_count_flag_W_the_window_is_asked_T_it_names_the_count():
    assert BashRead("head -n 20 notes.txt").window(0) == "first 20 lines"


def G_a_head_with_a_short_count_W_the_window_is_asked_T_it_names_the_count():
    assert BashRead("head -20 notes.txt").window(0) == "first 20 lines"


def G_a_bare_head_W_the_window_is_asked_T_it_defaults_to_ten():
    assert BashRead("head notes.txt").window(0) == "first 10 lines"


def G_a_tail_with_a_count_W_the_window_is_asked_T_it_names_the_count():
    assert BashRead("tail -n 5 build.log").window(0) == "last 5 lines"


def G_a_bare_tail_W_the_window_is_asked_T_it_defaults_to_ten():
    assert BashRead("tail build.log").window(0) == "last 10 lines"


def G_a_grep_W_the_window_is_asked_T_it_reads_matching_lines_only():
    assert BashRead("grep pattern src.py").window(0) == "matching lines only"


def G_a_sed_print_range_W_the_window_is_asked_T_it_names_both_ends():
    assert BashRead("sed -n '1,50p' src.py").window(0) == "lines 1-50"


def G_a_sed_print_of_one_line_W_the_window_is_asked_T_it_names_the_line():
    assert BashRead("sed -n '40p' src.py").window(0) == "line 40"


def G_a_bare_cat_W_the_window_is_asked_T_it_is_the_whole_file():
    assert BashRead("cat notes.txt").window(0) is None


def G_a_window_W_it_is_phrased_T_it_is_a_read_window():
    assert isinstance(BashRead("head f").window(0), ReadWindow)


def G_a_read_on_the_second_line_W_judged_T_the_newline_ends_the_first_command():
    assert _arguments("cd .\ncat notes.txt") == ["notes.txt"]


def G_a_newline_inside_quotes_W_candidates_are_asked_T_it_splits_nothing():
    assert _arguments("echo 'one\ncat two.txt'\nwc three.txt") \
        == ["three.txt"]


def G_a_pipe_carried_over_a_line_W_candidates_are_asked_T_both_sides_are_commands():
    assert _arguments("cat one.txt |\ngrep alpha two.txt") \
        == ["one.txt", "alpha", "two.txt"]


def G_a_heredoc_before_a_read_W_candidates_are_asked_T_the_body_offers_nothing():
    command = ("python3 - <<'EOF'\ncat it's.txt\nprint(1)\nEOF\n"
               "grep -n alpha notes.txt")
    assert _arguments(command) == ["alpha", "notes.txt"]


def G_a_herestring_W_candidates_are_asked_T_it_is_not_a_heredoc():
    assert _arguments("cat <<< word\nwc notes.txt") == ["notes.txt"]


def G_a_read_inside_a_loop_W_judged_T_the_keyword_is_not_the_command():
    assert _arguments("for f in a b; do cat notes.txt; done") == ["notes.txt"]
    assert _arguments("if true; then head notes.txt; fi") == ["notes.txt"]


def G_a_tail_from_a_line_W_the_window_is_asked_T_it_runs_from_that_line():
    assert BashRead("tail -n +5 notes.txt").window(0) \
        == ReadWindow.onwards(5)


def G_a_head_or_tail_counting_bytes_W_the_window_is_asked_T_it_names_bytes():
    assert BashRead("head -c 600 notes.txt").window(0) \
        == ReadWindow.first_bytes(600)
    assert BashRead("tail -c 600 notes.txt").window(0) \
        == ReadWindow.last_bytes(600)
