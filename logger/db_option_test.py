"""Tests for db_option: which database --env picks when --db names none.

Naming: G_<premise>_W_<action>_T_<assert>.

Moved here with resolve_db_path itself, which log_tail.py used to own and the
three tailing scripts now share.
"""

import os

import db_option
from logs_config import LogsConfig

TEST_LOGS_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "test_logs")


def G_dev_env_W_the_db_path_is_resolved_T_it_matches_the_default_logs_config():
    # when
    resolved = db_option.resolve_db_path("dev")

    # then
    assert resolved == LogsConfig().db_path


def G_test_env_W_the_db_path_is_resolved_T_it_points_under_the_test_logs_root():
    # when
    resolved = db_option.resolve_db_path("test")

    # then
    assert resolved == os.path.join(TEST_LOGS_ROOT,
                                    LogsConfig().default_db_file_name)
