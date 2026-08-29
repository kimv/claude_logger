---
type: guide
description: The human-facing landing page for the vault — where to start, what each folder means, which Obsidian features pay off here, and how to add a note by hand. Written for Kim rather than for Claude.
audience: kim
status: active
---

# Vault guide

How to get around your own notes. Conventions are in [[Notes standards]].

## Start here
- `python3 .claude/skills/notes/vault.py todo` — every open item across every
  TODO file, in one list. The fastest answer to "what's open". Narrow it with
  `--feature logger`, `--tag bug`, `--section "to test"` or `--open`.
- `python3 .claude/skills/notes/vault.py map` — every note with a one-line
  description of what it covers. The fastest answer to "which note was that in".
- [[TODO]] — the items that belong to no single feature, one line each. Work
  scoped to a feature lives in that feature's own file instead:
  [[agentIdsTODO]] · [[architectureTODO]] · [[guardrailTODO]] · [[hookTODO]] ·
  [[loggerTODO]] · [[skillsTODO]] · [[telemetryTODO]] · [[testingTODO]] ·
  [[vaultDoctorTODO]]. Claude ticks items off, moves them between sections and
  files, and adds new ones; a finished item moves into **To test**, taking the
  note behind it with it if it was a bug — see [[Notes standards]] → Writing
  rules.
- [[Project overview]] — what the code does, where it lives, how to run and test
  it. Written for me, but it is the fastest way back into the project.
- Each item points at a feature entry note: [[Logger]], [[Hook]],
  [[Agent-ids]], [[Skills]], [[Guardrail]], [[Testing]], [[Architecture]],
  [[Telemetry]], [[Vault-doctor]].
- The feature note links down into its own folders.

So the path to any detail is always: **TODO → feature → note**. Three hops, max.

## What the folders mean
- `features/<feature>/adrs/` — architectural decision records; settled. Read
  this to find out *why* something is the way it is.
- `features/<feature>/ideas/` — not settled. Bugs, cleanups, open questions and
  actual ideas all live here; the `kind:` property separates them.
- `features/<feature>/acceptance_criteria/` — what the feature or the bug has
  to do, as numbered given-when-then scenarios. Kept apart from `ideas/` so a
  bug's scenarios survive the bug being fixed.
- `features/<feature>/prompts_for_claude/` — prompts handed to Claude, kept as
  a record of what was asked for.
- `notes_management/` — the vault's own docs. You are reading one.

## Obsidian features worth using here
- **Backlinks pane** (bottom of any note) — everything pointing at it. This is
  usually faster than searching.
- **Graph view** — clusters by feature. Orphan notes stick out as loose dots.
- **Quick switcher** (`Ctrl+O`) — jump by note name. Names are unique vault-wide,
  so this always lands where you expect.
- **Search** — `path:features/logger` scopes to one feature;
  `["status: open"]` finds unfinished work across everything.

## Adding a note
1. Decide the feature, then the folder (settled → `adrs/`, not settled →
   `ideas/`).
2. Frontmatter first line, with at least `type:` and `description:` — one line
   saying what it covers and when you would need it. That description is what
   `vault.py map` prints, so it is what saves anyone opening the note to find
   out. Schema in [[Notes standards]].
3. Link it from the feature entry note, otherwise nothing reaches it. Put a few
   words after the link saying what it is — that gloss is how I decide whether
   a note is worth opening, so a bare link makes me read more than I need to.
4. If it is work to be done, add a tagged title line to that feature's own
   `<feature>TODO.md` — [[TODO]] only for work that belongs to no one feature.
   Each section in those files carries an `Answers live in:` line naming the
   notes that actually hold the knowledge for it, which is often a different
   feature from the one that owns the item.

A note that breaks one of the four rules in [[Vault-doctor]] — no TODO note in
its feature folder, no frontmatter, a link resolving nowhere, or a filename or
`type` off standard — will have Claude's next commit refused until it is fixed.
Running `vault.py check` first tells you the same thing without the refusal.

## Asking me to do it instead
Say "add a note about X" or "what's open on the logger" and I will use the
`notes` skill, which follows [[Notes standards]] and keeps [[TODO]] in sync.
