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
    """This session's rows, once every one of these titles has appeared."""
    wanted = set(titles)
    return wait_for(last_id, session_id,
                    lambda rows: wanted <= {row.title for row in rows},
                    logs_root=logs_root, timeout=timeout)


def wait_for(last_id, session_id, is_complete,
             logs_root=None, timeout=_WAIT_TIMEOUT_SECONDS):
    """This session's rows, once is_complete says they are all there.

    A title appearing is enough for most scenarios, and wait_for_titles says
    so in one line. One that spawns has to wait on a shape instead — two
    distinct subagents having started, say — because the same title arriving
    twice is not the same fact as it arriving once.

    Returns what it has when the timeout runs out rather than nothing at all,
    so a scenario that timed out can say which rows did land — a session that
    started and never finished and a hook that is not registered look nothing
    alike in a failure message, and both look like None.
    """
    deadline = time.monotonic() + timeout
    while True:
        rows = rows_for_session(last_id, session_id, logs_root)
        if is_complete(rows):
            return rows
        if time.monotonic() >= deadline:
            return rows
        time.sleep(_POLL_INTERVAL_SECONDS)


def wait_for_message(last_id, session_id, title, message,
                     logs_root=None, timeout=_WAIT_TIMEOUT_SECONDS):
    """This session's rows, once one carries this title and this message.

    wait_for_titles is not enough for a `Skill Triggered` row. The skill loader
    hook writes one per auto-loaded skill at session start, so that title is
    already in the table before the model has reached for anything, and waiting
    on the title alone returns before the row the scenario is about has landed —
    see notes/features/hook/adrs/A loaded skill is logged by the loader.md.
    """
    return wait_for(
        last_id, session_id,
        lambda rows: first_with_message(rows, title, message) is not None,
        logs_root=logs_root, timeout=timeout)


def first_with_message(rows, title, message):
    """The earliest of these rows with this title and this message, or None.

    `Skill Triggered` is the one title a session writes for more than one
    reason, so "the skill row" is no longer something a scenario can ask for:
    the rows the loader hook wrote name skills nobody invoked, and they come
    first. A scenario about a skill the model reached for names which skill it
    means instead.
    """
    for row in rows:
        if row.title == title and row.message == message:
            return row
    return None


def first_with_title(rows, title):
    """The earliest of these rows with this title, or None if there is none."""
    for row in rows:
        if row.title == title:
            return row
    return None


def last_with_title(rows, title):
    """The latest of these rows with this title, or None if there is none.

    Not every title arrives once. A session that spawns reports the main
    thread's turn done several times, and only the last of those is the turn
    that ended the session, so which end of the run a scenario means has to be
    said rather than assumed.
    """
    for row in reversed(rows):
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


def rows_for_agent(rows, agent_id):
    """These rows, narrowed to the ones one agent wrote, oldest first.

    A session that spawns logs for several agents at once, so "what did this
    run log" and "what did this agent log" stop being the same question the
    moment there is more than one of them.
    """
    return [row for row in rows if row.agent_id == agent_id]


def agents_with_title(rows, title):
    """The distinct agents that logged this title, in the order they first did.

    The order is what names a chain: the agent the main thread spawned logs
    its Subagent Start before the agent that one spawns can log its own.
    """
    seen = []
    for row in rows:
        if row.title == title and row.agent_id not in seen:
            seen.append(row.agent_id)
    return seen
