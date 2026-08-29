---
type: idea
description: The hook trigger points marked future work in the v1 spec, and which of them have since shipped.
kind: feature
feature: hook
status: open
---

# Deferred v1 trigger points

Marked "future version" in the [[Hook]] v1 spec. Some have since shipped.

## Trigger points
- subagent start — done, `SubagentStart` is registered and firing
- subagent work done — done, `SubagentStop` is registered and firing
- subagent spawned — done, `PreToolUse` on the `Agent` tool, logged from inside
  the spawner
- permission request — done, `PermissionRequest` is registered and firing. Its
  payload shape was read off the Claude Code binary's own hook input schema:
  the base fields every hook gets, plus `tool_name`, `tool_input` and an
  optional `permission_suggestions`, with no `tool_use_id` (unlike
  `PreToolUse`). See [[Hook]] for what the line carries.
- permission use, even when pre-approved — open. `PermissionRequest` fires only
  before a prompt, so a call an allow rule or the sandbox already permitted
  logs nothing.

`PostToolUse` on the `Agent` tool is registered too, but deliberately logs
nothing: it exists only to confirm a lineage edge.

## Extra information
- current parent agent id -> maps to `parentAgentId`. Done, and owned by
  [[Agent-ids]]; the sidecar it used to read is gone, see
  [[Parent lineage without the sidecar]].

## Open questions
- Does the `SubagentStart` payload name the spawning agent? Answered: no. Its
  schema is `agent_id` and `agent_type` only, read off the Claude Code binary
  rather than inferred from a dump — see [[Session id vs agent id]].
- Can a `PermissionRequest` be provoked from a headless session, so the e2e
  suite can assert on it? Answered: no, in 2.1.251. Six driven sessions across
  `default`, `dontAsk`, `auto` and stream-json all denied without consulting
  the hook; the binary bails to "Permission prompts are not available in this
  context" before the hook runs, which only the interactive prompt path
  reaches. `--permission-prompt-tool` is SDK-only and not a CLI flag. See
  [[Testing]] for what covers it instead.
- Sub-subagents: reached. The lineage map resolves a parent at any depth, since
  a spawn is recorded from inside whichever agent makes the call.
