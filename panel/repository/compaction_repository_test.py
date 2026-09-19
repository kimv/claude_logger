"""Tests for panel.repository.compaction_repository: append, the one row per
boundary, and a session's compactions read back."""

import pytest

from panel.repository import compaction_repository, sqlite
from panel.repository.compaction_repository import Compaction
from panel.values import MAIN_AGENT_ID

_EARLY = "2026-09-18T11:02:40.118000+00:00"
_LATE = "2026-09-18T12:26:05.392000+00:00"


def _append(db, **fields):
    fields.setdefault("at", _LATE)
    fields.setdefault("session_id", "s1")
    fields.setdefault("agent_id", MAIN_AGENT_ID)
    fields.setdefault("boundary_uuid", "u1")
    fields.setdefault("context_before", 272225)
    fields.setdefault("context_after", 57969)
    return compaction_repository.append(
        str(db), compaction_repository.Entry(**fields))


def _read(db, session_id="s1"):
    connection = sqlite.read_connection(str(db))
    try:
        return compaction_repository.by_session(connection, session_id)
    finally:
        if connection is not None:
            connection.close()


def G_fresh_file_W_append_T_table_created_and_compaction_reads_back(tmp_path):
    db = tmp_path / "db" / "panel.db"
    assert _append(db) is True
    assert _read(db) == (Compaction(MAIN_AGENT_ID, _LATE, 272225, 57969),)


def G_one_boundary_offered_twice_W_append_T_second_refused_one_row(tmp_path):
    db = tmp_path / "panel.db"
    assert _append(db) is True
    assert _append(db, context_after=61052) is False
    assert _read(db) == (Compaction(MAIN_AGENT_ID, _LATE, 272225, 57969),)


@pytest.mark.parametrize("missing", ("at", "session_id", "agent_id",
                                     "boundary_uuid"))
def G_required_field_left_none_W_append_T_false_and_no_row(tmp_path, missing):
    db = tmp_path / "panel.db"
    assert _append(db, **{missing: None}) is False
    assert _read(db) == ()


def G_a_boundary_that_named_no_count_W_append_T_it_lands_with_a_null(
        tmp_path):
    db = tmp_path / "panel.db"
    assert _append(db, context_before=None) is True
    assert _read(db)[0].context_before is None


def G_two_sessions_compacted_out_of_order_W_by_session_T_its_own_oldest_first(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, boundary_uuid="late", at=_LATE, agent_id="kid")
    _append(db, boundary_uuid="other", session_id="s2")
    _append(db, boundary_uuid="early", at=_EARLY, context_before=268640,
            context_after=55521)
    assert _read(db) == (Compaction(MAIN_AGENT_ID, _EARLY, 268640, 55521),
                         Compaction("kid", _LATE, 272225, 57969))


def G_no_database_yet_W_by_session_T_empty(tmp_path):
    assert _read(tmp_path / "absent.db") == ()
