"""Time formatting helpers for the logger package.

Month abbreviations are hardcoded rather than taken from strftime("%b")
because %b is locale dependent and would emit non-English names under a
different LC_TIME.
"""

from datetime import datetime

_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def _date_part(moment):
    """ddMMMYY, e.g. 23Aug26."""
    return "{:02d}{}{:02d}".format(
        moment.day,
        _MONTHS[moment.month - 1],
        moment.year % 100,
    )


def current_time_pretty(moment=None):
    """ddMMMYY-hh:mm:ss:ms, e.g. 23Aug26-14:07:03:482516."""
    moment = moment or datetime.now()
    return "{}-{:02d}:{:02d}:{:02d}:{:06d}".format(
        _date_part(moment),
        moment.hour,
        moment.minute,
        moment.second,
        moment.microsecond,
    )


def current_iso(moment=None):
    """ISO-8601 local time with microseconds, e.g. 2026-08-28T14:07:03.482516.

    What the log table stores. It sorts as text, round-trips through
    datetime.fromisoformat, and carries the same precision the printed format
    shows.
    """
    return (moment or datetime.now()).isoformat()


def _minute_part(moment):
    """ddMMMYY-hh:mm, e.g. 23Aug26-14:07."""
    return "{}-{:02d}:{:02d}".format(
        _date_part(moment), moment.hour, moment.minute)


def _formatted(logged_at, shape):
    """A stored ISO timestamp through `shape`, or as stored if it will not parse.

    An odd looking time is more use than a line that never appears, so a
    timestamp that will not parse is printed as it was stored rather than
    dropped.
    """
    try:
        return shape(datetime.fromisoformat(logged_at))
    except Exception:
        return logged_at


def format_time(logged_at):
    """A stored ISO timestamp as ddMMMYY-hh:mm:ss:ms.

    The table stores ISO because that sorts and parses; the log has always read
    in the project's own format, so it still does.
    """
    return _formatted(logged_at, current_time_pretty)


def format_time_short(logged_at):
    """A stored ISO timestamp as ddMMMYY-hh:mm, in 13 characters not 23.

    The panel footer budgets 13 for its clock and declines a skills field to
    keep them; format_time spends 23 and the clock is what falls off an 80
    column pane. Seconds and microseconds say nothing about the one question
    the footer's clock answers, which is whether the session has gone quiet.
    """
    return _formatted(logged_at, _minute_part)
