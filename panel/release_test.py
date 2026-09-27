"""Tests for panel.release: the number a copy of the code is released under."""

import json

from panel import release


def _copy_released_as(tmp_path, version):
    root = tmp_path / "copy-{}".format(version)
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "claude-panel", "version": version}))
    return str(root)


def G_a_copy_with_a_manifest_W_number_T_its_version_as_numbers(tmp_path):
    assert release.number(_copy_released_as(tmp_path, "1.20.3")) == (1, 20, 3)


def G_a_copy_with_no_manifest_W_number_T_empty(tmp_path):
    assert release.number(str(tmp_path)) == ()


def G_a_copy_that_has_gone_W_number_T_empty(tmp_path):
    assert release.number(str(tmp_path / "gone")) == ()


def G_a_manifest_naming_no_version_W_number_T_empty(tmp_path):
    root = _copy_released_as(tmp_path, "1.0.0")
    (tmp_path / "copy-1.0.0" / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "claude-panel"}))
    assert release.number(root) == ()


def G_a_version_that_is_not_numbers_W_number_T_empty(tmp_path):
    assert release.number(_copy_released_as(tmp_path, "1.0.0-beta")) == ()


def G_release_ten_and_release_nine_W_compared_T_ten_outranks_nine(tmp_path):
    assert release.number(_copy_released_as(tmp_path, "0.10.0")) > (
        release.number(_copy_released_as(tmp_path, "0.9.0")))


def G_a_numbered_release_W_compared_with_none_T_the_numbered_one_outranks(
        tmp_path):
    assert release.number(_copy_released_as(tmp_path, "0.0.1")) > (
        release.number(str(tmp_path)))
