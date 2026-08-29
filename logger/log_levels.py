"""The four levels the tag column can hold, and how they rank against each other.

Every row carries a tag. Until now that tag was whatever a caller passed, with
`INFO` from logs.config standing in when nobody passed anything, and nothing
compared two of them. These four give it a scale:

    DEBUG   the log talking to itself — a file read, a search, anything the
            harness records because it can rather than because a person asked.
            Frequent enough to bury everything else, which is why log_tail can
            filter it out and log_format paints it apart.
    INFO    the default from logs.config, and what the shape of a session is
            made of: opened, spawned, finished, ended.
    WARN    something a person should look at, that did not stop the session —
            the guardrail refusing a command is what writes this today.
    ERROR   the session did not carry on. The guardrail stopping a session on a
            second failed check is what writes this; the level was here unused
            first, so that a caller with a real failure had one to reach for
            rather than inventing a spelling of its own.

The scale is severity, quietest first, and it is what `--level` filters on: a
level names the floor, so `--level warn` prints warnings and errors and drops
the rest. A tag outside these four is never ranked and never filtered away —
the log has held free-form tags since before this module existed, and hiding a
row because its tag is unrecognised would lose it silently.

The values are the stored spelling, in the tag column, uppercase. How short
they read in a printed line is log_format's call, the same way it is for every
other stored value: `DEBUG` prints as `D`.
"""

from enum import Enum


class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"


# Quietest first. The index into this is the rank, so the order here is the
# whole definition of the scale.
_ORDER = (LogLevel.DEBUG, LogLevel.INFO, LogLevel.WARN, LogLevel.ERROR)

# The stored spellings, in the same order, for a caller that needs to offer
# them — argparse choices, say — without reaching into the enum itself.
NAMES = tuple(level.value for level in _ORDER)

_RANKS = {level.value: index for index, level in enumerate(_ORDER)}


def rank(tag):
    """How severe this tag is, or None when it is not one of the four.

    Case is ignored, since a tag is compared rather than printed here and a
    caller typing `warn` on a command line means the same thing as `WARN`.
    """
    if not isinstance(tag, str):
        return None
    return _RANKS.get(tag.upper())


def at_least(tag, minimum):
    """Whether a row tagged `tag` clears a floor of `minimum`.

    True for anything this scale cannot rank — an unknown tag on the row, or no
    floor asked for at all. A filter is there to hide the noise it knows about,
    not to swallow a row nobody has classified.
    """
    tag_rank = rank(tag)
    minimum_rank = rank(minimum)
    if tag_rank is None or minimum_rank is None:
        return True
    return tag_rank >= minimum_rank
