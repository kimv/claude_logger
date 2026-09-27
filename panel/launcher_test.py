"""Tests for panel.launcher: which script a launcher hands over to, and the
launcher run for real from a folder of its own."""

import os
import subprocess
import sys

from panel import launcher
from panel.hook import launcher_install

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
