"""Tests for panel.launcher: which script a launcher hands over to, and the
launcher run for real from a folder of its own, as the panel and as the status
line."""

import json
import os
import subprocess
import sys

from panel import config, launcher
from panel.hook import launcher_install
from panel.repository import schema_version, sqlite, usage_limit_repository

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_NOW = 1_789_300_000
_DB_NAME = schema_version.file_name(schema_version.VERSION)
_PAYLOAD = json.dumps({
    "session_id": "s1",
    "rate_limits": {"five_hour": {"used_percentage": 23.5,
                                  "resets_at": _NOW + 3_600}},
}).encode("utf-8")


def _copy_of_the_code(tmp_path):
    root = tmp_path / "copy"
    (root / "panel").mkdir(parents=True)
    (root / "panel" / "panel.py").write_text("")
    return root


def _folder_pointing_at(tmp_path, root):
    folder = tmp_path / "per_user"
    folder.mkdir()
    (folder / launcher.CODE_ROOT_FILE).write_text("{}\n".format(root))
    (folder / launcher.PANEL).write_text("")
    return folder


def _run(launcher_path, *arguments):
    return subprocess.run(
        [sys.executable, str(launcher_path)] + list(arguments),
        capture_output=True, text=True, timeout=30)


def _installed(tmp_path):
    folder = tmp_path / "per_user"
    assert launcher_install.install(str(folder), _REPO_ROOT)
    return folder


def _keep_status_line(folder, command):
    (folder / launcher.PREVIOUS_STATUS_LINE_FILE).write_text(
        json.dumps({"type": "command", "command": command}))


def _run_status_line(folder, logs_root):
    environment = dict(os.environ)
    environment[config.LOGS_ROOT_ENV] = str(logs_root)
    return subprocess.run(
        [sys.executable, str(folder / launcher.STATUS_LINE)], input=_PAYLOAD,
        capture_output=True, env=environment, timeout=30)


def _readings(logs_root):
    connection = sqlite.read_connection(str(logs_root / _DB_NAME))
    if connection is None:
        return ()
    try:
        return usage_limit_repository.live_readings(connection, _NOW)
    finally:
        connection.close()


def G_a_folder_pointing_at_a_copy_W_script_for_T_that_copy_s_panel(tmp_path):
    root = _copy_of_the_code(tmp_path)
    folder = _folder_pointing_at(tmp_path, root)
    assert launcher.script_for(str(folder / launcher.PANEL)) == str(
        root / "panel" / "panel.py")


def G_a_folder_with_no_pointer_W_script_for_T_none(tmp_path):
    folder = _folder_pointing_at(tmp_path, _copy_of_the_code(tmp_path))
    (folder / launcher.CODE_ROOT_FILE).unlink()
    assert launcher.script_for(str(folder / launcher.PANEL)) is None


def G_an_empty_pointer_W_script_for_T_none(tmp_path):
    folder = _folder_pointing_at(tmp_path, "")
    assert launcher.script_for(str(folder / launcher.PANEL)) is None


def G_a_pointer_at_a_copy_that_has_gone_W_script_for_T_none(tmp_path):
    folder = _folder_pointing_at(tmp_path, tmp_path / "gone")
    assert launcher.script_for(str(folder / launcher.PANEL)) is None


def G_a_launcher_under_a_name_it_does_not_know_W_script_for_T_none(tmp_path):
    folder = _folder_pointing_at(tmp_path, _copy_of_the_code(tmp_path))
    assert launcher.script_for(str(folder / "other.py")) is None


def G_a_symlink_to_the_launcher_W_script_for_T_the_launcher_s_own_answer(
        tmp_path):
    root = _copy_of_the_code(tmp_path)
    folder = _folder_pointing_at(tmp_path, root)
    link = tmp_path / "claude-panel"
    link.symlink_to(folder / launcher.PANEL)
    assert launcher.script_for(str(link)) == str(root / "panel" / "panel.py")


def G_an_installed_launcher_W_run_with_help_T_the_panel_answers(tmp_path):
    folder = tmp_path / "per_user"
    assert launcher_install.install(str(folder), _REPO_ROOT)
    ran = _run(folder / launcher.PANEL, "--help")
    assert ran.returncode == 0
    assert "--window" in ran.stdout


def G_an_installed_launcher_W_run_through_a_symlink_T_the_panel_answers(
        tmp_path):
    folder = tmp_path / "per_user"
    assert launcher_install.install(str(folder), _REPO_ROOT)
    link = tmp_path / "claude-panel"
    link.symlink_to(folder / launcher.PANEL)
    assert "--window" in _run(link, "--help").stdout


def G_a_launcher_with_no_pointer_W_run_T_it_says_no_session_has_run(tmp_path):
    folder = tmp_path / "per_user"
    assert launcher_install.install(str(folder), _REPO_ROOT)
    (folder / launcher.CODE_ROOT_FILE).unlink()
    ran = _run(folder / launcher.PANEL)
    assert ran.returncode == 1
    assert ran.stdout == ""
    assert "no Claude Code session has run" in ran.stderr


def G_a_folder_pointing_at_a_copy_W_script_for_the_status_line_T_its_script(
        tmp_path):
    root = _copy_of_the_code(tmp_path)
    (root / "panel" / "hook").mkdir()
    (root / "panel" / "hook" / "status_line.py").write_text("")
    folder = _folder_pointing_at(tmp_path, root)
    assert launcher.script_for(str(folder / launcher.STATUS_LINE)) == str(
        root / "panel" / "hook" / "status_line.py")


def G_no_status_line_kept_W_previous_command_T_none(tmp_path):
    assert launcher.previous_command(str(tmp_path)) is None


def G_a_status_line_kept_W_previous_command_T_its_command(tmp_path):
    _keep_status_line(tmp_path, "echo mine")
    assert launcher.previous_command(str(tmp_path)) == "echo mine"


def G_a_kept_file_that_names_no_command_W_previous_command_T_none(tmp_path):
    for kept in ("not json", "[]", "{}", '{"command": ""}', '{"command": 3}'):
        (tmp_path / launcher.PREVIOUS_STATUS_LINE_FILE).write_text(kept)
        assert launcher.previous_command(str(tmp_path)) is None


def G_a_status_line_kept_W_previous_output_T_what_it_prints_for_the_payload(
        tmp_path):
    _keep_status_line(tmp_path, "cat")
    assert launcher.previous_output(str(tmp_path), _PAYLOAD) == _PAYLOAD


def G_the_status_line_launcher_W_run_T_rows_land_and_nothing_is_printed(
        tmp_path):
    ran = _run_status_line(_installed(tmp_path), tmp_path)
    assert (ran.returncode, ran.stdout) == (0, b"")
    assert [reading.limit_window
            for reading in _readings(tmp_path)] == ["five_hour"]


def G_a_status_line_kept_W_the_launcher_runs_T_its_line_shows_and_rows_land(
        tmp_path):
    folder = _installed(tmp_path)
    _keep_status_line(folder, "echo mine")
    ran = _run_status_line(folder, tmp_path)
    assert (ran.returncode, ran.stdout) == (0, b"mine\n")
    assert len(_readings(tmp_path)) == 1


def G_a_kept_status_line_that_fails_W_the_launcher_runs_T_rows_still_land(
        tmp_path):
    folder = _installed(tmp_path)
    _keep_status_line(folder, "exit 3")
    ran = _run_status_line(folder, tmp_path)
    assert (ran.returncode, ran.stdout) == (0, b"")
    assert len(_readings(tmp_path)) == 1


def G_the_code_has_gone_W_the_status_line_launcher_runs_T_silent_exit_zero(
        tmp_path):
    folder = _installed(tmp_path)
    (folder / launcher.CODE_ROOT_FILE).write_text(str(tmp_path / "gone"))
    ran = _run_status_line(folder, tmp_path)
    assert (ran.returncode, ran.stdout, ran.stderr) == (0, b"", b"")


def G_the_code_has_gone_W_a_status_line_is_kept_T_its_line_still_shows(
        tmp_path):
    folder = _installed(tmp_path)
    (folder / launcher.CODE_ROOT_FILE).write_text(str(tmp_path / "gone"))
    _keep_status_line(folder, "echo mine")
    ran = _run_status_line(folder, tmp_path)
    assert (ran.returncode, ran.stdout) == (0, b"mine\n")
