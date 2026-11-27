"""The `/usage` body, asked of a headless Claude Code with the `get_usage`
control request its own usage meters send, so Claude Code asks Anthropic with
its own login and the panel reads no token and sends nothing itself.

`--safe-mode` keeps the panel's own hooks from logging a session per ask, and
no prompt is sent, so no model is called. Why this source, per
notes/features/telemetry/adrs/usageFromStatusLine.md.
"""

import json
import os
import shutil
import subprocess

EXECPATH_ENV = "CLAUDE_CODE_EXECPATH"
COMMAND_NAME = "claude"
ARGUMENTS = ("-p", "--safe-mode", "--no-session-persistence",
             "--input-format", "stream-json",
             "--output-format", "stream-json", "--verbose")
REQUEST_ID = "claude-panel-usage"
TIMEOUT_SECONDS = 20

_TYPE = "type"
_CONTROL_REQUEST = "control_request"
_CONTROL_RESPONSE = "control_response"
_REQUEST_ID = "request_id"
_REQUEST = "request"
_SUBTYPE = "subtype"
_GET_USAGE = "get_usage"
_SKIP_BEHAVIORS = "skip_behaviors"
_RESPONSE = "response"
_RATE_LIMITS = "rate_limits"


def body():
    """The `/usage` body Claude Code answers with, or None when there is no
    `claude` to ask, it gives no answer in time, or the answer holds none."""
    executable = claude()
    if executable is None:
        return None
    try:
        completed = subprocess.run(
            [executable, *ARGUMENTS], input=request(), text=True,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=TIMEOUT_SECONDS)
    except (OSError, subprocess.SubprocessError):
        return None
    return rate_limits_in(completed.stdout)


def claude():
    """The Claude Code to ask: the one a Bash tool names as running, else
    `claude` on the PATH, else None."""
    return os.environ.get(EXECPATH_ENV) or shutil.which(COMMAND_NAME)


def request():
    """The one stdin line asking for usage, without the scan of the week's
    transcripts the request otherwise runs."""
    return json.dumps({_TYPE: _CONTROL_REQUEST, _REQUEST_ID: REQUEST_ID,
                       _REQUEST: {_SUBTYPE: _GET_USAGE,
                                  _SKIP_BEHAVIORS: True}}) + "\n"


def rate_limits_in(output):
    """The `rate_limits` of the control response to REQUEST_ID among the
    stdout lines `output`, or None when no line carries one."""
    for line in output.splitlines():
        reply = _response_to_the_request(line)
        if reply is not None:
            limits = reply.get(_RATE_LIMITS)
            return limits if isinstance(limits, dict) else None
    return None


def _response_to_the_request(line):
    """The `response` inside `line` when it is the control response to
    REQUEST_ID, else None."""
    try:
        message = json.loads(line)
    except ValueError:
        return None
    if not isinstance(message, dict) or message.get(_TYPE) != _CONTROL_RESPONSE:
        return None
    outer = message.get(_RESPONSE)
    if not isinstance(outer, dict) or outer.get(_REQUEST_ID) != REQUEST_ID:
        return None
    inner = outer.get(_RESPONSE)
    return inner if isinstance(inner, dict) else None
