"""Tests for panel.other_versions: which files beside the watched database
count as another version's, and how lately one must have taken a write."""

import os
import time

import pytest

from panel import other_versions
from panel.other_versions import OtherVersion

NOW = 1_790_000_000.0
WINDOW = 1.0
LATELY = 10
LONG_AGO = 3_600


def _file(tmp_path, name, seconds_ago):
    path = tmp_path / name
    path.write_bytes(b"")
    os.utime(str(path), (NOW - seconds_ago, NOW - seconds_ago))
    return str(path)


def _others(tmp_path, watched="panel.db", window=WINDOW):
    return other_versions.being_written(str(tmp_path / watched), window,
                                        now=NOW)


def G_a_database_alone_W_being_written_T_none(tmp_path):
    _file(tmp_path, "panel.db", LATELY)
    assert _others(tmp_path) == ()


def G_no_database_yet_W_being_written_T_none(tmp_path):
    assert _others(tmp_path) == ()


def G_a_directory_that_is_not_there_W_being_written_T_none(tmp_path):
    assert other_versions.being_written(
        str(tmp_path / "nowhere" / "panel.db"), WINDOW, now=NOW) == ()


def G_a_later_version_written_lately_W_being_written_T_it_is_newer(tmp_path):
    _file(tmp_path, "panel.db", LATELY)
    _file(tmp_path, "panel-v2.db", LATELY)
    assert _others(tmp_path) == (OtherVersion("panel-v2.db", True),)


def G_an_earlier_version_written_lately_W_being_written_T_it_is_not_newer(
        tmp_path):
    _file(tmp_path, "panel.db", LATELY)
    _file(tmp_path, "panel-v2.db", LATELY)
    assert _others(tmp_path, watched="panel-v2.db") == (
        OtherVersion("panel.db", False),)


def G_another_version_written_long_ago_W_being_written_T_none(tmp_path):
    _file(tmp_path, "panel-v2.db", LONG_AGO)
    assert _others(tmp_path) == ()


@pytest.mark.parametrize("seconds_ago, found", (
    (59, True), (60, True), (61, False)))
def G_a_write_at_the_windows_edge_W_being_written_T_in_up_to_the_edge(
        tmp_path, seconds_ago, found):
    _file(tmp_path, "panel-v2.db", seconds_ago)
    assert bool(_others(tmp_path)) is found


def G_a_longer_window_W_being_written_T_an_older_write_is_inside_it(tmp_path):
    _file(tmp_path, "panel-v2.db", LONG_AGO)
    assert _others(tmp_path, window=61.0) == (
        OtherVersion("panel-v2.db", True),)


def G_a_write_still_in_the_log_W_being_written_T_found_by_the_log(tmp_path):
    _file(tmp_path, "panel-v2.db", LONG_AGO)
    _file(tmp_path, "panel-v2.db-wal", LATELY)
    assert _others(tmp_path) == (OtherVersion("panel-v2.db", True),)


def G_a_log_with_no_database_W_being_written_T_none(tmp_path):
    _file(tmp_path, "panel-v2.db-wal", LATELY)
    assert _others(tmp_path) == ()


def G_files_that_are_no_database_W_being_written_T_none(tmp_path):
    for name in ("panel.db-wal", "panel.db-shm", "session-abc.html",
                 "usage_endpoint.stamp", "panel-v1.db", "panel-v02.db",
                 "other.db"):
        _file(tmp_path, name, LATELY)
    assert _others(tmp_path) == ()


def G_a_directory_named_as_a_database_W_being_written_T_none(tmp_path):
    (tmp_path / "panel-v2.db").mkdir()
    assert other_versions.being_written(
        str(tmp_path / "panel.db"), WINDOW, now=time.time()) == ()


def G_a_watched_name_that_states_no_version_W_being_written_T_none(tmp_path):
    _file(tmp_path, "panel.db", LATELY)
    _file(tmp_path, "panel-v2.db", LATELY)
    assert _others(tmp_path, watched="copy-of-panel.db") == ()


def G_several_versions_written_W_being_written_T_lowest_version_first(
        tmp_path):
    for name in ("panel-v10.db", "panel.db", "panel-v3.db", "panel-v2.db"):
        _file(tmp_path, name, LATELY)
    assert _others(tmp_path, watched="panel-v3.db") == (
        OtherVersion("panel.db", False), OtherVersion("panel-v2.db", False),
        OtherVersion("panel-v10.db", True))


def G_a_relative_path_W_being_written_T_the_directory_it_names(
        tmp_path, monkeypatch):
    (tmp_path / "db").mkdir()
    _file(tmp_path / "db", "panel-v2.db", LATELY)
    monkeypatch.chdir(tmp_path)
    assert other_versions.being_written(
        os.path.join("db", "panel.db"), WINDOW, now=NOW) == (
            OtherVersion("panel-v2.db", True),)


def G_no_moment_given_W_being_written_T_the_clock_is_asked(tmp_path):
    (tmp_path / "panel-v2.db").write_bytes(b"")
    assert other_versions.being_written(
        str(tmp_path / "panel.db"), WINDOW) == (
            OtherVersion("panel-v2.db", True),)
