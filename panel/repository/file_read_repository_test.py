"""Tests for panel.repository.file_read_repository: append, totals, activity
and the newest sessions."""

import pytest

from panel.repository import event_repository
from panel.repository import file_read_repository
from panel.repository import schema
from panel.repository import sqlite

_T1 = "2026-08-31T10:00:01+00:00"
_T2 = "2026-08-31T10:00:02+00:00"
_T3 = "2026-08-31T10:00:03+00:00"
_T4 = "2026-08-31T10:00:04+00:00"


def _append(db, **fields):
    fields.setdefault("at", _T1)
    fields.setdefault("session_id", "s1")
    fields.setdefault("agent_id", "a1")
    entry = file_read_repository.Entry(**fields)
    assert file_read_repository.append(str(db), entry) is True


def _read(db, query, argument):
    return _ask(db, query, argument)


def _ask(db, query, *arguments):
    connection = sqlite.read_connection(str(db))
    try:
        return query(connection, *arguments)
    finally:
        connection.close()


def G_fresh_file_W_append_T_database_created_and_row_lands(tmp_path):
    db = tmp_path / "db" / "panel.db"
    _append(db, at=_T1, chars=120,
            estimate_of=file_read_repository.OUTPUT_ESTIMATE)
    assert db.exists()
    totals = _read(db, file_read_repository.totals_by_agent, "s1")
    assert totals == (file_read_repository.AgentTotals(
        "a1", None, 1, 120, 0, 1, _T1),)


@pytest.mark.parametrize("missing", ("at", "session_id", "agent_id"))
def G_required_field_left_none_W_append_T_false_and_no_row(tmp_path, missing):
    db = tmp_path / "panel.db"
    fields = {"at": _T1, "session_id": "s1", "agent_id": "a1", missing: None}
    entry = file_read_repository.Entry(**fields)
    assert file_read_repository.append(str(db), entry) is False
    assert _read(db, file_read_repository.totals_by_agent, "s1") == ()


def G_measured_and_unmeasured_reads_W_totals_T_sum_skips_null_and_counts_it(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, chars=100)
    _append(db, at=_T2, chars=None)
    _append(db, at=_T3, chars=50)
    totals = _read(db, file_read_repository.totals_by_agent, "s1")
    assert totals == (file_read_repository.AgentTotals(
        "a1", None, 3, 150, 1, 1, _T3),)
    assert totals[0].unmeasured == 1


def G_only_unmeasured_reads_W_totals_T_chars_none_never_zero(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, chars=None)
    _append(db, at=_T2, chars=None)
    totals = _read(db, file_read_repository.totals_by_agent, "s1")
    assert totals[0].chars is None
    assert totals[0].unmeasured == 2
    assert totals[0].files == 2


def G_parent_disagreement_W_totals_T_groups_kept_in_min_id_order(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, chars=10)
    _append(db, at=_T2, agent_id="a2", parent_agent_id="a1", chars=20)
    _append(db, at=_T3, parent_agent_id="p", chars=30)
    _append(db, at=_T4, chars=40)
    _append(db, at=_T4, session_id="s2", chars=5)
    totals = _read(db, file_read_repository.totals_by_agent, "s1")
    assert totals == (
        file_read_repository.AgentTotals("a1", None, 2, 50, 0, 1, _T4),
        file_read_repository.AgentTotals("a2", "a1", 1, 20, 0, 2, _T2),
        file_read_repository.AgentTotals("a1", "p", 1, 30, 0, 3, _T3))


def G_sliding_window_W_sessions_active_since_T_order_stable_quiet_dropped(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, session_id="s-old")
    _append(db, at=_T2, session_id="s-new")
    _append(db, at=_T3, session_id="s-old")
    active = _read(db, file_read_repository.sessions_active_since, _T2)
    assert active == ("s-old", "s-new")
    later = _read(db, file_read_repository.sessions_active_since, _T3)
    assert later == ("s-old",)


def G_three_sessions_W_sessions_last_seen_T_each_once_newest_first(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, session_id="s-long")
    _append(db, at=_T2, session_id="s-quiet")
    _append(db, at=_T3, session_id="s-later")
    _append(db, at=_T4, session_id="s-long")
    assert _ask(db, file_read_repository.sessions_last_seen) == (
        event_repository.SessionSeen("s-long", _T4),
        event_repository.SessionSeen("s-later", _T3),
        event_repository.SessionSeen("s-quiet", _T2))


def G_rows_naming_no_session_or_no_agent_W_sessions_last_seen_T_left_out(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, session_id="s1")
    _append(db, at=_T2, session_id="")
    _append(db, at=_T3, session_id="s-agentless", agent_id="")
    assert _ask(db, file_read_repository.sessions_last_seen) == (
        event_repository.SessionSeen("s1", _T1),)


def G_a_boundary_W_totals_by_agent_T_only_reads_at_or_after_it(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, chars=1000)
    _append(db, at=_T2, chars=200)
    _append(db, at=_T3, chars=30)
    _append(db, at=_T4, chars=4)
    connection = sqlite.read_connection(str(db))
    try:
        kept = file_read_repository.totals_by_agent(connection, "s1", _T3)
        assert (kept[0].files, kept[0].chars) == (2, 34)
        whole = file_read_repository.totals_by_agent(connection, "s1")
        assert (whole[0].files, whole[0].chars) == (4, 1234)
    finally:
        connection.close()


def G_database_without_file_reads_table_W_every_read_T_fallback_empty(tmp_path):
    db = tmp_path / "panel.db"
    other = schema.TableSchema(
        "other", (("id", "INTEGER PRIMARY KEY"), ("at", "TEXT")))
    assert sqlite.insert(str(db), other, (_T1,)) is True
    assert _read(db, file_read_repository.totals_by_agent, "s1") == ()
    assert _read(db, file_read_repository.sessions_active_since, _T1) == ()
    assert _ask(db, file_read_repository.sessions_last_seen) == ()
