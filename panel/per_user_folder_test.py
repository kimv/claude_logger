"""Tests for the per-user folder as a whole: whatever writes to it first
leaves every directory in it the owner's alone, and one that was there is left
as it was; per notes/features/telemetry/adrs/ownerOnlyFolder.md."""

import json
import os
import shutil
import subprocess
import sys

import pytest

from panel import config, launcher, options, private_folder
from panel.hook import launcher_install, lineage_repository, model_limits
from panel.repository import sqlite
from panel.setup import set_up, settings_file, status_line_setting

_PACKAGE = os.path.dirname(os.path.abspath(__file__))
_NOT_INSTALLED = ("db", "lineage", "__pycache__", ".pytest_cache", "*_test.py")
_HOOK = os.path.join("panel", "hook", "claude_hook.py")

_PERMISSIONS = 0o777
_NOW = 1_790_000_000
_THEIRS = {"type": "command", "command": "echo mine"}
_SESSION_START = {"hook_event_name": "SessionStart", "session_id": "s1"}
_SPAWN = {"hook_event_name": "PreToolUse", "session_id": "s1",
          "tool_name": "Agent", "tool_use_id": "t1",
          "tool_input": {"subagent_type": "helper"}}


def _directories(folder):
    """{path under `folder`: its permissions} for `folder` and every
    directory in it."""
    return {os.path.relpath(path, folder):
            os.stat(path).st_mode & _PERMISSIONS
            for path, _, _ in os.walk(folder)}


def _private(*directories):
    """What _directories says of a folder holding `directories` and nothing
    else, each its owner's alone."""
    return dict.fromkeys((".",) + directories, private_folder.MODE)


@pytest.fixture
def an_installed_copy(monkeypatch, tmp_path, umask_taking_nothing):
    """The data where a copy of the package that keeps no `db` keeps it."""
    monkeypatch.setattr(config, "_PACKAGE_DIR", str(tmp_path))
    monkeypatch.delenv(config.LOGS_ROOT_ENV, raising=False)
    monkeypatch.delenv(config.LINEAGE_ROOT_ENV, raising=False)


def _the_database():
    sqlite.connect_for_writing(config.db_path()).close()


def _a_lineage_record():
    assert lineage_repository.record_spawn(
        config.lineage_root_path(), "s1", "t1", None)


def _the_stamp_of_the_usage_call():
    model_limits.payload("s1", fetch=dict, now=lambda: _NOW)


def _the_launcher():
    assert launcher_install.install()


def _an_option():
    options.turn(options.MODEL_WEEK, True)


def _the_status_line_from_before():
    status_line_setting.keep(config.home_path(), _THEIRS)


def _a_copy_of_the_settings():
    path = settings_file.path()
    os.makedirs(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("{}")
    assert settings_file.write(
        path, {}, os.path.join(config.home_path(), set_up.BACKUP_DIR))


def _the_setup():
    set_up.main([])


_FIRST_WRITES = (
    (_the_database, ("db",)),
    (_a_lineage_record, ("lineage",)),
    (_the_stamp_of_the_usage_call, ("db",)),
    (_the_launcher, ()),
    (_an_option, ()),
    (_the_status_line_from_before, ()),
    (_a_copy_of_the_settings, (set_up.BACKUP_DIR,)),
    (_the_setup, ()),
)


@pytest.mark.parametrize(
    "write, made", _FIRST_WRITES,
    ids=[write.__name__ for write, _ in _FIRST_WRITES])
def G_no_per_user_folder_W_written_to_first_T_each_directory_made_is_private(
        write, made, an_installed_copy):
    assert not os.path.lexists(config.home_path())
    write()
    assert _directories(config.home_path()) == _private(*made)


def G_a_per_user_folder_others_can_open_W_written_to_T_its_mode_is_left(
        an_installed_copy):
    os.mkdir(config.home_path(), 0o755)
    _the_database()
    assert _directories(config.home_path()) == dict(_private("db"),
                                                    **{".": 0o755})


def G_an_override_naming_a_missing_directory_W_written_to_T_made_private(
        monkeypatch, tmp_path, umask_taking_nothing):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path / "moved" / "db"))
    _the_database()
    assert _directories(str(tmp_path / "moved")) == _private("db")
    assert not os.path.lexists(config.home_path())


def _installed(tmp_path):
    """The root of a copy of the code as a plugin install leaves it: no `db`
    in it, so its data goes to the per-user folder."""
    root = tmp_path / "plugin"
    shutil.copytree(_PACKAGE, str(root / "panel"),
                    ignore=shutil.ignore_patterns(*_NOT_INSTALLED))
    return str(root)


def _environment():
    """This process's environment, with no override of where the data goes."""
    return {name: value for name, value in os.environ.items()
            if name not in (config.LOGS_ROOT_ENV, config.LINEAGE_ROOT_ENV)}


def _hooked(root, payload):
    """The installed hook run on `payload` as Claude Code runs it, under an
    umask that takes nothing away."""
    return subprocess.run(
        [sys.executable, os.path.join(root, _HOOK)],
        input=json.dumps(payload).encode("utf-8"), env=_environment(),
        capture_output=True, umask=0, timeout=30)


def G_a_plugin_installed_W_a_session_starts_and_spawns_T_all_made_is_private(
        tmp_path):
    root = _installed(tmp_path)
    for payload in (_SESSION_START, _SPAWN):
        ran = _hooked(root, payload)
        assert (ran.returncode, ran.stdout, ran.stderr) == (0, b"", b"")
    assert _directories(config.home_path()) == _private("db", "lineage")
    assert launcher.code_root(config.home_path()) == root
    assert os.path.isfile(os.path.join(
        config.home_path(), "db", os.path.basename(config.db_path())))
