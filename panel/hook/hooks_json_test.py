"""Tests for hooks/hooks.json: which events the plugin registers, and the
command each one runs."""

import json
import os

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_HOOKS_JSON = os.path.join(_REPO_ROOT, "hooks", "hooks.json")

_PLUGIN_ROOT = "${CLAUDE_PLUGIN_ROOT}"
_COMMAND = 'python3 "{}/panel/hook/claude_hook.py"'.format(_PLUGIN_ROOT)
_TIMEOUT_SECONDS = 10

_REGISTERED = {
    ("SessionStart", None), ("Stop", None), ("SubagentStart", None),
    ("SubagentStop", None), ("UserPromptSubmit", None),
    ("PreToolUse", "Skill"), ("PreToolUse", "Agent"),
    ("PostToolUse", "Agent"), ("PostToolUse", "Read"),
    ("PostToolUse", "Grep"), ("PostToolUse", "Glob"),
    ("PostToolUse", "Bash")}


def _groups():
    with open(_HOOKS_JSON, encoding="utf-8") as handle:
        registered = json.load(handle)["hooks"]
    return [(event, group) for event, groups in registered.items()
            for group in groups]


def _handlers():
    return [handler for _, group in _groups() for handler in group["hooks"]]


def G_hooks_json_W_read_T_registers_each_event_and_tool_once():
    registered = [(event, group.get("matcher")) for event, group in _groups()]
    assert sorted(registered, key=str) == sorted(_REGISTERED, key=str)


def G_hooks_json_W_read_T_every_handler_runs_the_hook_under_the_plugin_root():
    assert _handlers() == [
        {"type": "command", "command": _COMMAND,
         "timeout": _TIMEOUT_SECONDS}] * len(_REGISTERED)


def G_the_command_W_rooted_at_this_repo_T_names_a_script_that_exists():
    script = _COMMAND.replace(_PLUGIN_ROOT, _REPO_ROOT).split('"')[1]
    assert os.path.isfile(script)
