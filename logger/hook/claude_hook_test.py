"""Tests for the hook that turns a Claude Code event into a log entry.

Naming: G_<premise>_W_<action>_T_<assert>, as in logger_test.py.

The interesting work is resolving the three ids a line carries, and only the
parent needs anything more than a dictionary lookup: it comes from the sidecar
Claude Code writes beside a subagent transcript. These tests build that layout
under pytest's tmp_path,

    <tmp>/sess.jsonl                                  session transcript
    <tmp>/sess/subagents/agent-<agent id>.meta.json   the sidecar

so the sidecar can be handed contents the real one is never expected to have.
The sidecar is internal to Claude Code, so the cases that matter most are the
ones where it is missing or malformed: those must resolve to the unknown-parent
marker rather than to a wrong parent or an exception.

Expected values are spelled out literally rather than imported from the module
under test, so that a changed constant fails a test instead of being followed.
"""

import json

import claude_hook
from claude_events import ClaudeEvent

SESSION_ID = "session-7"
AGENT_ID = "a501795d7419a8bc9"
PARENT_AGENT_ID = "aa41057143808ffc5"
MAIN = "main"
UNKNOWN = "UNKNOWN_PARENT_AGENT_ID"


def write_sidecar(tmp_path, agent_id, contents):
    """The sidecar for one subagent, as raw text so malformed cases fit too."""
    subagents = tmp_path / "sess" / "subagents"
    subagents.mkdir(parents=True, exist_ok=True)
    sidecar = subagents / "agent-{}.meta.json".format(agent_id)
    sidecar.write_text(contents)
    return sidecar


def subagent_payload(tmp_path, agent_id=AGENT_ID):
    """What a hook firing inside a subagent receives, minus the sidecar."""
    transcript = tmp_path / "sess.jsonl"
    transcript.write_text("")
    return {
        "hook_event_name": "SubagentStart",
        "session_id": SESSION_ID,
        "transcript_path": str(transcript),
        "agent_id": agent_id,
    }


def G_the_payload_names_a_session_W_the_session_id_is_resolved_T_that_id_is_returned():
    # given
    payload = {"session_id": SESSION_ID}

    # when
    session_id = claude_hook.resolve_session_id(payload)

    # then
    assert session_id == SESSION_ID


def G_the_payload_has_an_agent_id_W_the_agent_id_is_resolved_T_that_id_is_returned():
    # given
    payload = {"session_id": SESSION_ID, "agent_id": AGENT_ID}

    # when
    agent_id = claude_hook.resolve_agent_id(payload)

    # then
    assert agent_id == AGENT_ID


def G_the_payload_has_no_agent_id_W_the_agent_id_is_resolved_T_the_main_thread_is_returned():
    # given
    payload = {"session_id": SESSION_ID}

    # when
    agent_id = claude_hook.resolve_agent_id(payload)

    # then
    assert agent_id == MAIN


def G_the_payload_has_no_agent_id_W_the_parent_is_resolved_T_there_is_none():
    # given
    payload = {"session_id": SESSION_ID, "transcript_path": "/tmp/sess.jsonl"}

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent is None


def G_the_sidecar_names_a_parent_agent_W_the_parent_is_resolved_T_that_agent_id_is_returned(tmp_path):
    # given
    payload = subagent_payload(tmp_path)
    write_sidecar(tmp_path, AGENT_ID, json.dumps(
        {"agentType": "general-purpose", "parentAgentId": PARENT_AGENT_ID,
         "spawnDepth": 2}))

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == PARENT_AGENT_ID


def G_the_sidecar_is_at_the_first_spawn_depth_W_the_parent_is_resolved_T_the_main_thread_is_returned(tmp_path):
    # given
    payload = subagent_payload(tmp_path)
    write_sidecar(tmp_path, AGENT_ID, json.dumps(
        {"agentType": "general-purpose", "spawnDepth": 1}))

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == MAIN


def G_no_sidecar_was_written_W_the_parent_is_resolved_T_the_unknown_parent_marker_is_returned(tmp_path):
    # given
    payload = subagent_payload(tmp_path)

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == UNKNOWN


def G_the_sidecar_holds_malformed_json_W_the_parent_is_resolved_T_the_unknown_parent_marker_is_returned(tmp_path):
    # given
    payload = subagent_payload(tmp_path)
    write_sidecar(tmp_path, AGENT_ID, "not json at all")

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == UNKNOWN


def G_the_sidecar_holds_neither_a_parent_nor_the_first_depth_W_the_parent_is_resolved_T_the_unknown_parent_marker_is_returned(tmp_path):
    # given
    payload = subagent_payload(tmp_path)
    write_sidecar(tmp_path, AGENT_ID, json.dumps(
        {"agentType": "general-purpose", "spawnDepth": 3}))

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == UNKNOWN


def G_the_payload_carries_no_transcript_at_all_W_the_parent_is_resolved_T_the_unknown_parent_marker_is_returned():
    # given
    payload = {"session_id": SESSION_ID, "agent_id": AGENT_ID}

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == UNKNOWN


def G_a_subagent_transcript_is_named_W_the_sidecar_is_located_T_it_sits_beside_that_transcript(tmp_path):
    # given
    agent_transcript = tmp_path / "sess" / "subagents" / "agent-{}.jsonl".format(
        AGENT_ID)
    payload = subagent_payload(tmp_path)
    payload["agent_transcript_path"] = str(agent_transcript)

    # when
    meta_path = claude_hook.resolve_meta_path(payload, AGENT_ID)

    # then
    assert meta_path == str(agent_transcript).replace(".jsonl", ".meta.json")


def G_only_the_session_transcript_is_named_W_the_sidecar_is_located_T_it_sits_in_the_sessions_subagents_directory(tmp_path):
    # given
    payload = subagent_payload(tmp_path)

    # when
    meta_path = claude_hook.resolve_meta_path(payload, AGENT_ID)

    # then
    assert meta_path == str(
        tmp_path / "sess" / "subagents" / "agent-{}.meta.json".format(AGENT_ID))


def G_a_subagent_transcript_is_named_W_the_parent_is_resolved_T_it_is_preferred_over_the_session_transcript(tmp_path):
    # given
    payload = subagent_payload(tmp_path)
    payload["agent_transcript_path"] = str(
        tmp_path / "sess" / "subagents" / "agent-{}.jsonl".format(AGENT_ID))
    write_sidecar(tmp_path, AGENT_ID, json.dumps(
        {"parentAgentId": PARENT_AGENT_ID, "spawnDepth": 2}))

    # when
    parent = claude_hook.resolve_parent_agent_id(payload)

    # then
    assert parent == PARENT_AGENT_ID


def G_a_subagent_start_arrives_W_the_event_is_resolved_T_it_is_the_subagent_start_event():
    # given
    payload = {"hook_event_name": "SubagentStart"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.SUBAGENT_START


def G_a_subagent_stop_arrives_W_the_event_is_resolved_T_it_is_the_subagent_work_done_event():
    # given
    payload = {"hook_event_name": "SubagentStop"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.SUBAGENT_WORK_DONE


def G_a_skill_tool_use_arrives_W_the_event_is_resolved_T_it_is_the_skill_triggered_event():
    # given
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Skill"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.SKILL_TRIGGERED


def G_an_unregistered_event_arrives_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    payload = {"hook_event_name": "PermissionRequest"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None
