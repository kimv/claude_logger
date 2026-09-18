"""Tests for panel.hook.usage_endpoint: which token it would ask with, and that
without one nothing is sent."""

import json
import urllib.request

import pytest

from panel.hook import usage_endpoint

NOW = 1_789_300_000
LIVE_MS = (NOW + 3_600) * 1000


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv(usage_endpoint.CONFIG_DIR_ENV, str(tmp_path))
    return tmp_path


def write_credentials(config_dir, credentials):
    text = credentials if isinstance(credentials, str) else json.dumps(credentials)
    (config_dir / ".credentials.json").write_text(text, encoding="utf-8")


def G_a_live_token_W_access_token_T_the_token(config_dir):
    write_credentials(config_dir, {"claudeAiOauth": {
        "accessToken": "sk-live", "expiresAt": LIVE_MS}})
    assert usage_endpoint.access_token(NOW) == "sk-live"


def G_no_credentials_file_W_access_token_T_none(config_dir):
    assert usage_endpoint.access_token(NOW) is None


@pytest.mark.parametrize("credentials", (
    {"claudeAiOauth": {"accessToken": "sk-old", "expiresAt": NOW * 1000}},
    {"claudeAiOauth": {"accessToken": "sk-live"}},
    {"claudeAiOauth": {"accessToken": "", "expiresAt": LIVE_MS}},
    {"claudeAiOauth": {"expiresAt": LIVE_MS}},
    {"claudeAiOauth": None},
    {},
    [],
    "not json",
))
def G_no_live_token_in_the_file_W_access_token_T_none(config_dir, credentials):
    write_credentials(config_dir, credentials)
    assert usage_endpoint.access_token(NOW) is None


def G_no_live_token_W_body_T_none_and_nothing_sent(config_dir, monkeypatch):
    def refuse(*arguments, **keywords):
        raise AssertionError("a request was sent")
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    assert usage_endpoint.body() is None
