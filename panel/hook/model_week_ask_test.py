"""Tests for panel.hook.model_week_ask: the child that asks for the `/usage`
body writes its windows as asked, and nothing when nothing answers."""

import subprocess
import sys

import pytest

from panel import config
from panel.hook import model_week_ask, status_line
from panel.repository import sqlite, usage_limit_repository
from panel.repository.usage_limit_repository import LimitReading

NOW = 1_789_300_000
FABLE_BODY = {"limits": [{
    "kind": "weekly_scoped", "percent": 30,
    "resets_at": "2026-09-24T22:00:00.379661+00:00",
    "scope": {"model": {"id": None, "display_name": "Fable"}}}]}
FABLE = LimitReading("seven_day_fable", 30.0, 1_790_287_200)
WEEK_RESET = 1_790_287_200
WEEK_BODY = {"seven_day": {"utilization": 38,
                           "resets_at": "2026-09-24T21:59:59.691340+00:00"}}


@pytest.fixture
def logs_root(tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    return tmp_path


def live(db_path):
    connection = sqlite.read_connection(db_path)
    try:
        return usage_limit_repository.live_readings(connection, NOW)
    finally:
        if connection is not None:
            connection.close()


def G_a_claude_that_answers_W_ask_T_the_fable_week_lands(
        logs_root, fake_claude):
    fake_claude.answers(FABLE_BODY)
    assert model_week_ask.ask("s1") == 1
    assert live(config.db_path()) == (FABLE,)


def G_a_status_line_week_then_an_ask_W_ask_T_the_week_reads_the_ask(
        logs_root, fake_claude):
    status_line.record({"session_id": "s1", "rate_limits": {"seven_day": {
        "used_percentage": 55, "resets_at": WEEK_RESET}}})
    fake_claude.answers(WEEK_BODY)
    assert model_week_ask.ask("s1") == 1
    assert live(config.db_path()) == (
        LimitReading("seven_day", 38.0, WEEK_RESET),)


def G_no_claude_W_ask_T_nothing_lands(logs_root):
    assert model_week_ask.ask("s1") == 0


def G_the_script_W_run_as_the_status_line_starts_it_T_silent_and_the_week_lands(
        logs_root, fake_claude):
    fake_claude.answers(FABLE_BODY)
    ran = subprocess.run([sys.executable, model_week_ask.__file__, "s1"],
                         capture_output=True, timeout=30)
    assert (ran.returncode, ran.stdout, ran.stderr) == (0, b"", b"")
    assert live(config.db_path()) == (FABLE,)


def G_an_ask_that_fails_W_main_T_exit_zero(logs_root, monkeypatch):
    def fail(session_id):
        raise OSError("disk full")
    monkeypatch.setattr(model_week_ask, "ask", fail)
    with pytest.raises(SystemExit) as exited:
        model_week_ask.main(["s1"])
    assert exited.value.code == 0
