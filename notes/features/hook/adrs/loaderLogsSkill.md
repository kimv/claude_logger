---
type: decision
description: Why a skill the loader hook puts into an agent's context at SessionStart or SubagentStart writes its own Skill Triggered row from inside that hook rather than from claude_hook.py, and what the row's subtitle is for.
feature: hook
status: active
---

# A loaded skill is logged by the loader

A skill reaches the log by three roads, because Claude Code and this repo
between them run one three ways. Two are in
[[slashCommandIsSkill]]: the model calling the
`Skill` tool, and Kim typing a slash command. The third is neither. The
hook `.claude/hooks/skill-loader.py` reads a `SKILL.md`, strips its
frontmatter and prints the body on stdout, which Claude Code feeds into the
model's context — see [[skills]]. It fires at `SessionStart` for the main
thread and at `SubagentStart` for each subagent, because a subagent starts
with a context of its own that `SessionStart` never reaches. Nobody invoked it, and
until now nothing recorded that it happened.

## Only the loader can see it

`logger/hook/claude_hook.py` cannot log this one, because no event it is
registered for ever mentions it. There is no tool call, so `PreToolUse` sees
nothing; there is no prompt, so `UserPromptSubmit` sees nothing; and the
`SessionStart` payload the logging hook does get says nothing about what any
*other* `SessionStart` hook is about to print.

The alternative was to have the logging hook read
`.claude/settings.json`, find the loader's command line and log the names
argued to it. That is a hook inferring another hook's behaviour from a config
file, and it is wrong the moment the two disagree — a skill named in the
settings but missing from disk would be logged as loaded when nothing was
loaded. So the row is written where the fact is known: by the loader, for each
skill whose ruleset it actually put into the context.

## The subtitle is what tells the road apart

The message is the skill's name, spelled the way the loader was asked for it,
because that is what the other two roads write and what the panel folds on —
[[oneTreePerSession]]. So a loaded skill's row is otherwise
indistinguishable from one the model chose, which would be a line that misleads
rather than one that lies. The subtitle carries the difference:

```
+++ auto-loaded at session start — not invoked +++
```

This is the road that has no chooser. Everything else in the log happened
because Claude or Kim did something; these two rows are in the table because
the settings say so.

## What is deliberately not logged

- **A skill named in the settings and not found on disk.** `load_skill` returns
  nothing, so nothing entered the context and no row is written — the same rule
  `skill_command.py` follows for a typed slash command.
- **A run by hand.** With no payload on stdin there is no session
  for a row to belong to, so the hook prints its rulesets and writes nothing.
  This is what keeps the replay in [[projectOverview]] free of junk rows.

## Two constraints this hook does not share

**stdout is the ruleset.** Claude Code reads it back into the model's context —
as plain text at `SessionStart`, and at `SubagentStart` only as the JSON
`hookSpecificOutput.additionalContext`, so that is the form it takes there —
which is exactly what the loader wants and exactly what the logging hook spends
a whole decision avoiding — see [[hook]]. So nothing else
may ever be printed there, and a failure goes to stderr.

**The logger is imported inside the logging function, not at the top of the
file.** Printing the rulesets is this hook's job; logging them is only its
record. An import that fails has to cost the rows and not the ruleset, and at
the top of the file it would cost both.

## The columns are always unknown

Every row is written at an agent's start, before its first turn has been
written down, so the model comes off an empty transcript and there is no effort
to read. A subagent's row can carry `PARENT_CLAIM_NOT_FOUND` too: hooks on one
event run in parallel, and a row that lands before the logging hook's own
`SubagentStart` has claimed the spawn finds no edge. The panel still places
that agent, because a marker never wins its parent over a row that names one.
`UNKNOWN_MODEL`, `UNKNOWN_EFFORT` and that marker on these lines are by
construction, catalogued with every other cause in [[unknownLogValues]].
