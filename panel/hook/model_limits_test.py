"""Tests for panel.hook.model_limits: which of the usage endpoint's limits
become per-model windows, how often the endpoint is asked, and the Fable slot
they feed."""

from datetime import datetime, timezone

import pytest

from panel import config, usage_row
from panel.hook import model_limits, status_line
from panel.repository import sqlite, usage_limit_repository
from panel.repository.usage_limit_repository import LimitReading

NOW = 1_789_300_000
WEEK_RESET = int(datetime(2026, 9, 24, 22, tzinfo=timezone.utc).timestamp())
WEEK_RESET_ISO = "2026-09-24T22:00:00.379661+00:00"

FABLE_WEEK = {
    "kind": "weekly_scoped", "group": "weekly", "percent": 30,
    "resets_at": WEEK_RESET_ISO,
    "scope": {"model": {"id": None, "display_name": "Fable"}, "surface": None},
}
BODY = {
    "five_hour": {"utilization": 4.0,
                  "resets_at": "2026-09-18T15:40:00.379485+00:00"},
    "limits": [
        {"kind": "session", "group": "session", "percent": 4,
         "resets_at": "2026-09-18T15:40:00.379485+00:00", "scope": None},
        {"kind": "weekly_all", "group": "weekly", "percent": 16,
         "resets_at": WEEK_RESET_ISO, "scope": None},
        FABLE_WEEK,
    ],
}


class Endpoint:
    """A stand-in for usage_endpoint.body that counts how often it was asked."""

    def __init__(self, answer=BODY):
        self.answer = answer
        self.asked = 0

    def __call__(self):
        self.asked += 1
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def at(moment):
    return lambda: moment


def live(db_path, now=NOW):
    connection = sqlite.read_connection(db_path)
    try:
        return usage_limit_repository.live_readings(connection, now)
    finally:
        if connection is not None:
            connection.close()


@pytest.fixture
def logs_root(tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    return tmp_path


def G_the_endpoint_body_W_rate_limits_T_one_seven_day_window_per_model():
    assert model_limits.rate_limits(BODY) == {
        "seven_day_fable": {"used_percentage": 30, "resets_at": WEEK_RESET}}


@pytest.mark.parametrize("limit", (
    None,
    [],
    {"kind": "weekly_all", "percent": 16, "resets_at": WEEK_RESET_ISO},
    dict(FABLE_WEEK, kind="weekly"),
    dict(FABLE_WEEK, scope=None),
    dict(FABLE_WEEK, scope={"model": None, "surface": "claude_code"}),
    dict(FABLE_WEEK, scope={"model": {"display_name": ""}}),
    dict(FABLE_WEEK, scope={"model": {"display_name": 7}}),
))
def G_a_limit_scoped_to_no_model_W_rate_limits_T_none(limit):
    assert model_limits.rate_limits({"limits": [limit]}) == {}


@pytest.mark.parametrize("body", (None, [], {}, {"limits": None},
                                  {"limits": {"kind": "weekly_scoped"}}))
def G_a_body_without_a_limits_list_W_rate_limits_T_none(body):
    assert model_limits.rate_limits(body) == {}


@pytest.mark.parametrize("broken", (
    dict(FABLE_WEEK, resets_at=None),
    dict(FABLE_WEEK, resets_at="next Thursday"),
    dict(FABLE_WEEK, resets_at="2026-09-24T22:00:00"),
    dict(FABLE_WEEK, percent=None),
    dict(FABLE_WEEK, percent="30"),
))
def G_a_model_week_missing_a_figure_W_status_line_entries_T_skipped(broken):
    fields = {"rate_limits": model_limits.rate_limits({"limits": [broken]})}
    assert status_line.entries(fields, "2026-09-18T10:00:00+00:00") == []


def G_never_asked_W_payload_T_asked_and_shaped_as_a_status_line_payload(
        logs_root):
    endpoint = Endpoint()
    assert model_limits.payload("s1", fetch=endpoint, now=at(NOW)) == {
        "session_id": "s1",
        "rate_limits": {"seven_day_fable": {"used_percentage": 30,
                                            "resets_at": WEEK_RESET}}}
    assert endpoint.asked == 1


def G_asked_under_a_minute_ago_W_payload_T_empty_and_not_asked(logs_root):
    endpoint = Endpoint()
    model_limits.payload("s1", fetch=endpoint, now=at(NOW))
    assert model_limits.payload("s2", fetch=endpoint, now=at(NOW + 59)) == {}
    assert endpoint.asked == 1
    model_limits.payload("s2", fetch=endpoint, now=at(NOW + 60))
    assert endpoint.asked == 2


def G_the_endpoint_fails_W_asked_again_within_a_minute_T_not_asked(logs_root):
    endpoint = Endpoint(OSError("HTTP Error 429"))
    with pytest.raises(OSError):
        model_limits.payload("s1", fetch=endpoint, now=at(NOW))
    assert model_limits.payload("s1", fetch=endpoint, now=at(NOW + 30)) == {}
    assert endpoint.asked == 1


def G_no_live_token_W_payload_T_no_windows(logs_root):
    assert model_limits.payload("s1", fetch=Endpoint(None), now=at(NOW)) == {
        "session_id": "s1", "rate_limits": {}}


def G_a_fable_week_W_recorded_and_drawn_T_the_fable_slot_reads_it(logs_root):
    fields = model_limits.payload("s1", fetch=Endpoint(), now=at(NOW))
    assert status_line.record(fields) == 1
    readings = live(config.db_path())
    assert readings == (LimitReading("seven_day_fable", 30.0, WEEK_RESET),)
    assert "Fable 30% " in usage_row.line(readings, 200, decorated=False)
