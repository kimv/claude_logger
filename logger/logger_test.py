"""Tests for the logger: a call in, a row in the log table out.

Naming: G_<premise>_W_<action>_T_<assert>.
Every test writes to a real database under ./test_logs and asserts against what
is read back out of it.

This suite used to assert on formatted lines. Those assertions did not go away
— they moved to log_format_test.py, which is where the formatting went. What is
left here is the logger's own job, which since the table was declared once is
a short one: the two fields a caller cannot know — when the line was written,
and the tag it takes when none was named. Every other column is the record's,
and log_store_test is where those are asserted.

Each test gets a database of its own, named after the test, so a row from one
never turns up in another's read.
"""

import os

import log_store
from log_values import (UNKNOWN_EFFORT, UNKNOWN_MODEL,
                        UNKNOWN_PARENT_AGENT_ID)
from logger import Logger
from logs_config import LogsConfig

TEST_LOGS_ROOT = "./test_logs"
SESSION_ID = "session-7"
AGENT_ID = "agent-42"
PARENT_AGENT_ID = "agent-1"
MODEL = "claude-sonnet-5"
EFFORT = "xhigh"


def create_test_logger(name):
    """A logger writing to an empty database of this test's own."""
    config = LogsConfig(db_name_override="{}.db".format(name),
                        root_path_override=TEST_LOGS_ROOT)
    for suffix in ("", "-wal", "-shm"):
        if os.path.isfile(config.db_path + suffix):
            os.remove(config.db_path + suffix)
    return Logger(config), config


def row(message="Some message", **fields):
    """One row as a caller builds it: no timestamp, and a tag only if named."""
    return log_store.LogRow(message=message, **fields)


def rows(config):
    return log_store.read_since(config.db_path, 0)


def G_a_message_and_three_ids_W_log_is_called_T_one_row_holds_all_of_them():
    # given
    logger, config = create_test_logger("logger_all_fields")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID,
                   parent_agent_id=PARENT_AGENT_ID))

    # then
    written = rows(config)
    assert len(written) == 1
    assert written[0].message == "Some message"
    assert written[0].session_id == SESSION_ID
    assert written[0].agent_id == AGENT_ID
    assert written[0].parent_agent_id == PARENT_AGENT_ID


def G_a_title_and_a_subtitle_W_log_is_called_T_they_are_columns_on_the_same_row():
    # given
    logger, config = create_test_logger("logger_title")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID,
                   title="Session Start", subtitle="A subtitle"))

    # then
    written = rows(config)
    assert len(written) == 1
    assert written[0].title == "Session Start"
    assert written[0].subtitle == "A subtitle"


def G_no_title_and_no_subtitle_W_log_is_called_T_both_columns_are_null():
    # given
    logger, config = create_test_logger("logger_no_title")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID))

    # then
    assert rows(config)[0].title is None
    assert rows(config)[0].subtitle is None


def G_no_ids_are_given_W_log_is_called_T_all_three_columns_are_null():
    # given
    logger, config = create_test_logger("logger_no_ids")

    # when
    logger.log(row())

    # then
    written = rows(config)[0]
    assert written.session_id is None
    assert written.agent_id is None
    assert written.parent_agent_id is None


def G_a_model_and_an_effort_W_log_is_called_T_they_are_columns_on_the_same_row():
    # given
    logger, config = create_test_logger("logger_model_and_effort")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID, model=MODEL,
                   effort=EFFORT))

    # then
    written = rows(config)[0]
    assert written.model == MODEL
    assert written.effort == EFFORT


def G_no_model_and_no_effort_W_log_is_called_T_both_columns_are_null():
    # given
    logger, config = create_test_logger("logger_no_model")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID))

    # then
    written = rows(config)[0]
    assert written.model is None
    assert written.effort is None


def G_neither_was_observed_W_log_is_called_T_the_markers_are_stored_rather_than_nulls():
    # given
    logger, config = create_test_logger("logger_unknown_model")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID,
                   model=UNKNOWN_MODEL, effort=UNKNOWN_EFFORT))

    # then
    written = rows(config)[0]
    assert written.model == UNKNOWN_MODEL
    assert written.effort == UNKNOWN_EFFORT


def G_the_parent_could_not_be_resolved_W_log_is_called_T_the_marker_is_stored_rather_than_a_null():
    # given
    logger, config = create_test_logger("logger_unknown_parent")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID,
                   parent_agent_id=UNKNOWN_PARENT_AGENT_ID))

    # then
    assert rows(config)[0].parent_agent_id == UNKNOWN_PARENT_AGENT_ID


def G_a_custom_tag_is_given_W_log_is_called_T_the_row_uses_that_tag_instead_of_the_default():
    # given
    logger, config = create_test_logger("logger_custom_tag")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID, tag="ERROR"))

    # then
    assert rows(config)[0].tag == "ERROR"


def G_no_tag_is_given_W_log_is_called_T_the_row_uses_the_default_tag_from_the_config():
    # given
    logger, config = create_test_logger("logger_default_tag")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID))

    # then
    assert rows(config)[0].tag == config.default_log_tag


def G_a_logger_W_log_is_called_T_the_row_is_stamped_with_a_timestamp_that_parses():
    # given
    logger, config = create_test_logger("logger_timestamp")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID))

    # then
    from datetime import datetime
    assert datetime.fromisoformat(rows(config)[0].logged_at)


def G_three_calls_W_log_is_called_each_time_T_the_rows_come_back_in_the_order_they_were_made():
    # given
    logger, config = create_test_logger("logger_order")

    # when
    logger.log(row(message="first"))
    logger.log(row(message="second"))
    logger.log(row(message="third"))

    # then
    assert [row.message for row in rows(config)] == ["first", "second",
                                                     "third"]


def G_a_logger_W_log_is_called_T_nothing_is_printed(capsys):
    # given
    logger, _ = create_test_logger("logger_silent")

    # when
    logger.log(row(session_id=SESSION_ID, agent_id=AGENT_ID,
                   title="Session Start"))

    # then
    assert capsys.readouterr().out == ""


def G_a_config_with_no_overrides_W_a_logs_config_is_created_T_the_database_is_the_one_named_in_the_config():
    # when
    config = LogsConfig()

    # then
    assert os.path.basename(config.db_path) == config.default_db_file_name
    assert os.path.dirname(config.db_path) == config.logs_root_path


def G_a_database_name_override_W_a_logs_config_is_created_T_it_names_the_database_inside_the_same_root():
    # when
    config = LogsConfig(db_name_override="somewhere_else.db",
                        root_path_override=TEST_LOGS_ROOT)

    # then
    assert os.path.basename(config.db_path) == "somewhere_else.db"
    assert config.db_path.startswith(config.logs_root_path)
