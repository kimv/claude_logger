---
type: feature
description: The Claude Code hooks that feed session events into the logger — which events are registered, when each fires, and how the wiring in `.claude/settings.local.json` is put together. Per-event message contracts live in their own notes.
feature: hook
status: active
---

# Hook

Claude Code hooks that feed session events into the [[Logger]]. Code lives in
`logger/hook/`, wiring lives in `.claude/settings.local.json`.

Registered: `SessionStart`, `SessionEnd`, `SubagentStart`, `SubagentStop`,
`Stop`, `PermissionRequest`, `UserPromptSubmit`, `PreToolUse` on the `Skill` and
`Agent` tools, and `PostToolUse` on `Agent`, `Read`, `Grep`, `Glob` and `Bash`.
`PostToolUse` on `Agent` logs nothing — it only confirms a lineage edge; the
other four are how a file read is logged. `UserPromptSubmit` logs nothing for
almost every prompt: it is registered for the one case with no other event at
all, a skill Kim invokes by typing its slash command —
[[A slash command is a skill only if one is on disk]].

One row a session carries is written by neither of these. The skill loader
hook in `.claude/hooks/` prints a skill's ruleset straight into the model's
context at `SessionStart`, which no registered event mentions, so it writes
its own `Skill Triggered` row per skill it loaded —
[[A loaded skill is logged by the loader]].

`Stop` fires when the main thread finishes a turn, the same moment
`SubagentStop` marks one level down, and is logged as `Main Agent Work Done`.
This is no longer the only hook in settings.local.json. The [[Guardrail]]'s
`commit_guard_hook.py` sits alongside it on `PreToolUse`, matching `Bash`,
where this one matches `Skill` and `Agent` — separate entries, separate
reasons, one file.

`SessionEnd` is registered without a matcher, so it fires however the session
ended — `clear`, `resume`, `logout`, `prompt_input_exit` or `other`. The reason
is on the payload and is deliberately not logged: the line carries the
placeholder message like every other lifecycle line, and no field holds a reason
yet. Claude Code gives every `SessionEnd` hook in the settings a shared 1.5
second budget and lets none of them block, so this one may only ever write its
one row.

The hook writes its row to the table and prints nothing. Claude Code reads a
hook's stdout back into the model's context, so a printed log line costs tokens at
every session start — see [[Log output spills into context]], fixed. Only a
failure is printed. `Logger` still echoes by default for anyone running it by
hand; the hook passes `echo=False`.

## What a row says

Four events carry a real message instead of the placeholder — see
[[What each event's message carries]] for the shape of each and the constraint
behind it. Colours are separate: [[Title colours by event]], which also holds
the rule to ask Kim for a colour whenever a new `ClaudeEvent` is added.

Every row also carries a `model` and an `effort` **column**, describing the
agent in its own `agent_id` column and nothing else — see
[[Model and effort as columns]]. A subagent's come from the lineage map, since
no payload of its own names them
([[Model and effort come from the spawn]]); the main thread's effort is on its
own payload and its model off its transcript
([[The main thread reads its own transcript]]). A model that takes no effort
parameter reads `none`, which is an answer and not a gap.

Two more columns say the session and that same agent in words rather than in
ids — `session_name` and `agent_name`, whose shape is
[[Session and agent names as columns]]. Neither name is on a payload in a form
worth trusting, so both are read from the transcript and the lineage map:
[[Neither name is on the payload]] is the measured evidence and the fallback
order.

Every reason each marker can appear — `UNKNOWN_PARENT_AGENT_ID`,
`UNKNOWN_MODEL`, `UNKNOWN_EFFORT`, `UNKNOWN_SKILL_NAME`, `UNKNOWN_TOOL_NAME` —
is catalogued in [[Unknown log values]], along with the renderings that look
like gaps but are not. **When adding a new unknown marker, or on finding a new
cause for an existing one, write it into that note in the same change.**

Agent-identity bugs (parentAgentId, main agent id vs session id) moved to
their own feature: [[Agent-ids]]. Both are fixed.

## Decisions
- [[What each event's message carries]] — what the message column holds for the
  four events that do not use the placeholder, and the constraint behind each
- [[Title colours by event]] — the colour scale, and the rule to ask Kim for a
  colour when adding an event
- [[Model and effort come from the spawn]] — why a subagent's row reads its
  model and effort out of the lineage map rather than its own payload
- [[Neither name is on the payload]] — what a hook payload really says about
  the session's name and the agent's, and the three sources that answer instead
- [[The main thread reads its own transcript]] — why the one agent the map
  cannot answer for gets its model from a file rather than a payload, and which
  lines that still leaves unanswerable
- [[A slash command is a skill only if one is on disk]] — why a typed skill is
  logged from `UserPromptSubmit`, and what tells it apart from `/clear`
- [[A loaded skill is logged by the loader]] — why the third road to a `Skill
  Triggered` row is the loader hook itself, and what its subtitle is for
- [[Hook commands resolve the repo root themselves]] — why every registered
  command builds its script path from `git rev-parse --show-toplevel` rather
  than trusting `CLAUDE_PROJECT_DIR`

No new unit tests get added to `logger/hook/*_test.py` — see
[[E2E over unit tests]]. New coverage goes into [[Testing]]'s e2e suite.
`PermissionRequest` is the one registered event the suite cannot reach —
[[What the e2e suite cannot reach]].

## Open work
See [[hookTODO]].
