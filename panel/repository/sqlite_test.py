"""Tests for panel.repository.sqlite: create-on-fresh-file, total reads, WAL."""

from collections import namedtuple

import pytest

from panel.repository import schema
from panel.repository import sqlite

COLUMNS = (
    ("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
    ("at", "TEXT NOT NULL"),
    ("kind", "TEXT"),
)

SCHEMA = schema.TableSchema(
    "things", COLUMNS, index=("things_by_kind", "kind"))


class _BuiltOnce(schema.TableSchema):
    """A schema whose creation statements refuse to be asked for again."""

    @property
    def create_table(self):
        raise AssertionError("schema built a second time")


def _rows(db_path):
    connection = sqlite.read_connection(str(db_path))
    try:
        return sqlite.run_read(
            connection, "SELECT at, kind FROM things", (), list, None)
    finally:
        connection.close()


def G_fresh_file_W_insert_T_table_index_and_row_created(tmp_path):
    db = tmp_path / "panel.db"
    assert sqlite.insert(str(db), SCHEMA, ("t1", "event")) is True
    connection = sqlite.read_connection(str(db))
    names = sqlite.run_read(
        connection,
        "SELECT name FROM sqlite_master WHERE name IN (?, ?)",
        ("things", "things_by_kind"),
        lambda rows: {row[0] for row in rows}, set())
    connection.close()
    assert names == {"things", "things_by_kind"}
    assert _rows(db) == [("t1", "event")]


def G_existing_table_W_second_insert_T_creation_never_consulted(tmp_path):
    db = tmp_path / "panel.db"
    sqlite.insert(str(db), SCHEMA, ("t1", "event"))
    guarded = _BuiltOnce("things", COLUMNS, index=("things_by_kind", "kind"))
    assert sqlite.insert(str(db), guarded, ("t2", "event")) is True
    assert len(_rows(db)) == 2


def G_directory_as_db_path_W_insert_T_false(tmp_path):
    assert sqlite.insert(str(tmp_path), SCHEMA, ("t1", "event")) is False


def G_locked_database_W_insert_T_false_and_no_row(tmp_path, monkeypatch):
    monkeypatch.setattr(sqlite, "BUSY_TIMEOUT_SECONDS", 0.05)
    db = tmp_path / "panel.db"
    sqlite.insert(str(db), SCHEMA, ("t1", "event"))
    blocker = sqlite.connect_for_writing(str(db))
    blocker.execute("BEGIN EXCLUSIVE")
    try:
        assert sqlite.insert(str(db), SCHEMA, ("t2", "event")) is False
    finally:
        blocker.rollback()
        blocker.close()
    assert len(_rows(db)) == 1


def G_unbuildable_schema_W_insert_on_fresh_file_T_false(tmp_path):
    broken = schema.TableSchema("no such table", COLUMNS)
    db = tmp_path / "panel.db"
    assert sqlite.insert(str(db), broken, ("t1", "event")) is False


def G_existing_table_W_wrong_arity_values_T_false(tmp_path):
    db = tmp_path / "panel.db"
    sqlite.insert(str(db), SCHEMA, ("t1", "event"))
    assert sqlite.insert(str(db), SCHEMA, ("only-one",)) is False
    assert len(_rows(db)) == 1


def G_missing_file_W_read_connection_T_none_and_file_not_created(tmp_path):
    db = tmp_path / "absent.db"
    assert sqlite.read_connection(str(db)) is None
    assert not db.exists()


def G_open_database_W_run_read_of_bad_sql_T_fallback(tmp_path):
    db = tmp_path / "panel.db"
    sqlite.insert(str(db), SCHEMA, ("t1", "event"))
    connection = sqlite.read_connection(str(db))
    result = sqlite.run_read(
        connection, "SELECT nope FROM missing", (), list, "fallback")
    connection.close()
    assert result == "fallback"


def G_successful_query_W_drifted_extract_shape_T_error_reaches_caller(tmp_path):
    db = tmp_path / "panel.db"
    sqlite.insert(str(db), SCHEMA, ("t1", "event"))
    connection = sqlite.read_connection(str(db))
    Drifted = namedtuple("Drifted", "at kind extra")
    try:
        with pytest.raises(TypeError):
            sqlite.run_read(
                connection, "SELECT at, kind FROM things", (),
                lambda rows: [Drifted(*row) for row in rows], [])
    finally:
        connection.close()


def G_read_only_connection_W_insert_statement_T_refused_and_nothing_written(tmp_path):
    db = tmp_path / "panel.db"
    sqlite.insert(str(db), SCHEMA, ("t1", "event"))
    connection = sqlite.read_connection(str(db))
    result = sqlite.run_read(
        connection, "INSERT INTO things (at, kind) VALUES ('t2', 'e')", (),
        lambda rows: "written", "refused")
    connection.close()
    assert result == "refused"
    assert len(_rows(db)) == 1


def G_path_with_uri_characters_W_insert_then_read_T_row_comes_back(tmp_path):
    db = tmp_path / "odd%20dir?q#f" / "panel.db"
    assert sqlite.insert(str(db), SCHEMA, ("t1", "event")) is True
    assert _rows(db) == [("t1", "event")]


def G_fresh_database_W_writer_connects_T_wal_mode(tmp_path):
    connection = sqlite.connect_for_writing(str(tmp_path / "panel.db"))
    try:
        mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
    finally:
        connection.close()
    assert str(mode).lower() == "wal"


def G_wal_database_W_second_writer_T_wal_survives_without_second_switch(tmp_path):
    db = str(tmp_path / "panel.db")
    sqlite.connect_for_writing(db).close()
    second = sqlite.connect_for_writing(db)
    statements = []
    second.set_trace_callback(statements.append)
    sqlite._enable_wal(second)
    mode = second.execute("PRAGMA journal_mode").fetchone()[0]
    second.close()
    assert str(mode).lower() == "wal"
    assert statements
    assert all("journal_mode=WAL" not in statement for statement in statements)


def G_a_row_written_mid_tick_W_a_held_snapshot_reads_again_T_it_still_sees_the_first_moment(
        tmp_path):
    db_path = str(tmp_path / "panel.db")
    assert sqlite.insert(db_path, SCHEMA, ("t1", "event"))
    connection = sqlite.read_connection(db_path)
    sqlite.hold_snapshot(connection)
    before = connection.execute("SELECT COUNT(*) FROM things").fetchone()[0]
    assert sqlite.insert(db_path, SCHEMA, ("t2", "event"))
    after = connection.execute("SELECT COUNT(*) FROM things").fetchone()[0]
    connection.close()
    assert (before, after) == (1, 1)


def G_no_connection_W_a_snapshot_is_held_T_nothing_raises():
    sqlite.hold_snapshot(None)
