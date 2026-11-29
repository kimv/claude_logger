"""The `usage_limits` table: append a reading, and read the live ones back two
ways — the highest under each reset, and each window's newest.

A reading is one subscription limit window as a status line payload reported
it — how much of it was used and when it resets. Which reading of a window is
current is panel/usage_row.py's judgement, per
notes/features/telemetry/adrs/usageFromStatusLine.md.
"""

from collections import namedtuple

from panel.repository import sqlite
from panel.repository.schema import TableSchema

SCHEMA = TableSchema(
    table="usage_limits",
    columns=(("id", "INTEGER PRIMARY KEY AUTOINCREMENT"),
             ("at", "TEXT NOT NULL"),
             ("session_id", "TEXT"),
             ("limit_window", "TEXT NOT NULL"),
             ("used_percentage", "REAL NOT NULL"),
             ("resets_at", "INTEGER NOT NULL")),
    index=("usage_limits_by_reset", "resets_at"))

Entry = SCHEMA.row("Entry")

LimitReading = namedtuple("LimitReading",
                          "limit_window used_percentage resets_at")

_SELECT_LIVE_READINGS = """
SELECT limit_window,
       MAX(used_percentage),
       resets_at
FROM usage_limits
WHERE resets_at > ?
GROUP BY limit_window, resets_at
ORDER BY limit_window, resets_at
"""

_SELECT_NEWEST_READINGS = """
SELECT limit_window,
       used_percentage,
       resets_at
FROM usage_limits
WHERE id IN (SELECT MAX(id)
             FROM usage_limits
             WHERE resets_at > ?
             GROUP BY limit_window)
ORDER BY limit_window
"""


def append(db_path, entry):
    """One Entry as a row; `at` filled by the caller from panel.clock.now_iso().

    Returns whether it was written. The NOT NULLs refuse a reading that cannot
    say which window it is, how much of it is used, or when it resets.
    """
    return sqlite.insert(db_path, SCHEMA, tuple(entry))


def live_readings(connection, now_epoch):
    """One LimitReading per (window, reset) still ahead of `now_epoch`, with
    the highest percentage any session reported for it: a window's use only
    climbs until it resets, so a lower figure is a session that has not heard
    since."""
    return sqlite.run_read(connection, _SELECT_LIVE_READINGS, (now_epoch,),
                           _rows_as(LimitReading), ())


def newest_readings(connection, now_epoch):
    """One LimitReading per window still ahead of `now_epoch`: the last one
    written, whatever its reset and figure — how a source that never repeats a
    stale figure is read, so a reset by hand shows at once."""
    return sqlite.run_read(connection, _SELECT_NEWEST_READINGS, (now_epoch,),
                           _rows_as(LimitReading), ())


def _rows_as(record):
    """An extractor reading every raw row back as one `record`."""
    def extract(rows):
        return tuple(record(*row) for row in rows)
    return extract
