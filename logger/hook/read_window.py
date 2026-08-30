"""How a partial read is named, in the words `file_reads.read_range` stores.

A call asks for part of a file in more than one way and two modules recognise
them: the Read tool states an `offset` and a `limit`, and a shell command
carries a count on a `head`, a range on a `sed`, or the fact that a grep prints
only what matched. Both halves were formatting the same phrases from their own
literals, so `lines 40-99` was written twice and `first 20 lines` twice, in two
files that had no reason to agree.

A ReadWindow is a string, and that string is exactly what the column stores.
Being one means nothing converts at a boundary: the resolver hands its answer
straight to the store, a test compares it to a literal, and the type is still
there to say where the phrase came from.

None is the whole file — the ordinary case, and the one the column is NULL for.
There is no empty ReadWindow, because a call that asked for everything did not
ask for a window badly, it asked for no window at all.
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
    def matching_lines(cls):
        """Whatever matched, which no line number names."""
        return cls("matching lines only")


def line_number(value):
    """`value` as a line number, or None when it is not one.

    A payload is JSON and a command line is text, so the same figure arrives as
    an int from one and a string from the other. Zero and below are dropped:
    neither names a line, and a `limit` of 0 is not a read of no lines.
    """
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None
