"""Tests for panel.atomic_file: what a swap leaves behind, done or failed."""

import os
import stat

import pytest

from panel import atomic_file


def G_no_file_yet_W_swap_in_T_the_file_holds_the_text_under_the_mode(tmp_path):
    path = str(tmp_path / "note")
    atomic_file.swap_in(path, "new", 0o640)
    assert atomic_file.holds(path, "new")
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o640


def G_a_file_holding_something_else_W_swap_in_T_only_the_new_text_is_left(
        tmp_path):
    path = tmp_path / "note"
    path.write_text("old, and longer than what replaces it")
    atomic_file.swap_in(str(path), "new", 0o644)
    assert path.read_text() == "new"
    assert os.listdir(str(tmp_path)) == ["note"]


def G_a_target_that_is_a_directory_W_swap_in_T_raised_and_no_scratch_left(
        tmp_path):
    (tmp_path / "note").mkdir()
    with pytest.raises(OSError):
        atomic_file.swap_in(str(tmp_path / "note"), "new", 0o644)
    assert os.listdir(str(tmp_path)) == ["note"]


def G_no_file_W_holds_T_false(tmp_path):
    assert not atomic_file.holds(str(tmp_path / "gone"), "")


def G_a_file_that_is_not_text_W_holds_T_false(tmp_path):
    (tmp_path / "note").write_bytes(b"\xff\xfe\xfd")
    assert not atomic_file.holds(str(tmp_path / "note"), "new")
