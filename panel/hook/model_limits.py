"""The usage row's windows asked of a headless Claude Code: each model's week
— `/usage`'s *Current week (Fable)* — which no status line payload names, and
the session and week it does, which show a reset by hand at once.

The `/usage` body's `five_hour` and `seven_day`, and every model-scoped weekly
limit it lists under `seven_day_<model>`, come back shaped as a status line
payload's `rate_limits`, so panel/hook/status_line.py checks and stores them
exactly as it does its own. A Claude Code is asked at most once a minute
across every session, per notes/features/telemetry/adrs/usageFromStatusLine.md:
the status line claims the minute, and the child it starts asks.
"""

import os
import time

from panel import clock, config, private_folder
from panel.hook import headless_usage

INTERVAL_SECONDS = 60
WINDOW_PREFIX = "seven_day_"
OWN_WINDOWS = ("five_hour", "seven_day")

_STAMP_FILE = "usage_ask.stamp"
_MINUTE = 60

_SESSION_ID = "session_id"
_RATE_LIMITS = "rate_limits"
_USED_PERCENTAGE = "used_percentage"
_RESETS_AT = "resets_at"
_UTILIZATION = "utilization"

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
    """A status line payload for `session_id` carrying the session, the week
    and every model's week of the body `fetch` hands back."""
    return {_SESSION_ID: session_id, _RATE_LIMITS: rate_limits(fetch())}


def rate_limits(body):
    """{window: its percentage and epoch reset to the minute} for the body's
    own `five_hour` and `seven_day` and, under `seven_day_<model>`, every
    model-scoped weekly limit in its `limits`; a figure missing here is left
    for the status line's own check to drop."""
    return {**_own_windows(body), **_model_weeks(body)}


def _own_windows(body):
    """The body's session and week, under the names the status line gives
    them."""
    fields = body if isinstance(body, dict) else {}
    return {name: _window(fields[name].get(_UTILIZATION),
                          fields[name].get(_RESETS_AT))
            for name in OWN_WINDOWS if isinstance(fields.get(name), dict)}


def _model_weeks(body):
    """{`seven_day_<model>`: its window} for every model-scoped weekly limit
    in the body's `limits`."""
    windows = {}
    for limit in _limits(body):
        model = _scoped_model(limit)
        if model is not None:
            windows[WINDOW_PREFIX + model.lower()] = _window(
                limit.get(_PERCENT), limit.get(_RESETS_AT))
    return windows


def _window(percent, reset_iso):
    """A status line window: `percent` used, resetting at `reset_iso` to the
    minute."""
    return {_USED_PERCENTAGE: percent,
            _RESETS_AT: _to_minute(clock.epoch_seconds(reset_iso))}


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
