"""How a partial read is named, in the words `file_reads.read_range` stores.

A ReadWindow is exactly the stored phrase, so nothing converts at a boundary.
None is the whole file — there is no empty ReadWindow. Which call names which
window, and why a Read's comes off its response:
notes/features/telemetry/adrs/measureWhatReachedContext.md.
"""


class ReadWindow(str):
    """The part of a file one call asked for, as the row says it."""

    @classmethod
    def between(cls, first, last):
        """Lines `first` to `last`, both ends named."""
        return cls("lines {}-{}".format(first, last))

    @classmethod
    def at(cls, line):
        """One line, named alone."""
        return cls("line {}".format(line))

    @classmethod
    def onwards(cls, first):
        """From `first` to wherever the file ends."""
        return cls("from line {}".format(first))

    @classmethod
    def first_lines(cls, count):
        """The `count` lines at the top."""
        return cls("first {} lines".format(count))

    @classmethod
    def last_lines(cls, count):
        """The `count` lines at the bottom."""
        return cls("last {} lines".format(count))

    @classmethod
    def first_bytes(cls, count):
        """The `count` bytes at the top, which no line count names."""
        return cls("first {} bytes".format(count))

    @classmethod
    def last_bytes(cls, count):
        """The `count` bytes at the bottom."""
        return cls("last {} bytes".format(count))

    @classmethod
    def matching_lines(cls):
        """Whatever matched, which no line number names."""
        return cls("matching lines only")


def line_number(value):
    """`value` as a line number, or None when it is not one.

    The same figure arrives as an int from a JSON payload and a string from a
    command line. Zero and below name no line, so they are dropped.
    """
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None
