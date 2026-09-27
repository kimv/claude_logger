"""Tests for panel.hook.launcher_install: what lands in the per-user folder,
and when it is left alone."""

import json
import os
import shutil
import stat

from panel import config, launcher
from panel.hook import launcher_install


def _pointer(folder):
    with open(os.path.join(folder, launcher.CODE_ROOT_FILE)) as handle:
        return handle.read()


def _launcher(folder):
    return os.path.join(folder, launcher.PANEL)


def _copy_released_as(tmp_path, version):
    root = tmp_path / "copy-{}".format(version)
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "claude-panel", "version": version}))
    return str(root)


def G_no_folder_yet_W_install_T_the_pointer_names_the_code_root(tmp_path):
    folder = str(tmp_path / "per_user")
    assert launcher_install.install(folder, "/some/copy")
    assert _pointer(folder) == "/some/copy\n"


def G_no_folder_yet_W_install_T_the_launcher_is_this_copy_s_and_runs(tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, "/some/copy")
    with open(launcher.__file__) as shipped, open(_launcher(folder)) as copied:
        assert copied.read() == shipped.read()
    assert os.stat(_launcher(folder)).st_mode & stat.S_IXUSR


def G_a_folder_pointing_elsewhere_W_install_T_the_pointer_moves(tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, "/an/older/copy")
    assert launcher_install.install(folder, "/a/newer/copy")
    assert _pointer(folder) == "/a/newer/copy\n"


def G_a_folder_pointing_at_an_earlier_release_W_install_T_the_pointer_moves(
        tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, _copy_released_as(tmp_path, "0.9.0"))
    later = _copy_released_as(tmp_path, "0.10.0")
    assert launcher_install.install(folder, later)
    assert _pointer(folder) == later + "\n"


def G_a_folder_pointing_at_a_later_release_W_install_T_it_is_left_alone(
        tmp_path):
    folder = str(tmp_path / "per_user")
    later = _copy_released_as(tmp_path, "0.10.0")
    launcher_install.install(folder, later)
    assert not launcher_install.install(
        folder, _copy_released_as(tmp_path, "0.9.0"))
    assert _pointer(folder) == later + "\n"


def G_a_later_release_that_has_gone_W_install_T_the_pointer_moves(tmp_path):
    folder = str(tmp_path / "per_user")
    later = _copy_released_as(tmp_path, "0.10.0")
    launcher_install.install(folder, later)
    shutil.rmtree(later)
    earlier = _copy_released_as(tmp_path, "0.9.0")
    assert launcher_install.install(folder, earlier)
    assert _pointer(folder) == earlier + "\n"


def G_a_launcher_from_another_version_W_install_T_it_is_replaced(tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, "/some/copy")
    with open(_launcher(folder), "w") as handle:
        handle.write("an older launcher")
    launcher_install.install(folder, "/some/copy")
    with open(launcher.__file__) as shipped, open(_launcher(folder)) as copied:
        assert copied.read() == shipped.read()


def G_a_folder_already_pointing_here_W_install_T_no_file_is_rewritten(
        tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, "/some/copy")
    before = sorted((name, os.stat(os.path.join(folder, name)).st_ino)
                    for name in os.listdir(folder))
    assert launcher_install.install(folder, "/some/copy")
    assert sorted((name, os.stat(os.path.join(folder, name)).st_ino)
                  for name in os.listdir(folder)) == before


def G_no_folder_named_W_install_T_the_per_user_folder_is_written():
    assert launcher_install.install(code_root="/some/copy")
    assert _pointer(config.home_path()) == "/some/copy\n"


def G_a_folder_that_cannot_be_made_W_install_T_false_and_nothing_raised(
        tmp_path):
    (tmp_path / "a_file").write_text("")
    assert not launcher_install.install(
        str(tmp_path / "a_file" / "per_user"), "/some/copy")


def G_no_folder_yet_W_install_T_the_launcher_lands_under_each_of_its_names(
        tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, "/some/copy")
    with open(launcher.__file__) as shipped:
        source = shipped.read()
    for name in (launcher.PANEL, launcher.STATUS_LINE):
        with open(os.path.join(folder, name)) as copied:
            assert copied.read() == source


def G_an_install_W_done_T_no_scratch_file_is_left_beside_the_three(tmp_path):
    folder = str(tmp_path / "per_user")
    launcher_install.install(folder, "/some/copy")
    assert sorted(os.listdir(folder)) == sorted(
        [launcher.CODE_ROOT_FILE, launcher.PANEL, launcher.STATUS_LINE])
