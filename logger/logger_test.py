"""Tests for the logger package.

Naming: G_<premise>_W_<action>_T_<assert>.
Every test writes to a real file under ./test_logs and asserts against the
contents read back from disk. The file name is the name from logs.config with
the suffix _test_<ddMMMYYhhmmss>.

Log files are opened in append mode, so tests created within the same second
share a file. Each test therefore records how many lines the file already has
and asserts only against the lines its own log call appended.
"""

import os

import time_utils
from logger import Logger, LogsConfig

TEST_LOGS_ROOT = "./test_logs"


def create_test_logger():
    base_config = LogsConfig()
    test_name = "{}_test_{}".format(
        base_config.default_log_file_name,
        time_utils.current_timestamp_compact(),
    )
    config = LogsConfig(file_name_override=test_name,
                        root_path_override=TEST_LOGS_ROOT)
    return Logger(config), config.file_name


def count_lines(path):
    if not os.path.exists(path):
        return 0
    with open(path) as f:
        return len(f.read().splitlines())


def read_lines_written_after(path, offset):
    with open(path) as f:
        return f.read().splitlines()[offset:]


def G_log_only_contains_a_message_W_log_is_called_T_the_message_line_is_written_to_the_file():
    # given
    logger, path = create_test_logger()
    message = "Some message"
    offset = count_lines(path)

    # when
    logger.log(message=message, title=None, subtitle=None)

    # then
    lines = read_lines_written_after(path, offset)
    assert len(lines) == 1
    assert lines[0].endswith(": INFO -> Some message")


def G_log_has_a_title_W_log_is_called_T_the_title_is_wrapped_in_dashes_of_equal_length():
    # given
    logger, path = create_test_logger()
    title = "My Title Yes"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", title=title, subtitle=None)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0] == ""
    assert lines[1] == "-" * len(title)
    assert lines[2] == title
    assert lines[3] == "-" * len(title)
    assert lines[4].endswith("-> Some message")


def G_log_has_a_subtitle_and_no_title_W_log_is_called_T_the_subtitle_is_written_with_plus_markers():
    # given
    logger, path = create_test_logger()
    subtitle = "A subtitle"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", title=None, subtitle=subtitle)

    # then
    lines = read_lines_written_after(path, offset)
    assert len(lines) == 2
    assert lines[0] == "+++ A subtitle +++"
    assert lines[1].endswith("-> Some message")


def G_log_has_a_title_and_a_subtitle_W_log_is_called_T_both_blocks_precede_the_message_line():
    # given
    logger, path = create_test_logger()
    title = "Title"
    subtitle = "Subtitle"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", title=title, subtitle=subtitle)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines == [
        "",
        "-----",
        "Title",
        "-----",
        "+++ Subtitle +++",
        lines[5],
    ]
    assert lines[5].endswith(": INFO -> Some message")


def G_a_custom_tag_is_given_W_log_is_called_T_the_line_uses_that_tag_instead_of_the_default():
    # given
    logger, path = create_test_logger()
    tag = "ERROR"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", tag=tag)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(": ERROR -> Some message")


def G_no_tag_is_given_W_log_is_called_T_the_line_uses_the_default_tag_from_the_config():
    # given
    logger, path = create_test_logger()
    expected_tag = LogsConfig().default_log_tag
    offset = count_lines(path)

    # when
    logger.log(message="Some message")

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(": {} -> Some message".format(expected_tag))


def G_a_config_with_no_overrides_W_a_logs_config_is_created_T_the_file_name_ends_with_todays_date():
    # given
    expected_suffix = "_{}.log".format(time_utils.current_date_pretty())

    # when
    config = LogsConfig()

    # then
    assert config.file_name.endswith(expected_suffix)
    assert os.path.basename(config.file_name).startswith(
        config.default_log_file_name)
