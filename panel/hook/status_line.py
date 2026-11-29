"""Entry point for Claude Code's status line command, which feeds the panel's
usage row.

Claude Code runs the command with the session's state as JSON on stdin. Its
`rate_limits` object is the one documented place that says how much of the
subscription's limits is used and when each resets — no hook payload carries
it — so every window it names becomes one `usage_limits` row, per
notes/features/telemetry/adrs/usageFromStatusLine.md. Whatever this prints is
what the status line shows, so it prints nothing: a failure is one stderr line,
and the exit is always 0. A payload carrying limits is a subscriber session
that has heard from the API: only then, at most once a minute, does it start
panel/hook/model_week_ask.py, detached, to ask for the per-model windows and
store them alongside.
"""

import json
import math
import os
import subprocess
import sys

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

try:
    from panel import clock, config
    from panel.hook import model_limits
    from panel.repository import usage_limit_repository
except Exception as error:
    if __name__ != "__main__":
        raise
    print("status_line import failed: {}".format(error), file=sys.stderr)
    raise SystemExit(0)

_SESSION_ID = "session_id"
_RATE_LIMITS = "rate_limits"
_USED_PERCENTAGE = "used_percentage"
_RESETS_AT = "resets_at"

_FAILURE_PREFIX = "status-line panel failed: "
_ASK_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "model_week_ask.py")


def entries(payload, at, asked=False):
    """One usage_limit_repository.Entry per window under `rate_limits` that
    carries both figures, in payload order, each under its own key and marked
    `asked` when a headless Claude Code's body gave it; a payload without the
    object — an API key, or no response yet — names none."""
    fields = payload if isinstance(payload, dict) else {}
    windows = fields.get(_RATE_LIMITS)
    if not isinstance(windows, dict):
        return []
    return [usage_limit_repository.Entry(
                at=at, session_id=fields.get(_SESSION_ID), limit_window=name,
                used_percentage=float(window[_USED_PERCENTAGE]),
                resets_at=int(window[_RESETS_AT]), asked=int(asked))
            for name, window in windows.items() if _is_reading(window)]


def _is_reading(window):
    """Whether a window carries a used percentage and a reset, both numbers."""
    return (isinstance(window, dict)
            and _is_number(window.get(_USED_PERCENTAGE))
            and _is_number(window.get(_RESETS_AT)))


def _is_number(value):
    """A finite int or float; a bool is neither, whatever Python says."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def record(payload, asked=False):
    """Every reading the payload carries, written and marked `asked` or not;
    returns how many landed."""
    return sum(usage_limit_repository.append(config.db_path(), entry)
               for entry in entries(payload, clock.now_iso(), asked))


def start_model_week_ask(session_id):
    """Starts the child that asks for the per-model windows of `session_id`,
    in a session of its own so a cancelled status line does not end it, and
    does not wait for it."""
    named = [session_id] if isinstance(session_id, str) else []
    return subprocess.Popen(
        [sys.executable, _ASK_SCRIPT, *named],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)


def main():
    """Stdin to rows, and the per-model windows asked for when this run
    claims the minute: any failure is one stderr line, stdout stays empty,
    and the exit is always 0."""
    try:
        payload = json.load(sys.stdin)
        if record(payload) and model_limits.claim():
            start_model_week_ask(payload.get(_SESSION_ID))
    except Exception as error:
        print("{}{}".format(_FAILURE_PREFIX, error), file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
