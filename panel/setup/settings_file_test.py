"""Tests for panel.setup.settings_file: what is read, what a write leaves in
the file, and the copy it leaves behind."""

import json
import os
import stat

import pytest

from panel.setup import settings_file

MOMENT = 1_790_504_100
STAMPED = "settings-20260927T101500Z.json"


def _settings(tmp_path, text):
    path = tmp_path / "claude" / "settings.json"
    path.parent.mkdir()
    path.write_text(text, encoding="utf-8")
    return path


def _write(path, settings, tmp_path):
    return settings_file.write(str(path), settings, str(tmp_path / "backups"),
                               now=lambda: MOMENT)


def G_a_home_directory_W_path_T_settings_json_in_its_dot_claude():
    assert settings_file.path() == os.path.join(
        os.path.expanduser("~"), ".claude", "settings.json")


def G_no_file_W_read_T_empty(tmp_path):
    assert settings_file.read(str(tmp_path / "settings.json")) == {}


def G_a_file_holding_an_object_W_read_T_that_object(tmp_path):
    path = _settings(tmp_path, '{"theme": "dark"}')
    assert settings_file.read(str(path)) == {"theme": "dark"}


@pytest.mark.parametrize("text", ("", "not json", "[]", '"words"', "3"))
def G_a_file_holding_no_object_W_read_T_value_error(tmp_path, text):
    with pytest.raises(ValueError):
        settings_file.read(str(_settings(tmp_path, text)))


def G_a_file_W_write_T_the_settings_land_and_what_it_held_is_copied(tmp_path):
    path = _settings(tmp_path, '{"theme": "dark"}')
    backup = _write(path, {"theme": "light"}, tmp_path)
    assert json.loads(path.read_text()) == {"theme": "light"}
    assert backup == str(tmp_path / "backups" / STAMPED)
    with open(backup) as handle:
        assert handle.read() == '{"theme": "dark"}'


def G_no_file_W_write_T_written_with_its_directory_and_no_copy_made(tmp_path):
    path = tmp_path / "claude" / "settings.json"
    assert _write(path, {"theme": "light"}, tmp_path) is None
    assert json.loads(path.read_text()) == {"theme": "light"}
    assert not (tmp_path / "backups").exists()


def G_two_writes_in_one_second_W_write_T_neither_copy_replaces_the_other(
        tmp_path):
    path = _settings(tmp_path, '{"write": 0}')
    first = _write(path, {"write": 1}, tmp_path)
    second = _write(path, {"write": 2}, tmp_path)
    assert first != second
    with open(first) as one, open(second) as two:
        assert (json.load(one), json.load(two)) == ({"write": 0},
                                                    {"write": 1})


def G_a_settings_file_that_is_a_link_W_write_T_its_target_is_rewritten(
        tmp_path):
    target = _settings(tmp_path, '{"theme": "dark"}')
    link = tmp_path / "settings.json"
    link.symlink_to(target)
    _write(link, {"theme": "light"}, tmp_path)
    assert link.is_symlink()
    assert json.loads(target.read_text()) == {"theme": "light"}


def G_a_file_only_its_owner_reads_W_write_T_it_stays_that_way(tmp_path):
    path = _settings(tmp_path, "{}")
    os.chmod(str(path), 0o600)
    _write(path, {"theme": "light"}, tmp_path)
    assert stat.S_IMODE(os.stat(str(path)).st_mode) == 0o600


def G_a_file_anyone_reads_W_write_T_only_its_owner_reads_the_copy(tmp_path):
    path = _settings(tmp_path, "{}")
    os.chmod(str(path), 0o644)
    backup = _write(path, {"theme": "light"}, tmp_path)
    assert stat.S_IMODE(os.stat(str(path)).st_mode) == 0o644
    assert stat.S_IMODE(os.stat(backup).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(os.path.dirname(backup)).st_mode) == 0o700


def G_settings_in_another_script_W_write_T_read_back_as_written(tmp_path):
    path = _settings(tmp_path, "{}")
    _write(path, {"name": "Zoë ✓"}, tmp_path)
    assert "Zoë ✓" in path.read_text(encoding="utf-8")
    assert settings_file.read(str(path)) == {"name": "Zoë ✓"}


def G_a_write_W_done_T_nothing_but_the_file_is_left_beside_it(tmp_path):
    path = _settings(tmp_path, "{}")
    _write(path, {"theme": "light"}, tmp_path)
    assert os.listdir(str(path.parent)) == ["settings.json"]
