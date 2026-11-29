"""Tests for panel.hook.status_line: which readings a status line payload
carries, the rows they become, a run that prints nothing, and the model week
asked for by a child it does not wait for, at most once a minute."""

import io
import json
import os
import subprocess
import sys
import time

import pytest

from panel import config
from panel.hook import status_line
from panel.repository import schema_version, sqlite, usage_limit_repository
from panel.repository.usage_limit_repository import Entry, LimitReading

AT = "2026-09-13T10:00:00+00:00"
NOW = 1_789_300_000
DB_NAME = schema_version.file_name(schema_version.VERSION)
FIVE_HOUR_RESET = NOW + 3_600
SEVEN_DAY_RESET = NOW + 400_000
SEVEN_DAY = {"used_percentage": 41, "resets_at": SEVEN_DAY_RESET}
_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(status_line.__file__)),
                       "status_line.py")

PAYLOAD = {
    "session_id": "s1",
    "model": {"id": "claude-opus-5", "display_name": "Opus"},
    "rate_limits": {
        "five_hour": {"used_percentage": 23.5, "resets_at": FIVE_HOUR_RESET},
        "seven_day": SEVEN_DAY,
    },
}


def live(db_path):
    connection = sqlite.read_connection(db_path)
    try:
        return usage_limit_repository.live_readings(connection, NOW)
    finally:
        if connection is not None:
            connection.close()


def run_script(stdin, logs_root):
    environment = dict(os.environ)
    environment[config.LOGS_ROOT_ENV] = str(logs_root)
    return subprocess.run([sys.executable, _SCRIPT], input=stdin,
                          capture_output=True, env=environment, timeout=20)


def G_both_windows_W_entries_T_one_entry_each_in_payload_order():
    assert status_line.entries(PAYLOAD, AT) == [
        Entry(at=AT, session_id="s1", limit_window="five_hour",
              used_percentage=23.5, resets_at=FIVE_HOUR_RESET, asked=0),
        Entry(at=AT, session_id="s1", limit_window="seven_day",
              used_percentage=41.0, resets_at=SEVEN_DAY_RESET, asked=0)]


def G_an_asked_payload_W_entries_T_every_entry_marked_asked():
    assert {entry.asked
            for entry in status_line.entries(PAYLOAD, AT, asked=True)} == {1}


@pytest.mark.parametrize("payload", (
    {"session_id": "s1"},
    {"rate_limits": None},
    {"rate_limits": []},
    [],
    None,
))
def G_no_rate_limits_object_W_entries_T_none(payload):
    assert status_line.entries(payload, AT) == []


@pytest.mark.parametrize("window", (
    None,
    {"used_percentage": 10},
    {"resets_at": FIVE_HOUR_RESET},
    {"used_percentage": "10", "resets_at": FIVE_HOUR_RESET},
    {"used_percentage": True, "resets_at": FIVE_HOUR_RESET},
    {"used_percentage": float("nan"), "resets_at": FIVE_HOUR_RESET},
))
def G_a_window_missing_a_figure_W_entries_T_only_that_window_skipped(window):
    payload = {"rate_limits": {"five_hour": window, "seven_day": SEVEN_DAY}}
    assert [entry.limit_window
            for entry in status_line.entries(payload, AT)] == ["seven_day"]


def G_an_unfamiliar_window_W_entries_T_kept_under_its_own_key():
    payload = {"rate_limits": {"spend_limit": {"used_percentage": 62.8,
                                               "resets_at": SEVEN_DAY_RESET}}}
    assert [entry.limit_window
            for entry in status_line.entries(payload, AT)] == ["spend_limit"]


def G_a_payload_W_record_T_every_reading_lands(tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert status_line.record(PAYLOAD) == 2
    assert live(config.db_path()) == (
        LimitReading("five_hour", 23.5, FIVE_HOUR_RESET),
        LimitReading("seven_day", 41.0, SEVEN_DAY_RESET))


def G_a_payload_on_stdin_W_the_script_runs_T_rows_land_and_nothing_printed(
        tmp_path):
    completed = run_script(json.dumps(PAYLOAD).encode("utf-8"), tmp_path)
    assert completed.returncode == 0
    assert completed.stdout == b""
    assert len(live(str(tmp_path / DB_NAME))) == 2


def G_garbage_on_stdin_W_the_script_runs_T_one_stderr_line_and_exit_zero(
        tmp_path):
    completed = run_script(b"not json", tmp_path)
    assert completed.returncode == 0
    assert completed.stdout == b""
    assert completed.stderr.startswith(b"status-line panel failed: ")


def run_main(stdin, monkeypatch):
    """main() in-process, returning the session ids it started an ask for."""
    started = []
    monkeypatch.setattr(status_line, "start_model_week_ask", started.append)
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    with pytest.raises(SystemExit):
        status_line.main()
    return started


def G_a_payload_with_limits_W_main_T_the_model_week_asked_for(
        tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert run_main(json.dumps(PAYLOAD), monkeypatch) == ["s1"]
    assert len(live(config.db_path())) == 2


def G_asked_under_a_minute_ago_W_main_T_not_asked_again(
        tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    run_main(json.dumps(PAYLOAD), monkeypatch)
    assert run_main(json.dumps(dict(PAYLOAD, session_id="s2")),
                    monkeypatch) == []


def G_a_payload_without_limits_W_main_T_not_asked_and_not_claimed(
        tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert run_main(json.dumps({"session_id": "s1"}), monkeypatch) == []
    assert STAMP not in os.listdir(str(tmp_path))


FABLE_BODY = {"limits": [{
    "kind": "weekly_scoped", "percent": 30,
    "resets_at": "2026-09-24T22:00:00.379661+00:00",
    "scope": {"model": {"id": None, "display_name": "Fable"}}}]}
FABLE_RESET = 1_790_287_200
FABLE = LimitReading("seven_day_fable", 30.0, FABLE_RESET)
STAMP = "usage_ask.stamp"
ASK_SECONDS = 1.5
LANDS_WITHIN_SECONDS = 15


def wait_for(reading, db_path):
    deadline = time.monotonic() + LANDS_WITHIN_SECONDS
    while time.monotonic() < deadline:
        if reading in live(db_path):
            return True
        time.sleep(0.1)
    return False


def G_a_claude_that_answers_W_the_script_runs_T_it_ends_first_and_the_week_lands(
        tmp_path, fake_claude):
    fake_claude.answers(FABLE_BODY, delay=ASK_SECONDS)
    started = time.monotonic()
    completed = run_script(json.dumps(PAYLOAD).encode("utf-8"), tmp_path)
    assert time.monotonic() - started < ASK_SECONDS
    assert (completed.returncode, completed.stdout, completed.stderr) == (
        0, b"", b"")
    assert wait_for(FABLE, str(tmp_path / DB_NAME))
    assert len(fake_claude.calls()) == 1


def G_no_claude_W_the_script_runs_T_the_rows_land_and_nothing_printed(
        tmp_path):
    completed = run_script(json.dumps(PAYLOAD).encode("utf-8"), tmp_path)
    assert (completed.returncode, completed.stdout, completed.stderr) == (
        0, b"", b"")
    assert STAMP in os.listdir(str(tmp_path))
    assert len(live(str(tmp_path / DB_NAME))) == 2
