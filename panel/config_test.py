"""Tests for panel.config: which folder the defaults sit in, and the env
overrides."""

import os

from panel import config
from panel.repository import schema_version

CURRENT = schema_version.file_name(schema_version.VERSION)


def _package_at(monkeypatch, tmp_path, keeps_db):
    package = tmp_path / "checkout" / "panel"
    package.mkdir(parents=True)
    if keeps_db:
        (package / "db").mkdir()
    monkeypatch.setattr(config, "_PACKAGE_DIR", str(package))
    monkeypatch.delenv(config.LOGS_ROOT_ENV, raising=False)
    monkeypatch.delenv(config.LINEAGE_ROOT_ENV, raising=False)
    return str(package)


def _home_at(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    return str(tmp_path / "home" / ".claude-panel")


def G_a_home_directory_W_home_path_T_the_claude_panel_folder_in_it(
        monkeypatch, tmp_path):
    home = _home_at(monkeypatch, tmp_path)
    assert config.home_path() == home


def G_a_package_keeping_a_db_W_db_path_T_the_current_file_in_that_db(
        monkeypatch, tmp_path):
    package = _package_at(monkeypatch, tmp_path, keeps_db=True)
    assert config.logs_root_path() == os.path.join(package, "db")
    assert config.db_path() == os.path.join(package, "db", CURRENT)


def G_a_later_schema_version_W_db_path_T_the_file_that_states_it(
        monkeypatch, tmp_path):
    package = _package_at(monkeypatch, tmp_path, keeps_db=True)
    later = schema_version.VERSION + 1
    monkeypatch.setattr(schema_version, "VERSION", later)
    assert config.logs_root_path() == os.path.join(package, "db")
    assert config.db_path() == os.path.join(
        package, "db", "panel-v{}.db".format(later))


def G_a_later_schema_version_W_lineage_root_path_T_where_it_was(
        monkeypatch, tmp_path):
    package = _package_at(monkeypatch, tmp_path, keeps_db=True)
    monkeypatch.setattr(schema_version, "VERSION", schema_version.VERSION + 1)
    assert config.lineage_root_path() == os.path.join(package, "lineage")


def G_a_package_keeping_a_db_W_lineage_root_path_T_lineage_beside_that_db(
        monkeypatch, tmp_path):
    package = _package_at(monkeypatch, tmp_path, keeps_db=True)
    assert config.lineage_root_path() == os.path.join(package, "lineage")


def G_a_package_keeping_no_db_W_db_path_T_the_current_file_per_user(
        monkeypatch, tmp_path):
    _package_at(monkeypatch, tmp_path, keeps_db=False)
    home = _home_at(monkeypatch, tmp_path)
    assert config.db_path() == os.path.join(home, "db", CURRENT)


def G_a_package_keeping_no_db_W_lineage_root_path_T_the_per_user_folder(
        monkeypatch, tmp_path):
    _package_at(monkeypatch, tmp_path, keeps_db=False)
    home = _home_at(monkeypatch, tmp_path)
    assert config.lineage_root_path() == os.path.join(home, "lineage")


def G_a_file_named_db_W_data_root_path_T_the_per_user_folder(
        monkeypatch, tmp_path):
    package = _package_at(monkeypatch, tmp_path, keeps_db=False)
    home = _home_at(monkeypatch, tmp_path)
    open(os.path.join(package, "db"), "w").close()
    assert config.data_root_path() == home


def G_logs_env_set_W_db_path_T_override_honoured(monkeypatch, tmp_path):
    _package_at(monkeypatch, tmp_path, keeps_db=True)
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert config.logs_root_path() == str(tmp_path)
    assert config.db_path() == str(tmp_path / CURRENT)


def G_lineage_env_set_W_lineage_root_path_T_override_honoured(
        monkeypatch, tmp_path):
    _package_at(monkeypatch, tmp_path, keeps_db=False)
    monkeypatch.setenv(config.LINEAGE_ROOT_ENV, str(tmp_path))
    assert config.lineage_root_path() == str(tmp_path)


def G_relative_override_W_logs_root_path_T_resolved_against_package(
        monkeypatch, tmp_path):
    package = _package_at(monkeypatch, tmp_path, keeps_db=False)
    monkeypatch.setenv(config.LOGS_ROOT_ENV, "./elsewhere")
    assert config.logs_root_path() == os.path.join(package, "elsewhere")
