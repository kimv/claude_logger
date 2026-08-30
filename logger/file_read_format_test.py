"""Tests for file_read_format: the seven-column contract file_read_tail prints.

Naming: G_<premise>_W_<action>_T_<assert>.

The column order is a published CLI contract — a reader pipes `cut -d'|' -f5`
for the file path — and until this file existed nothing held the order, the
module docstring promising it, and the row shape to each other. That is what
these assert; what the tail does with a formatted row belongs to the tail.
"""

import file_read_format
import file_read_store
from field_display import FIELD_SEPARATOR

READ_AT = "2026-08-23T14:07:03.482516"


def entry(**fields):
    """One file_reads row, with every column filled unless a test empties it."""
    values = dict(id=1, read_at=READ_AT, session_id="aaaa1111",
                  agent_id="bbbb2222", parent_agent_id=None, tool_name="Read",
                  file_path="notes/TODO.md", sonnet_tokens=120,
                  opus_tokens=150, read_range=None)
    values.update(fields)
    return file_read_store.Entry(**values)


def fields_of(row):
    return file_read_format.format_entry(row).split(FIELD_SEPARATOR)


def G_the_declared_column_order_W_it_is_counted_T_it_is_the_seven_the_docstring_names():
    # then
    assert len(file_read_format.COLUMNS) == 7


def G_the_docstring_promising_the_fifth_field_W_it_is_checked_against_the_order_T_the_fifth_is_the_file_path():
    # when
    fifth = file_read_format.COLUMNS[file_read_format.FILE_PATH_FIELD - 1]

    # then the prose, FILE_PATH_FIELD and COLUMNS agree, which is the contract
    assert fifth == "file_path"


def G_every_declared_column_W_it_is_looked_for_on_a_row_T_the_row_carries_it():
    # then a column renamed on Entry breaks here rather than at a reader's pipe
    assert set(file_read_format.COLUMNS) <= set(file_read_store.Entry._fields)


def G_a_fully_measured_read_W_it_is_formatted_T_its_values_print_in_the_declared_order():
    # when
    fields = fields_of(entry())

    # then
    assert fields == [READ_AT, "aaaa1111", "bbbb2222", "Read",
                      "notes/TODO.md", "120", "150"]


def G_a_formatted_read_W_the_fifth_field_is_taken_T_it_is_the_path_that_was_read():
    # when
    fields = fields_of(entry(file_path="logger/log_store.py"))

    # then this is what `cut -d'|' -f5` gets
    assert fields[file_read_format.FILE_PATH_FIELD - 1] == "logger/log_store.py"


def G_a_read_nothing_measured_W_it_is_formatted_T_both_counts_print_null_and_not_a_zero():
    # when
    fields = fields_of(entry(sonnet_tokens=None, opus_tokens=None))

    # then a zero would sum into a total as though the read had cost nothing
    assert fields[-2:] == ["null", "null"]


def G_the_row_id_W_a_row_is_formatted_T_it_is_not_one_of_the_columns():
    # then it is the tail's cursor, not a fact about the read
    assert "id" not in file_read_format.COLUMNS
    assert fields_of(entry(id=4242))[0] == READ_AT
