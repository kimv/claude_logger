"""Tests for panel.repository.schema_version: the file name each version
writes, and the record that holds VERSION to the tables as they are declared.

RECORDED is the shape every table had under each version. A version's tables
never change shape once a release wrote them, and a table that is new joins
the version it arrived under; per
notes/features/telemetry/adrs/versionInFileName.md.
"""

import ast
import importlib
import os
import pkgutil

import pytest

from panel import config, repository
from panel.repository import schema_version, sqlite
from panel.repository.schema import TableSchema

RECORDED = {
    1: {
        "compactions": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "agent_id TEXT NOT NULL",
            "boundary_uuid TEXT NOT NULL UNIQUE",
            "context_before INTEGER",
            "context_after INTEGER",
            "index compactions_by_session on session_id"),
        "events": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "session_name TEXT",
            "agent_id TEXT NOT NULL",
            "agent_name TEXT",
            "parent_agent_id TEXT",
            "model TEXT",
            "effort TEXT",
            "skill TEXT",
            "context_tokens INTEGER",
            "start_source TEXT",
            "index events_by_session on session_id"),
        "file_reads": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "agent_id TEXT NOT NULL",
            "parent_agent_id TEXT",
            "tool_name TEXT",
            "file_path TEXT",
            "chars INTEGER",
            "read_range TEXT",
            "estimate_of TEXT",
            "index file_reads_by_session on session_id"),
        "usage_limits": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT",
            "limit_window TEXT NOT NULL",
            "used_percentage REAL NOT NULL",
            "resets_at INTEGER NOT NULL",
            "index usage_limits_by_reset on resets_at"),
    },
    2: {
        "compactions": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "agent_id TEXT NOT NULL",
            "boundary_uuid TEXT NOT NULL UNIQUE",
            "context_before INTEGER",
            "context_after INTEGER",
            "index compactions_by_session on session_id"),
        "events": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "session_name TEXT",
            "agent_id TEXT NOT NULL",
            "agent_name TEXT",
            "parent_agent_id TEXT",
            "model TEXT",
            "effort TEXT",
            "skill TEXT",
            "context_tokens INTEGER",
            "start_source TEXT",
            "index events_by_session on session_id"),
        "file_reads": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "agent_id TEXT NOT NULL",
            "parent_agent_id TEXT",
            "tool_name TEXT",
            "file_path TEXT",
            "chars INTEGER",
            "read_range TEXT",
            "estimate_of TEXT",
            "index file_reads_by_session on session_id"),
        "usage_limits": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT",
            "limit_window TEXT NOT NULL",
            "used_percentage REAL NOT NULL",
            "resets_at INTEGER NOT NULL",
            "asked INTEGER NOT NULL",
            "index usage_limits_by_reset on resets_at"),
    },
    3: {
        "compactions": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "agent_id TEXT NOT NULL",
            "boundary_uuid TEXT NOT NULL UNIQUE",
            "context_before INTEGER",
            "context_after INTEGER",
            "index compactions_by_session on session_id"),
        "events": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "session_name TEXT",
            "agent_id TEXT NOT NULL",
            "agent_name TEXT",
            "parent_agent_id TEXT",
            "model TEXT",
            "effort TEXT",
            "skill TEXT",
            "context_tokens INTEGER",
            "start_source TEXT",
            "project TEXT",
            "index events_by_session on session_id"),
        "file_reads": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT NOT NULL",
            "agent_id TEXT NOT NULL",
            "parent_agent_id TEXT",
            "tool_name TEXT",
            "file_path TEXT",
            "chars INTEGER",
            "read_range TEXT",
            "estimate_of TEXT",
            "index file_reads_by_session on session_id"),
        "usage_limits": (
            "id INTEGER PRIMARY KEY AUTOINCREMENT",
            "at TEXT NOT NULL",
            "session_id TEXT",
            "limit_window TEXT NOT NULL",
            "used_percentage REAL NOT NULL",
            "resets_at INTEGER NOT NULL",
            "asked INTEGER NOT NULL",
            "index usage_limits_by_reset on resets_at"),
    },
}

_UNRECORDED = (
    "`{table}` is declared and not recorded. Add its shape to "
    "RECORDED[{version}] in this file: a new table needs no new version, "
    "since its first insert builds it.")
_RESHAPED = (
    "`{table}` is declared in another shape than version {version} recorded. "
    "A database that version already wrote keeps the old shape and refuses "
    "every insert without a word, so raise VERSION in "
    "panel/repository/schema_version.py and record every table under the new "
    "number, leaving RECORDED[{version}] as it is.")

_COLUMNS = (("id", "INTEGER PRIMARY KEY AUTOINCREMENT"), ("kind", "TEXT"))
_THINGS = TableSchema("things", _COLUMNS)
_THINGS_WITH_A_SIZE = TableSchema("things", _COLUMNS + (("size", "INTEGER"),))


def _declared():
    """{table: its schema} for every table a module of panel/repository
    declares, so a repository added later is held to the record too."""
    names = [info.name for info in pkgutil.iter_modules(repository.__path__)
             if not info.name.endswith("_test")]
    modules = [importlib.import_module("{}.{}".format(repository.__name__,
                                                      name))
               for name in names]
    return {value.table: value
            for module in modules for value in vars(module).values()
            if isinstance(value, TableSchema)}


def _shape(schema):
    """What a database built from `schema` holds, a line per column and one
    for the index, spelled one way whatever the declaration's spacing and
    case."""
    lines = tuple("{} {}".format(column.name,
                                 " ".join(column.type.split()).upper())
                  for column in schema.columns)
    if schema.index is None:
        return lines
    return lines + ("index {} on {}".format(*schema.index),)


def _rows(db_path, table):
    connection = sqlite.read_connection(db_path)
    try:
        return connection.execute("SELECT * FROM {}".format(table)).fetchall()
    finally:
        connection.close()


def _at_the_next_version(monkeypatch, tmp_path):
    """The database a release one version on writes, beside the one this
    version wrote a row of `things` to; returns (this one, the next)."""
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    written = config.db_path()
    assert sqlite.insert(written, _THINGS, ("event",))
    monkeypatch.setattr(schema_version, "VERSION", schema_version.VERSION + 1)
    return written, config.db_path()


def G_the_module_W_parsed_T_it_imports_nothing():
    with open(schema_version.__file__, encoding="utf-8") as handle:
        parsed = ast.parse(handle.read())
    assert not [node for node in ast.walk(parsed)
                if isinstance(node, (ast.Import, ast.ImportFrom))]


def G_a_table_already_written_W_a_column_more_is_inserted_T_refused(tmp_path):
    db_path = str(tmp_path / "panel.db")
    assert sqlite.insert(db_path, _THINGS, ("event",))
    assert not sqlite.insert(db_path, _THINGS_WITH_A_SIZE, ("event", 3))
    assert _rows(db_path, "things") == [(1, "event")]


def G_a_version_on_W_the_column_more_is_inserted_T_a_file_of_its_own_holds_it(
        monkeypatch, tmp_path):
    written, following = _at_the_next_version(monkeypatch, tmp_path)
    assert sqlite.insert(following, _THINGS_WITH_A_SIZE, ("event", 3))
    assert os.path.dirname(following) == os.path.dirname(written)
    assert _rows(following, "things") == [(1, "event", 3)]


def G_a_version_on_W_it_writes_T_the_database_before_it_is_as_it_was(
        monkeypatch, tmp_path):
    written, following = _at_the_next_version(monkeypatch, tmp_path)
    with open(written, "rb") as handle:
        before = handle.read()
    assert sqlite.insert(following, _THINGS_WITH_A_SIZE, ("event", 3))
    with open(written, "rb") as handle:
        assert handle.read() == before
    assert _rows(written, "things") == [(1, "event")]


def G_the_first_version_W_file_name_T_the_name_from_before_versions():
    assert schema_version.file_name(1) == "panel.db"


@pytest.mark.parametrize("version, name", (
    (2, "panel-v2.db"), (10, "panel-v10.db"), (137, "panel-v137.db")))
def G_a_later_version_W_file_name_T_the_name_states_its_number(version, name):
    assert schema_version.file_name(version) == name


@pytest.mark.parametrize("version", (1, 2, 9, 10, 11, 100))
def G_a_version_W_its_file_name_is_read_back_T_that_version(version):
    assert schema_version.version_of(
        schema_version.file_name(version)) == version


@pytest.mark.parametrize("name", (
    "", "panel", "panel.db-wal", "panel.db-shm", "panel-v2.db-wal",
    "panel-v.db", "panel-v0.db", "panel-v1.db", "panel-v02.db",
    "panel-v-2.db", "panel-v2x.db", "panel-v².db", "panel-v2.0.db",
    "Panel.db", "xpanel.db", "panel-v2.database", "session-abc.html"))
def G_a_name_no_version_writes_W_version_of_T_none(name):
    assert schema_version.version_of(name) is None


def G_the_version_W_read_T_a_whole_number_from_one_up():
    assert isinstance(schema_version.VERSION, int)
    assert schema_version.VERSION >= 1


def G_the_record_W_read_T_the_version_is_the_last_one_recorded():
    assert max(RECORDED) == schema_version.VERSION


def G_the_repositories_W_searched_T_the_four_tables_are_among_those_declared():
    assert {"events", "file_reads", "usage_limits",
            "compactions"} <= set(_declared())


@pytest.mark.parametrize("table", sorted(_declared()))
def G_a_declared_table_W_held_to_the_record_T_the_shape_its_version_recorded(
        table):
    version = schema_version.VERSION
    recorded = RECORDED[version]
    assert table in recorded, _UNRECORDED.format(table=table, version=version)
    assert _shape(_declared()[table]) == recorded[table], _RESHAPED.format(
        table=table, version=version)


def G_a_declaration_W_shape_T_a_line_per_column_then_the_index():
    declared = TableSchema("things", _COLUMNS, index=("things_by_kind",
                                                      "kind"))
    assert _shape(declared) == ("id INTEGER PRIMARY KEY AUTOINCREMENT",
                                "kind TEXT",
                                "index things_by_kind on kind")


def G_a_declaration_spaced_and_cased_otherwise_W_shape_T_the_same_shape():
    loosely = (("id", "integer  primary key\n autoincrement"),
               ("kind", " text "))
    assert _shape(TableSchema("things", loosely)) == _shape(_THINGS)


@pytest.mark.parametrize("columns, index", (
    (_COLUMNS + (("size", "INTEGER"),), None),
    (_COLUMNS[:1], None),
    ((_COLUMNS[0], ("sort", "TEXT")), None),
    ((_COLUMNS[0], ("kind", "TEXT NOT NULL")), None),
    (_COLUMNS[::-1], None),
    (_COLUMNS, ("things_by_kind", "kind"))))
def G_a_declaration_changed_W_shape_T_another_shape(columns, index):
    assert _shape(TableSchema("things", columns, index=index)) != _shape(
        _THINGS)
