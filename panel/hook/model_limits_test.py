"""Tests for panel.hook.model_limits: which of the `/usage` body's limits
become per-model windows, how often a Claude Code is asked, and the Fable slot
they feed."""

import os
from datetime import datetime, timezone

import pytest

from panel import config, poll, usage_row
from panel.hook import model_limits, status_line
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


class Ask:
    """A stand-in for headless_usage.body that counts how often it was asked."""

    def __init__(self, answer=BODY):
        self.answer = answer
        self.asked = 0

    def __call__(self):
        self.asked += 1
        return self.answer


def at(moment):
    return lambda: moment


@pytest.fixture
def logs_root(tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    return tmp_path


def G_the_usage_body_W_rate_limits_T_one_seven_day_window_per_model():
    assert model_limits.rate_limits(BODY) == {
        "seven_day_fable": {"used_percentage": 30, "resets_at": WEEK_RESET}}


@pytest.mark.parametrize("reset", ("2026-09-24T21:59:59.900000+00:00",
                                   "2026-09-24T22:00:00.700000+00:00",
                                   "2026-09-24T22:00:01.700000+00:00"))
def G_a_reset_a_second_either_side_of_the_hour_W_rate_limits_T_the_minute(
        reset):
    body = {"limits": [dict(FABLE_WEEK, resets_at=reset)]}
    assert model_limits.rate_limits(body)["seven_day_fable"]["resets_at"] == (
        WEEK_RESET)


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


def G_an_answer_W_payload_T_asked_once_and_shaped_as_a_status_line_payload():
    ask = Ask()
    assert model_limits.payload("s1", fetch=ask) == {
        "session_id": "s1",
        "rate_limits": {"seven_day_fable": {"used_percentage": 30,
                                            "resets_at": WEEK_RESET}}}
    assert ask.asked == 1


def G_no_answer_W_payload_T_no_windows():
    assert model_limits.payload("s1", fetch=Ask(None)) == {
        "session_id": "s1", "rate_limits": {}}


def G_never_claimed_W_claim_T_claimed(logs_root):
    assert model_limits.claim(now=at(NOW)) is True
    assert "usage_ask.stamp" in os.listdir(str(logs_root))


def G_claimed_under_a_minute_ago_W_claim_T_refused_until_the_minute_is_up(
        logs_root):
    model_limits.claim(now=at(NOW))
    assert model_limits.claim(now=at(NOW + 59)) is False
    assert model_limits.claim(now=at(NOW + 60)) is True
    assert model_limits.claim(now=at(NOW + 61)) is False


def G_a_fable_week_W_recorded_and_drawn_T_the_fable_slot_reads_it(logs_root):
    fields = model_limits.payload("s1", fetch=Ask())
    assert status_line.record(fields) == 1
    usage = poll.usage_readings(config.db_path(),
                                now=datetime.fromtimestamp(NOW, timezone.utc))
    assert usage.newest == (LimitReading("seven_day_fable", 30.0, WEEK_RESET),)
    assert "Fable 30% " in usage_row.line(usage, 200, decorated=False)
