"""Tests for panel.poll: which sessions a tick covers, what it holds, and
that the whole tick rides one connection."""

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from panel import poll
from panel.repository import (compaction_repository, event_repository,
                              file_read_repository, sqlite,
                              usage_limit_repository)
from panel.repository.compaction_repository import Compaction
from panel.repository.event_repository import AgentCompactions
from panel.repository.usage_limit_repository import LimitReading
from panel.values import MAIN_AGENT_ID

NOW = datetime(2026, 8, 30, 14, 7, 3, 482516, tzinfo=timezone.utc)


def minutes_ago(count):
    return (NOW - timedelta(minutes=count)).isoformat()


def read(db_path, session_id, when, agent_id=MAIN_AGENT_ID, parent=None,
         chars=400):
    assert file_read_repository.append(db_path, file_read_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        parent_agent_id=parent, tool_name="Read", file_path="some.py",
        chars=chars))


def logged(db_path, session_id, when, agent_id=MAIN_AGENT_ID, **fields):
    assert event_repository.append(db_path, event_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        **fields))


def fresh(tmp_path):
    return str(tmp_path / "panel.db")


def active(db_path, window_minutes=15.0):
    connection = sqlite.read_connection(db_path)
    try:
        return poll.recently_active(connection, window_minutes, NOW)
    finally:
        connection.close()


def G_a_session_is_named_W_sessions_to_draw_T_it_alone_and_no_query_runs():
    assert poll.sessions_to_draw(None, "named", 15.0, now=NOW) == ["named"]


def G_a_named_session_quiet_for_hours_W_poll_all_T_it_is_still_drawn(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "quiet", 300)
    polls = poll.poll_all(db_path, "quiet", 15.0, now=NOW)
    assert [session_id for session_id, _ in polls] == ["quiet"]
    assert len(polls[0][1].read_totals) == 1


def G_a_reader_and_a_logger_W_recently_active_T_both_drawn_reader_first(
        tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "logger", 10, model="sonnet")
    read(db_path, "reader", 1)
    assert active(db_path) == ["reader", "logger"]


def G_a_session_in_both_tables_W_recently_active_T_it_appears_once(tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "busy", 2)
    logged(db_path, "busy", 2, skill="notes")
    assert active(db_path) == ["busy"]


def G_a_session_quiet_before_the_window_W_recently_active_T_not_drawn(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "stale", 40)
    logged(db_path, "stale", 40)
    read(db_path, "fresh", 1)
    assert active(db_path) == ["fresh"]


def G_a_wider_window_W_recently_active_T_the_older_session_comes_back(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "older", 40)
    read(db_path, "newer", 1)
    assert active(db_path, 15.0) == ["newer"]
    assert active(db_path, 60.0) == ["older", "newer"]


def G_a_session_starts_after_the_first_tick_W_recently_active_again_T_it_has_joined(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "first", 5)
    before = active(db_path)
    read(db_path, "second", 1)
    assert before == ["first"]
    assert active(db_path) == ["first", "second"]


def G_no_session_active_W_poll_all_T_empty_tuple(tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "long_gone", 200)
    assert poll.poll_all(db_path, None, 15.0, now=NOW) == ()


def G_two_active_sessions_W_poll_all_T_the_ids_are_part_of_the_value(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "first", 5)
    read(db_path, "second", 1)
    both = poll.poll_all(db_path, None, 15.0, now=NOW)
    assert [session_id for session_id, _ in both] == ["first", "second"]
    assert both != poll.poll_all(db_path, "first", 15.0, now=NOW)


def G_the_same_rows_twice_W_poll_all_twice_T_the_ticks_compare_equal(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "steady", 1)
    logged(db_path, "steady", 1, model="opus", context_tokens=1200)
    first = poll.poll_all(db_path, None, 15.0, now=NOW)
    assert first == poll.poll_all(db_path, None, 15.0, now=NOW)


def G_two_sessions_to_draw_W_poll_all_T_one_connection_opened_and_closed(
        tmp_path, monkeypatch):
    db_path = fresh(tmp_path)
    read(db_path, "first", 5)
    logged(db_path, "second", 1, model="sonnet")
    opened = []
    real = sqlite.read_connection

    def counting(path):
        opened.append(real(path))
        return opened[-1]

    monkeypatch.setattr(poll.sqlite, "read_connection", counting)
    polls = poll.poll_all(db_path, None, 15.0, now=NOW)
    assert [session_id for session_id, _ in polls] == ["first", "second"]
    assert len(opened) == 1
    with pytest.raises(sqlite3.ProgrammingError):
        opened[0].execute("SELECT 1")


def G_a_query_raises_mid_tick_W_poll_all_T_connection_closed_error_raised(
        tmp_path, monkeypatch):
    db_path = fresh(tmp_path)
    read(db_path, "first", 1)
    opened = []
    real = sqlite.read_connection

    def counting(path):
        opened.append(real(path))
        return opened[-1]

    def failing(connection, session_id):
        raise RuntimeError("drifted")

    monkeypatch.setattr(poll.sqlite, "read_connection", counting)
    monkeypatch.setattr(poll, "poll", failing)
    with pytest.raises(RuntimeError):
        poll.poll_all(db_path, None, 15.0, now=NOW)
    with pytest.raises(sqlite3.ProgrammingError):
        opened[0].execute("SELECT 1")


def G_no_database_yet_W_poll_all_T_nothing_drawn_and_a_named_one_empty(
        tmp_path):
    db_path = str(tmp_path / "missing" / "panel.db")
    assert poll.poll_all(db_path, None, 15.0, now=NOW) == ()
    assert poll.poll_all(db_path, "named", 15.0, now=NOW) == (
        ("named", poll.SessionPoll(read_totals=())),)


def G_a_window_of_fifteen_minutes_W_window_start_T_fifteen_minutes_back():
    assert poll.window_start(15.0, NOW) == (
        NOW - timedelta(minutes=15)).isoformat()


def G_no_now_given_W_window_start_T_utc_aware_in_the_stored_format():
    since = datetime.fromisoformat(poll.window_start(1.0))
    assert since.tzinfo == timezone.utc
    assert poll.window_start(1.0).endswith("+00:00")


def polled(tmp_path):
    """One session's tick off a database where the main thread read once
    and logged a model, effort, names, a context and a skill, and a child
    agent logged its parent."""
    db_path = fresh(tmp_path)
    read(db_path, "s1", 1)
    logged(db_path, "s1", 1, model="claude-opus-5", effort="high",
           agent_name="kim", session_name="v2", context_tokens=383412)
    logged(db_path, "s1", 1, skill="notes")
    logged(db_path, "s1", 1, agent_id="kid", parent_agent_id=MAIN_AGENT_ID)
    connection = sqlite.read_connection(db_path)
    try:
        return poll.poll(connection, "s1")
    finally:
        connection.close()


def G_an_agent_logged_model_effort_and_names_W_poll_T_those_lists_carry_them(
        tmp_path):
    tick = polled(tmp_path)
    assert len(tick.read_totals) == 1
    assert [row.model for row in tick.models if row.model] == ["claude-opus-5"]
    assert [row.effort for row in tick.efforts if row.effort] == ["high"]
    assert [(row.agent_name, row.session_name) for row in tick.names
            if row.agent_name] == [("kim", "v2")]


def G_an_agent_logged_skill_context_and_a_child_W_poll_T_those_lists_carry_them(
        tmp_path):
    tick = polled(tmp_path)
    assert [row.skill for row in tick.skills] == ["notes"]
    assert [(row.agent_id, row.context_tokens) for row in tick.contexts] == [
        (MAIN_AGENT_ID, 383412)]
    assert [row.agent_id for row in tick.agents] == [MAIN_AGENT_ID, "kid"]


def G_a_compacted_session_W_poll_T_frame_cut_at_the_boundary_reads_whole(
        tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 30, skill="unslop")
    read(db_path, "s1", 30, chars=900)
    logged(db_path, "s1", 10, start_source="compact")
    logged(db_path, "s1", 10, skill="notes")
    read(db_path, "s1", 5, chars=100)
    tick = poll.poll_all(db_path, "s1", 60.0, now=NOW)[0][1]
    assert tick.kept_from == minutes_ago(10)
    assert [row.skill for row in tick.skills] == ["notes"]
    assert [(row.files, row.chars) for row in tick.read_totals] == [(1, 100)]
    assert len(tick.reads) == 2


def G_a_session_that_never_compacted_W_poll_T_nothing_is_cut(tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 30, start_source="startup", skill=None)
    logged(db_path, "s1", 30, skill="unslop")
    read(db_path, "s1", 30, chars=900)
    read(db_path, "s1", 5, chars=100)
    tick = poll.poll_all(db_path, "s1", 60.0, now=NOW)[0][1]
    assert tick.kept_from is None
    assert [row.skill for row in tick.skills] == ["unslop"]
    assert [(row.files, row.chars) for row in tick.read_totals] == [(2, 1000)]


def G_only_read_totals_given_W_a_SessionPoll_is_made_T_the_rest_default_empty():
    tick = poll.SessionPoll(read_totals=("x",))
    assert tick.skills == tick.models == tick.efforts == ()
    assert tick.names == tick.contexts == tick.agents == tick.reads == ()
    assert tick.kept_from is None
    assert tick.compactions == ()
    assert tick.compaction_contexts == ()
    assert tick._fields == ("read_totals", "skills", "models", "efforts",
                            "names", "contexts", "agents", "reads",
                            "kept_from", "compactions", "compaction_contexts")


def G_a_session_that_compacted_twice_W_poll_T_the_tick_counts_both(tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 30, start_source="startup")
    logged(db_path, "s1", 20, start_source="compact")
    logged(db_path, "s1", 10, start_source="compact")
    logged(db_path, "s1", 10, skill="notes")
    tick = poll.poll_all(db_path, "s1", 60.0, now=NOW)[0][1]
    assert tick.compactions == (AgentCompactions(MAIN_AGENT_ID, 2),)
    assert tick.kept_from == minutes_ago(10)


def compacted(db_path, session_id, when, uuid, before, after,
              agent_id=MAIN_AGENT_ID):
    assert compaction_repository.append(db_path, compaction_repository.Entry(
        at=minutes_ago(when), session_id=session_id, agent_id=agent_id,
        boundary_uuid=uuid, context_before=before, context_after=after))


def G_two_agents_compacted_W_poll_T_the_tick_carries_each_pair_oldest_first(
        tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 30, start_source="startup")
    compacted(db_path, "s1", 10, "u2", 268640, 55521, agent_id="kid")
    compacted(db_path, "s1", 20, "u1", 272225, 57969)
    compacted(db_path, "s2", 15, "u3", 1, 2)
    tick = poll.poll_all(db_path, "s1", 60.0, now=NOW)[0][1]
    assert tick.compaction_contexts == (
        Compaction(MAIN_AGENT_ID, minutes_ago(20), 272225, 57969),
        Compaction("kid", minutes_ago(10), 268640, 55521))


def G_a_database_from_before_the_table_W_poll_T_no_compactions_and_no_error(
        tmp_path):
    db_path = fresh(tmp_path)
    logged(db_path, "s1", 30, start_source="compact")
    tick = poll.poll_all(db_path, "s1", 60.0, now=NOW)[0][1]
    assert tick.compactions == (AgentCompactions(MAIN_AGENT_ID, 1),)
    assert tick.compaction_contexts == ()


def G_sessions_seen_over_ticks_W_update_T_admitted_in_first_seen_order():
    shown = poll.ShownSessions()
    assert shown.update(["a"]) == ["a"]
    assert shown.update(["a", "b"]) == ["a", "b"]
    assert shown.update(["c", "a", "b"]) == ["a", "b", "c"]


def G_a_session_gone_quiet_W_update_T_still_drawn_below_the_active_ones():
    shown = poll.ShownSessions()
    shown.update(["a", "b", "c"])
    assert shown.update(["c"]) == ["c", "a", "b"]
    assert shown.update([]) == ["a", "b", "c"]
    assert shown.update(["b"]) == ["b", "a", "c"]


def G_a_shown_record_kept_W_sessions_to_draw_across_ticks_T_quiet_one_stays(
        tmp_path):
    db_path = fresh(tmp_path)
    read(db_path, "early", 12)
    read(db_path, "late", 1)
    shown = poll.ShownSessions()
    connection = sqlite.read_connection(db_path)
    try:
        wide = poll.sessions_to_draw(connection, None, 15.0, shown, NOW)
        narrow = poll.sessions_to_draw(connection, None, 5.0, shown, NOW)
        filtered = poll.sessions_to_draw(connection, None, 5.0, now=NOW)
    finally:
        connection.close()
    assert wide == ["early", "late"]
    assert narrow == ["late", "early"]
    assert filtered == ["late"]


def limit(db_path, window, used, resets_at):
    assert usage_limit_repository.append(db_path, usage_limit_repository.Entry(
        at=NOW.isoformat(), session_id="s1", limit_window=window,
        used_percentage=used, resets_at=resets_at, asked=0))


def G_a_live_and_a_spent_reading_W_usage_readings_T_only_the_live_one(
        tmp_path):
    db_path = fresh(tmp_path)
    now = int(NOW.timestamp())
    limit(db_path, "five_hour", 80.0, now - 1)
    limit(db_path, "five_hour", 3.0, now + 18_000)
    assert poll.usage_readings(db_path, now=NOW) == (
        LimitReading("five_hour", 3.0, now + 18_000),)


def G_no_database_yet_W_usage_readings_T_empty(tmp_path):
    assert poll.usage_readings(fresh(tmp_path), now=NOW) == ()
