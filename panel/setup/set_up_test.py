"""Tests for panel.setup.set_up: a setup, a removal and a model week turned
on or off from the command line, what each leaves behind, and what each
reports."""

import json
import os
import subprocess
import sys

import pytest

from panel import config, launcher, options
from panel.setup import command_link, set_up, settings_file
from panel.setup import status_line_setting as setting

THEIRS = {"type": "command", "command": "echo mine", "padding": 2}
LAUNCHER = {"type": "command", "command": setting.COMMAND}
PAYLOAD = json.dumps({"session_id": "s1"}).encode("utf-8")


@pytest.fixture(autouse=True)
def local_bin_on_the_path(monkeypatch):
    monkeypatch.setenv("PATH", os.pathsep.join([
        os.environ["PATH"],
        os.path.join(os.path.expanduser("~"), ".local", "bin")]))


def _settings(settings):
    os.makedirs(os.path.dirname(settings_file.path()))
    with open(settings_file.path(), "w") as handle:
        json.dump(settings, handle)


def _written():
    return settings_file.read(settings_file.path())


def _report(capsys, *arguments):
    set_up.main(list(arguments))
    return capsys.readouterr().out


def _backups():
    folder = os.path.join(config.home_path(), set_up.BACKUP_DIR)
    return sorted(os.listdir(folder)) if os.path.isdir(folder) else []


def G_a_new_machine_W_set_up_T_status_line_command_and_launcher_in_place(
        capsys):
    report = _report(capsys)
    assert _written() == {"statusLine": LAUNCHER}
    assert os.path.isfile(os.path.join(config.home_path(), launcher.PANEL))
    assert os.readlink(command_link.path()) == os.path.join(
        config.home_path(), launcher.PANEL)
    assert "status line: registered." in report
    assert "there was none before" in report
    assert report.endswith("start the panel with: claude-panel\n")


def G_settings_with_no_status_line_W_set_up_T_the_rest_kept_and_copied(capsys):
    _settings({"theme": "dark"})
    report = _report(capsys)
    assert _written() == {"theme": "dark", "statusLine": LAUNCHER}
    assert len(_backups()) == 1
    assert os.path.join(config.home_path(), set_up.BACKUP_DIR,
                        _backups()[0]) in report


def G_another_status_line_W_set_up_T_a_choice_asked_for_and_nothing_written(
        capsys):
    _settings({"statusLine": THEIRS})
    report = _report(capsys)
    assert "NEEDS A CHOICE" in report
    assert "echo mine" in report
    assert "--status-line keep" in report and "--status-line skip" in report
    assert _written() == {"statusLine": THEIRS}
    assert _backups() == []


def G_another_status_line_W_set_up_to_keep_T_theirs_still_shows(capsys):
    _settings({"statusLine": THEIRS})
    report = _report(capsys, "--status-line", "keep")
    assert _written() == {"statusLine": dict(LAUNCHER, padding=2)}
    assert "Yours keeps showing" in report
    ran = subprocess.run(
        [sys.executable,
         os.path.join(config.home_path(), launcher.STATUS_LINE)],
        input=PAYLOAD, capture_output=True, timeout=30)
    assert (ran.returncode, ran.stdout) == (0, b"mine\n")


def G_another_status_line_W_set_up_to_skip_T_left_alone_and_panel_linked(
        capsys):
    _settings({"statusLine": THEIRS})
    report = _report(capsys, "--status-line", "skip")
    assert _written() == {"statusLine": THEIRS}
    assert "left alone, as asked" in report
    assert os.path.islink(command_link.path())
    assert _backups() == []


def G_a_setup_done_W_set_up_again_T_nothing_changes_and_no_copy_is_made(
        capsys):
    _settings({"theme": "dark"})
    _report(capsys)
    report = _report(capsys)
    assert "already feeds the panel" in report
    assert len(_backups()) == 1


def G_local_bin_not_on_the_path_W_set_up_T_the_panel_is_started_by_path(
        capsys, monkeypatch):
    monkeypatch.setenv("PATH", "/usr/bin")
    report = _report(capsys)
    assert "command: not linked" in report
    assert report.endswith("start the panel with: python3 {}\n".format(
        os.path.join(config.home_path(), launcher.PANEL)))
    assert not os.path.lexists(command_link.path())


def G_theirs_kept_W_remove_T_the_settings_are_as_they_were(capsys):
    _settings({"theme": "dark", "statusLine": THEIRS})
    _report(capsys, "--status-line", "keep")
    report = _report(capsys, "--remove")
    assert _written() == {"theme": "dark", "statusLine": THEIRS}
    assert "yours is back" in report
    assert setting.kept(config.home_path()) is None
    assert not os.path.lexists(command_link.path())
    assert len(_backups()) == 2


def G_a_setup_on_a_new_machine_W_remove_T_no_status_line_and_the_data_stays(
        capsys):
    _report(capsys)
    report = _report(capsys, "--remove")
    assert _written() == {}
    assert "the panel's is removed" in report
    assert "data: kept in {}".format(config.home_path()) in report
    assert os.path.isdir(config.home_path())


def G_a_status_line_changed_since_W_remove_T_it_is_left_alone(capsys):
    _settings({"statusLine": THEIRS})
    report = _report(capsys, "--remove")
    assert "not the panel's" in report
    assert _written() == {"statusLine": THEIRS}
    assert _backups() == []


def G_settings_that_are_not_json_W_set_up_T_exit_one_and_the_file_untouched(
        capsys):
    os.makedirs(os.path.dirname(settings_file.path()))
    with open(settings_file.path(), "w") as handle:
        handle.write("{not json")
    with pytest.raises(SystemExit) as raised:
        set_up.main([])
    assert "claude-panel setup failed" in str(raised.value)
    with open(settings_file.path()) as handle:
        assert handle.read() == "{not json"


def G_the_script_W_run_as_the_skill_runs_it_T_the_report_is_on_stdout():
    ran = subprocess.run([sys.executable, set_up.__file__],
                         capture_output=True, text=True, timeout=30)
    assert ran.returncode == 0
    assert "status line: registered." in ran.stdout
    assert _written() == {"statusLine": LAUNCHER}


def G_a_new_machine_W_set_up_T_the_model_week_is_off_and_said_to_be(capsys):
    report = _report(capsys)
    assert not options.is_on(options.MODEL_WEEK)
    assert not os.path.lexists(options.path())
    assert "\nmodel week: off. " in report
    assert "\n  --model-week on " in report
    assert report.endswith("start the panel with: claude-panel\n")


def G_a_new_machine_W_the_model_week_turned_on_T_on_and_nothing_else_done(
        capsys):
    report = _report(capsys, "--model-week", "on")
    assert options.is_on(options.MODEL_WEEK)
    assert report.startswith("model week: on. ")
    assert report.count("\n") == 1
    assert os.listdir(config.home_path()) == ["options.json"]
    assert not os.path.lexists(settings_file.path())
    assert not os.path.lexists(command_link.path())


def G_another_status_line_W_the_model_week_turned_on_T_no_choice_asked_for(
        capsys):
    _settings({"statusLine": THEIRS})
    report = _report(capsys, "--model-week", "on", "--status-line", "keep")
    assert "status line:" not in report
    assert _written() == {"statusLine": THEIRS}
    assert _backups() == []


def G_the_model_week_on_W_set_up_T_it_stays_on_and_is_said_to_be(capsys):
    _report(capsys, "--model-week", "on")
    report = _report(capsys)
    assert options.is_on(options.MODEL_WEEK)
    assert "\nmodel week: on. " in report
    assert "--model-week on" not in report


def G_the_model_week_on_W_turned_off_T_off_and_the_setup_is_as_it_was(capsys):
    _report(capsys)
    _report(capsys, "--model-week", "on")
    report = _report(capsys, "--model-week", "off")
    assert not options.is_on(options.MODEL_WEEK)
    assert report.startswith("model week: off. ")
    assert _written() == {"statusLine": LAUNCHER}
    assert os.path.islink(command_link.path())


def G_the_model_week_on_W_remove_T_it_is_turned_off_and_said_to_be(capsys):
    _report(capsys)
    _report(capsys, "--model-week", "on")
    report = _report(capsys, "--remove")
    assert not options.is_on(options.MODEL_WEEK)
    assert "\nmodel week: off. " in report
    assert report.endswith("Delete that folder to remove it.\n")


def G_the_model_week_never_on_W_remove_T_the_report_does_not_name_it(capsys):
    _report(capsys)
    assert "model week" not in _report(capsys, "--remove")


@pytest.mark.parametrize("arguments", (
    ["--remove", "--model-week", "on"],
    ["--model-week", "off", "--remove"],
    ["--model-week"],
    ["--model-week", "yes"],
    ["--model-week", "ON"],
))
def G_a_command_line_asking_two_things_or_neither_W_main_T_refused_unrun(
        arguments, capsys):
    with pytest.raises(SystemExit) as raised:
        set_up.main(arguments)
    assert raised.value.code == 2
    assert capsys.readouterr().out == ""
    assert not os.path.lexists(config.home_path())


def G_the_script_W_run_to_turn_the_model_week_on_T_on_and_said_on_stdout():
    ran = subprocess.run([sys.executable, set_up.__file__,
                          "--model-week", "on"],
                         capture_output=True, text=True, timeout=30)
    assert (ran.returncode, ran.stderr) == (0, "")
    assert ran.stdout.startswith("model week: on. ")
    assert options.is_on(options.MODEL_WEEK)
