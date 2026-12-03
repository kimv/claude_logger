"""The recorded sessions, the one heard from last first, whatever the window:
what `--search` lists.

A row in either table is a session heard from, as it is for panel/poll.py, and
each session's facts are read off the tree picking it would draw;
notes/features/telemetry/adrs/searchPicksSession.md.
"""

from collections import namedtuple

from panel import claims, poll, tree
from panel.repository import event_repository, file_read_repository, sqlite

RecentSession = namedtuple(
    "RecentSession",
    "session_id name last_at context compactions subagents",
    defaults=(None, 0, 0))


def newest(db_path):
    """Every session as a RecentSession, newest first, read on one connection
    opened and closed here; none for a database nothing has written yet."""
    connection = sqlite.read_connection(db_path)
    sqlite.hold_snapshot(connection)
    try:
        return tuple(_recent(connection, session_id, last_at)
                     for session_id, last_at in _last_heard(connection))
    finally:
        if connection is not None:
            connection.close()


def _last_heard(connection):
    """(session id, its newest stamp in either table), newest first."""
    last_at = {}
    for seen in (event_repository.sessions_last_seen(connection)
                 + file_read_repository.sessions_last_seen(connection)):
        last_at[seen.session_id] = claims.latest(
            last_at.get(seen.session_id), seen.last_at)
    return sorted(last_at.items(), key=lambda heard: heard[1], reverse=True)


def _recent(connection, session_id, last_at):
    """One session as its own line on a frame has it: the name, the main
    thread's context, the compactions, and a count of every subagent drawn."""
    drawn = tree.build(session_id, poll.poll(connection, session_id))
    return RecentSession(session_id, drawn.session_name, last_at,
                         drawn.main_context, drawn.compactions,
                         len(tree.flatten(drawn)))
