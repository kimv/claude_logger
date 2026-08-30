"""What one file_reads row prints as on file_read_tail.py's stdout.

Seven fields joined by " | " and nothing else: no colour, no banner, no indent,
nothing that has to be stripped before the output goes into a spreadsheet or
through `cut`. A log entry is three lines with colours because a log is read
for its shape; a read is a row of values because it is read for its numbers.

    <read at> | <session id> | <agent id> | <tool> | <file>
              | <sonnet tokens> | <opus tokens>

**COLUMNS is a published CLI contract.** The docstring above and every reader
piping `cut -d'|' -f5` agree that the fifth field is the file path, and until
this module existed that order was a tuple literal inside a join with nothing
asserting the two matched. Reordering or inserting a column breaks a command
line somebody already wrote, so it is a change to make on purpose, with the
prose above, FILE_PATH_FIELD and file_read_format_test.py all moving together.

The row id is not among the fields — it is the tail's cursor, not a fact about
the read. The session id prints in full rather than boxed to four characters
the way an agent id is on a log line, because the whole id is what the script
takes back as its argument.
"""

from field_display import FIELD_SEPARATOR, MISSING_VALUE

# The seven, in the order they print. Names on file_read_store.Entry, so the
# order is declared once here rather than implied by a tuple of attribute
# reads.
COLUMNS = ("read_at", "session_id", "agent_id", "tool_name", "file_path",
           "sonnet_tokens", "opus_tokens")

# Which field the docstring above promises the file path is, counting from one
# the way `cut -f` does. Written down so a test can hold the prose and the
# order to each other.
FILE_PATH_FIELD = 5


def format_entry(entry):
    """One row as its values, separated by " | ", in COLUMNS order.

    Every field goes through the same NULL filler, including the two token
    counts: a read that could not be measured prints `null` rather than a zero
    that would sum into a total as though it had cost nothing.
    """
    return FIELD_SEPARATOR.join(
        _value(getattr(entry, column)) for column in COLUMNS)


def _value(field):
    return MISSING_VALUE if field is None else str(field)
