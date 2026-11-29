"""Tests for panel.repository.usage_limit_repository: append, and the live
readings cut at each window's newest asked one."""

import pytest

from panel.repository import sqlite, usage_limit_repository
from panel.repository.usage_limit_repository import LimitReading

_AT = "2026-09-13T10:00:00+00:00"
_NOW = 1_789_300_000
_SOON = _NOW + 3_600
_LATER = _NOW + 86_400


def _append(db, **fields):
    fields.setdefault("at", _AT)
    fields.setdefault("session_id", "s1")
    fields.setdefault("limit_window", "five_hour")
    fields.setdefault("used_percentage", 10.0)
    fields.setdefault("resets_at", _SOON)
    fields.setdefault("asked", 0)
    return usage_limit_repository.append(
        str(db), usage_limit_repository.Entry(**fields))


def _live(db, now=_NOW):
    connection = sqlite.read_connection(str(db))
    try:
        return usage_limit_repository.live_readings(connection, now)
    finally:
        if connection is not None:
            connection.close()


def G_fresh_file_W_append_T_database_created_and_reading_lands(tmp_path):
    db = tmp_path / "db" / "panel.db"
    assert _append(db) is True
    assert db.exists()
    assert _live(db) == (LimitReading("five_hour", 10.0, _SOON),)


@pytest.mark.parametrize("missing", ("at", "limit_window", "used_percentage",
                                     "resets_at", "asked"))
def G_required_field_left_none_W_append_T_false_and_no_row(tmp_path, missing):
    db = tmp_path / "panel.db"
    assert _append(db, **{missing: None}) is False
    assert _live(db) == ()


def G_a_reset_at_or_before_now_W_live_readings_T_left_out(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, resets_at=_NOW)
    _append(db, resets_at=_NOW - 1)
    assert _live(db) == ()


def G_sessions_report_one_window_differently_W_live_readings_T_the_highest(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, session_id="s1", used_percentage=10.0)
    _append(db, session_id="s2", used_percentage=25.0)
    _append(db, session_id="s1", used_percentage=12.0)
    assert _live(db) == (LimitReading("five_hour", 25.0, _SOON),)


def G_windows_and_resets_differ_W_live_readings_T_one_each_by_window_then_reset(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, limit_window="seven_day", used_percentage=40.0,
            resets_at=_LATER)
    _append(db, limit_window="five_hour", used_percentage=10.0,
            resets_at=_SOON)
    _append(db, limit_window="five_hour", used_percentage=3.0,
            resets_at=_LATER)
    assert _live(db) == (LimitReading("five_hour", 10.0, _SOON),
                         LimitReading("five_hour", 3.0, _LATER),
                         LimitReading("seven_day", 40.0, _LATER))


def G_no_database_yet_W_live_readings_T_empty(tmp_path):
    assert _live(tmp_path / "missing.db") == ()


def G_a_status_line_figure_then_a_lower_ask_W_live_readings_T_the_ask(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, limit_window="seven_day", used_percentage=55.0)
    _append(db, limit_window="seven_day", used_percentage=38.0, asked=1)
    assert _live(db) == (LimitReading("seven_day", 38.0, _SOON),)


def G_status_line_figures_after_the_ask_W_live_readings_T_the_highest_since(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, used_percentage=55.0)
    _append(db, used_percentage=38.0, asked=1)
    _append(db, session_id="stale", used_percentage=37.0)
    _append(db, session_id="s2", used_percentage=39.0)
    assert _live(db) == (LimitReading("five_hour", 39.0, _SOON),)


def G_an_ask_for_one_window_W_live_readings_T_the_others_uncut(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, limit_window="five_hour", used_percentage=40.0)
    _append(db, limit_window="seven_day", used_percentage=10.0, asked=1)
    _append(db, limit_window="five_hour", used_percentage=20.0)
    assert _live(db) == (LimitReading("five_hour", 40.0, _SOON),
                         LimitReading("seven_day", 10.0, _SOON))


def G_a_spent_ask_W_live_readings_T_no_cut(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, used_percentage=50.0)
    _append(db, used_percentage=20.0, resets_at=_NOW, asked=1)
    _append(db, used_percentage=30.0)
    assert _live(db) == (LimitReading("five_hour", 50.0, _SOON),)


def G_two_asks_of_a_window_only_asked_W_live_readings_T_the_newest(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, limit_window="seven_day_fable", used_percentage=100.0, asked=1)
    _append(db, limit_window="seven_day_fable", used_percentage=58.0, asked=1)
    assert _live(db) == (LimitReading("seven_day_fable", 58.0, _SOON),)


def G_an_ask_under_a_stray_later_reset_then_one_W_live_readings_T_the_newest(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, used_percentage=30.0, resets_at=_SOON + 1, asked=1)
    _append(db, used_percentage=58.0, asked=1)
    assert _live(db) == (LimitReading("five_hour", 58.0, _SOON),)
