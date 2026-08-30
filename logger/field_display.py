"""How one value is shown beside another: boxed, cut, separated, or absent.

The rules three renderers apply to the same values — log_format.py, which
chose them, session_panel_format.py, which re-declared the name cut and the
pair separator with a comment saying they were log_format's, and
file_read_tail.py, which copied the field separator and the null filler.

What a particular column does with a value is still each renderer's own call.
What is here is the shape a value takes once that call is made.
"""

# Between two fields, and inside a field between two renderings of one thing —
# an id and its name, or a model and the effort it ran at. The pair separator
# has no spaces around it, so the pair reads as one field against the spaced
# `|` between fields.
FIELD_SEPARATOR = " | "
PAIR_SEPARATOR = "/"

# What stands in for a value the table holds as NULL, wherever a null is a
# legitimate answer rather than an error: a root agent's parent, a model or
# effort no caller spoke about, a name that does not exist, a read nothing
# measured. One word everywhere, so a gap reads the same in all three
# renderings.
MISSING_VALUE = "null"

# How much of a name prints. Both names are written by people or by a model — a
# session title is a sentence and an agent name is up to 64 characters — and
# the id line is the width the whole entry sits in, so a name is cut rather
# than allowed to set that width. The front survives, because that is the part
# that tells two sessions apart.
NAME_LIMIT = 20
_NAME_ELLIPSIS = "…"


def last4(id_str):
    """The last four characters of an id, so every id box is the same width.

    The last four rather than the first: a generator's ids typically share a
    prefix, so the tail is the part that still tells two of them apart at a
    glance.
    """
    return id_str[-4:]


def cut_name(name):
    """A name at most NAME_LIMIT characters, ellipsis included.

    Cut from the end for the same reason a message is: the front of a session
    title or an agent name is the part that tells it apart from the next one.
    A single character ellipsis, rather than the message's three dots, because
    the budget here is a fifth of the size and three of it would be spent
    saying that something was cut.
    """
    if len(name) <= NAME_LIMIT:
        return name
    return name[:NAME_LIMIT - len(_NAME_ELLIPSIS)] + _NAME_ELLIPSIS
