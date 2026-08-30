---
type: decision
description: Why a skill the SessionStart loader hook puts into a session's context writes its own Skill Triggered row from inside that hook rather than from claude_hook.py, and what the row's subtitle is for.
feature: hook
status: active
---

# A loaded skill is logged by the loader

A skill reaches the log by three roads, because Claude Code and this repo
between them run one three ways. Two are in
[[A slash command is a skill only if one is on disk]]: the model calling the
`Skill` tool, and Kim typing a slash command. The third is neither. The
`SessionStart` hook `.claude/hooks/adhd-mode-session-start.py` reads a
`SKILL.md`, strips its frontmatter and prints the body on stdout, which Claude
Code feeds into the model's context — see [[Skills]]. Nobody invoked it, and
until now nothing recorded that it happened.

## Only the loader can see it

`logger/hook/claude_hook.py` cannot log this one, because no event it is
registered for ever mentions it. There is no tool call, so `PreToolUse` sees
nothing; there is no prompt, so `UserPromptSubmit` sees nothing; and the
`SessionStart` payload the logging hook does get says nothing about what any
*other* `SessionStart` hook is about to print.

The alternative was to have the logging hook read
`.claude/settings.local.json`, find the loader's command line and log the names
argued to it. That is a hook inferring another hook's behaviour from a config
file, and it is wrong the moment the two disagree — a skill named in the
settings but missing from disk would be logged as loaded when nothing was
loaded. So the row is written where the fact is known: by the loader, for each
skill whose ruleset it actually put into the context.

That is the same shape [[Guardrail]]'s `commit_guard_hook.py` already uses to
write `Guardrail Violation` rows from outside `logger/hook/`, and for the same
reason.

## The subtitle is what tells the road apart

The message is the skill's name, spelled the way the loader was asked for it,
because that is what the other two roads write and what the panel folds on —
[[Every recent session, one tree each]]. So a loaded skill's row is otherwise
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
- **A run by hand.** With no `SessionStart` payload on stdin there is no session
  for a row to belong to, so the hook prints its rulesets and writes nothing.
  This is what keeps the replay in [[Project overview]] free of junk rows.

## Two constraints this hook does not share

**stdout is the ruleset.** Claude Code reads it back into the model's context,
which is exactly what the loader wants and exactly what the logging hook spends
a whole decision avoiding — [[Log output spills into context]]. So nothing else
may ever be printed there, and a failure goes to stderr.

**The logger is imported inside the logging function, not at the top of the
file.** Printing the rulesets is this hook's job; logging them is only its
record. An import that fails has to cost the rows and not the ruleset, and at
the top of the file it would cost both.

## The columns are always unknown

Both rows are written from `SessionStart`, before the session's first turn has
been written down, so the model comes off an empty transcript and there is no
effort to read. `UNKNOWN_MODEL` and `UNKNOWN_EFFORT` on these lines are by
construction, catalogued with every other cause in [[Unknown log values]].
