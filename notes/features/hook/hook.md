---
type: feature
description: The Claude Code hooks that feed session events into the logger — which events are registered, when each fires, and the two places the wiring lives, `hooks/hooks.json` for an installed plugin and `~/.claude/settings.json` for a checkout. Per-event message contracts live in their own notes.
feature: hook
status: active
---

# Hook

Claude Code hooks that feed session events into the panel. Code lives in
`panel/hook/`. An installed copy is wired by the plugin's own
`hooks/hooks.json` — [[pluginRegistersHooks]] — and a checkout run in place by
`~/.claude/settings.json` — [[hooksAreUserWide]].

Registered: `SessionStart`, `SubagentStart`, `SubagentStop`, `Stop`,
`UserPromptSubmit`, `PreToolUse` on the `Skill` and `Agent` tools, and
`PostToolUse` on `Agent`, `Read`, `Grep`, `Glob` and `Bash`.
`PostToolUse` on `Agent` logs nothing — it only confirms a lineage edge; the
other four are how a file read is logged. `UserPromptSubmit` logs nothing for
almost every prompt: it is registered for the one case with no other event at
all, a skill Kim invokes by typing its slash command —
[[slashCommandIsSkill]].

One row a session can carry is written by neither of these. The skill loader
hook in `.claude/hooks/` prints a skill's ruleset straight into every agent's
context at `SessionStart` and `SubagentStart`, which no payload the logging
hook receives mentions, so it writes
its own `Skill Triggered` row per skill it loaded —
[[loaderLogsSkill]].

`Stop` fires when the main thread finishes a turn, the same moment
`SubagentStop` marks one level down, and is logged as `Main Agent Work Done`.

`SessionStart` does one thing besides writing its row: it points the launcher
in `~/.claude-panel/` at the copy of the code that just ran —
[[launcherFollowsCode]].

The hook writes its row to the table and prints nothing. Claude Code reads a
hook's stdout back into the model's context, so a printed log line costs tokens at
every session start — fixed. Only a
failure is printed. `Logger` still echoes by default for anyone running it by
hand; the hook passes `echo=False`.

## What a row says

Four events carry a real message instead of the placeholder — see
[[eventMessageContents]] for the shape of each and the constraint
behind it. Colours are separate: [[titleColoursByEvent]], which also holds
the rule to ask Kim for a colour whenever a new `ClaudeEvent` is added.

Every row also carries a `model` and an `effort` **column**, describing the
agent in its own `agent_id` column and nothing else. A subagent's come from the
lineage map, since no payload of its own names them
([[modelEffortFromSpawn]]); the main thread's effort is on its own payload and
its model off its transcript ([[mainThreadReadsTranscript]]). A model that takes no effort
parameter reads `none`, which is an answer and not a gap.

Two more columns say the session and that same agent in words rather than in
ids — `session_name` and `agent_name`. Neither name is on a payload in a form
worth trusting, so both are read from the transcript and the lineage map:
[[namesNotOnPayload]] is the measured evidence and the fallback
order.

Every reason each marker can appear — `UNKNOWN_PARENT_AGENT_ID`,
`UNKNOWN_MODEL`, `UNKNOWN_EFFORT`, `UNKNOWN_SKILL_NAME`, `UNKNOWN_TOOL_NAME` —
is catalogued in [[unknownLogValues]], along with the renderings that look
like gaps but are not. **When adding a new unknown marker, or on finding a new
cause for an existing one, write it into that note in the same change.**

Agent-identity bugs (parentAgentId, main agent id vs session id) moved to
their own feature: [[agentIds]]. Both are fixed.

## Decisions
- [[eventMessageContents]] — what the message column holds for the
  four events that do not use the placeholder, and the constraint behind each
- [[titleColoursByEvent]] — the colour scale, and the rule to ask Kim for a
  colour when adding an event
- [[modelEffortFromSpawn]] — why a subagent's row reads its
  model and effort out of the lineage map rather than its own payload
- [[namesNotOnPayload]] — what a hook payload really says about
  the session's name and the agent's, and the three sources that answer instead
- [[mainThreadReadsTranscript]] — why the one agent the map
  cannot answer for gets its model from a file rather than a payload, and which
  lines that still leaves unanswerable
- [[slashCommandIsSkill]] — why a typed skill is
  logged from `UserPromptSubmit`, and what tells it apart from `/clear`
- [[loaderLogsSkill]] — why the third road to a `Skill
  Triggered` row is the loader hook itself, and what its subtitle is for
- [[hooksAreUserWide]] — why a checkout's commands sit in
  `~/.claude/settings.json` and name the script by absolute path
- [[pluginRegistersHooks]] — why an installed copy is wired by
  `hooks/hooks.json`, versioned by hand, and never beside the hand-written
  registrations

## Open work
See [[hookTODO]].
