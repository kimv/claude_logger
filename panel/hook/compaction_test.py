"""Tests for panel.hook.compaction: the row a compaction writes, whose it is,
and that seeing it again writes nothing."""

import json
import sqlite3

from panel import config
from panel.hook import compaction
from panel.repository import schema_version
from panel.values import MAIN_AGENT_ID

_BOUNDARY_AT = "2026-09-18T12:26:05.392Z"
_STORED_AT = "2026-09-18T12:26:05.392000+00:00"


def _point_env(monkeypatch, tmp_path):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path / "db"))
    monkeypatch.setenv(config.LINEAGE_ROOT_ENV, str(tmp_path / "lineage"))


def _write(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in records))


def _compacted(uuid, pre_tokens, context_after, sidechain=False):
    """A tail holding one boundary and the first call made after it."""
    return [{"type": "system", "subtype": "compact_boundary", "uuid": uuid,
             "timestamp": _BOUNDARY_AT, "isSidechain": sidechain,
             "compactMetadata": {"preTokens": pre_tokens}},
            {"type": "assistant", "isSidechain": sidechain,
             "message": {"model": "m",
                         "usage": {"input_tokens": context_after}}}]


def _rows(tmp_path):
    db = tmp_path / "db" / schema_version.file_name(schema_version.VERSION)
    if not db.exists():
        return []
    try:
        return sqlite3.connect(str(db)).execute(
            "SELECT at, session_id, agent_id, boundary_uuid, context_before, "
            "context_after FROM compactions").fetchall()
    except sqlite3.OperationalError:
        return []


def G_the_main_transcript_shows_a_compaction_W_record_T_one_row_with_both_figures(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    session = tmp_path / "s.jsonl"
    _write(session, _compacted("u1", 272225, 57969))
    assert compaction.record({"session_id": "s1",
                              "transcript_path": str(session)}) == 1
    assert _rows(tmp_path) == [
        (_STORED_AT, "s1", MAIN_AGENT_ID, "u1", 272225, 57969)]


def G_the_same_compaction_seen_by_a_later_hook_W_record_T_nothing_more_lands(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    session = tmp_path / "s.jsonl"
    _write(session, _compacted("u1", 272225, 57969))
    payload = {"session_id": "s1", "transcript_path": str(session)}
    compaction.record(payload)
    assert compaction.record(payload) == 0
    assert len(_rows(tmp_path)) == 1


def G_a_subagents_event_W_record_T_its_own_transcript_answers_under_its_id(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    session = tmp_path / "s.jsonl"
    _write(session, _compacted("u-main", 272225, 57969))
    _write(tmp_path / "s" / "subagents" / "agent-kid.jsonl",
           _compacted("u-kid", 266329, 35002, sidechain=True))
    assert compaction.record({"session_id": "s1", "agent_id": "kid",
                              "transcript_path": str(session)}) == 1
    assert _rows(tmp_path) == [
        (_STORED_AT, "s1", "kid", "u-kid", 266329, 35002)]


def G_a_tail_with_no_compaction_W_record_T_nothing_written(tmp_path,
                                                          monkeypatch):
    _point_env(monkeypatch, tmp_path)
    session = tmp_path / "s.jsonl"
    _write(session, _compacted("u1", 272225, 57969)[1:])
    assert compaction.record({"session_id": "s1",
                              "transcript_path": str(session)}) == 0
    assert _rows(tmp_path) == []
