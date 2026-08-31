"""Tests for panel.config: package-relative defaults and env overrides."""

import os

from panel import config

_PACKAGE_DIR = os.path.dirname(os.path.abspath(config.__file__))


def G_no_env_W_logs_root_path_T_package_db_dir(monkeypatch):
    monkeypatch.delenv(config.LOGS_ROOT_ENV, raising=False)
    assert config.logs_root_path() == os.path.join(_PACKAGE_DIR, "db")


def G_no_env_W_db_path_T_panel_db_in_package_db_dir(monkeypatch):
    monkeypatch.delenv(config.LOGS_ROOT_ENV, raising=False)
    expected = os.path.join(_PACKAGE_DIR, "db", "panel.db")
    assert config.db_path() == expected


def G_no_env_W_lineage_root_path_T_package_lineage_dir(monkeypatch):
    monkeypatch.delenv(config.LINEAGE_ROOT_ENV, raising=False)
    assert config.lineage_root_path() == os.path.join(_PACKAGE_DIR, "lineage")


def G_logs_env_set_W_db_path_T_override_honoured(monkeypatch, tmp_path):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert config.logs_root_path() == str(tmp_path)
    assert config.db_path() == str(tmp_path / "panel.db")


def G_lineage_env_set_W_lineage_root_path_T_override_honoured(
        monkeypatch, tmp_path):
    monkeypatch.setenv(config.LINEAGE_ROOT_ENV, str(tmp_path))
    assert config.lineage_root_path() == str(tmp_path)


def G_relative_override_W_logs_root_path_T_resolved_against_package(
        monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, "./elsewhere")
    assert config.logs_root_path() == os.path.join(_PACKAGE_DIR, "elsewhere")
