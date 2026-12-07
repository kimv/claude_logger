"""Tests for panel.repository.event_repository: append and the seven reads."""

import pytest

from panel import values
from panel.repository import event_repository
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
    entry = event_repository.Entry(**fields)
    assert event_repository.append(str(db), entry) is True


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
    _append(db, model="opus")
    assert db.exists()
    agents = _read(db, event_repository.agents_by_session, "s1")
    assert agents == (event_repository.AgentSeen("a1", None, 1),)
    assert agents[0].agent_id == "a1"


@pytest.mark.parametrize("missing", ("at", "session_id", "agent_id"))
def G_required_field_left_none_W_append_T_false_and_no_row(tmp_path, missing):
    db = tmp_path / "panel.db"
    fields = {"at": _T1, "session_id": "s1", "agent_id": "a1", missing: None}
    entry = event_repository.Entry(**fields)
    assert event_repository.append(str(db), entry) is False
    assert _read(db, event_repository.agents_by_session, "s1") == ()


def G_repeated_skill_W_skills_by_agent_T_once_in_first_use_order(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, skill="notes")
    _append(db, at=_T1, agent_id="a2", skill="todo")
    _append(db, at=_T2, skill="notes")
    _append(db, at=_T2)
    _append(db, at=_T2, skill="unslop")
    _append(db, at=_T2, session_id="s2", skill="worktree")
    skills = _read(db, event_repository.skills_by_agent, "s1")
    assert skills == (event_repository.AgentSkill("a1", "notes"),
                      event_repository.AgentSkill("a2", "todo"),
                      event_repository.AgentSkill("a1", "unslop"))
    assert skills[0].skill == "notes"


def G_agent_first_silent_about_model_W_models_by_agent_T_both_values(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1)
    _append(db, at=_T2, model="opus")
    _append(db, at=_T3, model="opus")
    models = _read(db, event_repository.models_by_agent, "s1")
    assert models == (event_repository.AgentModel("a1", None, 1),
                      event_repository.AgentModel("a1", "opus", 3))
    assert models[1].last_id == 3


def G_effort_observed_late_W_efforts_by_agent_T_row_per_value(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, agent_id="a2", effort="high")
    _append(db, at=_T2, effort=values.UNKNOWN_EFFORT)
    _append(db, at=_T3, effort="low")
    efforts = _read(db, event_repository.efforts_by_agent, "s1")
    assert efforts == (
        event_repository.AgentEffort("a2", "high", 1),
        event_repository.AgentEffort("a1", values.UNKNOWN_EFFORT, 2),
        event_repository.AgentEffort("a1", "low", 3))


def G_session_named_partway_W_names_by_agent_T_pairs_carry_session_name(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1)
    _append(db, at=_T2, agent_name="planner", session_name="river")
    names = _read(db, event_repository.names_by_agent, "s1")
    assert names == (
        event_repository.AgentName("a1", None, None, 1, None, 1),
        event_repository.AgentName("a1", "planner", "river", 2, None, 2))
    assert names[1].session_name == "river"


def G_agent_seen_in_two_projects_W_names_by_agent_T_each_kept_with_its_first_and_last_row(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, project="harness")
    _append(db, at=_T2, project="harness/search")
    _append(db, at=_T3, project="harness")
    assert _read(db, event_repository.names_by_agent, "s1") == (
        event_repository.AgentName("a1", None, None, 2, "harness/search", 2),
        event_repository.AgentName("a1", None, None, 3, "harness", 1))


def G_newer_unmeasured_row_W_context_by_agent_T_last_measurement_stands(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, context_tokens=100)
    _append(db, at=_T2, context_tokens=250)
    _append(db, at=_T3)
    _append(db, at=_T3, agent_id="a2")
    contexts = _read(db, event_repository.context_by_agent, "s1")
    assert contexts == (event_repository.AgentContext("a1", 250, 2),)
    assert contexts[0].context_tokens == 250


def G_agent_claiming_two_parents_W_agents_by_session_T_both_rows_kept_with_last_ids(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1)
    _append(db, at=_T2, agent_id="a2",
            parent_agent_id=values.UNKNOWN_PARENT_AGENT_ID)
    _append(db, at=_T3, agent_id="a2", parent_agent_id="a1")
    _append(db, at=_T4)
    agents = _read(db, event_repository.agents_by_session, "s1")
    assert agents == (
        event_repository.AgentSeen("a1", None, 4),
        event_repository.AgentSeen("a2", values.UNKNOWN_PARENT_AGENT_ID, 2),
        event_repository.AgentSeen("a2", "a1", 3))


def G_sliding_window_W_sessions_active_since_T_order_stable_quiet_dropped(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, session_id="s-old")
    _append(db, at=_T2, session_id="s-new")
    _append(db, at=_T3, session_id="s-old")
    active = _read(db, event_repository.sessions_active_since, _T2)
    assert active == ("s-old", "s-new")
    later = _read(db, event_repository.sessions_active_since, _T3)
    assert later == ("s-old",)


def G_three_sessions_W_sessions_last_seen_T_each_once_newest_first(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, session_id="s-long")
    _append(db, at=_T2, session_id="s-quiet")
    _append(db, at=_T3, session_id="s-later")
    _append(db, at=_T4, session_id="s-long")
    assert _ask(db, event_repository.sessions_last_seen) == (
        event_repository.SessionSeen("s-long", _T4),
        event_repository.SessionSeen("s-later", _T3),
        event_repository.SessionSeen("s-quiet", _T2))


def G_rows_naming_no_session_or_no_agent_W_sessions_last_seen_T_left_out(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, session_id="s1")
    _append(db, at=_T2, session_id="")
    _append(db, at=_T3, session_id="s-agentless", agent_id="")
    assert _ask(db, event_repository.sessions_last_seen) == (
        event_repository.SessionSeen("s1", _T1),)


def G_no_compaction_W_compaction_boundary_T_none(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, start_source="startup")
    _append(db, at=_T2, session_id="s2", start_source="compact")
    assert _read(db, event_repository.compaction_boundary, "s1") is None


def G_two_compactions_W_compaction_boundary_T_the_newer_stamp(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, start_source="startup")
    _append(db, at=_T2, start_source="compact")
    _append(db, at=_T4, start_source="compact")
    _append(db, at=_T3, start_source="clear")
    assert _read(db, event_repository.compaction_boundary, "s1") == _T4


def G_no_compaction_W_compactions_by_agent_T_none(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, start_source="startup")
    _append(db, at=_T2, session_id="s2", start_source="compact")
    assert _read(db, event_repository.compactions_by_agent, "s1") == ()


def G_compactions_among_other_rows_W_compactions_by_agent_T_only_they_count(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, start_source="startup")
    _append(db, at=_T2, start_source="compact")
    _append(db, at=_T2, skill="notes")
    _append(db, at=_T3, start_source="clear")
    _append(db, at=_T4, start_source="compact")
    _append(db, at=_T4, session_id="s2", start_source="compact")
    assert _read(db, event_repository.compactions_by_agent, "s1") == (
        event_repository.AgentCompactions("a1", 2),)


def G_two_agents_compacted_W_compactions_by_agent_T_each_counts_its_own(
        tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, agent_id="kid", start_source="compact")
    _append(db, at=_T2, start_source="compact")
    _append(db, at=_T3, agent_id="kid", start_source="compact")
    assert _read(db, event_repository.compactions_by_agent, "s1") == (
        event_repository.AgentCompactions("kid", 2),
        event_repository.AgentCompactions("a1", 1))


def G_a_boundary_W_skills_by_agent_T_only_those_named_at_or_after_it(tmp_path):
    db = tmp_path / "panel.db"
    _append(db, at=_T1, skill="unslop")
    _append(db, at=_T1, skill="notes")
    _append(db, at=_T3, skill="notes")
    _append(db, at=_T4, skill="todo")
    connection = sqlite.read_connection(str(db))
    try:
        kept = event_repository.skills_by_agent(connection, "s1", _T3)
        assert kept == (event_repository.AgentSkill("a1", "notes"),
                        event_repository.AgentSkill("a1", "todo"))
        assert len(event_repository.skills_by_agent(connection, "s1")) == 3
    finally:
        connection.close()


def G_database_without_events_table_W_every_read_T_fallback_empty(tmp_path):
    db = tmp_path / "panel.db"
    other = schema.TableSchema(
        "other", (("id", "INTEGER PRIMARY KEY"), ("at", "TEXT")))
    assert sqlite.insert(str(db), other, (_T1,)) is True
    for query in (event_repository.skills_by_agent,
                  event_repository.models_by_agent,
                  event_repository.efforts_by_agent,
                  event_repository.names_by_agent,
                  event_repository.context_by_agent,
                  event_repository.agents_by_session):
        assert _read(db, query, "s1") == ()
    assert _read(db, event_repository.sessions_active_since, _T1) == ()
    assert _read(db, event_repository.compaction_boundary, "s1") is None
    assert _read(db, event_repository.compactions_by_agent, "s1") == ()
    assert _ask(db, event_repository.sessions_last_seen) == ()
