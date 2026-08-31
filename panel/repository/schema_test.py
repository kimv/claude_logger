"""Tests for panel.repository.schema: one declaration, every statement."""

from panel.repository import schema

COLUMNS = (
    ("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
    ("at", "TEXT NOT NULL"),
    ("kind", "TEXT"),
)


def _indexed():
    return schema.TableSchema(
        "things", COLUMNS, index=("things_by_kind", "kind"))


def G_declared_columns_W_names_T_writable_columns_in_declared_order():
    assert _indexed().names == ("at", "kind")


def G_row_class_W_built_from_kwargs_T_values_land_in_their_fields():
    Row = _indexed().row("Row")
    row = Row(at="2026-08-31T00:00:00+00:00", kind="event")
    assert row.at == "2026-08-31T00:00:00+00:00"
    assert row.kind == "event"


def G_row_class_W_built_from_values_dict_T_same_record_as_kwargs():
    Row = _indexed().row("Row")
    assert Row(**{"at": "t", "kind": "k"}) == Row(at="t", kind="k")


def G_row_class_W_built_with_no_arguments_T_every_field_none():
    Row = _indexed().row("Row")
    assert Row() == Row(at=None, kind=None)


def G_row_class_W_with_key_T_key_field_first():
    Entry = _indexed().row("Entry", with_key=True)
    assert Entry._fields == ("id", "at", "kind")


def G_schema_W_selection_T_key_then_writable_columns():
    assert _indexed().selection == "id, at, kind"


def G_schema_W_insert_T_columns_named_with_one_placeholder_each():
    assert _indexed().insert == "INSERT INTO things (at, kind) VALUES (?, ?)"


def G_schema_W_create_table_T_if_not_exists_with_declared_types():
    statement = _indexed().create_table
    assert statement.startswith("CREATE TABLE IF NOT EXISTS things")
    assert "id INTEGER PRIMARY KEY AUTOINCREMENT" in statement
    assert "at TEXT NOT NULL" in statement


def G_indexed_schema_W_create_index_T_if_not_exists():
    assert _indexed().create_index == (
        "CREATE INDEX IF NOT EXISTS things_by_kind ON things(kind)")


def G_unindexed_schema_W_create_index_T_none():
    assert schema.TableSchema("things", COLUMNS).create_index is None
