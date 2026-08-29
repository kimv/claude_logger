"""Tests for the hook that turns a Claude Code event into a log entry.

Naming: G_<premise>_W_<action>_T_<assert>, as in logger_test.py.

Two things are tested here. Which ClaudeEvent a payload describes, which is a
lookup on the hook name and, for the two tools that stand in for events of
their own, on the tool name. And handle(), the whole path from payload to a row
in the log table — the part that has to be exercised end to end, because the
suite this replaces stayed green on a feature that resolved no parent at all.
Those tests spawn a subagent that spawns another, then read the table back and
assert the literal spawning agent's id in the parent_agent_id column.

Resolving the ids themselves lives in agent_ids_test.py, and the records behind
the parent in lineage_store_test.py.

Assertions are on stored fields, not on printed lines: the hook decides what a
row says and nothing about how it looks. What a row prints as belongs to
log_format and is tested in log_format_test.py, so only the two tests that care
whether a colour survives the whole path format a row here.

Both the log database and the lineage records go to pytest's tmp_path, so
nothing here touches the roots a live session writes to and no two tests share
a table.

The last two tests guard the hook's stdout rather than its log. Claude Code
reads that stdout back into the model's context, so a line printed there is a
line the model pays for at every session start. One of them runs the script the
way Claude Code does, as a subprocess fed JSON on stdin, because that is the
only place the guarantee actually holds.

Expected values are spelled out literally rather than imported from the module
under test, so that a changed constant fails a test instead of being followed.
"""

import json
import os
import subprocess
import sys

import log_format
import log_store
from logger import LogsConfig

import claude_hook
from claude_events import ClaudeEvent

SESSION_ID = "session-7"
MAIN_AGENT = "---MAIN AGENT---"
AGENT_A = "a1111111111111111"
AGENT_B = "b2222222222222222"
TOOL_USE_ONE = "toolu_01aaaaaaaaaaaaaaaaaaaaaa"
TOOL_USE_TWO = "toolu_01bbbbbbbbbbbbbbbbbbbbbb"
NO_PAYLOAD_MESSAGE = "noPayload"
SKILL_NAME = "notes"
UNNAMED_SKILL = "UNKNOWN_SKILL_NAME"
MODEL = "sonnet"
RESOLVED_MODEL = "claude-sonnet-5"

# What the agent doing the spawning is itself running on, which is a different
# question from the model it asks for and is read off its transcript.
SPAWNER_MODEL = "claude-opus-5"
EFFORT = "xhigh"
NO_EFFORT = "none"
UNKNOWN_MODEL = "UNKNOWN_MODEL"
UNKNOWN_EFFORT = "UNKNOWN_EFFORT"

# A parent that should exist but could not be worked out. Spelled out rather
# than imported for the same reason as everything else here.
UNRESOLVED_PARENT = "The claim found no match"

# The palette is spelled out here rather than imported from log_format, so that
# a changed colour fails these tests instead of being followed. Only the two
# tests that follow a colour all the way from a payload to a printed line use
# it.
RESET = "\033[0m"
GREEN = "\033[38;5;10m"
DARK_GREEN = "\033[38;5;28m"
GRAY = "\033[38;5;244m"
BLACK = "\033[38;5;16m"

# One level of the indent a subagent's row takes, spelled out for the same
# reason as the palette above.
INDENT = "    "


def create_test_config(tmp_path):
    """A config with a log database and a lineage root of this test's own."""
    return LogsConfig(root_path_override=str(tmp_path / "logs"),
                      lineage_root_override=str(tmp_path / "lineage"))


def rows(config):
    """Every row this test's hook calls have written, oldest first."""
    return log_store.read_since(config.db_path, 0)


def assert_banner_line(line, color, title, indent=""):
    """The banner's title line reads "<time> <title>" in the given colour.

    The time is whatever the hook actually logged at, so this checks the
    coloured line ends in the title rather than pinning the exact timestamp.
    """
    assert line.startswith(indent + color)
    assert line.endswith(" " + title + RESET)


def logged(config, agent_id, parent_agent_id, message=NO_PAYLOAD_MESSAGE,
           index=0, tag="INFO"):
    """Whether the nth row says what it should about one agent.

    Bundled into one assertion because these four fields are the point of the
    hook: who logged, under whom, and what about. The tag defaults to INFO,
    which is what every event but a read is logged at.
    """
    row = rows(config)[index]
    return (row.session_id, row.agent_id, row.parent_agent_id, row.tag,
            row.message) == (SESSION_ID, agent_id, parent_agent_id, tag,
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
    """The message a spawn line carries about the child it is starting.

    Only a spawn says this. What an agent itself runs at is its own row's model
    and effort columns, read back with ran_as below.
    """
    return "model={} effort={}".format(model, effort)


def ran_as(config, index=0):
    """The model and effort columns of the nth row, as one pair."""
    row = rows(config)[index]
    return (row.model, row.effort)


def write_transcript(tmp_path, model):
    """A transcript holding one assistant turn, and the path to it.

    The main thread's model is on no payload, so a test that expects one has to
    put a transcript where the hook will look for it.
    """
    path = tmp_path / "session.jsonl"
    path.write_text(json.dumps(
        {"type": "assistant", "isSidechain": False,
         "message": {"role": "assistant", "model": model}}) + "\n")
    return str(path)


def start_payload(agent_id):
    return {
        "hook_event_name": "SubagentStart",
        "session_id": SESSION_ID,
        "agent_id": agent_id,
        "agent_type": "general-purpose",
    }


def session_end_payload(reason="other"):
    """What Claude Code sends when the session itself ends.

    No agent_id: SessionEnd fires on the main thread only, so the row it writes
    is the main agent's with no parent, the same shape as SessionStart's.
    """
    return {
        "hook_event_name": "SessionEnd",
        "session_id": SESSION_ID,
        "reason": reason,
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


def main_stop_payload(effort=None, transcript_path=None):
    """What Claude Code sends when the main thread finishes a turn.

    No agent_id: Stop fires on the main thread only, the same shape as
    SessionEnd's.
    """
    payload = {"hook_event_name": "Stop", "session_id": SESSION_ID}
    if effort is not None:
        payload["effort"] = {"level": effort}
    if transcript_path is not None:
        payload["transcript_path"] = transcript_path
    return payload


# --- Which event a payload describes --------------------------------------

def G_the_payload_names_a_session_W_the_session_id_is_resolved_T_that_id_is_returned():
    # given
    payload = {"session_id": SESSION_ID}

    # when
    session_id = claude_hook.resolve_session_id(payload)

    # then
    assert session_id == SESSION_ID


def G_a_session_end_arrives_W_the_event_is_resolved_T_it_is_the_session_end_event():
    # given
    payload = {"hook_event_name": "SessionEnd", "reason": "clear"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.SESSION_END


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


def G_a_stop_event_arrives_W_the_event_is_resolved_T_it_is_the_main_agent_work_done_event():
    # given
    payload = {"hook_event_name": "Stop"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.MAIN_AGENT_WORK_DONE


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
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Write"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


def G_a_read_tool_has_returned_W_the_event_is_resolved_T_it_is_the_file_read_event():
    # given
    payload = {"hook_event_name": "PostToolUse", "tool_name": "Read"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.FILE_READ


def G_a_grep_tool_has_returned_W_the_event_is_resolved_T_it_is_the_file_read_event():
    # given
    payload = {"hook_event_name": "PostToolUse", "tool_name": "Grep"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.FILE_READ


def G_a_glob_tool_has_returned_W_the_event_is_resolved_T_it_is_the_file_read_event():
    # given
    payload = {"hook_event_name": "PostToolUse", "tool_name": "Glob"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.FILE_READ


def G_a_read_tool_is_about_to_run_W_the_event_is_resolved_T_nothing_is_logged_yet():
    # given a read on the way in, which carries no response to measure and is
    # logged on the way out instead
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Read"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


def G_a_bash_call_read_a_file_W_the_event_is_resolved_T_it_is_the_file_read_event():
    # given
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "cat notes/TODO.md"},
    }

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.FILE_READ


def G_a_bash_call_piped_into_a_read_command_W_the_event_is_resolved_T_it_is_the_file_read_event():
    # given
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "rm scratch.txt; cat notes/TODO.md | head"},
    }

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is ClaudeEvent.FILE_READ


def G_a_bash_call_did_not_read_a_file_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "rm scratch.txt"},
    }

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


def G_a_bash_call_names_no_command_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash"}

    # when
    event = claude_hook.resolve_event(payload)

    # then
    assert event is None


def G_an_unregistered_event_arrives_W_the_event_is_resolved_T_nothing_is_logged():
    # given
    # PreCompact is a real Claude Code event this project does not register.
    # It used to be PermissionRequest, which is registered now.
    payload = {"hook_event_name": "PreCompact"}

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
    assert message == NO_PAYLOAD_MESSAGE


def G_a_file_is_read_W_the_message_is_resolved_T_it_names_the_tool_the_size_and_the_path():
    # given a finished read whose response is 12 bytes of JSON: "hello world"
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Read",
        "tool_input": {"file_path": "notes/TODO.md"},
        "tool_response": "hello world",
    }

    # when
    message = claude_hook.resolve_message(ClaudeEvent.FILE_READ, payload)

    # then the size sits between the tool and the path, so that a long path is
    # what log_format's 50 character cut takes off rather than the size
    assert message == "tool=Read out=11B file_path=notes/TODO.md"


def G_a_read_returned_more_than_a_kilobyte_W_the_message_is_resolved_T_the_size_is_scaled():
    # given
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Grep",
        "tool_input": {"pattern": "TODO"},
        "tool_response": "x" * 2048,
    }

    # when
    message = claude_hook.resolve_message(ClaudeEvent.FILE_READ, payload)

    # then
    assert message == "tool=Grep out=2.0kB pattern=TODO"


def G_a_read_returned_a_structure_rather_than_a_string_W_the_message_is_resolved_T_its_json_is_measured():
    # given the shape some tools hand back, which is measured as it arrived
    # rather than reached into
    response = {"content": "abc"}
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Read",
        "tool_input": {"file_path": "a.txt"},
        "tool_response": response,
    }

    # when
    message = claude_hook.resolve_message(ClaudeEvent.FILE_READ, payload)

    # then
    assert message == "tool=Read out={}B file_path=a.txt".format(
        len(json.dumps(response)))


def G_a_bash_call_read_a_file_W_the_message_is_resolved_T_it_names_the_command():
    # given
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "cat notes/TODO.md"},
        "tool_response": "",
    }

    # when
    message = claude_hook.resolve_message(ClaudeEvent.FILE_READ, payload)

    # then an empty response is still a response, and reads as no bytes
    assert message == "tool=Bash out=0B command=cat notes/TODO.md"


def G_a_session_ends_for_a_reason_W_the_message_is_resolved_T_the_reason_is_not_on_the_line():
    # given
    payload = session_end_payload(reason="prompt_input_exit")

    # when
    message = claude_hook.resolve_message(ClaudeEvent.SESSION_END, payload)

    # then
    assert message == NO_PAYLOAD_MESSAGE


# --- The model and effort columns ------------------------------------------

def G_a_subagent_starts_W_the_payload_is_handled_T_its_row_names_its_model_but_not_its_effort(tmp_path):
    # given
    config = create_test_config(tmp_path)
    claude_hook.handle(spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT),
                       config)

    # when
    claude_hook.handle(start_payload(AGENT_A), config)

    # then
    assert ran_as(config, index=1) == (MODEL, UNKNOWN_EFFORT)


def G_a_subagent_has_stopped_W_the_payload_is_handled_T_its_row_names_the_effort_it_ran_at(tmp_path):
    # given
    config = create_test_config(tmp_path)
    claude_hook.handle(spawn_payload(TOOL_USE_ONE, model=MODEL), config)
    claude_hook.handle(start_payload(AGENT_A), config)

    # when
    claude_hook.handle(stop_payload(AGENT_A, effort=EFFORT), config)

    # then
    assert ran_as(config, index=-1) == (MODEL, EFFORT)


def G_nothing_observed_a_subagent_at_all_W_its_row_is_written_T_both_columns_are_the_unknown_markers(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(start_payload(AGENT_A), config)

    # then
    assert ran_as(config) == (UNKNOWN_MODEL, UNKNOWN_EFFORT)


def G_the_spawner_is_the_main_thread_W_a_spawn_is_logged_T_the_columns_are_its_own_and_the_message_the_childs(tmp_path):
    # given a spawner at xhigh calling for a child on another model
    config = create_test_config(tmp_path)
    payload = spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT)
    payload["transcript_path"] = write_transcript(tmp_path, SPAWNER_MODEL)

    # when
    claude_hook.handle(payload, config)

    # then
    assert ran_as(config) == (SPAWNER_MODEL, EFFORT)
    assert rows(config)[0].message == started_with(model=MODEL)


def G_a_skill_is_triggered_from_the_main_thread_W_it_is_logged_T_the_row_says_what_that_thread_runs_as(tmp_path):
    # given
    config = create_test_config(tmp_path)
    payload = skill_payload(SKILL_NAME)
    payload["transcript_path"] = write_transcript(tmp_path, SPAWNER_MODEL)
    payload["effort"] = {"level": EFFORT}

    # when
    claude_hook.handle(payload, config)

    # then
    assert ran_as(config) == (SPAWNER_MODEL, EFFORT)


# --- The whole path, payload to row in the table ---------------------------

def G_the_main_thread_triggers_a_skill_W_the_payload_is_handled_T_the_row_names_that_skill(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    event = claude_hook.handle(skill_payload(SKILL_NAME), config)

    # then
    assert event is ClaudeEvent.SKILL_TRIGGERED
    assert rows(config)[0].title == "Skill Triggered"
    assert logged(config, MAIN_AGENT, None, message=SKILL_NAME)


def G_the_main_thread_reads_a_file_W_the_payload_is_handled_T_the_row_names_that_file(tmp_path):
    # given
    config = create_test_config(tmp_path)
    payload = {
        "hook_event_name": "PostToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Read",
        "tool_input": {"file_path": "notes/TODO.md"},
        "tool_response": "hello world",
    }

    # when
    event = claude_hook.handle(payload, config)

    # then
    assert event is ClaudeEvent.FILE_READ
    assert rows(config)[0].title == "File Read"
    assert logged(config, MAIN_AGENT, None, tag="DEBUG",
                  message="tool=Read out=11B file_path=notes/TODO.md")


def G_a_file_is_read_W_the_payload_is_handled_T_the_row_is_tagged_debug(tmp_path):
    # given a read, the one event logged below the INFO default
    config = create_test_config(tmp_path)
    payload = {
        "hook_event_name": "PostToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Read",
        "tool_input": {"file_path": "notes/TODO.md"},
        "tool_response": "hello world",
    }

    # when
    claude_hook.handle(payload, config)

    # then
    assert rows(config)[0].tag == "DEBUG"


def G_a_session_starts_W_the_payload_is_handled_T_the_row_takes_the_default_tag(tmp_path):
    # given anything that is not a read
    config = create_test_config(tmp_path)
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    claude_hook.handle(payload, config)

    # then
    assert rows(config)[0].tag == "INFO"


def G_a_subagent_reads_a_file_W_the_payload_is_handled_T_the_row_carries_that_subagents_own_id(tmp_path):
    # given a subagent already known to the lineage map
    config = create_test_config(tmp_path)
    claude_hook.handle(spawn_payload(TOOL_USE_ONE), config)
    claude_hook.handle(start_payload(AGENT_A), config)

    # when that subagent, not the main thread, reads a file
    payload = {
        "hook_event_name": "PostToolUse",
        "session_id": SESSION_ID,
        "agent_id": AGENT_A,
        "tool_name": "Grep",
        "tool_input": {"pattern": "TODO", "path": "notes/"},
        "tool_response": "",
    }
    event = claude_hook.handle(payload, config)

    # then the row this read wrote is stamped with the reading agent's own id
    assert event is ClaudeEvent.FILE_READ
    assert logged(config, AGENT_A, MAIN_AGENT, index=-1, tag="DEBUG",
                  message="tool=Grep out=0B path=notes/")


def G_a_session_starts_W_the_payload_is_handled_T_the_row_it_writes_still_prints_a_green_banner(tmp_path):
    # given
    config = create_test_config(tmp_path)
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    claude_hook.handle(payload, config)

    # then
    lines = log_format.format_entry(rows(config)[0])
    assert_banner_line(lines[0], GREEN, "Session Start")


def G_the_main_thread_finishes_a_turn_W_the_payload_is_handled_T_the_row_is_the_main_agent_with_no_parent(tmp_path):
    # given
    config = create_test_config(tmp_path)
    payload = main_stop_payload(
        effort=EFFORT, transcript_path=write_transcript(tmp_path, SPAWNER_MODEL))

    # when
    event = claude_hook.handle(payload, config)

    # then
    assert event is ClaudeEvent.MAIN_AGENT_WORK_DONE
    assert rows(config)[0].title == "Main Agent Work Done"
    assert logged(config, MAIN_AGENT, None)
    assert ran_as(config) == (SPAWNER_MODEL, EFFORT)


def G_a_session_opened_and_the_main_thread_finished_a_turn_W_both_payloads_are_handled_T_the_turn_row_prints_grey(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(
        {"hook_event_name": "SessionStart", "session_id": SESSION_ID}, config)
    claude_hook.handle(main_stop_payload(), config)

    # then
    written = rows(config)
    assert_banner_line(
        log_format.format_entry(written[1])[0], GRAY, "Main Agent Work Done")


def G_a_session_ends_W_the_payload_is_handled_T_the_row_is_the_main_agent_with_no_parent(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    event = claude_hook.handle(session_end_payload(reason="clear"), config)

    # then
    assert event is ClaudeEvent.SESSION_END
    assert rows(config)[0].title == "Session End"
    assert logged(config, MAIN_AGENT, None)


def G_a_session_opened_and_closed_W_both_payloads_are_handled_T_the_ending_row_prints_a_black_banner(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(
        {"hook_event_name": "SessionStart", "session_id": SESSION_ID}, config)
    claude_hook.handle(session_end_payload(), config)

    # then
    written = rows(config)
    assert_banner_line(
        log_format.format_entry(written[0])[0], GREEN, "Session Start")
    assert_banner_line(
        log_format.format_entry(written[1])[0], BLACK, "Session End")


def G_a_subagent_spawned_another_W_every_payload_is_handled_T_the_log_names_the_spawning_agent(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(
        spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT), config)
    claude_hook.handle(start_payload(AGENT_A), config)
    claude_hook.handle(spawn_payload(TOOL_USE_TWO, spawner=AGENT_A), config)
    claude_hook.handle(start_payload(AGENT_B), config)
    claude_hook.handle(stop_payload(AGENT_B, effort=EFFORT), config)

    # then
    written = rows(config)
    assert [row.title for row in written] == [
        "Subagent Spawned", "Subagent Start", "Subagent Spawned",
        "Subagent Start", "Subagent Work Done"]
    assert logged(config, AGENT_A, MAIN_AGENT, index=1)
    assert logged(config, AGENT_B, AGENT_A, index=3)
    assert logged(config, AGENT_B, AGENT_A, index=4)
    assert ran_as(config, index=1) == (MODEL, UNKNOWN_EFFORT)
    assert ran_as(config, index=4) == (UNKNOWN_MODEL, EFFORT)


def G_a_subagent_starts_under_a_session_W_both_rows_are_printed_T_the_subagent_takes_the_darker_green(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(
        {"hook_event_name": "SessionStart", "session_id": SESSION_ID}, config)
    claude_hook.handle(start_payload(AGENT_A), config)

    # then
    written = rows(config)
    assert_banner_line(
        log_format.format_entry(written[0])[0], GREEN, "Session Start")
    assert_banner_line(
        log_format.format_entry(written[1])[0], DARK_GREEN, "Subagent Start",
        indent=INDENT)


def G_the_main_thread_spawns_a_subagent_W_the_payload_is_handled_T_the_row_is_the_main_agent_with_no_parent(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    event = claude_hook.handle(spawn_payload(TOOL_USE_ONE), config)

    # then
    assert event is ClaudeEvent.SUBAGENT_SPAWNED
    assert rows(config)[0].title == "Subagent Spawned"
    assert logged(config, MAIN_AGENT, None, started_with())


def G_the_spawning_call_names_a_model_W_the_payload_is_handled_T_the_row_says_that_model(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(
        spawn_payload(TOOL_USE_ONE, model=MODEL, effort=EFFORT), config)

    # then
    assert logged(config, MAIN_AGENT, None, started_with(model=MODEL))


def G_a_fork_is_spawned_with_a_model_W_the_payload_is_handled_T_the_model_is_the_unknown_marker(tmp_path):
    # given
    config = create_test_config(tmp_path)
    payload = spawn_payload(TOOL_USE_ONE, model=MODEL)
    payload["tool_input"]["subagent_type"] = "fork"

    # when
    claude_hook.handle(payload, config)

    # then
    assert logged(config, MAIN_AGENT, None, started_with())


def G_two_spawns_disagree_on_the_spawner_W_a_subagent_starts_T_its_row_is_marked_unconfirmed(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(spawn_payload(TOOL_USE_ONE), config)
    claude_hook.handle(spawn_payload(TOOL_USE_TWO, spawner=AGENT_A), config)
    claude_hook.handle(start_payload(AGENT_B), config)

    # then
    assert rows(config)[-1].subtitle == (
        "unconfirmed parent — ambiguous spawn claim")
    assert logged(config, AGENT_B, MAIN_AGENT, index=-1)


def G_an_agent_nothing_saw_start_W_its_stop_is_handled_T_the_parent_is_the_claim_not_found_marker(tmp_path):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(stop_payload(AGENT_A), config)

    # then
    assert logged(config, AGENT_A, UNRESOLVED_PARENT)
    assert ran_as(config) == (UNKNOWN_MODEL, NO_EFFORT)


def G_the_agent_tool_has_returned_W_the_payload_is_handled_T_no_row_is_written(tmp_path):
    # given
    config = create_test_config(tmp_path)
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
    assert rows(config) == []


def G_the_agent_tool_named_its_child_W_that_child_later_stops_T_the_row_names_the_spawner(tmp_path):
    # given
    config = create_test_config(tmp_path)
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
    assert logged(config, AGENT_B, AGENT_A)
    assert ran_as(config) == (UNKNOWN_MODEL, EFFORT)


def G_a_payload_that_is_logged_W_it_is_handled_T_nothing_is_printed(tmp_path, capsys):
    # given
    config = create_test_config(tmp_path)

    # when
    claude_hook.handle(start_payload(AGENT_A), config)

    # then
    assert capsys.readouterr().out == ""
    assert len(rows(config)) == 1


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
    written = rows(config)
    assert len(written) == 1
    assert written[0].message == NO_PAYLOAD_MESSAGE
