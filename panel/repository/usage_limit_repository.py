"""The `usage_limits` table: append a reading, and read the live ones back as
the highest under each reset since each window's newest asked reading.

A reading is one subscription limit window as a status line payload, or a
headless Claude Code asked for its `/usage` body, reported it — how much of it
was used and when it resets. Which reset of a window is current is
panel/usage_row.py's judgement, per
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
             ("resets_at", "INTEGER NOT NULL"),
             ("asked", "INTEGER NOT NULL")),
    index=("usage_limits_by_reset", "resets_at"))

Entry = SCHEMA.row("Entry")

LimitReading = namedtuple("LimitReading",
                          "limit_window used_percentage resets_at")

_SELECT_LIVE_READINGS = """
WITH cut AS (
    SELECT limit_window,
           MAX(id) AS from_id
    FROM usage_limits
    WHERE resets_at > ? AND asked = 1
    GROUP BY limit_window)
SELECT reading.limit_window,
       MAX(reading.used_percentage),
       reading.resets_at
FROM usage_limits AS reading
LEFT JOIN cut ON cut.limit_window = reading.limit_window
WHERE reading.resets_at > ?
  AND reading.id >= COALESCE(cut.from_id, 0)
GROUP BY reading.limit_window, reading.resets_at
ORDER BY reading.limit_window, reading.resets_at
"""


def append(db_path, entry):
    """One Entry as a row; `at` filled by the caller from panel.clock.now_iso().

    Returns whether it was written. The NOT NULLs refuse a reading that cannot
    say which window it is, how much of it is used, when it resets, or whether
    it was asked.
    """
    return sqlite.insert(db_path, SCHEMA, tuple(entry))


def live_readings(connection, now_epoch):
    """One LimitReading per (window, reset) still ahead of `now_epoch`, with
    the highest percentage reported since the window's newest asked reading,
    or ever when none was asked: a status line figure under the highest is a
    session that has not heard since, and an ask is never stale, so a reset
    by hand shows at the next one."""
    return sqlite.run_read(connection, _SELECT_LIVE_READINGS,
                           (now_epoch, now_epoch), _rows_as(LimitReading), ())


def _rows_as(record):
    """An extractor reading every raw row back as one `record`."""
    def extract(rows):
        return tuple(record(*row) for row in rows)
    return extract
