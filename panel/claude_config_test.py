"""Tests for panel.claude_config: which directory a Claude Code file is in."""

import os

from panel import claude_config


def G_no_override_W_path_T_the_file_in_dot_claude_under_home(monkeypatch,
                                                              tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv(claude_config.CONFIG_DIR_ENV, raising=False)
    assert claude_config.path("settings.json") == os.path.join(
        str(tmp_path), ".claude", "settings.json")


def G_the_override_set_W_path_T_the_file_in_that_directory(monkeypatch,
                                                            tmp_path):
    monkeypatch.setenv(claude_config.CONFIG_DIR_ENV, str(tmp_path / "other"))
    assert claude_config.path("settings.json") == str(
        tmp_path / "other" / "settings.json")


def G_an_empty_override_W_path_T_the_default_directory(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv(claude_config.CONFIG_DIR_ENV, "")
    assert claude_config.path("settings.json") == os.path.join(
        str(tmp_path), ".claude", "settings.json")
