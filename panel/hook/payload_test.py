"""Tests for panel.hook.payload: safe reads over untrusted hook input."""

from panel.hook.payload import HookPayload

_TOP_LEVEL = {
    "hook_event_name": "PreToolUse",
    "session_id": "s1",
    "session_title": "handmade title",
    "agent_id": "a1",
    "agent_type": "general",
    "transcript_path": "/tmp/t.jsonl",
    "cwd": "/somewhere",
    "prompt": "hello",
    "tool_name": "Read",
    "tool_use_id": "toolu_1",
}

_TOP_LEVEL_ACCESSORS = {
    "hook_event_name": "event_name",
    "session_id": "session_id",
    "session_title": "session_title",
    "agent_id": "agent_id",
    "agent_type": "agent_type",
    "transcript_path": "transcript_path",
    "cwd": "cwd",
    "prompt": "prompt",
    "tool_name": "tool_name",
    "tool_use_id": "tool_use_id",
}


def G_non_dict_payload_W_wrap_T_fields_empty():
    assert HookPayload("garbage").fields == {}
    assert HookPayload(None).fields == {}
    assert HookPayload([1, 2]).fields == {}


def G_wrapped_payload_W_wrap_again_T_same_fields():
    inner = HookPayload({"session_id": "s1"})
    assert HookPayload(inner).fields is inner.fields


def G_full_payload_W_read_top_level_T_values_returned():
    payload = HookPayload(dict(_TOP_LEVEL))
    read = {field: getattr(payload, accessor)
            for field, accessor in _TOP_LEVEL_ACCESSORS.items()}
    assert read == _TOP_LEVEL


def G_tool_input_fields_W_read_nested_T_values_returned():
    payload = HookPayload({"tool_input": {
        "command": "ls", "skill": "notes", "subagent_type": "general",
        "model": "opus", "name": "child", "description": "Read the logs",
        "offset": 5, "limit": 100}})
    assert payload.command == "ls"
    assert payload.skill_name == "notes"
    assert payload.subagent_type == "general"
    assert payload.requested_model == "opus"
    assert payload.agent_name == "child"
    assert payload.task_description == "Read the logs"
    assert payload.offset == 5
    assert payload.limit == 100


def G_tool_response_dict_W_read_nested_T_values_returned():
    payload = HookPayload({
        "tool_response": {"agentId": "c1", "resolvedModel": "claude-x"},
        "effort": {"level": "high"}})
    assert payload.child_agent_id == "c1"
    assert payload.resolved_model == "claude-x"
    assert payload.effort_level == "high"


def G_tool_response_string_W_read_T_string_kept_nested_absent():
    payload = HookPayload({"tool_response": "raw text"})
    assert payload.tool_response == "raw text"
    assert payload.child_agent_id is None
    assert payload.resolved_model is None


def G_tool_input_not_dict_W_read_command_T_none():
    payload = HookPayload({"tool_input": "not a dict"})
    assert payload.tool_input == {}
    assert payload.command is None


def G_empty_payload_W_read_every_accessor_T_none_or_empty():
    payload = HookPayload({})
    for name, member in vars(HookPayload).items():
        if isinstance(member, property):
            assert getattr(payload, name) in (None, {})


def G_garbage_nested_fields_W_read_every_accessor_T_never_raises():
    payload = HookPayload({"tool_input": 7, "tool_response": 3, "effort": [],
                           "session_id": {"weird": True}})
    for name, member in vars(HookPayload).items():
        if isinstance(member, property):
            getattr(payload, name)
