"""Tests for panel.hook.claude_hook: routing, rows landing, the script."""

import json
import os
import sqlite3
import subprocess
import sys

from panel import config
from panel import launcher
from panel.hook import claude_hook
from panel.hook import lineage_repository
from panel.repository import schema_version
from panel.values import MAIN_AGENT_ID, UNKNOWN_SKILL_NAME

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))


def _point_env(monkeypatch, tmp_path):
    monkeypatch.setenv(config.LOGS_ROOT_ENV, str(tmp_path / "db"))
    monkeypatch.setenv(config.LINEAGE_ROOT_ENV, str(tmp_path / "lineage"))


def _env(tmp_path):
    env = dict(os.environ)
    env[config.LOGS_ROOT_ENV] = str(tmp_path / "db")
    env[config.LINEAGE_ROOT_ENV] = str(tmp_path / "lineage")
    return env


def _run(env, payload):
    data = payload if isinstance(payload, bytes) else json.dumps(
        payload).encode("utf-8")
    return subprocess.run([sys.executable, claude_hook.__file__], input=data,
                          env=env, capture_output=True, timeout=30)


def _rows(tmp_path, statement):
    db = tmp_path / "db" / schema_version.file_name(schema_version.VERSION)
    if not db.exists():
        return []
    try:
        return sqlite3.connect(str(db)).execute(statement).fetchall()
    except sqlite3.OperationalError:
        return []


def _counts(tmp_path):
    return (len(_rows(tmp_path, "SELECT id FROM events")),
            len(_rows(tmp_path, "SELECT id FROM file_reads")))


def G_session_events_W_route_T_event_row():
    for name in ("SessionStart", "Stop", "SubagentStart", "SubagentStop"):
        assert claude_hook.route(
            {"hook_event_name": name}) == claude_hook.EVENT_ROW


def G_pre_tool_skill_W_route_T_skill_from_input():
    routed = claude_hook.route(
        {"hook_event_name": "PreToolUse", "tool_name": "Skill",
         "tool_input": {"skill": "notes"}})
    assert routed == claude_hook.Route(True, "notes", False)


def G_pre_tool_skill_unnamed_W_route_T_unknown_skill_marker():
    routed = claude_hook.route(
        {"hook_event_name": "PreToolUse", "tool_name": "Skill"})
    assert routed.skill == UNKNOWN_SKILL_NAME


def G_pre_tool_agent_W_route_T_identity_only_row():
    assert claude_hook.route(
        {"hook_event_name": "PreToolUse", "tool_name": "Agent",
         "tool_input": {"subagent_type": "helper"}}) == claude_hook.EVENT_ROW


def G_post_tool_agent_W_route_T_no_row():
    assert claude_hook.route(
        {"hook_event_name": "PostToolUse", "tool_name": "Agent",
         "tool_response": {"agentId": "c1"}}) == claude_hook.NO_ROW


def G_post_tool_read_tools_W_route_T_both_rows():
    for tool in ("Read", "Grep", "Glob"):
        assert claude_hook.route(
            {"hook_event_name": "PostToolUse",
             "tool_name": tool}) == claude_hook.READ_ROW


def G_post_tool_bash_W_route_T_read_only_when_read_like():
    def bash(command):
        return claude_hook.route(
            {"hook_event_name": "PostToolUse", "tool_name": "Bash",
             "tool_input": {"command": command}})
    assert bash("cat notes.md") == claude_hook.READ_ROW
    assert bash("rm -rf build") == claude_hook.NO_ROW


def G_plain_prompt_and_unknown_event_W_route_T_no_row():
    assert claude_hook.route(
        {"hook_event_name": "UserPromptSubmit",
         "prompt": "hello"}) == claude_hook.NO_ROW
    assert claude_hook.route({}) == claude_hook.NO_ROW


def G_pending_spawn_W_handle_subagent_start_T_claim_lands_on_own_row(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    lineage_repository.record_spawn(
        config.lineage_root_path(), "s1", tool_use_id="t1", spawner=None,
        agent_type="helper", model="opus")
    claude_hook.handle({"hook_event_name": "SubagentStart",
                        "session_id": "s1", "agent_id": "c1",
                        "agent_type": "helper"})
    rows = _rows(tmp_path,
                 "SELECT agent_id, parent_agent_id, model FROM events")
    assert rows == [("c1", MAIN_AGENT_ID, "opus")]


def G_transcript_usage_W_handle_stop_T_context_tokens_summed(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    transcript_path = tmp_path / "sess.jsonl"
    transcript_path.write_text(json.dumps(
        {"type": "assistant",
         "message": {"model": "m", "usage": {"input_tokens": 7,
                                             "cache_read_input_tokens": 3}}})
        + "\n")
    claude_hook.handle({"hook_event_name": "Stop", "session_id": "s1",
                        "transcript_path": str(transcript_path)})
    assert _rows(tmp_path, "SELECT context_tokens FROM events") == [(10,)]


def G_a_transcript_past_a_compaction_W_handle_stop_T_a_compactions_row_lands(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    transcript_path = tmp_path / "sess.jsonl"
    transcript_path.write_text("".join(json.dumps(record) + "\n" for record in (
        {"type": "system", "subtype": "compact_boundary", "uuid": "u1",
         "timestamp": "2026-09-18T12:26:05.392Z",
         "compactMetadata": {"preTokens": 272225}},
        {"type": "assistant",
         "message": {"model": "m", "usage": {"input_tokens": 57969}}})))
    claude_hook.handle({"hook_event_name": "Stop", "session_id": "s1",
                        "transcript_path": str(transcript_path)})
    assert _rows(tmp_path, "SELECT context_tokens FROM events") == [(57969,)]
    assert _rows(tmp_path, "SELECT agent_id, context_before, context_after "
                           "FROM compactions") == [
        (MAIN_AGENT_ID, 272225, 57969)]


def G_subagent_transcript_W_resolve_context_tokens_T_derived_path(tmp_path):
    transcript_path = tmp_path / "sess.jsonl"
    transcript_path.write_text("")
    own = tmp_path / "sess" / "subagents"
    own.mkdir(parents=True)
    (own / "agent-c1.jsonl").write_text(json.dumps(
        {"type": "assistant", "isSidechain": True,
         "message": {"usage": {"input_tokens": 5}}}) + "\n")
    assert claude_hook.resolve_context_tokens(
        {"transcript_path": str(transcript_path)}, "c1") == 5


def G_session_payload_W_log_skill_T_one_skill_row(tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    landed = claude_hook.log_skill(
        {"hook_event_name": "SessionStart", "session_id": "s1"},
        "i-have-adhd")
    assert landed is True
    rows = _rows(tmp_path, "SELECT agent_id, skill FROM events")
    assert rows == [(MAIN_AGENT_ID, "i-have-adhd")]


def G_a_session_start_W_handle_T_the_row_names_why_it_started(tmp_path,
                                                              monkeypatch):
    _point_env(monkeypatch, tmp_path)
    claude_hook.handle({"hook_event_name": "SessionStart",
                        "session_id": "s1", "source": "compact"})
    claude_hook.handle({"hook_event_name": "Stop", "session_id": "s1"})
    assert _rows(tmp_path, "SELECT start_source FROM events ORDER BY id") == [
        ("compact",), (None,)]


def G_a_session_start_W_handle_T_the_per_user_launcher_runs_this_copy(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    claude_hook.handle({"hook_event_name": "SessionStart",
                        "session_id": "s1"})
    installed = os.path.join(config.home_path(), launcher.PANEL)
    assert launcher.script_for(installed) == os.path.join(
        _REPO_ROOT, "panel", "panel.py")


def G_an_event_that_starts_no_session_W_handle_T_no_per_user_folder(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    claude_hook.handle({"hook_event_name": "Stop", "session_id": "s1"})
    assert not os.path.exists(config.home_path())


def G_a_session_start_W_script_T_the_per_user_launcher_is_installed(tmp_path):
    env = _env(tmp_path)
    result = _run(env, {"hook_event_name": "SessionStart",
                        "session_id": "s1"})
    assert (result.returncode, result.stdout) == (0, b"")
    assert os.path.isfile(os.path.join(
        env["HOME"], config.HOME_DIR_NAME, launcher.PANEL))


def G_the_loader_logs_a_skill_W_log_skill_T_the_row_names_no_source(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    assert claude_hook.log_skill({"hook_event_name": "SessionStart",
                                  "session_id": "s1", "source": "compact"},
                                 "i-have-adhd") is True
    assert _rows(tmp_path,
                 "SELECT skill, start_source FROM events") == [
        ("i-have-adhd", None)]


def G_no_session_W_log_skill_T_false_nothing_written(tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    assert claude_hook.log_skill({}, "i-have-adhd") is False
    assert claude_hook.log_skill(None, "i-have-adhd") is False
    assert _counts(tmp_path) == (0, 0)


def G_synthetic_payloads_W_script_T_routing_table_row_counts(tmp_path):
    """Long: the whole routing table drives the real script, one run per event."""
    env = _env(tmp_path)
    note = tmp_path / "note.md"
    note.write_text("body")
    session = {"session_id": "s1"}
    table = (
        (dict(session, hook_event_name="SessionStart"), (1, 0)),
        (dict(session, hook_event_name="PreToolUse", tool_name="Skill",
              tool_input={"skill": "demo"}), (2, 0)),
        (dict(session, hook_event_name="PreToolUse", tool_name="Agent",
              tool_use_id="t1", tool_input={"subagent_type": "helper"}),
         (3, 0)),
        (dict(session, hook_event_name="PostToolUse", tool_name="Agent",
              tool_use_id="t1", tool_response={"agentId": "c1"}), (3, 0)),
        (dict(session, hook_event_name="PostToolUse", tool_name="Read",
              tool_input={"file_path": str(note)}, tool_response="body"),
         (4, 1)),
        (dict(session, hook_event_name="PostToolUse", tool_name="Bash",
              tool_input={"command": "cat {}".format(note)},
              tool_response="body"), (5, 2)),
        (dict(session, hook_event_name="PostToolUse", tool_name="Bash",
              tool_input={"command": "rm -rf build"}), (5, 2)),
        (dict(session, hook_event_name="UserPromptSubmit", prompt="hello"),
         (5, 2)),
        (dict(session, hook_event_name="Stop"), (6, 2)),
    )
    for payload, expected in table:
        result = _run(env, payload)
        assert (result.returncode, result.stdout) == (0, b"")
        assert _counts(tmp_path) == expected
    for at, in _rows(tmp_path, "SELECT at FROM events"):
        assert at.endswith("+00:00")
    assert (tmp_path / "lineage" / "s1.jsonl").is_file()


def G_typed_skill_command_W_script_T_skill_row(tmp_path):
    env = _env(tmp_path)
    project = tmp_path / "project"
    skill_dir = project / ".claude" / "skills" / "panel-test-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text("# skill")
    result = _run(env, {"hook_event_name": "UserPromptSubmit",
                        "session_id": "s1", "prompt": "/panel-test-skill go",
                        "cwd": str(project)})
    assert (result.returncode, result.stdout) == (0, b"")
    assert _rows(tmp_path,
                 "SELECT skill FROM events") == [("panel-test-skill",)]


def G_garbage_stdin_W_script_T_exit_zero_stderr_only(tmp_path):
    result = _run(_env(tmp_path), b"not json")
    assert result.returncode == 0
    assert result.stdout == b""
    assert result.stderr.startswith(b"claude-hook panel failed: ")
    assert _counts(tmp_path) == (0, 0)


def G_payloads_from_a_project_its_worktree_and_nowhere_W_handle_T_each_row_says_where(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    for cwd in ({"cwd": "/dev/claude_harness"},
                {"cwd": "/dev/claude_harness/.claude/worktrees/search/panel"},
                {}):
        claude_hook.handle({"hook_event_name": "Stop", "session_id": "s1",
                            **cwd})
    assert _rows(tmp_path, "SELECT project FROM events ORDER BY id") == [
        ("claude_harness",), ("claude_harness/search",), (None,)]


def G_a_subagent_isolated_in_a_worktree_W_handle_T_its_row_names_that_worktree(
        tmp_path, monkeypatch):
    _point_env(monkeypatch, tmp_path)
    claude_hook.handle({"hook_event_name": "SubagentStart",
                        "session_id": "s1", "agent_id": "ae81",
                        "agent_type": "general-purpose",
                        "cwd": "/dev/repo/.claude/worktrees/agent-ae81"})
    assert _rows(tmp_path, "SELECT agent_id, project FROM events") == [
        ("ae81", "repo/agent-ae81")]


def G_a_cwd_that_is_no_path_W_script_run_T_the_row_lands_and_the_exit_is_zero(
        tmp_path):
    result = _run(_env(tmp_path), {"hook_event_name": "Stop",
                                   "session_id": "s1", "cwd": ["not", "one"]})
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")
    assert _rows(tmp_path, "SELECT project FROM events") == [(None,)]


def G_a_project_to_name_W_handle_T_no_process_is_started(tmp_path,
                                                         monkeypatch):
    _point_env(monkeypatch, tmp_path)
    started = []
    monkeypatch.setattr(subprocess, "Popen",
                        lambda *given, **named: started.append(given))
    claude_hook.handle({"hook_event_name": "Stop", "session_id": "s1",
                        "cwd": "/dev/claude_harness"})
    assert _rows(tmp_path, "SELECT project FROM events") == [
        ("claude_harness",)]
    assert started == []
