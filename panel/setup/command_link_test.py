"""Tests for panel.setup.command_link: when the `claude-panel` command is
linked, and what is never touched."""

import os

import pytest

from panel.setup import command_link


@pytest.fixture
def bin_dir(monkeypatch):
    directory = os.path.join(os.path.expanduser("~"), ".local", "bin")
    monkeypatch.setenv("PATH", os.pathsep.join(["/usr/bin", directory]))
    return directory


@pytest.fixture
def launcher_path(tmp_path):
    path = tmp_path / "panel.py"
    path.write_text("")
    return str(path)


def G_a_home_directory_W_path_T_claude_panel_in_its_local_bin(bin_dir):
    assert command_link.path() == os.path.join(bin_dir, "claude-panel")


def G_the_directory_on_the_path_W_link_T_the_command_links_to_the_launcher(
        bin_dir, launcher_path):
    assert command_link.link(launcher_path) == command_link.LINKED
    assert os.readlink(command_link.path()) == launcher_path


def G_the_directory_named_with_a_tilde_W_link_T_linked(monkeypatch,
                                                       launcher_path):
    monkeypatch.setenv("PATH", os.pathsep.join(["/usr/bin", "~/.local/bin"]))
    assert command_link.link(launcher_path) == command_link.LINKED


def G_the_directory_not_on_the_path_W_link_T_nothing_is_made(monkeypatch,
                                                              launcher_path):
    monkeypatch.setenv("PATH", "/usr/bin")
    assert command_link.link(launcher_path) == command_link.NOT_ON_PATH
    assert not os.path.lexists(os.path.dirname(command_link.path()))


def G_the_command_linked_already_W_link_T_linked_and_left_as_it_is(
        bin_dir, launcher_path):
    command_link.link(launcher_path)
    before = os.lstat(command_link.path()).st_ino
    assert command_link.link(launcher_path) == command_link.LINKED
    assert os.lstat(command_link.path()).st_ino == before


def G_a_file_under_the_name_W_link_T_taken_and_the_file_untouched(
        bin_dir, launcher_path):
    os.makedirs(bin_dir)
    with open(command_link.path(), "w") as handle:
        handle.write("someone else's")
    assert command_link.link(launcher_path) == command_link.TAKEN
    with open(command_link.path()) as handle:
        assert handle.read() == "someone else's"


def G_a_link_elsewhere_under_the_name_W_link_T_taken_and_left_pointing_there(
        bin_dir, launcher_path, tmp_path):
    os.makedirs(bin_dir)
    os.symlink(str(tmp_path / "elsewhere"), command_link.path())
    assert command_link.link(launcher_path) == command_link.TAKEN
    assert os.readlink(command_link.path()) == str(tmp_path / "elsewhere")


def G_the_command_linked_W_unlink_T_true_and_gone(bin_dir, launcher_path):
    command_link.link(launcher_path)
    assert command_link.unlink(launcher_path) is True
    assert not os.path.lexists(command_link.path())


def G_a_file_under_the_name_W_unlink_T_false_and_the_file_stays(
        bin_dir, launcher_path):
    os.makedirs(bin_dir)
    with open(command_link.path(), "w") as handle:
        handle.write("someone else's")
    assert command_link.unlink(launcher_path) is False
    assert os.path.isfile(command_link.path())


def G_no_command_W_unlink_T_false(bin_dir, launcher_path):
    assert command_link.unlink(launcher_path) is False
