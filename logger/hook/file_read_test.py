"""Characterization tests for file_read: which file a call read, and how much.

Naming: G_<premise>_W_<action>_T_<assert>.

Written before the wave C moves as a net under them. The surface pinned here is
`resolve_read` — the three-part answer (the path the call named, the file on
disk, the window it asked for) that every `file_reads` row is built from. It is
a heuristic over a shell command, so it is the part of the hook whose behaviour
is easiest to change by accident and hardest to notice having changed: a wrong
answer still writes a row, and the row still looks like a read.

Every test writes real files into a temporary directory and hands their
directory to the payload as `cwd`, because a relative path is resolved against
it and "is this a file on disk" is half of what the function decides. Nothing
here touches a database: `record` is the part that does, and what it writes is
already covered by the driven sessions in `tests/`.
"""

import json
import os
import shutil

import file_read
import file_read_store
from hook_payload import HookPayload

TEST_FILES_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "test_reads")

CONTENTS = "one\ntwo\nthree\n"


def create_test_dir(name):
    """A directory of this test's own holding `real.txt`, and nothing else."""
    directory = os.path.join(TEST_FILES_ROOT, name)
    shutil.rmtree(directory, ignore_errors=True)
    os.makedirs(directory)
    with open(os.path.join(directory, "real.txt"), "w") as handle:
        handle.write(CONTENTS)
    return directory


def bash(command, directory):
    """A finished Bash call, as the hook payload carries one."""
    return {"tool_name": "Bash", "cwd": directory,
            "tool_input": {"command": command}}


def call(tool_name, directory, **tool_input):
    """A finished Read, Grep or Glob call."""
    return {"tool_name": tool_name, "cwd": directory,
            "tool_input": tool_input}


def G_a_read_naming_a_file_W_the_read_is_resolved_T_the_path_and_the_file_on_disk_come_back():
    # given
    directory = create_test_dir("read_plain")

    # when
    named, on_disk, window = file_read.resolve_read(
        call("Read", directory, file_path="real.txt"))

    # then
    assert named == "real.txt"
    assert on_disk == os.path.join(directory, "real.txt")
    assert window is None


def G_a_read_with_an_offset_and_a_limit_W_the_read_is_resolved_T_the_window_names_both_ends():
    # given
    directory = create_test_dir("read_offset_limit")

    # when
    _, _, window = file_read.resolve_read(
        call("Read", directory, file_path="real.txt", offset=40, limit=60))

    # then
    assert window == "lines 40-99"


def G_a_read_with_an_offset_alone_W_the_read_is_resolved_T_the_window_is_open_ended():
    # given
    directory = create_test_dir("read_offset")

    # when
    _, _, window = file_read.resolve_read(
        call("Read", directory, file_path="real.txt", offset=12))

    # then
    assert window == "from line 12"


def G_a_read_with_a_limit_alone_W_the_read_is_resolved_T_the_window_counts_from_the_top():
    # given
    directory = create_test_dir("read_limit")

    # when
    _, _, window = file_read.resolve_read(
        call("Read", directory, file_path="real.txt", limit=20))

    # then
    assert window == "first 20 lines"


def G_a_read_whose_offset_arrived_as_a_string_W_the_read_is_resolved_T_it_is_read_as_a_line_number():
    # given - a payload is JSON and a command line is text, so both shapes reach
    # the same field
    directory = create_test_dir("read_string_offset")

    # when
    _, _, window = file_read.resolve_read(
        call("Read", directory, file_path="real.txt", offset="5", limit="0"))

    # then
    assert window == "from line 5"


def G_a_grep_over_a_directory_W_the_read_is_resolved_T_the_window_is_the_matching_lines():
    # given - Grep names a path that is not a file, which is measured as nothing
    directory = create_test_dir("grep_tool")

    # when
    named, on_disk, window = file_read.resolve_read(
        call("Grep", directory, path=directory, pattern="two"))

    # then
    assert named == directory
    assert on_disk is None
    assert window == "matching lines only"


def G_a_call_naming_no_path_at_all_W_the_read_is_resolved_T_every_part_is_none():
    # given
    directory = create_test_dir("no_path")

    # when
    answer = file_read.resolve_read(call("Glob", directory, pattern="*.py"))

    # then
    assert answer == (None, None, None)


def G_a_bash_cat_of_a_real_file_W_the_read_is_resolved_T_the_file_is_found_and_no_window_is_named():
    # given
    directory = create_test_dir("bash_cat")

    # when
    named, on_disk, window = file_read.resolve_read(
        bash("cat real.txt", directory))

    # then
    assert named == "real.txt"
    assert on_disk == os.path.join(directory, "real.txt")
    assert window is None


def G_a_bash_head_with_a_count_W_the_read_is_resolved_T_the_window_counts_from_the_top():
    # given
    directory = create_test_dir("bash_head")

    # when
    _, _, window = file_read.resolve_read(
        bash("head -n 5 real.txt", directory))

    # then
    assert window == "first 5 lines"


def G_a_bash_head_with_a_short_count_W_the_read_is_resolved_T_the_short_form_reads_the_same():
    # given
    directory = create_test_dir("bash_head_short")

    # when
    _, _, window = file_read.resolve_read(bash("head -5 real.txt", directory))

    # then
    assert window == "first 5 lines"


def G_a_bash_tail_with_no_count_W_the_read_is_resolved_T_the_window_is_the_ten_lines_tail_defaults_to():
    # given
    directory = create_test_dir("bash_tail")

    # when
    _, _, window = file_read.resolve_read(bash("tail real.txt", directory))

    # then
    assert window == "last 10 lines"


def G_a_bash_sed_selecting_a_range_W_the_read_is_resolved_T_the_window_names_both_ends():
    # given
    directory = create_test_dir("bash_sed_range")

    # when
    _, _, window = file_read.resolve_read(
        bash("sed -n '1,50p' real.txt", directory))

    # then
    assert window == "lines 1-50"


def G_a_bash_sed_selecting_one_line_W_the_read_is_resolved_T_the_window_names_that_line():
    # given
    directory = create_test_dir("bash_sed_line")

    # when
    _, _, window = file_read.resolve_read(
        bash("sed -n '40p' real.txt", directory))

    # then
    assert window == "line 40"


def G_a_bash_sed_with_no_print_script_W_the_read_is_resolved_T_no_window_is_named():
    # given - a sed that is not the range-and-print form streams the whole file
    directory = create_test_dir("bash_sed_stream")

    # when
    _, _, window = file_read.resolve_read(
        bash("sed 's/one/two/' real.txt", directory))

    # then
    assert window is None


def G_a_bash_grep_of_a_real_file_W_the_read_is_resolved_T_the_window_is_the_matching_lines():
    # given
    directory = create_test_dir("bash_grep")

    # when
    named, _, window = file_read.resolve_read(
        bash("grep -n two real.txt", directory))

    # then
    assert named == "real.txt"
    assert window == "matching lines only"


def G_a_first_read_like_word_naming_nothing_on_disk_W_the_read_is_resolved_T_a_later_one_answers_with_its_own_window():
    # given - the window has to travel with the word that won, not with the
    # first one tried
    directory = create_test_dir("bash_second_word")

    # when
    named, _, window = file_read.resolve_read(
        bash("head -5 absent.txt; sed -n '2,3p' real.txt", directory))

    # then
    assert named == "real.txt"
    assert window == "lines 2-3"


def G_a_pipeline_whose_first_word_names_nothing_W_the_read_is_resolved_T_the_second_read_like_word_answers():
    # given - every read-like word is tried, so a grep further down the
    # pipeline answers for the cat that found nothing, window and all
    directory = create_test_dir("bash_pipeline")

    # when
    named, _, window = file_read.resolve_read(
        bash("cat absent.txt | grep real.txt", directory))

    # then
    assert named == "real.txt"
    assert window == "matching lines only"


def G_a_filename_sitting_after_a_separator_W_the_read_is_resolved_T_it_does_not_answer_for_the_command_before_it():
    # given - xargs is not read-like, so real.txt is reachable only by cat's
    # arguments bleeding past the pipe, which is what the separators stop
    directory = create_test_dir("bash_separator")

    # when
    named, on_disk, _ = file_read.resolve_read(
        bash("cat absent.txt | xargs real.txt", directory))

    # then
    assert named is None
    assert on_disk is None


def G_a_command_with_an_unbalanced_quote_W_the_read_is_resolved_T_the_rough_split_still_finds_the_file():
    # given - shlex refuses this, and the fallback tokeniser is what answers
    directory = create_test_dir("bash_unbalanced")

    # when
    named, on_disk, _ = file_read.resolve_read(
        bash("cat real.txt 'unclosed", directory))

    # then
    assert named == "real.txt"
    assert on_disk is not None


def G_a_command_with_no_read_like_word_W_it_is_asked_whether_it_is_a_read_T_it_is_not():
    # when
    answer = file_read.is_read_like_bash({"command": "rm -rf real.txt"})

    # then
    assert answer is False


def G_a_read_like_word_named_by_its_full_path_W_it_is_asked_whether_it_is_a_read_T_it_is():
    # when
    answer = file_read.is_read_like_bash({"command": "/usr/bin/cat real.txt"})

    # then
    assert answer is True


def G_a_real_file_W_its_tokens_are_estimated_T_both_families_come_back_measured():
    # given
    directory = create_test_dir("estimate_real")

    # when
    sonnet_tokens, opus_tokens = file_read.estimate_tokens(
        os.path.join(directory, "real.txt"))

    # then
    assert sonnet_tokens is not None
    assert opus_tokens is not None


def G_no_file_on_disk_W_tokens_are_estimated_T_neither_family_is_measured():
    # when
    answer = file_read.estimate_tokens(None)

    # then
    assert answer == (None, None)


def G_a_file_past_the_measurable_size_W_its_tokens_are_estimated_T_neither_family_is_measured():
    # given - a read this large is not what the estimate is for, and opening it
    # inside a hook costs the session
    directory = create_test_dir("estimate_huge")
    huge = os.path.join(directory, "huge.txt")
    with open(huge, "wb") as handle:
        handle.truncate(file_read._MEASURABLE_BYTES_LIMIT + 1)

    # when
    answer = file_read.estimate_tokens(huge)

    # then
    assert answer == (None, None)


def G_a_relative_path_and_no_cwd_on_the_payload_W_the_read_is_resolved_T_the_file_is_looked_for_elsewhere():
    # given - a hook's cwd is not something the module assumes, so a payload
    # without one still answers rather than raising
    create_test_dir("no_cwd")

    # when
    named, on_disk, _ = file_read.resolve_read(
        {"tool_name": "Bash", "tool_input": {"command": "cat real.txt"}})

    # then
    assert named is None
    assert on_disk is None


def G_a_payload_whose_tool_input_is_not_a_dict_W_the_read_is_resolved_T_every_part_is_none():
    # when
    answer = file_read.resolve_read({"tool_name": "Read", "tool_input": None})

    # then
    assert answer == (None, None, None)


def G_an_absolute_path_and_no_usable_cwd_W_the_read_is_resolved_T_it_is_taken_as_given():
    # given - the pair to the test above: the same unusable cwd, but a path
    # that needs no base to resolve
    directory = create_test_dir("absolute_path")
    absolute = os.path.join(directory, "real.txt")

    # when
    named, on_disk, _ = file_read.resolve_read(
        bash("cat {}".format(absolute), {}))

    # then
    assert named == absolute
    assert on_disk == absolute


def G_a_pipeline_that_read_no_file_W_it_is_measured_T_its_output_is_costed_and_the_row_says_so():
    # given - the case that made half of every Bash row read as unmeasured: a
    # read-like word to the right of a pipe read a stream, so nothing is on disk
    event = HookPayload({"tool_name": "Bash",
                         "tool_input": {"command": "pytest | tail -60"},
                         "tool_response": "x" * 400})

    # when
    sonnet_tokens, opus_tokens, estimate_of = file_read.measure(event, None)

    # then
    assert sonnet_tokens == 100
    assert opus_tokens == 135
    assert estimate_of == file_read_store.OUTPUT_ESTIMATE


def G_a_call_that_named_a_real_file_W_it_is_measured_T_the_file_wins_and_nothing_qualifies_it():
    # given - the output is there to fall back to and is deliberately not used
    directory = create_test_dir("measure_real")
    event = HookPayload({"tool_name": "Read", "cwd": directory,
                         "tool_input": {"file_path": "real.txt"},
                         "tool_response": "x" * 4000})

    # when
    sonnet_tokens, _, estimate_of = file_read.measure(
        event, os.path.join(directory, "real.txt"))

    # then
    assert sonnet_tokens == round(len(CONTENTS) / 4)
    assert estimate_of is None


def G_a_call_that_handed_nothing_back_W_it_is_measured_T_it_is_the_one_case_still_unmeasured():
    # given - no file and no response, which is what a NULL estimate now means
    event = HookPayload({"tool_name": "Bash", "tool_input": {}})

    # when
    answer = file_read.measure(event, None)

    # then
    assert answer == (None, None, None)


def G_a_grep_that_matched_nothing_W_it_is_measured_T_an_empty_output_is_a_real_zero():
    # given - nothing reached the context, which is a thing that was measured
    # rather than a measurement that failed
    event = HookPayload({"tool_name": "Bash", "tool_input": {},
                         "tool_response": ""})

    # when
    sonnet_tokens, opus_tokens, estimate_of = file_read.measure(event, None)

    # then
    assert (sonnet_tokens, opus_tokens) == (0, 0)
    assert estimate_of == file_read_store.OUTPUT_ESTIMATE


def G_a_response_that_is_a_structure_W_its_tokens_are_estimated_T_it_is_measured_as_the_json_it_arrived_as():
    # given - some tools answer with a string and some with a structure
    response = {"filenames": ["a.py", "b.py"], "numFiles": 2}

    # when
    sonnet_tokens, _ = file_read.estimate_output(response)

    # then
    assert sonnet_tokens == round(len(json.dumps(response)) / 4)
