"""Tests for panel.usage_row: the frame's top row of usage limits."""

import os
import re
import time
from datetime import datetime, timezone

import pytest

from panel import ansi, poll, usage_row
from panel.repository import usage_limit_repository
from panel.repository.usage_limit_repository import LimitReading

SUNDAY_14_00_UTC = 1_789_308_000
THURSDAY_07_00_UTC = 1_789_628_400
NOW = datetime.fromtimestamp(1_789_300_000, timezone.utc)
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


def stored(db_path, used, resets_at, window="seven_day_fable", asked=1):
    assert usage_limit_repository.append(db_path, usage_limit_repository.Entry(
        at=NOW.isoformat(), session_id="s1", limit_window=window,
        used_percentage=used, resets_at=resets_at, asked=asked))


def drawn(db_path):
    return usage_row.line(poll.usage_readings(db_path, now=NOW), 110,
                          decorated=False)


def G_fable_at_100_then_58_under_one_reset_W_line_T_the_fable_slot_reads_58(
        tmp_path):
    db_path = str(tmp_path / "panel.db")
    stored(db_path, 100.0, THURSDAY_07_00_UTC)
    stored(db_path, 58.0, THURSDAY_07_00_UTC)
    assert drawn(db_path).endswith("Fable 58% ↻Thu 07:00")


def G_a_stray_reset_a_second_later_stored_first_W_line_T_the_newer_one_wins(
        tmp_path):
    db_path = str(tmp_path / "panel.db")
    stored(db_path, 30.0, THURSDAY_07_00_UTC + 1)
    stored(db_path, 58.0, THURSDAY_07_00_UTC)
    assert drawn(db_path).endswith("Fable 58% ↻Thu 07:00")


def G_a_week_reset_by_hand_then_asked_W_line_T_the_week_slot_reads_the_ask(
        tmp_path):
    db_path = str(tmp_path / "panel.db")
    stored(db_path, 55.0, THURSDAY_07_00_UTC, window="seven_day", asked=0)
    stored(db_path, 38.0, THURSDAY_07_00_UTC, window="seven_day")
    assert "week 38% ↻Thu 07:00" in drawn(db_path)


def G_a_stale_session_after_the_ask_W_line_T_the_week_slot_keeps_the_ask(
        tmp_path):
    db_path = str(tmp_path / "panel.db")
    stored(db_path, 38.0, THURSDAY_07_00_UTC, window="seven_day")
    stored(db_path, 30.0, THURSDAY_07_00_UTC, window="seven_day", asked=0)
    assert "week 38% ↻Thu 07:00" in drawn(db_path)


def G_nothing_asked_W_line_T_the_week_slot_reads_the_highest(tmp_path):
    db_path = str(tmp_path / "panel.db")
    stored(db_path, 41.0, THURSDAY_07_00_UTC, window="seven_day", asked=0)
    stored(db_path, 30.0, THURSDAY_07_00_UTC, window="seven_day", asked=0)
    assert "week 41% ↻Thu 07:00" in drawn(db_path)
