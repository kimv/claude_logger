"""The usage row's per-model windows — `/usage`'s *Current week (Fable)* —
asked of a headless Claude Code, since no status line payload names them.

Every model-scoped weekly limit the `/usage` body lists comes back shaped as a
status line payload's `rate_limits`, under `seven_day_<model>`, so
panel/hook/status_line.py checks and stores it exactly as it does its own. A
Claude Code is asked at most once a minute across every session, per
notes/features/telemetry/adrs/usageFromStatusLine.md: the status line claims
the minute, and the child it starts asks.
"""

import os
import time

from panel import clock, config, private_folder
from panel.hook import headless_usage

INTERVAL_SECONDS = 60
WINDOW_PREFIX = "seven_day_"

_STAMP_FILE = "usage_ask.stamp"
_MINUTE = 60

_SESSION_ID = "session_id"
_RATE_LIMITS = "rate_limits"
_USED_PERCENTAGE = "used_percentage"
_RESETS_AT = "resets_at"

_LIMITS = "limits"
_KIND = "kind"
_WEEKLY_SCOPED = "weekly_scoped"
_SCOPE = "scope"
_MODEL = "model"
_DISPLAY_NAME = "display_name"
_PERCENT = "percent"


def claim(now=time.time):
    """Whether this caller is the one to ask: true when nobody claimed the
    last INTERVAL_SECONDS, the stamp moved before anyone asks, so a failing
    ask is tried no more often than a working one."""
    moment = now()
    if not _due(moment):
        return False
    _stamp(moment)
    return True


def payload(session_id, fetch=headless_usage.body):
    """A status line payload for `session_id` carrying every model's weekly
    window that `fetch` hands back."""
    return {_SESSION_ID: session_id, _RATE_LIMITS: rate_limits(fetch())}


def rate_limits(body):
    """{`seven_day_<model>`: its percentage and epoch reset to the minute} for
    every model-scoped weekly limit in the body's `limits`; a figure missing
    here is left for the status line's own check to drop."""
    windows = {}
    for limit in _limits(body):
        model = _scoped_model(limit)
        if model is not None:
            windows[WINDOW_PREFIX + model.lower()] = {
                _USED_PERCENTAGE: limit.get(_PERCENT),
                _RESETS_AT: _to_minute(
                    clock.epoch_seconds(limit.get(_RESETS_AT)))}
    return windows


def _to_minute(epoch):
    """`epoch` rounded to the nearest minute, or None for none: the body's
    reset wobbles a second either side of one, which would store one week
    under three resets; notes/features/telemetry/adrs/usageFromStatusLine.md."""
    if epoch is None:
        return None
    return (epoch + _MINUTE // 2) // _MINUTE * _MINUTE


def _limits(body):
    """The body's `limits` list, or none when it has no such list."""
    limits = body.get(_LIMITS) if isinstance(body, dict) else None
    return limits if isinstance(limits, list) else []


def _scoped_model(limit):
    """The name of the model a weekly limit is scoped to, or None for any
    other limit."""
    if not isinstance(limit, dict) or limit.get(_KIND) != _WEEKLY_SCOPED:
        return None
    name = _field(_field(limit.get(_SCOPE), _MODEL), _DISPLAY_NAME)
    return name if isinstance(name, str) and name else None


def _field(value, key):
    """`value[key]` when `value` is a dict, else None."""
    return value.get(key) if isinstance(value, dict) else None


def _due(moment):
    """Whether INTERVAL_SECONDS have passed since the stamp last moved."""
    try:
        return moment - os.path.getmtime(_stamp_path()) >= INTERVAL_SECONDS
    except OSError:
        return True


def _stamp(moment):
    """Moves the stamp to `moment`, creating it and its directory if need be."""
    path = _stamp_path()
    private_folder.make(os.path.dirname(path))
    with open(path, "a", encoding="utf-8"):
        pass
    os.utime(path, (moment, moment))


def _stamp_path():
    """The file whose mtime says when the minute was last claimed."""
    return os.path.join(config.logs_root_path(), _STAMP_FILE)
