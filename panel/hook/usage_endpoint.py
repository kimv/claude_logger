"""Anthropic's OAuth usage endpoint — where `/usage` gets its per-model week —
asked with the OAuth token Claude Code keeps in its credentials file.

The endpoint is undocumented and the token is Claude Code's: it is read and
never refreshed, since a refresh rotates it under Claude Code. Why this source,
per notes/features/telemetry/adrs/usageFromStatusLine.md. Nothing here runs
until the user turned the model week on: the caller,
panel/hook/status_line.py, asks panel/options.py first, per
notes/features/telemetry/adrs/modelWeekOptIn.md.
"""

import json
import time
import urllib.request

from panel import claude_config

CONFIG_DIR_ENV = claude_config.CONFIG_DIR_ENV
URL = "https://api.anthropic.com/api/oauth/usage"

_CREDENTIALS_FILE = ".credentials.json"
_OAUTH = "claudeAiOauth"
_ACCESS_TOKEN = "accessToken"
_EXPIRES_AT_MS = "expiresAt"

_BETA = "oauth-2025-04-20"
_USER_AGENT = "claude-harness-panel"
_TIMEOUT_SECONDS = 3


def body():
    """The endpoint's JSON, or None when there is no live token to ask with;
    a failed request raises."""
    token = access_token(time.time())
    if token is None:
        return None
    request = urllib.request.Request(URL, headers={
        "Authorization": "Bearer " + token,
        "anthropic-beta": _BETA,
        "User-Agent": _USER_AGENT})
    with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
        return json.loads(response.read())


def access_token(now_epoch):
    """Claude Code's OAuth access token, or None with no credentials file — an
    API key session — or a token past its expiry, which is Claude Code's to
    refresh."""
    oauth = _credentials().get(_OAUTH)
    if not isinstance(oauth, dict):
        return None
    token = oauth.get(_ACCESS_TOKEN)
    expires_at_ms = oauth.get(_EXPIRES_AT_MS)
    if not isinstance(token, str) or not token:
        return None
    if not isinstance(expires_at_ms, (int, float)):
        return None
    return token if expires_at_ms / 1000 > now_epoch else None


def _credentials():
    """The credentials file as a dict; empty when it is missing or unreadable."""
    try:
        with open(claude_config.path(_CREDENTIALS_FILE),
                  encoding="utf-8") as handle:
            credentials = json.load(handle)
    except (OSError, ValueError):
        return {}
    return credentials if isinstance(credentials, dict) else {}
