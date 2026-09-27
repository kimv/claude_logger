"""Tests for panel.private_folder: the mode of a directory it makes, the mode
one already there keeps, and what it refuses to make a directory of."""

import concurrent.futures
import os

import pytest

from panel import private_folder

_PERMISSIONS = 0o777
_OWNER_ALONE = 0o700


def _mode(path):
    return os.stat(str(path)).st_mode & _PERMISSIONS


def G_the_mode_W_read_T_it_lets_the_owner_in_and_nobody_else():
    assert private_folder.MODE == _OWNER_ALONE


@pytest.mark.parametrize("umask", (0o000, 0o002, 0o022, 0o027, 0o077))
def G_any_umask_W_make_T_the_directory_is_its_owners_alone(umask, tmp_path):
    previous = os.umask(umask)
    try:
        private_folder.make(str(tmp_path / "folder"))
    finally:
        os.umask(previous)
    assert _mode(tmp_path / "folder") == _OWNER_ALONE


def G_three_directories_missing_W_make_T_each_is_its_owners_alone(
        tmp_path, umask_taking_nothing):
    private_folder.make(str(tmp_path / "a" / "b" / "c"))
    assert [_mode(tmp_path / "a"), _mode(tmp_path / "a" / "b"),
            _mode(tmp_path / "a" / "b" / "c")] == [_OWNER_ALONE] * 3


@pytest.mark.parametrize("mode", (0o755, 0o775, 0o750, 0o777))
def G_a_directory_already_there_W_make_T_its_mode_and_what_it_holds_are_left(
        mode, tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    (folder / "kept").write_text("kept")
    os.chmod(str(folder), mode)
    private_folder.make(str(folder))
    assert _mode(folder) == mode
    assert os.listdir(str(folder)) == ["kept"]


def G_a_wider_directory_above_W_make_T_it_is_left_and_the_new_one_private(
        tmp_path, umask_taking_nothing):
    above = tmp_path / "above"
    above.mkdir()
    os.chmod(str(above), 0o755)
    private_folder.make(str(above / "new"))
    assert (_mode(above), _mode(above / "new")) == (0o755, _OWNER_ALONE)


def G_a_file_where_the_directory_goes_W_make_T_refused_and_the_file_kept(
        tmp_path):
    (tmp_path / "taken").write_text("theirs")
    with pytest.raises(FileExistsError):
        private_folder.make(str(tmp_path / "taken"))
    assert (tmp_path / "taken").read_text() == "theirs"


def G_a_file_above_the_directory_W_make_T_refused_and_the_file_kept(tmp_path):
    (tmp_path / "taken").write_text("theirs")
    with pytest.raises(FileExistsError):
        private_folder.make(str(tmp_path / "taken" / "below"))
    assert (tmp_path / "taken").read_text() == "theirs"


def G_a_link_to_a_directory_W_make_T_the_link_and_the_directory_are_left(
        tmp_path, umask_taking_nothing):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    os.chmod(str(elsewhere), 0o755)
    os.symlink(str(elsewhere), str(tmp_path / "folder"))
    private_folder.make(str(tmp_path / "folder" / "db"))
    assert os.path.islink(str(tmp_path / "folder"))
    assert (_mode(elsewhere), _mode(elsewhere / "db")) == (
        0o755, _OWNER_ALONE)


def G_a_link_to_nothing_W_make_T_refused_and_nothing_made_through_it(
        tmp_path):
    os.symlink(str(tmp_path / "gone"), str(tmp_path / "folder"))
    with pytest.raises(FileExistsError):
        private_folder.make(str(tmp_path / "folder"))
    assert not os.path.lexists(str(tmp_path / "gone"))


def G_a_relative_path_W_make_T_made_under_the_working_directory(
        tmp_path, monkeypatch, umask_taking_nothing):
    monkeypatch.chdir(tmp_path)
    private_folder.make(os.path.join("a", "b"))
    assert (_mode(tmp_path / "a"), _mode(tmp_path / "a" / "b")) == (
        _OWNER_ALONE, _OWNER_ALONE)


def G_no_directory_named_W_make_T_nothing_is_made(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    private_folder.make("")
    assert os.listdir(str(tmp_path)) == []


def G_another_process_making_it_first_W_make_T_no_failure(
        tmp_path, monkeypatch):
    make_one = os.mkdir

    def beaten_to_it(path, mode):
        make_one(path, mode)
        raise FileExistsError(path)

    monkeypatch.setattr(private_folder.os, "mkdir", beaten_to_it)
    private_folder.make(str(tmp_path / "a" / "b"))
    assert os.path.isdir(str(tmp_path / "a" / "b"))


def G_many_writers_at_once_W_make_T_none_fails_and_each_level_is_private(
        tmp_path, umask_taking_nothing):
    paths = [str(tmp_path / str(number) / "db")
             for number in range(20) for _ in range(8)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as writers:
        list(writers.map(private_folder.make, paths))
    made = set(paths) | {os.path.dirname(path) for path in paths}
    assert len(made) == 40
    assert {_mode(path) for path in made} == {_OWNER_ALONE}
