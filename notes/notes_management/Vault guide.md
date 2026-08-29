---
type: guide
audience: kim
status: active
---

# Vault guide

How to get around your own notes. Conventions are in [[Notes standards]].

## Start here
- [[TODO]] — everything open, one line each. Your landing page. Claude may tick
  items off, move them between sections and add new ones; removing an item and
  deleting a note file are yours alone, and the [[Guardrail]] hooks enforce that
  rather than trusting anyone to remember it. The one exception is the note
  behind a bug Claude has just fixed — see [[Notes standards]] → Writing rules.
- [[Project overview]] — what the code does, where it lives, how to run and test
  it. Written for me, but it is the fastest way back into the project.
- Each item links to a feature entry note: [[Logger]], [[Hook]], [[Agent-ids]],
  [[Skills]], [[Guardrail]].
- The feature note links down into its own folders.

So the path to any detail is always: **TODO → feature → note**. Three hops, max.

## What the folders mean
- `features/<feature>/architectural_decisions/` — settled. Read this to find out
  *why* something is the way it is.
- `features/<feature>/ideas/` — not settled. Bugs, cleanups, open questions and
  actual ideas all live here; the `kind:` property separates them.
- `features/<feature>/acceptance_criteria/` — what the feature or the bug has
  to do, as numbered given-when-then scenarios. Kept apart from `ideas/` so a
  bug's scenarios survive the bug being fixed.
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
1. Decide the feature, then the folder (settled → `architectural_decisions/`,
   not settled → `ideas/`).
2. Frontmatter first line, with at least `type:`. Schema in [[Notes standards]].
3. Link it from the feature entry note, otherwise nothing reaches it. Put a few
   words after the link saying what it is — that gloss is how I decide whether
   a note is worth opening, so a bare link makes me read more than I need to.
4. If it is work to be done, add a title line to [[TODO]].

## Asking me to do it instead
Say "add a note about X" or "what's open on the logger" and I will use the
`notes` skill, which follows [[Notes standards]] and keeps [[TODO]] in sync.
