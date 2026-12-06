"""Tests for panel.hook.spawns: the four branches, the shrinking pool, and
the name a spawn leaves its child."""

from panel.hook import identity
from panel.hook import lineage_fold
from panel.hook import lineage_record
from panel.hook import lineage_repository
from panel.hook import spawns


def _spawn_payload(tool_use_id, agent_id=None, agent_type="helper",
                   model=None, name=None, description=None):
    return {"hook_event_name": "PreToolUse", "session_id": "s1",
            "tool_name": "Agent", "tool_use_id": tool_use_id,
            "agent_id": agent_id,
            "tool_input": {"subagent_type": agent_type, "model": model,
                           "name": name, "description": description}}


def _start_payload(agent_id, agent_type="helper"):
    return {"hook_event_name": "SubagentStart", "session_id": "s1",
            "agent_id": agent_id, "agent_type": agent_type}


def _result_payload(child_id, tool_use_id, agent_id=None, model=None):
    return {"hook_event_name": "PostToolUse", "session_id": "s1",
            "tool_name": "Agent", "tool_use_id": tool_use_id,
            "agent_id": agent_id,
            "tool_response": {"agentId": child_id, "resolvedModel": model}}


def G_pre_tool_agent_W_observe_T_pending_spawn_recorded(tmp_path):
    root = str(tmp_path)
    spawns.observe(_spawn_payload("t1", model="opus", name="kid"), root)
    recorded = lineage_fold.spawns(
        lineage_repository.read(root, "s1").records)
    assert len(recorded) == 1
    assert recorded[0].spawner is None
    assert recorded[0].agent_type == "helper"
    assert recorded[0].model == "opus"
    assert recorded[0].name == "kid"


def G_pending_spawn_W_subagent_start_T_claims_oldest(tmp_path):
    root = str(tmp_path)
    spawns.observe(_spawn_payload("t1"), root)
    spawns.observe(_start_payload("c1"), root)
    lineage = lineage_repository.read(root, "s1")
    assert lineage.knows("c1")
    assert lineage.parent_of("c1") is None


def G_claimed_pool_W_second_start_T_no_spawn_left_to_claim(tmp_path):
    root = str(tmp_path)
    spawns.observe(_spawn_payload("t1"), root)
    spawns.observe(_start_payload("c1"), root)
    spawns.observe(_start_payload("c2"), root)
    lineage = lineage_repository.read(root, "s1")
    assert lineage.knows("c1")
    assert not lineage.knows("c2")


def G_fold_already_knows_agent_W_start_T_claims_nothing(tmp_path):
    root = str(tmp_path)
    spawns.observe(_spawn_payload("t1"), root)
    spawns.observe(_result_payload("c1", "t1"), root)
    spawns.observe(_start_payload("c1"), root)
    lineage = lineage_repository.read(root, "s1")
    assert lineage.unclaimed_spawns("helper") == []
    assert len([record for record in lineage.records
                if lineage_record.as_edge(record)]) == 1


def G_post_tool_agent_W_observe_T_confirmed_edge_with_model(tmp_path):
    root = str(tmp_path)
    spawns.observe(
        _result_payload("c1", "t1", agent_id="p1", model="claude-opus-4"),
        root)
    lineage = lineage_repository.read(root, "s1")
    assert lineage.parent_of("c1") == "p1"
    assert lineage.details_of("c1").model == "claude-opus-4"


def G_subagent_stop_without_effort_W_observe_T_no_effort_detail(tmp_path):
    root = str(tmp_path)
    spawns.observe({"hook_event_name": "SubagentStop", "session_id": "s1",
                    "agent_id": "c1"}, root)
    detail = lineage_repository.read(root, "s1").details_of("c1")
    assert detail.effort == lineage_record.NO_EFFORT


def G_subagent_stop_with_effort_W_observe_T_level_recorded(tmp_path):
    root = str(tmp_path)
    spawns.observe({"hook_event_name": "SubagentStop", "session_id": "s1",
                    "agent_id": "c1", "effort": {"level": "high"}}, root)
    assert lineage_repository.read(root, "s1").details_of("c1").effort == "high"


def G_any_payload_W_observe_T_returns_nothing(tmp_path):
    root = str(tmp_path)
    assert spawns.observe(_spawn_payload("t1"), root) is None
    assert spawns.observe(_start_payload("c1"), root) is None
    assert spawns.observe(None, root) is None
    assert spawns.observe({"hook_event_name": "SubagentStart"}, None) is None


def _named_child(root, **spawn):
    """One `Agent` call observed, its child started, and the name it stores."""
    spawns.observe(_spawn_payload("t1", **spawn), root)
    spawns.observe(_start_payload("c1"), root)
    return identity.Identity.of(_start_payload("c1"), root).agent_name


def G_a_spawn_with_a_name_and_a_description_W_the_child_starts_T_the_name_wins(
        tmp_path):
    assert _named_child(str(tmp_path), name="kid",
                        description="Read the logs") == "kid"


def G_a_spawn_with_only_a_description_W_the_child_starts_T_the_description_names_it(
        tmp_path):
    assert _named_child(str(tmp_path),
                        description="Read the logs") == "Read the logs"


def G_a_spawn_with_neither_W_the_child_starts_T_its_agent_type_names_it(
        tmp_path):
    assert _named_child(str(tmp_path)) == "helper"
