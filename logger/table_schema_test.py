"""Tests for the one rule a declared table has to get right: the column order.

Naming: G_<premise>_W_<action>_T_<assert>.

These are here because the rule is a predicate over a declaration and nothing
else — [[e2eOverUnit]]'s own exception. Everything a table does with its schema
is exercised through a real database in sqlite_store_test.py; what is asserted
here is only that the four statements and the two records the declaration
generates name the same columns in the same order, since that agreement is what
replaced five hand-written lists.

`add_columns_missing_from` moved here from sqlite_store when the schema stopped
being a callback. It is the same assertion it always was: of the columns added
after the table was in the wild, only the absent ones are added again.
"""

from table_schema import TableSchema

SCHEMA = TableSchema(
    table="widgets",
    columns=(("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
             ("made_at", "TEXT NOT NULL"),
             ("colour", "TEXT"),
             ("weight", "INTEGER")),
    index=("widgets_by_colour", "colour"),
    later=("colour", "weight"))


def G_a_declared_table_W_its_insert_and_its_record_are_read_T_they_name_the_same_columns_in_order():
    # given the one agreement five hand-written lists used to have to keep

    # when
    row = SCHEMA.row("Widget")

    # then
    assert SCHEMA.insert == ("INSERT INTO widgets (made_at, colour, weight) "
                            "VALUES (?, ?, ?)")
    assert row._fields == ("made_at", "colour", "weight")
    assert tuple(row(made_at="now", colour="red", weight=2)) == (
        "now", "red", 2)


def G_a_declared_table_W_a_record_is_built_naming_nothing_T_every_field_is_none():
    # given - absent is stored rather than filled in, so a field defaults

    # when
    row = SCHEMA.row("Widget")()

    # then
    assert tuple(row) == (None, None, None)


def G_a_declared_table_W_the_key_is_asked_for_too_T_it_comes_first():
    # given the shape a row read back out of the table has

    # when
    entry = SCHEMA.row("Entry", with_key=True)

    # then
    assert entry._fields == ("id", "made_at", "colour", "weight")
    assert SCHEMA.selection == "id, made_at, colour, weight"


def G_a_declared_table_W_its_create_is_read_T_every_column_is_declared_with_its_type():
    # given

    # when
    statement = SCHEMA.create_table

    # then
    assert statement.startswith("CREATE TABLE IF NOT EXISTS widgets (")
    assert "id INTEGER PRIMARY KEY AUTOINCREMENT" in statement
    assert "made_at TEXT NOT NULL" in statement
    assert "weight INTEGER" in statement


def G_a_named_index_W_it_is_read_T_the_name_is_the_declared_one():
    # given - a table already indexed in the wild has to keep the index it has

    # when
    statement = SCHEMA.create_index

    # then
    assert statement == ("CREATE INDEX IF NOT EXISTS widgets_by_colour "
                         "ON widgets(colour)")


def G_a_table_wanting_no_index_W_it_is_read_T_there_is_no_statement():
    # given
    schema = TableSchema(table="plain",
                         columns=(("id", "INTEGER PRIMARY KEY"),
                                  ("name", "TEXT")))

    # when
    statement = schema.create_index

    # then
    assert statement is None


def G_a_table_holding_one_later_column_W_the_missing_ones_are_asked_for_T_only_the_absent_one_comes_back():
    # given a database made before `weight` existed
    present = {"id", "made_at", "colour"}

    # when
    statements = SCHEMA.add_columns_missing_from(present)

    # then
    assert statements == ["ALTER TABLE widgets ADD COLUMN weight INTEGER"]


def G_a_column_that_was_never_later_W_it_is_absent_T_no_alter_is_offered_for_it():
    # given - a column the table was created with is not a migration; a
    # database without it is one the CREATE will make, not one to ALTER
    present = {"id", "colour", "weight"}

    # when
    statements = SCHEMA.add_columns_missing_from(present)

    # then
    assert statements == []
