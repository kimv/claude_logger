"""Tests for panel.recent_sessions: which sessions are listed, in what order,
and what each is called."""

from datetime import datetime, timedelta, timezone

from panel import recent_sessions
from panel.recent_sessions import RecentSession
from panel.repository import event_repository, file_read_repository
from panel.values import MAIN_AGENT_ID, UNKNOWN_SESSION_NAME

NOW = datetime(2026, 8, 30, 14, 7, 3, 482516, tzinfo=timezone.utc)


def minutes_ago(count):
    return (NOW - timedelta(minutes=count)).isoformat()


def read(db_path, session_id, when):
    assert file_read_repository.append(db_path, file_read_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=MAIN_AGENT_ID))


def logged(db_path, session_id, when, name=None, agent_id=MAIN_AGENT_ID,
           **columns):
    assert event_repository.append(db_path, event_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        session_name=name, **columns))


def fresh(tmp_path):
    return str(tmp_path / "panel.db")


def ids(db_path):
    return [session.session_id for session in recent_sessions.newest(db_path)]


def G_sessions_quiet_for_days_W_newest_T_listed_newest_first(tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "week", 10_080)
    logged(db_path, "month", 43_200)
    logged(db_path, "hour", 60)
    assert ids(db_path) == ["hour", "week", "month"]


def G_a_session_in_both_tables_W_newest_T_once_at_its_newest_row(tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "reader", 50, "notes")
    logged(db_path, "logger", 20)
    read(db_path, "reader", 10)
    read(db_path, "logger", 40)
    assert recent_sessions.newest(db_path) == (
        RecentSession("reader", "notes", minutes_ago(10)),
        RecentSession("logger", None, minutes_ago(20)))


def G_a_session_that_only_read_W_newest_T_listed_with_no_name(tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "reader", 5)
    assert recent_sessions.newest(db_path) == (
        RecentSession("reader", None, minutes_ago(5)),)


def G_sessions_in_one_table_each_W_newest_T_the_two_tables_interleaved(
        tmp_path):
    db_path = fresh(tmp_path)
    for index in range(2):
        logged(db_path, "logger{}".format(index), 2 * index + 1)
        read(db_path, "reader{}".format(index), 2 * index + 2)
    assert ids(db_path) == ["logger0", "reader0", "logger1", "reader1"]


def G_a_session_named_late_W_newest_T_the_name_the_frame_would_draw(tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 9, UNKNOWN_SESSION_NAME)
    logged(db_path, "s1", 8, "notes")
    logged(db_path, "s1", 7, UNKNOWN_SESSION_NAME, agent_id="agent-kid1")
    logged(db_path, "s2", 99, UNKNOWN_SESSION_NAME)
    assert [session.name for session in recent_sessions.newest(db_path)] == [
        "notes", None]


def G_a_session_with_subagents_W_newest_T_its_context_compactions_and_count(
        tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 9, context_tokens=200_000)
    for when in (8, 7):
        logged(db_path, "s1", when,
               start_source=event_repository.COMPACT_SOURCE)
    logged(db_path, "s1", 6, context_tokens=40_000)
    logged(db_path, "s1", 5, agent_id="kid1", parent_agent_id=MAIN_AGENT_ID,
           context_tokens=9_000)
    logged(db_path, "s1", 4, agent_id="kid2", parent_agent_id="kid1")
    assert recent_sessions.newest(db_path) == (
        RecentSession("s1", None, minutes_ago(4), 40_000, 2, 2),)


def G_a_stop_that_names_nothing_W_newest_T_not_counted_as_a_subagent(tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 9)
    logged(db_path, "s1", 8, agent_id="typeless")
    assert recent_sessions.newest(db_path)[0].subagents == 0


def G_no_database_yet_W_newest_T_empty_and_none_is_made(tmp_path):
    assert recent_sessions.newest(fresh(tmp_path)) == ()
    assert list(tmp_path.iterdir()) == []
