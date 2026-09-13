"""Tests for panel.usage_row: the frame's top row of usage limits."""

import os
import re
import time

import pytest

from panel import ansi, usage_row
from panel.repository.usage_limit_repository import LimitReading

SUNDAY_14_00_UTC = 1_789_308_000
THURSDAY_07_00_UTC = 1_789_628_400
ESCAPE = re.compile("\033\\[[0-9;]*m")

READINGS = (LimitReading("five_hour", 23.4, SUNDAY_14_00_UTC),
            LimitReading("seven_day", 41.0, THURSDAY_07_00_UTC),
            LimitReading("seven_day_fable", 12.6, THURSDAY_07_00_UTC))


@pytest.fixture(autouse=True)
def utc():
    """Every reset read in UTC, the process zone put back afterwards."""
    before = os.environ.get("TZ")
    os.environ["TZ"] = "UTC"
    time.tzset()
    yield
    if before is None:
        os.environ.pop("TZ", None)
    else:
        os.environ["TZ"] = before
    time.tzset()


def G_all_three_windows_W_line_T_each_figure_and_reset_in_slot_order():
    assert usage_row.line(READINGS, 110, decorated=False) == (
        "session 23% ↻Sun 14:00 · week 41% ↻Thu 07:00 · Fable 13% ↻Thu 07:00")


def G_no_readings_W_line_T_every_slot_null():
    assert usage_row.line((), 110, decorated=False) == (
        "session null · week null · Fable null")


def G_only_a_window_no_slot_names_W_line_T_every_slot_null():
    readings = (LimitReading("spend_limit", 62.8, THURSDAY_07_00_UTC),)
    assert usage_row.line(readings, 110, decorated=False) == (
        "session null · week null · Fable null")


def G_one_window_under_two_resets_W_line_T_the_later_reset_wins():
    readings = (LimitReading("five_hour", 90.0, SUNDAY_14_00_UTC),
                LimitReading("five_hour", 5.0, SUNDAY_14_00_UTC + 18_000))
    assert usage_row.line(readings, 110, decorated=False) == (
        "session 5% ↻Sun 19:00 · week null · Fable null")


def G_a_narrow_pane_W_line_T_cut_to_its_width_with_an_ellipsis():
    assert usage_row.line(READINGS, 20) == "session 23% ↻Sun 14…"


def G_ascii_marks_W_line_T_the_ascii_separator_and_reset_mark():
    assert usage_row.line(READINGS, 110, unicode_safe=False,
                          decorated=False) == (
        "session 23% @Sun 14:00 | week 41% @Thu 07:00 | Fable 13% @Thu 07:00")


def G_decorated_W_line_T_grey_labels_around_a_plain_figure():
    painted = usage_row.line(READINGS, 110)
    assert ESCAPE.sub("", painted) == usage_row.line(READINGS, 110,
                                                     decorated=False)
    assert ansi.paint("session ", ansi.GRAY) + "23%" in painted
