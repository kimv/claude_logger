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


def current_date_pretty(moment=None):
    """ddMMMYY, e.g. 23Aug26. Used for the daily log file name."""
    return _date_part(moment or datetime.now())


def current_iso(moment=None):
    """ISO-8601 local time with microseconds, e.g. 2026-08-28T14:07:03.482516.

    What the log table stores. It sorts as text, round-trips through
    datetime.fromisoformat, and carries the same precision the printed format
    shows, so a stored row renders exactly as the old log line did.
    """
    return (moment or datetime.now()).isoformat()


def current_timestamp_compact(moment=None):
    """ddMMMYYhhmmss, e.g. 23Aug26140703. Used for test file names."""
    moment = moment or datetime.now()
    return "{}{:02d}{:02d}{:02d}".format(
        _date_part(moment),
        moment.hour,
        moment.minute,
        moment.second,
    )
