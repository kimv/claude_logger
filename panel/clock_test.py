"""Tests for panel.clock: sortable UTC storage and the local footer clock."""

import os
import time
from datetime import datetime, timedelta, timezone

from panel import clock


def _in_tz(zone, run):
    """Run a callable with TZ set to `zone`, restoring the process TZ after."""
    before = os.environ.get("TZ")
    os.environ["TZ"] = zone
    time.tzset()
    try:
        return run()
    finally:
        _restore_tz(before)


def _restore_tz(before):
    if before is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = before
    time.tzset()


def G_now_iso_W_parsed_T_utc_aware():
    moment = datetime.fromisoformat(clock.now_iso())
    assert moment.utcoffset() == timedelta(0)


def G_dst_fall_back_wall_times_W_stored_as_utc_iso_T_text_order_is_time_order():
    """Two aware moments whose local wall clocks invert across the fall-back."""
    before_shift = datetime(2026, 10, 25, 2, 45,
                            tzinfo=timezone(timedelta(hours=2)))
    after_shift = datetime(2026, 10, 25, 2, 15,
                           tzinfo=timezone(timedelta(hours=1)))
    assert before_shift < after_shift
    stored = [m.astimezone(timezone.utc).isoformat()
              for m in (before_shift, after_shift)]
    assert stored == sorted(stored)


def G_utc_iso_W_footer_clock_in_paris_winter_T_local_hour_shown():
    shown = _in_tz("Europe/Paris",
                   lambda: clock.footer_clock("2026-01-05T14:07:03+00:00"))
    assert shown == "05Jan26-15:07"


def G_offset_carrying_iso_W_footer_clock_in_utc_T_converted_to_local():
    shown = _in_tz("UTC",
                   lambda: clock.footer_clock("2026-08-23T16:07:00+02:00"))
    assert shown == "23Aug26-14:07"


def G_any_parsed_timestamp_W_footer_clock_T_thirteen_characters():
    shown = _in_tz("UTC",
                   lambda: clock.footer_clock("2026-08-23T14:07:03+00:00"))
    assert len(shown) == 13


def G_unparsable_value_W_footer_clock_T_returned_as_stored():
    assert clock.footer_clock("not a time") == "not a time"


def G_a_thursday_morning_reset_W_reset_clock_in_paris_summer_T_local_weekday_and_time():
    shown = _in_tz("Europe/Paris", lambda: clock.reset_clock(1_789_628_400))
    assert shown == "Thu 09:00"


def G_a_reset_past_local_midnight_W_reset_clock_T_the_local_weekday():
    shown = _in_tz("Europe/Paris", lambda: clock.reset_clock(1_789_687_800))
    assert shown == "Fri 01:30"
