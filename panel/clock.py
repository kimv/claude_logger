"""UTC-aware ISO timestamps in, the panel's local clocks out: the footer's 13
characters, and when a usage limit resets; and an aware stamp as epoch seconds.

Month and weekday names are hardcoded because strftime's %b and %a are locale
dependent.
"""

from datetime import datetime, timezone

_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def now_iso():
    """UTC-aware ISO-8601 now, which sorts as text across a DST fall-back."""
    return datetime.now(timezone.utc).isoformat()


def footer_clock(stored_iso):
    """A stored aware ISO timestamp as local ddMMMYY-hh:mm, 13 characters.

    A value that will not parse is returned as stored rather than dropped.
    """
    try:
        moment = datetime.fromisoformat(stored_iso).astimezone()
    except Exception:
        return stored_iso
    return "{:02d}{}{:02d}-{:02d}:{:02d}".format(
        moment.day, _MONTHS[moment.month - 1], moment.year % 100,
        moment.hour, moment.minute)


def epoch_seconds(aware_iso):
    """An aware ISO-8601 timestamp as whole epoch seconds, or None for one
    that will not parse or names no offset."""
    try:
        moment = datetime.fromisoformat(aware_iso)
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        return None
    return int(moment.timestamp())


def reset_clock(epoch_seconds):
    """A limit's reset, stored as epoch seconds, as local `Ddd hh:mm`: every
    window the panel shows resets within a week, which a weekday names."""
    moment = datetime.fromtimestamp(epoch_seconds, timezone.utc).astimezone()
    return "{} {:02d}:{:02d}".format(_WEEKDAYS[moment.weekday()],
                                     moment.hour, moment.minute)
