"""Reads back what a driven session logged, as rows rather than as text.

This is the assertion side of an end to end test. A scenario notes the last row
id before it starts a session, runs one, and then asks here for what landed
after that id and under that session's id — which is what keeps a run's
assertions clear of every other session writing to the same database. The note
that asked for these tests defers data separation to a later iteration, so the
tests share the live database and separate themselves by session id instead.

Nothing here parses a printed line. log_tail.py renders rows for a person to
read, colours and separators included; a test wants the fields, and log_store
hands those over already typed. So this reads the same table log_tail.py reads,
through the same read-only functions, and skips the formatting entirely.

Rows are waited for rather than read once. Every hook is its own short lived
process, so `claude -p` returning means the session ended, not that the last
hook has finished its write.
"""

import time

import project_paths  # noqa: F401  (puts logger/ and logger/hook/ on the path)

import log_store
from logger import LogsConfig

# Long enough for a hook process to be scheduled, write its row and exit, short
# enough that a row which is never coming fails the test rather than hanging it.
_WAIT_TIMEOUT_SECONDS = 10.0
_POLL_INTERVAL_SECONDS = 0.25


def db_path():
    """The database a live session writes to.

    LogsConfig resolves logs.config's relative roots against logger/, not
    against the caller's cwd, so this is the same file the hooks write and
    log_tail.py prints — no matter where pytest was started from.
    """
    return LogsConfig().db_path


def latest_id():
    """The last row id already in the table. Where a scenario starts reading."""
    return log_store.latest_id(db_path())


def rows_since(last_id):
    """Every row written after last_id, oldest first."""
    return log_store.read_since(db_path(), last_id)


def rows_for_session(last_id, session_id):
    """Rows written after last_id by one session, oldest first.

    The session id comes from the driven run itself, so this is narrower than
    "what appeared while the test ran": a row from Kim's own session, or from a
    second test running beside this one, is not this run's evidence.
    """
    return [row for row in rows_since(last_id)
            if row.session_id == session_id]


def wait_for_title(last_id, session_id, title,
                   timeout=_WAIT_TIMEOUT_SECONDS):
    """The first row with this title from this session, or None if it never came.

    Polls, because the hook that writes the row is a separate process that may
    still be running when the session it belongs to has already exited.
    """
    deadline = time.monotonic() + timeout
    while True:
        for row in rows_for_session(last_id, session_id):
            if row.title == title:
                return row
        if time.monotonic() >= deadline:
            return None
        time.sleep(_POLL_INTERVAL_SECONDS)
