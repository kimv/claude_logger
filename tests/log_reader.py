"""Reads back what a driven session logged, as rows rather than as text.

This is the assertion side of an end to end test. A scenario notes the last row
id before it starts a session, runs one, and then asks here for what landed
after that id and under that session's id. Every function here takes the same
logs_root a scenario passed to claude_runner.run: pass none and this reads the
repo's real database, the same one log_tail.py prints; pass the isolated root a
test built and this reads only what that one run wrote, so a second test
running beside it, or Kim's own session, cannot appear in the rows.

Nothing here parses a printed line. log_tail.py renders rows for a person to
read, colours and separators included; a test wants the fields, and log_store
hands those over already typed. So this reads the same table log_tail.py reads,
through the same read-only functions, and skips the formatting entirely.

Rows are waited for rather than read once. Every hook is its own short lived
process, so `claude -p` returning means the session ended, not that the last
hook has finished its write. A scenario asserting on several events waits for
all of them together rather than one at a time: the events are ordered, but the
processes writing them are not, so the last row is not reliably the last write.
"""

import time

import project_paths  # noqa: F401  (puts logger/ and logger/hook/ on the path)

import log_store
from logger import LogsConfig

# Long enough for a hook process to be scheduled, write its row and exit, short
# enough that a row which is never coming fails the test rather than hanging it.
_WAIT_TIMEOUT_SECONDS = 10.0
_POLL_INTERVAL_SECONDS = 0.25


def db_path(logs_root=None):
    """The database a session with this logs_root writes to.

    LogsConfig resolves a relative root against logger/, not against the
    caller's cwd, so this is right no matter where pytest was started from.
    logs_root=None resolves to the repo's real database, matching a
    claude_runner.run() call made without one.
    """
    return LogsConfig(root_path_override=logs_root).db_path


def latest_id(logs_root=None):
    """The last row id already in the table. Where a scenario starts reading."""
    return log_store.latest_id(db_path(logs_root))


def rows_since(last_id, logs_root=None):
    """Every row written after last_id, oldest first."""
    return log_store.read_since(db_path(logs_root), last_id)


def rows_for_session(last_id, session_id, logs_root=None):
    """Rows written after last_id by one session, oldest first.

    The session id comes from the driven run itself, so this is narrower than
    "what appeared while the test ran": a row from Kim's own session, or from a
    second test running beside this one, is not this run's evidence. With an
    isolated logs_root neither could appear here in the first place.
    """
    return [row for row in rows_since(last_id, logs_root)
            if row.session_id == session_id]


def wait_for_titles(last_id, session_id, titles,
                    logs_root=None, timeout=_WAIT_TIMEOUT_SECONDS):
    """This session's rows, once every one of these titles has appeared.

    Returns what it has when the timeout runs out rather than nothing at all,
    so a scenario that timed out can say which titles did land — a session that
    started and never finished and a hook that is not registered look nothing
    alike in a failure message, and both look like None.
    """
    wanted = set(titles)
    deadline = time.monotonic() + timeout
    while True:
        rows = rows_for_session(last_id, session_id, logs_root)
        if wanted <= {row.title for row in rows}:
            return rows
        if time.monotonic() >= deadline:
            return rows
        time.sleep(_POLL_INTERVAL_SECONDS)


def first_with_title(rows, title):
    """The earliest of these rows with this title, or None if there is none."""
    for row in rows:
        if row.title == title:
            return row
    return None


def count_with_title(rows, title):
    """How many of these rows carry this title.

    A session logs exactly one Session Start and one Session End, and one Main
    Agent Work Done per turn, so a count is an assertion in its own right and
    not merely a way to find a row.
    """
    return sum(1 for row in rows if row.title == title)
