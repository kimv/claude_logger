"""Tests for the logger package.

Naming: G_<premise>_W_<action>_T_<assert>.
Every test writes to a real file under ./test_logs and asserts against the
contents read back from disk. The file name is the name from logs.config with
the suffix _test_<ddMMMYYhhmmss>.

A message line reads
<time> | <session id> | <agent id> | <parent agent id>: <tag> -> <message>, so
the tests assert on the suffix that starts at the session id, the only part of
the line that does not depend on the current time. The separators and the
missing-id placeholders are coloured, and the escape codes are written to the
file too, so the expected strings below embed them.

Log files are opened in append mode, so tests created within the same second
share a file. Each test therefore records how many lines the file already has
and asserts only against the lines its own log call appended.
"""

import os
import re

import time_utils
from logger import Logger, LogsConfig, UNKNOWN_PARENT_AGENT_ID

TEST_LOGS_ROOT = "./test_logs"
SESSION_ID = "session-7"
AGENT_ID = "agent-42"
PARENT_AGENT_ID = "agent-1"
TIME_PATTERN = re.compile(r"\d{2}[A-Za-z]{3}\d{2}-\d{2}:\d{2}:\d{2}:\d{6}")

# The palette is spelled out here instead of imported from logger, so that a
# changed colour fails these tests rather than being followed silently. The
# sentinel a caller passes in for an unresolvable parent is imported, because
# that one is the contract between logger and its callers, not a colour.
RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
SEPARATOR = DARK_BROWN + " | " + RESET
ARROW = DARK_BROWN + " -> " + RESET
MISSING_SESSION_ID = RED + "ERROR_MISSING_SESSION_ID" + RESET
MISSING_AGENT_ID = RED + "ERROR_MISSING_AGENT_ID" + RESET
MISSING_PARENT_AGENT_ID = GRAY + "null" + RESET
UNRESOLVED_PARENT_AGENT_ID = RED + UNKNOWN_PARENT_AGENT_ID + RESET


def create_test_logger(echo=True):
    base_config = LogsConfig()
    test_name = "{}_test_{}".format(
        base_config.default_log_file_name,
        time_utils.current_timestamp_compact(),
    )
    config = LogsConfig(file_name_override=test_name,
                        root_path_override=TEST_LOGS_ROOT)
    return Logger(config, echo=echo), config.file_name


def count_lines(path):
    if not os.path.exists(path):
        return 0
    with open(path) as f:
        return len(f.read().splitlines())


def read_lines_written_after(path, offset):
    with open(path) as f:
        return f.read().splitlines()[offset:]


def message_suffix(message, session_id=SESSION_ID, agent_id=AGENT_ID,
                   parent_agent_id=PARENT_AGENT_ID, tag="INFO"):
    """Everything a message line holds after the time."""
    return "{}{}{}{}{}{}: {}{}{}".format(
        SEPARATOR, session_id, SEPARATOR, agent_id, SEPARATOR, parent_agent_id,
        tag, ARROW, message)


def G_log_only_contains_a_message_W_log_is_called_T_the_message_line_is_written_to_the_file():
    # given
    logger, path = create_test_logger()
    message = "Some message"
    offset = count_lines(path)

    # when
    logger.log(message=message, sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title=None, subtitle=None)

    # then
    lines = read_lines_written_after(path, offset)
    assert len(lines) == 1
    assert lines[0].endswith(message_suffix("Some message"))


def G_all_three_ids_are_given_W_log_is_called_T_they_sit_between_the_time_and_the_tag():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    time, session_id, agent_id, rest = lines[0].split(SEPARATOR)
    assert TIME_PATTERN.fullmatch(time)
    assert session_id == SESSION_ID
    assert agent_id == AGENT_ID
    assert rest == "{}: INFO{}Some message".format(PARENT_AGENT_ID, ARROW)


def G_a_session_id_is_given_W_log_is_called_T_it_is_the_first_field_after_the_time():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].split(SEPARATOR)[1] == SESSION_ID


def G_no_session_id_is_given_W_log_is_called_T_the_session_id_is_written_as_the_missing_id_error():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(
        message_suffix("Some message", session_id=MISSING_SESSION_ID))


def G_no_agent_id_is_given_W_log_is_called_T_the_agent_id_is_written_as_the_missing_id_error():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(
        message_suffix("Some message", agent_id=MISSING_AGENT_ID))


def G_no_parent_agent_id_is_given_W_log_is_called_T_the_parent_agent_id_is_written_as_null():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(
        message_suffix("Some message",
                       parent_agent_id=MISSING_PARENT_AGENT_ID))


def G_the_parent_agent_id_could_not_be_resolved_W_log_is_called_T_it_is_written_as_the_unknown_parent_marker():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=UNKNOWN_PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(
        message_suffix("Some message",
                       parent_agent_id=UNRESOLVED_PARENT_AGENT_ID))


def G_an_unresolved_and_an_absent_parent_W_log_is_called_T_the_unknown_marker_is_red_and_the_absent_parent_grey():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Unresolved", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=UNKNOWN_PARENT_AGENT_ID)
    logger.log(message="Absent", sessionId=SESSION_ID, agentId=AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert "\033[38;5;9mUNKNOWN_PARENT_AGENT_ID\033[0m" in lines[0]
    assert "\033[38;5;244mnull\033[0m" not in lines[0]
    assert "\033[38;5;244mnull\033[0m" in lines[1]


def G_no_ids_are_given_W_log_is_called_T_the_line_holds_both_missing_id_errors_and_null():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message")

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(
        message_suffix("Some message", session_id=MISSING_SESSION_ID,
                       agent_id=MISSING_AGENT_ID,
                       parent_agent_id=MISSING_PARENT_AGENT_ID))


def G_all_ids_are_missing_W_log_is_called_T_the_error_ids_are_red_and_the_null_parent_is_grey():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message")

    # then
    lines = read_lines_written_after(path, offset)
    assert "\033[38;5;9mERROR_MISSING_SESSION_ID\033[0m" in lines[0]
    assert "\033[38;5;9mERROR_MISSING_AGENT_ID\033[0m" in lines[0]
    assert "\033[38;5;244mnull\033[0m" in lines[0]


def G_a_message_is_logged_W_log_is_called_T_all_separators_are_dark_brown():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].count("\033[38;5;94m | \033[0m") == 3
    assert lines[0].count("\033[38;5;94m -> \033[0m") == 1


def G_all_ids_are_given_W_log_is_called_T_the_ids_the_time_and_the_tag_stay_uncoloured():
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, tag="ERROR")

    # then
    lines = read_lines_written_after(path, offset)
    uncoloured = lines[0].replace(SEPARATOR, " | ").replace(ARROW, " -> ")
    assert "\033[" not in uncoloured
    assert uncoloured.endswith(
        " | session-7 | agent-42 | agent-1: ERROR -> Some message")


def G_log_has_a_title_W_log_is_called_T_the_title_is_wrapped_in_dashes_of_equal_length():
    # given
    logger, path = create_test_logger()
    title = "My Title Yes"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title=title, subtitle=None)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0] == ""
    assert lines[1] == "-" * len(title)
    assert lines[2] == title
    assert lines[3] == "-" * len(title)
    assert lines[4].endswith(message_suffix("Some message"))


def G_a_title_has_a_colour_W_log_is_called_T_the_title_and_both_rules_of_dashes_are_painted():
    # given
    logger, path = create_test_logger()
    title = "Session Start"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title=title,
               titleColor=GREEN)

    # then
    lines = read_lines_written_after(path, offset)
    dashes = "-" * len(title)
    assert lines[1] == GREEN + dashes + RESET
    assert lines[2] == GREEN + title + RESET
    assert lines[3] == GREEN + dashes + RESET


def G_a_title_has_a_colour_W_log_is_called_T_the_escape_codes_do_not_widen_the_dashes():
    # given
    logger, path = create_test_logger()
    title = "Session Start"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title=title,
               titleColor=GREEN)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[1].replace(GREEN, "").replace(RESET, "") == "-" * len(title)


def G_log_has_a_subtitle_and_no_title_W_log_is_called_T_the_subtitle_is_written_with_plus_markers():
    # given
    logger, path = create_test_logger()
    subtitle = "A subtitle"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title=None, subtitle=subtitle)

    # then
    lines = read_lines_written_after(path, offset)
    assert len(lines) == 2
    assert lines[0] == "+++ A subtitle +++"
    assert lines[1].endswith(message_suffix("Some message"))


def G_log_has_a_title_and_a_subtitle_W_log_is_called_T_both_blocks_precede_the_message_line():
    # given
    logger, path = create_test_logger()
    title = "Title"
    subtitle = "Subtitle"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title=title, subtitle=subtitle)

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
    assert lines[5].endswith(message_suffix("Some message"))


def G_a_custom_tag_is_given_W_log_is_called_T_the_line_uses_that_tag_instead_of_the_default():
    # given
    logger, path = create_test_logger()
    tag = "ERROR"
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, tag=tag)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(message_suffix("Some message", tag="ERROR"))


def G_no_tag_is_given_W_log_is_called_T_the_line_uses_the_default_tag_from_the_config():
    # given
    logger, path = create_test_logger()
    expected_tag = LogsConfig().default_log_tag
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    lines = read_lines_written_after(path, offset)
    assert lines[0].endswith(message_suffix("Some message", tag=expected_tag))


def G_a_config_with_no_overrides_W_a_logs_config_is_created_T_the_file_name_ends_with_todays_date():
    # given
    expected_suffix = "_{}.log".format(time_utils.current_date_pretty())

    # when
    config = LogsConfig()

    # then
    assert config.file_name.endswith(expected_suffix)
    assert os.path.basename(config.file_name).startswith(
        config.default_log_file_name)


def G_a_logger_that_echoes_W_log_is_called_T_the_line_is_printed_as_well_as_written(capsys):
    # given
    logger, path = create_test_logger()
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID)

    # then
    written = read_lines_written_after(path, offset)
    assert capsys.readouterr().out.splitlines() == written


def G_a_logger_that_does_not_echo_W_log_is_called_T_nothing_is_printed(capsys):
    # given
    logger, path = create_test_logger(echo=False)
    offset = count_lines(path)

    # when
    logger.log(message="Some message", sessionId=SESSION_ID, agentId=AGENT_ID,
               parentAgentId=PARENT_AGENT_ID, title="Session Start")

    # then
    assert capsys.readouterr().out == ""
    lines = read_lines_written_after(path, offset)
    assert lines[-1].endswith(message_suffix("Some message"))
    assert "Session Start" in lines
