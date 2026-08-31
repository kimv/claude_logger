"""UTC-aware ISO timestamps in, the footer's local 13-char clock out.

Month names are hardcoded because strftime's %b is locale dependent.
"""

from datetime import datetime, timezone

_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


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
