"""Tests for db_option: which database --env picks when --db names none.

Naming: G_<premise>_W_<action>_T_<assert>.

Moved here with resolve_db_path itself, which log_tail.py used to own and the
three tailing scripts now share.

The test root is redirected at a tmp_path of our own for every test that needs
it. The real test_logs/ is written by every other suite under logger/, so
asserting which database in it is newest would depend on the order pytest
happened to run them in.
"""

import os
import time

import pytest

import db_option
from logs_config import LogsConfig


@pytest.fixture
def test_logs(tmp_path, monkeypatch):
    """--env test pointed at an empty directory this test owns."""
    monkeypatch.setattr(db_option, "_TEST_LOGS_ROOT", str(tmp_path))
    return tmp_path


def write_db(directory, name, age_seconds):
    """An empty database of that name in that directory, aged to order."""
    path = directory / "{}.db".format(name)
    path.write_bytes(b"")
    stamp = time.time() - age_seconds
    os.utime(path, (stamp, stamp))
    return str(path)


def G_dev_env_W_the_db_path_is_resolved_T_it_matches_the_default_logs_config():
    # when
    resolved = db_option.resolve_db_path("dev")

    # then
    assert resolved == LogsConfig().db_path


def G_two_test_databases_W_the_db_path_is_resolved_T_it_is_the_newer_of_them(
        test_logs):
    # given
    write_db(test_logs, "older", age_seconds=600)
    newer = write_db(test_logs, "newer", age_seconds=1)

    # when
    resolved = db_option.resolve_db_path("test")

    # then
    assert resolved == newer


def G_one_test_database_W_the_db_path_is_resolved_T_it_is_that_file_not_app_db(
        test_logs):
    # given
    only = write_db(test_logs, "session_panel_test", age_seconds=1)

    # when
    resolved = db_option.resolve_db_path("test")

    # then
    assert resolved == only
    assert os.path.basename(resolved) != LogsConfig().default_db_file_name


def G_no_test_database_W_the_db_path_is_resolved_T_it_raises_rather_than_returns(
        test_logs):
    # then
    with pytest.raises(FileNotFoundError):
        db_option.resolve_db_path("test")
