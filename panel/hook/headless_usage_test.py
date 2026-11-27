"""Tests for panel.hook.headless_usage: which Claude Code it asks and how, the
reply it reads the `/usage` body out of, and None whenever nothing answers."""

import json
import os

import pytest

from panel.hook import headless_usage

FABLE_BODY = {"limits": [{
    "kind": "weekly_scoped", "percent": 9,
    "resets_at": "2026-12-03T22:00:00.687941+00:00",
    "scope": {"model": {"id": None, "display_name": "Fable"}}}]}


def response_line(request_id, rate_limits):
    return json.dumps({"type": "control_response", "response": {
        "subtype": "success", "request_id": request_id,
        "response": {"rate_limits": rate_limits}}})


def G_a_claude_that_answers_W_body_T_the_rate_limits_it_sent(fake_claude):
    fake_claude.answers(FABLE_BODY)
    assert headless_usage.body() == FABLE_BODY


def G_a_claude_W_body_T_run_headless_in_safe_mode_with_one_request_line(
        fake_claude):
    fake_claude.answers({})
    headless_usage.body()
    [call] = fake_claude.calls()
    assert call["argv"] == list(headless_usage.ARGUMENTS)
    assert "--safe-mode" in call["argv"]
    assert "--no-session-persistence" in call["argv"]
    [line] = call["stdin"].splitlines()
    assert json.loads(line) == {
        "type": "control_request", "request_id": headless_usage.REQUEST_ID,
        "request": {"subtype": "get_usage", "skip_behaviors": True}}


def G_no_claude_at_the_named_path_W_body_T_none():
    assert not os.path.exists(os.environ[headless_usage.EXECPATH_ENV])
    assert headless_usage.body() is None


def G_no_claude_named_and_none_on_the_path_W_body_T_none(
        monkeypatch, tmp_path):
    monkeypatch.delenv(headless_usage.EXECPATH_ENV)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert headless_usage.claude() is None
    assert headless_usage.body() is None


def G_no_claude_named_W_claude_T_the_one_on_the_path(monkeypatch, tmp_path):
    on_path = tmp_path / headless_usage.COMMAND_NAME
    on_path.write_text("#!/bin/sh\n")
    on_path.chmod(0o700)
    monkeypatch.delenv(headless_usage.EXECPATH_ENV)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert headless_usage.claude() == str(on_path)


def G_a_claude_slower_than_the_timeout_W_body_T_none(fake_claude, monkeypatch):
    fake_claude.answers(FABLE_BODY, delay=5)
    monkeypatch.setattr(headless_usage, "TIMEOUT_SECONDS", 0.5)
    assert headless_usage.body() is None


@pytest.mark.parametrize("output", (
    "",
    "not json\n",
    json.dumps({"type": "system", "subtype": "init"}) + "\n",
    response_line("someone-else", FABLE_BODY) + "\n",
    response_line(headless_usage.REQUEST_ID, None) + "\n",
    response_line(headless_usage.REQUEST_ID, [1]) + "\n",
    json.dumps({"type": "control_response", "response": {
        "subtype": "error", "request_id": headless_usage.REQUEST_ID,
        "error": "Unsupported control request subtype"}}) + "\n",
))
def G_output_without_the_answer_W_rate_limits_in_T_none(output):
    assert headless_usage.rate_limits_in(output) is None


def G_the_answer_after_other_lines_W_rate_limits_in_T_its_rate_limits():
    output = "\n".join((
        json.dumps({"type": "system", "subtype": "init"}),
        "not json",
        response_line(headless_usage.REQUEST_ID, FABLE_BODY)))
    assert headless_usage.rate_limits_in(output) == FABLE_BODY
