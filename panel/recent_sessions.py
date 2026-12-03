"""The recorded sessions, the one heard from last first, whatever the window:
what `--search` lists.

A row in either table is a session heard from, as it is for panel/poll.py;
notes/features/telemetry/adrs/searchPicksSession.md.
"""

from collections import namedtuple

from panel import claims
from panel.repository import event_repository, file_read_repository, sqlite

RecentSession = namedtuple("RecentSession", "session_id name last_at")


def newest(db_path):
    """Every session as a RecentSession, newest first, read on one connection
    opened and closed here; none for a database nothing has written yet."""
    connection = sqlite.read_connection(db_path)
    sqlite.hold_snapshot(connection)
    try:
        return tuple(RecentSession(session_id, _name(connection, session_id),
                                   last_at)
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


def _name(connection, session_id):
    """The name the session's own line on a frame carries, or None."""
    return claims.session_name(
        event_repository.names_by_agent(connection, session_id))
