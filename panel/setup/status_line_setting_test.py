"""Tests for panel.setup.status_line_setting: what a setup and a removal make
of each `statusLine` entry they can meet, and the entry kept between them."""

import copy

import pytest

from panel import launcher
from panel.setup import status_line_setting as setting

THEIRS = {"type": "command", "command": "~/.claude/statusline.sh",
          "padding": 2}
LAUNCHER = {"type": "command", "command": setting.COMMAND}
CHECKOUT = {"type": "command",
            "command": 'python3 "/home/kim/dev/panel/hook/status_line.py"'}


def _folder(tmp_path):
    return str(tmp_path / "per_user")


def G_the_command_W_read_T_runs_the_status_line_launcher_under_home():
    assert setting.COMMAND == 'python3 "$HOME/.claude-panel/status_line.py"'


@pytest.mark.parametrize("entry", (
    None, "words", [], {}, {"command": ""}, {"command": "  "}, {"command": 3}))
def G_an_entry_running_nothing_W_command_of_T_none(entry):
    assert setting.command_of(entry) is None


def G_no_status_line_W_set_up_T_the_launcher_registered(tmp_path):
    settings = {"theme": "dark"}
    assert setting.set_up(settings, _folder(tmp_path)) == setting.REGISTERED
    assert settings == {"theme": "dark", "statusLine": LAUNCHER}


def G_no_status_line_and_one_kept_long_ago_W_set_up_T_the_kept_one_forgotten(
        tmp_path):
    setting.keep(_folder(tmp_path), THEIRS)
    setting.set_up({}, _folder(tmp_path))
    assert setting.kept(_folder(tmp_path)) is None


def G_an_entry_running_nothing_W_set_up_T_registered_under_its_padding(
        tmp_path):
    settings = {"statusLine": {"padding": 2}}
    assert setting.set_up(settings, _folder(tmp_path)) == setting.REGISTERED
    assert settings["statusLine"] == dict(LAUNCHER, padding=2)


@pytest.mark.parametrize("entry", (LAUNCHER, CHECKOUT))
def G_a_status_line_feeding_the_panel_W_set_up_T_already_and_unchanged(
        tmp_path, entry):
    settings = {"statusLine": copy.deepcopy(entry)}
    assert setting.set_up(
        settings, _folder(tmp_path), setting.KEEP) == setting.ALREADY
    assert settings == {"statusLine": entry}
    assert setting.kept(_folder(tmp_path)) is None


def G_another_status_line_and_no_choice_W_set_up_T_a_choice_is_needed(
        tmp_path):
    settings = {"statusLine": copy.deepcopy(THEIRS)}
    assert setting.set_up(
        settings, _folder(tmp_path)) == setting.NEEDS_A_CHOICE
    assert settings == {"statusLine": THEIRS}
    assert setting.kept(_folder(tmp_path)) is None


def G_another_status_line_W_set_up_to_keep_T_registered_over_it_and_kept(
        tmp_path):
    settings = {"statusLine": copy.deepcopy(THEIRS)}
    assert setting.set_up(
        settings, _folder(tmp_path), setting.KEEP) == setting.KEPT
    assert settings["statusLine"] == dict(LAUNCHER, padding=2)
    assert setting.kept(_folder(tmp_path)) == THEIRS


def G_another_status_line_kept_W_the_launcher_asked_T_it_runs_that_command(
        tmp_path):
    setting.set_up({"statusLine": copy.deepcopy(THEIRS)}, _folder(tmp_path),
                   setting.KEEP)
    assert launcher.previous_command(
        _folder(tmp_path)) == THEIRS["command"]


def G_another_status_line_W_set_up_to_skip_T_left_alone(tmp_path):
    settings = {"statusLine": copy.deepcopy(THEIRS)}
    assert setting.set_up(
        settings, _folder(tmp_path), setting.SKIP) == setting.SKIPPED
    assert settings == {"statusLine": THEIRS}
    assert setting.kept(_folder(tmp_path)) is None


def G_the_launcher_and_one_kept_W_remove_T_the_kept_one_is_back(tmp_path):
    settings = {"theme": "dark", "statusLine": copy.deepcopy(THEIRS)}
    setting.set_up(settings, _folder(tmp_path), setting.KEEP)
    assert setting.remove(settings, _folder(tmp_path)) == setting.RESTORED
    assert settings == {"theme": "dark", "statusLine": THEIRS}


def G_the_launcher_and_none_kept_W_remove_T_no_status_line_is_left(tmp_path):
    settings = {"theme": "dark", "statusLine": copy.deepcopy(LAUNCHER)}
    assert setting.remove(settings, _folder(tmp_path)) == setting.REMOVED
    assert settings == {"theme": "dark"}


@pytest.mark.parametrize("settings", (
    {}, {"statusLine": THEIRS}, {"statusLine": CHECKOUT}))
def G_a_status_line_that_is_not_the_launcher_W_remove_T_left_alone(
        tmp_path, settings):
    before = copy.deepcopy(settings)
    assert setting.remove(
        settings, _folder(tmp_path)) == setting.NOT_THE_PANELS
    assert settings == before


def G_a_kept_file_that_runs_nothing_W_kept_T_none(tmp_path):
    setting.keep(_folder(tmp_path), {"padding": 2})
    assert setting.kept(_folder(tmp_path)) is None


def G_nothing_kept_W_forget_T_nothing_raised(tmp_path):
    setting.forget(_folder(tmp_path))
    assert setting.kept(_folder(tmp_path)) is None


def G_every_outcome_that_changes_the_settings_W_read_T_the_four_that_do():
    assert setting.CHANGES == {setting.REGISTERED, setting.KEPT,
                               setting.RESTORED, setting.REMOVED}
