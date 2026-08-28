"""Tests for the hook that turns a Claude Code event into a log entry.

Naming: G_<premise>_W_<action>_T_<assert>, as in logger_test.py.

Two things are tested here. Which ClaudeEvent a payload describes, which is a
lookup on the hook name and, for the two tools that stand in for events of
their own, on the tool name. And handle(), the whole path from payload to a
line on disk — the part that has to be exercised end to end, because the suite
this replaces stayed green on a feature that resolved no parent at all. Those
tests spawn a subagent that spawns another, then read the log file back and
assert the literal spawning agent's id in the parent column.

Resolving the ids themselves lives in agent_ids_test.py, and the records behind
the parent in lineage_store_test.py.

Log lines go to ./test_logs, under the same _test_<ddMMMYYhhmmss> name
logger_test.py uses, and the lineage records go to pytest's tmp_path, so
nothing here touches the roots a live session writes to.

The last two tests guard the hook's stdout rather than its log file. Claude
Code reads that stdout back into the model's context, so a line printed there
is a line the model pays for at every session start. One of them runs the
script the way Claude Code does, as a subprocess fed JSON on stdin, because
that is the only place the guarantee actually holds.

Expected values are spelled out literally rather than imported from the module
under test, so that a changed constant fails a test instead of being followed.
"""

import json
import os
import subprocess
import sys

import time_utils
from logger import LogsConfig

import claude_hook
from claude_events import ClaudeEvent

TEST_LOGS_ROOT = "./test_logs"
SESSION_ID = "session-7"
MAIN_AGENT = "---MAIN AGENT---"
AGENT_A = "a1111111111111111"
AGENT_B = "b2222222222222222"
TOOL_USE_ONE = "toolu_01aaaaaaaaaaaaaaaaaaaaaa"
TOOL_USE_TWO = "toolu_01bbbbbbbbbbbbbbbbbbbbbb"
TODO_MESSAGE = "TODO message goes here"
SKILL_NAME = "notes"
UNNAMED_SKILL = "UNKNOWN_SKILL_NAME"
MODEL = "sonnet"
RESOLVED_MODEL = "claude-sonnet-5"
EFFORT = "xhigh"
NO_EFFORT = "none"
UNKNOWN_MODEL = "UNKNOWN_MODEL"
UNKNOWN_EFFORT = "UNKNOWN_EFFORT"

# An entry is a blank line, dashes, the title, dashes, the message.
LINES_PER_ENTRY = 5
TITLE_OFFSET = 2
MESSAGE_OFFSET = 4

# The palette is spelled out here rather than imported from logger, so that a
# changed colour fails these tests instead of being followed.
RESET = "\033[0m"
RED = "\033[38;5;9m"
GRAY = "\033[38;5;244m"
DARK_BROWN = "\033[38;5;94m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
SEPARATOR = DARK_BROWN + " | " + RESET
ARROW = DARK_BROWN + " -> " + RESET
NO_PARENT = GRAY + "null" + RESET
UNRESOLVED_PARENT = RED + "UNKNOWN_PARENT_AGENT_ID" + RESET


def create_test_config(tmp_path):
    """A config writing its log beside logger_test's, its lineage in tmp_path."""
    base_config = LogsConfig()
    test_name = "{}_test_{}".format(
        base_config.default_log_file_name,
        time_utils.current_timestamp_compact(),
    )
    return LogsConfig(file_name_override=test_name,
                      root_path_override=TEST_LOGS_ROOT,
                      lineage_root_override=str(tmp_path / "lineage"))


def count_lines(path):
    try:
        with open(path) as log_file:
            return len(log_file.read().splitlines())
    except FileNotFoundError:
        return 0


def read_lines_written_after(path, offset):
    with open(path) as log_file:
        return log_file.read().splitlines()[offset:]


def entry(lines, index):
    """The title and message line of the nth entry written.

    Logger.log writes an entry as a blank line, dashes, the title, dashes and
    then the message, so entries sit at a fixed stride.
    """
    start = index * LINES_PER_ENTRY
    return lines[start + TITLE_OFFSET], lines[start + MESSAGE_OFFSET]


def titled(title, color=None):
    """A title as it lands in the file: painted, unless the event takes no
    colour."""
    return title if color is None else color + title + RESET


def message_line(agent_id, parent_agent_id, message=TODO_MESSAGE):
    """The part of a line from the session id on, which no clock affects."""
    return "{}{}{}{}{}: INFO{}{}".format(
        SESSION_ID, SEPARATOR, agent_id, SEPARATOR, parent_agent_id, ARROW,
        message)


def skill_payload(skill_name=None):
    tool_input = {} if skill_name is None else {"skill": skill_name}
    return {
        "hook_event_name": "PreToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Skill",
        "tool_use_id": TOOL_USE_ONE,
        "tool_input": tool_input,
    }


def spawn_payload(tool_use_id, spawner=None, model=None, effort=None):
    tool_input = {"subagent_type": "general-purpose"}
    if model is not None:
        tool_input["model"] = model
    payload = {
        "hook_event_name": "PreToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Agent",
        "tool_use_id": tool_use_id,
        "tool_input": tool_input,
    }
    if spawner is not None:
        payload["agent_id"] = spawner
    if effort is not None:
        payload["effort"] = {"level": effort}
    return payload


def started_with(model=UNKNOWN_MODEL, effort=UNKNOWN_EFFORT):
    """The message a line about one subagent's model and effort carries."""
    return "model={} effort={}".format(model, effort)


def start_payload(agent_id):
    return {
        "hook_event_name": "SubagentStart",
        "session_id": SESSION_ID,
        "agent_id": agent_id,
        "agent_type": "general-purpose",
    }


def stop_payload(agent_id, effort=None):
    payload = {
        "hook_event_name": "SubagentStop",
        "session_id": SESSION_ID,
        "agent_id": agent_id,
        "agent_type": "general-purpose",
    }
    if effort is not None:
        payload["effort"] = {"level": effort}
    return payload


# --- Which event a payload describes --------------------------------------

def G_the_payload_names_a_session_W_the_session_id_is_resolved_T_that_id_is_returned():
    # given
    payload = {"session_id": SESSION_ID}

    # when
    session_id = claude_hook.resolve_session_id(payload)

    # then
    assert session_id == SESSION_ID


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


def G_an_agent_tool_use_arrives_W_the_event_is_resolved_T_it_is_the_subagent_spawned_event():
    # given
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Agent"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.SUBAGENT_SPAWNED


def G_the_agent_tool_has_returned_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    payload = {"hook_event_name": "PostToolUse", "tool_name": "Agent"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


def G_some_other_tool_is_used_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


def G_an_unregistered_event_arrives_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    payload = {"hook_event_name": "PermissionRequest"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


# --- What the line says ---------------------------------------------------

def G_a_skill_was_triggered_W_the_message_is_resolved_T_it_is_the_skill_name():
    # given
    payload = skill_payload(SKILL_NAME)

    # when
    message = claude_hook.resolve_message(ClaudeEvent.SKILL_TRIGGERED, payload)

    # then
    assert message == SKILL_NAME


def G_a_plugin_skill_was_triggered_W_the_message_is_resolved_T_the_prefix_is_kept():
    # given
    payload = skill_payload("i-have-adhd:i-have-adhd")

    # when
    message = claude_hook.resolve_message(ClaudeEvent.SKILL_TRIGGERED, payload)

    # then
    assert message == "i-have-adhd:i-have-adhd"


def G_a_skill_call_names_no_skill_W_the_message_is_resolved_T_it_is_the_unknown_marker():
    # given
    payload = skill_payload()

    # when
    message = claude_hook.resolve_message(ClaudeEvent.SKILL_TRIGGERED, payload)

    # then
    assert message == UNNAMED_SKILL


def G_another_event_arrives_W_the_message_is_resolved_T_it_is_still_the_placeholder():
    # given
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    message = claude_hook.resolve_message(ClaudeEvent.SESSION_START, payload)

    # then
    assert message == TODO_MESSAGE


def G_a_subagent_starts_W_the_message_is_resolved_T_it_names_its_model_but_not_its_effort(tmp_path):
    # given
    config = create_test_config(tmp_path)
    claude_hook.handle(spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT),
                       config)
    payload = start_payload(AGENT_A)
    claude_hook.handle(payload, config)

    # when
    message = claude_hook.resolve_message(
        ClaudeEvent.SUBAGENT_START, payload, config.lineage_root_path)

    # then
    assert message == started_with(model=MODEL)


def G_a_subagent_has_stopped_W_the_message_is_resolved_T_it_names_the_effort_it_ran_at(tmp_path):
    # given
    config = create_test_config(tmp_path)
    claude_hook.handle(spawn_payload(TOOL_USE_ONE, model=MODEL), config)
    claude_hook.handle(start_payload(AGENT_A), config)
    payload = stop_payload(AGENT_A, effort=EFFORT)
    claude_hook.handle(payload, config)

    # when
    message = claude_hook.resolve_message(
        ClaudeEvent.SUBAGENT_WORK_DONE, payload, config.lineage_root_path)

    # then
    assert message == started_with(model=MODEL, effort=EFFORT)


def G_nothing_observed_a_subagent_at_all_W_the_message_is_resolved_T_both_are_the_unknown_markers(tmp_path):
    # given
    payload = start_payload(AGENT_A)

    # when
    message = claude_hook.resolve_message(
        ClaudeEvent.SUBAGENT_START, payload, str(tmp_path / "lineage"))

    # then
    assert message == started_with()


# --- The whole path, payload to line on disk ------------------------------

def G_the_main_thread_triggers_a_skill_W_the_payload_is_handled_T_the_line_names_that_skill(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    event = claude_hook.handle(skill_payload(SKILL_NAME), config)

    # then
    title, message = entry(
        read_lines_written_after(config.file_name, written_before), 0)
    assert event is ClaudeEvent.SKILL_TRIGGERED
    assert title == titled("Skill Triggered")
    assert message.endswith(
        message_line(MAIN_AGENT, NO_PARENT, message=SKILL_NAME))


def G_a_session_starts_W_the_payload_is_handled_T_its_title_and_the_dashes_around_it_are_green(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    claude_hook.handle(payload, config)

    # then
    lines = read_lines_written_after(config.file_name, written_before)
    dashes = "-" * len("Session Start")
    assert lines[1] == titled(dashes, GREEN)
    assert lines[2] == titled("Session Start", GREEN)
    assert lines[3] == titled(dashes, GREEN)

def G_a_subagent_spawned_another_W_every_payload_is_handled_T_the_log_names_the_spawning_agent(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    claude_hook.handle(
        spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT), config)
    claude_hook.handle(start_payload(AGENT_A), config)
    claude_hook.handle(spawn_payload(TOOL_USE_TWO, spawner=AGENT_A), config)
    claude_hook.handle(start_payload(AGENT_B), config)
    claude_hook.handle(stop_payload(AGENT_B, effort=EFFORT), config)

    # then
    lines = read_lines_written_after(config.file_name, written_before)
    a_started, a_start_line = entry(lines, 1)
    b_started, b_start_line = entry(lines, 3)
    b_stopped, b_stop_line = entry(lines, 4)
    assert (a_started, b_started, b_stopped) == (
        titled("Subagent Start", DARK_GREEN),
        titled("Subagent Start", DARK_GREEN),
        titled("Subagent Work Done", GRAY))
    assert a_start_line.endswith(message_line(
        AGENT_A, MAIN_AGENT, started_with(model=MODEL)))
    assert b_start_line.endswith(message_line(
        AGENT_B, AGENT_A, started_with()))
    assert b_stop_line.endswith(message_line(
        AGENT_B, AGENT_A, started_with(effort=EFFORT)))


def G_the_main_thread_spawns_a_subagent_W_the_payload_is_handled_T_the_line_is_the_main_agent_with_no_parent(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    event = claude_hook.handle(spawn_payload(TOOL_USE_ONE), config)

    # then
    title, message = entry(
        read_lines_written_after(config.file_name, written_before), 0)
    assert event is ClaudeEvent.SUBAGENT_SPAWNED
    assert title == "Subagent Spawned"
    assert message.endswith(message_line(
        MAIN_AGENT, NO_PARENT, started_with()))


def G_the_spawning_call_names_a_model_W_the_payload_is_handled_T_the_line_says_that_model(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    claude_hook.handle(
        spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT), config)

    # then
    _, message = entry(
        read_lines_written_after(config.file_name, written_before), 0)
    assert message.endswith(message_line(
        MAIN_AGENT, NO_PARENT, started_with(model=MODEL)))


def G_a_fork_is_spawned_with_a_model_W_the_payload_is_handled_T_the_model_is_the_unknown_marker(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)
    payload = spawn_payload(TOOL_USE_ONE, model=MODEL)
    payload["tool_input"]["subagent_type"] = "fork"

    # when
    claude_hook.handle(payload, config)

    # then
    _, message = entry(
        read_lines_written_after(config.file_name, written_before), 0)
    assert message.endswith(message_line(MAIN_AGENT, NO_PARENT,
                                         started_with()))


def G_two_spawns_disagree_on_the_spawner_W_a_subagent_starts_T_its_line_is_marked_unconfirmed(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    claude_hook.handle(spawn_payload(TOOL_USE_ONE), config)
    claude_hook.handle(spawn_payload(TOOL_USE_TWO, spawner=AGENT_A), config)
    claude_hook.handle(start_payload(AGENT_B), config)

    # then
    lines = read_lines_written_after(config.file_name, written_before)
    assert "+++ unconfirmed parent — ambiguous spawn claim +++" in lines
    assert lines[-1].endswith(
        message_line(AGENT_B, MAIN_AGENT, started_with()))


def G_an_agent_nothing_saw_start_W_its_stop_is_handled_T_the_parent_is_the_unknown_marker(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    claude_hook.handle(stop_payload(AGENT_A), config)

    # then
    _, message = entry(
        read_lines_written_after(config.file_name, written_before), 0)
    assert message.endswith(message_line(
        AGENT_A, UNRESOLVED_PARENT, started_with(effort=NO_EFFORT)))


def G_the_agent_tool_has_returned_W_the_payload_is_handled_T_no_line_is_written(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)
    payload = {
        "hook_event_name": "PostToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Agent",
        "tool_use_id": TOOL_USE_ONE,
        "tool_input": {},
        "tool_response": {"agentId": AGENT_B, "status": "completed"},
    }

    # when
    event = claude_hook.handle(payload, config)

    # then
    assert event is None
    assert count_lines(config.file_name) == written_before


def G_the_agent_tool_named_its_child_W_that_child_later_stops_T_the_line_names_the_spawner(tmp_path):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)
    returned = {
        "hook_event_name": "PostToolUse",
        "session_id": SESSION_ID,
        "agent_id": AGENT_A,
        "tool_name": "Agent",
        "tool_use_id": TOOL_USE_ONE,
        "tool_input": {},
        "tool_response": {"agentId": AGENT_B, "status": "completed"},
    }

    # when
    claude_hook.handle(returned, config)
    claude_hook.handle(stop_payload(AGENT_B, effort=EFFORT), config)

    # then
    _, message = entry(
        read_lines_written_after(config.file_name, written_before), 0)
    assert message.endswith(message_line(
        AGENT_B, AGENT_A, started_with(effort=EFFORT)))


def G_a_payload_that_is_logged_W_it_is_handled_T_nothing_is_printed(tmp_path, capsys):
    # given
    config = create_test_config(tmp_path)
    written_before = count_lines(config.file_name)

    # when
    claude_hook.handle(start_payload(AGENT_A), config)

    # then
    assert capsys.readouterr().out == ""
    assert count_lines(config.file_name) > written_before


def G_the_hook_runs_as_claude_code_runs_it_W_a_session_starts_T_its_stdout_is_empty(tmp_path):
    # given
    config = create_test_config(tmp_path)
    environment = dict(os.environ,
                       CLAUDE_HARNESS_LOGS_ROOT=str(tmp_path / "logs"),
                       CLAUDE_HARNESS_LINEAGE_ROOT=str(tmp_path / "lineage"))
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    completed = subprocess.run(
        [sys.executable, os.path.join(os.path.dirname(claude_hook.__file__),
                                      "claude_hook.py")],
        input=json.dumps(payload), env=environment, text=True,
        capture_output=True)

    # then
    assert completed.stdout == ""
    assert completed.returncode == 0
    log_files = list((tmp_path / "logs").iterdir())
    assert len(log_files) == 1
    assert TODO_MESSAGE in log_files[0].read_text()
