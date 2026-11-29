"""One tick of the panel: which sessions to draw, what each one holds, and the
usage limits drawn above them all.

Nothing here touches a terminal. Every session query of a tick rides one
read-only connection that the tick opens and closes, and the usage readings
one of their own, as UsageReadings; a caller wanting a tick's numbers without
a screen calls poll_all and usage_readings and formats them itself.
"""

from collections import namedtuple
from datetime import datetime, timedelta

from panel import clock
from panel.repository import (compaction_repository, event_repository,
                              file_read_repository, sqlite,
                              usage_limit_repository)

SessionPoll = namedtuple(
    "SessionPoll",
    "read_totals skills models efforts names contexts agents reads kept_from "
    "compactions compaction_contexts",
    defaults=((),) * 7 + (None, 0, ()))

UsageReadings = namedtuple("UsageReadings", "live newest",
                           defaults=((), ()))


class ShownSessions:
    """Every session one run has drawn, in first-seen order: the window
    admits a session and nothing ever evicts it;
    notes/features/telemetry/adrs/oneTreePerSession.md."""

    def __init__(self):
        self._shown = []

    def update(self, active):
        """The sessions to draw now: the active ones, then the quiet ones,
        first-seen order kept inside each group."""
        for session_id in active:
            if session_id not in self._shown:
                self._shown.append(session_id)
        busy = set(active)
        return ([session_id for session_id in self._shown
                 if session_id in busy]
                + [session_id for session_id in self._shown
                   if session_id not in busy])


def poll_all(db_path, session_id, window_minutes, shown=None, now=None):
    """One tick as a comparable tuple of (session id, SessionPoll) pairs in
    drawing order, every query on one connection and one snapshot of it,
    opened and closed here;
    notes/features/telemetry/adrs/panelCountsEverySecond.md."""
    connection = sqlite.read_connection(db_path)
    sqlite.hold_snapshot(connection)
    try:
        drawn = sessions_to_draw(connection, session_id, window_minutes,
                                 shown, now)
        return tuple((drawn_id, poll(connection, drawn_id))
                     for drawn_id in drawn)
    finally:
        if connection is not None:
            connection.close()


def poll(connection, session_id):
    """Past the body cap because it is one query per SessionPoll field: one
    session's nine lists off one connection, with when it last compacted and
    how many times it has.

    The skills and the read totals are cut at the session's last compaction,
    so the frame shows what the session still holds rather than everything it
    ever held; notes/features/telemetry/adrs/cutAtTheCompaction.md. The
    individual reads and the context either side of each compaction ride
    this same tick rather than being queried by the page, the reads uncut so
    the page keeps the record of what was dropped;
    notes/features/telemetry/adrs/truncatedIdLinks.md.
    """
    kept_from = event_repository.compaction_boundary(connection, session_id)
    return SessionPoll(
        kept_from=kept_from,
        compactions=event_repository.compaction_count(connection, session_id),
        compaction_contexts=compaction_repository.by_session(connection,
                                                             session_id),
        read_totals=file_read_repository.totals_by_agent(connection,
                                                         session_id,
                                                         kept_from),
        skills=event_repository.skills_by_agent(connection, session_id,
                                                kept_from),
        models=event_repository.models_by_agent(connection, session_id),
        efforts=event_repository.efforts_by_agent(connection, session_id),
        names=event_repository.names_by_agent(connection, session_id),
        contexts=event_repository.context_by_agent(connection, session_id),
        agents=event_repository.agents_by_session(connection, session_id),
        reads=file_read_repository.reads_by_agent(connection, session_id))


def usage_readings(db_path, now=None):
    """Every usage limit reading whose reset is still ahead, as UsageReadings
    — the highest under each reset and each window's newest, off one snapshot
    of a connection opened and closed here: no reading shares a row with any
    session, so nothing is gained riding theirs; `now` is an aware datetime
    for tests."""
    epoch = int(_now(now).timestamp())
    connection = sqlite.read_connection(db_path)
    sqlite.hold_snapshot(connection)
    try:
        return UsageReadings(
            live=usage_limit_repository.live_readings(connection, epoch),
            newest=usage_limit_repository.newest_readings(connection, epoch))
    finally:
        if connection is not None:
            connection.close()


def sessions_to_draw(connection, session_id, window_minutes, shown=None,
                     now=None):
    """The sessions one tick covers, in drawing order: a named session alone
    whatever the window, else the window's active ones, admitted through
    `shown` when the caller keeps one and filtered when not."""
    if session_id is not None:
        return [session_id]
    active = recently_active(connection, window_minutes, now)
    return active if shown is None else shown.update(active)


def recently_active(connection, window_minutes, now=None):
    """Sessions with a row inside the window in either table, each once:
    readers first, then the rest, since an id in one table says nothing
    about where it falls in the other."""
    since = window_start(window_minutes, now)
    sessions = list(file_read_repository.sessions_active_since(connection,
                                                               since))
    seen = set(sessions)
    for session_id in event_repository.sessions_active_since(connection,
                                                             since):
        if session_id not in seen:
            seen.add(session_id)
            sessions.append(session_id)
    return sessions


def window_start(window_minutes, now=None):
    """The window's opening moment as the tables store it: UTC-aware ISO
    from the same clock that stamps every row, which is what makes the
    text comparison in SQL hold; `now` is an aware datetime for tests."""
    return (_now(now) - timedelta(minutes=window_minutes)).isoformat()


def _now(now=None):
    """`now` as given, or the clock that stamps every row as an aware
    datetime."""
    return datetime.fromisoformat(clock.now_iso()) if now is None else now
