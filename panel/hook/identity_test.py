"""Tests for panel.hook.identity: the eight columns, marked as stored."""

import json

from panel.hook import identity
from panel.hook import lineage_record
from panel.hook import lineage_repository
from panel.values import (MAIN_AGENT_ID, PARENT_CLAIM_CONTRADICTED,
                          PARENT_CLAIM_NOT_FOUND, UNKNOWN_AGENT_NAME,
                          UNKNOWN_EFFORT, UNKNOWN_MODEL,
                          UNKNOWN_PARENT_AGENT_ID, UNKNOWN_SESSION_NAME)


def _transcript(tmp_path, records, name="session.jsonl"):
    path = tmp_path / name
    path.write_text("\n".join(json.dumps(record) for record in records) + "\n")
    return str(path)


def _assistant(model="claude-sonnet-4-5", effort="high"):
    return {"type": "assistant", "effort": effort,
            "message": {"model": model, "usage": {"input_tokens": 7}}}


def G_main_thread_with_transcript_W_of_T_columns_settled(tmp_path):
    transcript_path = _transcript(
        tmp_path, [_assistant(), {"type": "ai-title", "aiTitle": "Generated"}])
    settled = identity.Identity.of(
        {"hook_event_name": "Stop", "session_id": "s1",
         "transcript_path": transcript_path,
         "cwd": "/dev/claude_harness/.claude/worktrees/panel-search"},
        str(tmp_path / "lineage"))
    assert settled.columns == {
        "session_id": "s1", "session_name": "Generated",
        "agent_id": MAIN_AGENT_ID, "agent_name": None,
        "parent_agent_id": None, "model": "claude-sonnet-4-5",
        "effort": "high", "project": "claude_harness/panel-search"}


def G_bare_session_start_W_of_T_markers_not_blanks(tmp_path):
    settled = identity.Identity.of(
        {"hook_event_name": "SessionStart", "session_id": "s1"},
        str(tmp_path))
    assert settled.session_name == UNKNOWN_SESSION_NAME
    assert settled.agent_name is None
    assert settled.model == UNKNOWN_MODEL
    assert settled.effort == UNKNOWN_EFFORT


def G_a_payload_with_no_cwd_W_of_T_the_project_is_none(tmp_path):
    settled = identity.Identity.of(
        {"hook_event_name": "Stop", "session_id": "s1"}, str(tmp_path))
    assert settled.columns["project"] is None


def G_session_title_on_payload_W_resolve_session_name_T_beats_transcript(
        tmp_path):
    transcript_path = _transcript(
        tmp_path, [{"type": "custom-title", "customTitle": "Old"}])
    name = identity.resolve_session_name(
        {"session_title": "Current", "transcript_path": transcript_path})
    assert name == "Current"


def G_custom_and_ai_titles_W_resolve_session_name_T_custom_wins(tmp_path):
    transcript_path = _transcript(
        tmp_path, [{"type": "custom-title", "customTitle": "Mine"},
                   {"type": "ai-title", "aiTitle": "Generated"}])
    assert identity.resolve_session_name(
        {"transcript_path": transcript_path}) == "Mine"


def G_main_thread_W_resolve_parent_T_none():
    assert identity.resolve_parent_agent_id(
        {"hook_event_name": "Stop", "session_id": "s1"}, "anywhere") is None


def G_known_null_parent_W_resolve_parent_T_main_agent_id(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_edge(
        root, "s1", agent_id="c1", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_TOOL_RESULT)
    assert identity.resolve_parent_agent_id(
        {"session_id": "s1", "agent_id": "c1"}, root) == MAIN_AGENT_ID


def G_known_parent_W_resolve_parent_T_that_id(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_edge(
        root, "s1", agent_id="c1", parent="p1", tool_use_id="t1",
        source=lineage_record.SOURCE_TOOL_RESULT)
    assert identity.resolve_parent_agent_id(
        {"session_id": "s1", "agent_id": "c1"}, root) == "p1"


def G_contradicted_claim_W_resolve_parent_T_contradicted_marker(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_edge(
        root, "s1", agent_id="c1", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_CLAIM)
    lineage_repository.record_edge(
        root, "s1", agent_id="c2", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_TOOL_RESULT)
    assert identity.resolve_parent_agent_id(
        {"session_id": "s1", "agent_id": "c1"},
        root) == PARENT_CLAIM_CONTRADICTED


def G_agent_the_map_never_saw_W_resolve_parent_T_not_found_marker(tmp_path):
    assert identity.resolve_parent_agent_id(
        {"session_id": "s1", "agent_id": "ghost"},
        str(tmp_path)) == PARENT_CLAIM_NOT_FOUND


def G_lineage_read_raises_W_resolve_parent_T_unknown_marker(monkeypatch):
    monkeypatch.setattr(lineage_repository, "read",
                        lambda *_: (_ for _ in ()).throw(OSError()))
    assert identity.resolve_parent_agent_id(
        {"session_id": "s1", "agent_id": "c1"},
        "anywhere") == UNKNOWN_PARENT_AGENT_ID


def G_paired_spawn_W_of_T_model_and_name_from_map(tmp_path):
    root = str(tmp_path)
    lineage_repository.record_spawn(
        root, "s1", tool_use_id="t1", spawner=None, agent_type="helper",
        model="opus", name="kid")
    lineage_repository.record_edge(
        root, "s1", agent_id="c1", parent=None, tool_use_id="t1",
        source=lineage_record.SOURCE_CLAIM)
    settled = identity.Identity.of(
        {"hook_event_name": "SubagentStop", "session_id": "s1",
         "agent_id": "c1", "effort": {"level": "low"}}, root)
    assert settled.model == "opus"
    assert settled.agent_name == "kid"
    assert settled.effort == "low"


def G_two_ambiguous_claims_W_of_T_unknown_model_never_a_siblings(tmp_path):
    """Long: two spawns, two unforced claims and two reads set the sibling trap."""
    root = str(tmp_path)
    for tool_use_id, model in (("t1", "model-a"), ("t2", "model-b")):
        lineage_repository.record_spawn(
            root, "s1", tool_use_id=tool_use_id, spawner=None,
            agent_type="helper", model=model)
    for agent_id, tool_use_id, paired in (("c1", "t1", False),
                                          ("c2", "t2", False)):
        lineage_repository.record_edge(
            root, "s1", agent_id=agent_id, parent=None,
            tool_use_id=tool_use_id, source=lineage_record.SOURCE_CLAIM,
            paired=paired)
    for agent_id in ("c1", "c2"):
        settled = identity.Identity.of(
            {"hook_event_name": "SubagentStart", "session_id": "s1",
             "agent_id": agent_id}, root)
        assert settled.model == UNKNOWN_MODEL


def G_nameless_subagent_W_of_T_agent_type_then_marker(tmp_path):
    root = str(tmp_path)
    typed = identity.Identity.of(
        {"session_id": "s1", "agent_id": "c1", "agent_type": "helper"}, root)
    untyped = identity.Identity.of(
        {"session_id": "s1", "agent_id": "c1"}, root)
    assert typed.agent_name == "helper"
    assert untyped.agent_name == UNKNOWN_AGENT_NAME


def G_main_thread_of_agent_session_W_of_T_transcript_agent_name(tmp_path):
    transcript_path = _transcript(
        tmp_path, [{"type": "agent-name", "agentName": "runner"}])
    settled = identity.Identity.of(
        {"hook_event_name": "SessionStart", "session_id": "s1",
         "transcript_path": transcript_path}, str(tmp_path / "lineage"))
    assert settled.agent_name == "runner"


def G_a_subagent_no_spawn_named_a_model_for_W_of_T_its_own_transcript_answers(
        tmp_path):
    session = _transcript(tmp_path, [_assistant("claude-opus-5")])
    own = tmp_path / "session" / "subagents" / "workflows" / "run1"
    own.mkdir(parents=True)
    kid = _assistant("claude-haiku-4-5")
    kid["isSidechain"] = True
    _transcript(own, [kid], name="agent-kid.jsonl")
    settled = identity.Identity.of(
        {"hook_event_name": "PostToolUse", "session_id": "s1",
         "agent_id": "kid", "agent_type": "workflow-subagent",
         "transcript_path": session}, str(tmp_path / "lineage"))
    assert settled.model == "claude-haiku-4-5"
    assert settled.parent_agent_id == PARENT_CLAIM_NOT_FOUND
