"""Tests for panel.hook.status_line: which readings a status line payload
carries, the rows they become, and a run that prints nothing."""

import io
import json
import os
import subprocess
import sys

import pytest

from panel import config
from panel.hook import status_line, usage_endpoint
from panel.repository import sqlite, usage_limit_repository
from panel.repository.usage_limit_repository import Entry, LimitReading

AT = "2026-09-13T10:00:00+00:00"
NOW = 1_789_300_000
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
    environment[usage_endpoint.CONFIG_DIR_ENV] = str(logs_root)
    return subprocess.run([sys.executable, _SCRIPT], input=stdin,
                          capture_output=True, env=environment, timeout=20)


def G_both_windows_W_entries_T_one_entry_each_in_payload_order():
    assert status_line.entries(PAYLOAD, AT) == [
        Entry(at=AT, session_id="s1", limit_window="five_hour",
              used_percentage=23.5, resets_at=FIVE_HOUR_RESET),
        Entry(at=AT, session_id="s1", limit_window="seven_day",
              used_percentage=41.0, resets_at=SEVEN_DAY_RESET)]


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
    assert len(live(str(tmp_path / "panel.db"))) == 2


def G_garbage_on_stdin_W_the_script_runs_T_one_stderr_line_and_exit_zero(
        tmp_path):
    completed = run_script(b"not json", tmp_path)
    assert completed.returncode == 0
    assert completed.stdout == b""
    assert completed.stderr.startswith(b"status-line panel failed: ")


def run_main(stdin, monkeypatch):
    """main() in-process, returning the session ids it asked the endpoint for."""
    asked = []
    monkeypatch.setattr(status_line.model_limits, "payload",
                        lambda session_id: asked.append(session_id) or {})
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    with pytest.raises(SystemExit):
        status_line.main()
    return asked


def G_a_payload_carrying_limits_W_main_T_the_model_windows_asked_for(
        tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert run_main(json.dumps(PAYLOAD), monkeypatch) == ["s1"]


def G_a_payload_without_limits_W_main_T_the_endpoint_not_asked(
        tmp_path, monkeypatch):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path))
    assert run_main(json.dumps({"session_id": "s1"}), monkeypatch) == []
