---
type: guide
description: The human-facing landing page for the vault — where to start, what each folder means, which Obsidian features pay off here, and how to add a note by hand. Written for Kim rather than for Claude.
audience: kim
status: active
---

# Vault guide

How to get around your own notes. Conventions are in [[notesStandards]].

## Start here
- `vault.py todo` — every open item in one list. Narrow it with
  `--feature logger`, `--tag bug`, `--section "to test"`, `--open`.
- `vault.py map` — every note with a one-line description. The fastest answer to
  "which note was that in". Both live in `.claude/skills/notes/`.
- `vault.py refine` — what you wrote down but never thought through: items
  marked `[needs-refinement]` and notes whose `status:` says the same.
- [[TODO]] — items no single feature owns. Feature-scoped work lives in that
  feature's own file: [[agentIdsTODO]] · [[architectureTODO]] ·
  [[guardrailTODO]] · [[hookTODO]] · [[loggerTODO]] · [[skillsTODO]] ·
  [[telemetryTODO]] · [[testingTODO]] · [[vaultDoctorTODO]]. Claude keeps them
  current — see [[notesStandards]] → Writing rules.
- [[projectOverview]] — what the code does, where it lives, how to run it.
- Every item points at a feature entry note — [[logger]], [[hook]],
  [[agentIds]], [[skills]], [[guardrail]], [[testing]], [[architecture]],
  [[telemetry]], [[vaultDoctor]] — which links into its own folders.

The path to any detail: **TODO → feature → note**, following the glossed links
as far as they go.

## What the folders mean
- `adrs/` — settled decisions: *why* something is the way it is.
- `todos/` — not settled: bugs, cleanups and open questions, separated by the
  `kind:` property. One note per TODO item that needs more than its one line.
- `acceptanceCriteria/` — numbered given-when-then scenarios, kept apart from
  `todos/` so a bug's scenarios survive the fix.
- `promptsForClaude/` — what was asked for.
- `notesManagement/` — the vault's own docs. You are reading one.

The first four sit under `features/<feature>/`.

## Obsidian features worth using here
- **Backlinks pane** — everything pointing at a note, usually faster than
  searching.
- **Graph view** — clusters by feature; orphans stick out as loose dots.
- **Quick switcher** (`Ctrl+O`) — jump by name; names are unique vault-wide.
- **Search** — `path:features/logger` scopes to a feature, `["status: open"]`
  finds unfinished work.

## Adding a note
1. Decide the feature, then the folder (settled → `adrs/`, not settled →
   `todos/`).
2. Frontmatter on line 1, with at least `type:` and `description:` — that
   description is what `map` prints. Schema in [[notesStandards]].
3. Link it from the feature entry note, with a gloss — nothing reaches an
   unlinked note, and a bare link makes me open it to find out if I needed it.
4. If it is work to be done, add a tagged title line to that feature's
   `<feature>TODO.md`; [[TODO]] is only for work no one feature owns. Each
   section there carries an `Answers live in:` line, often pointing at another
   feature.

Breaking one of the four rules in [[vaultDoctor]] — no TODO note in the feature
folder, no frontmatter, a dead link, a filename or `type` off standard — gets
Claude's next commit refused; `vault.py check` says the same without it.

## Asking me to do it instead
Say "add a note about X" or "what's open on the logger" and I use the `notes`
skill, which follows [[notesStandards]] and keeps [[TODO]] in sync.

Adding, refining or deleting a TODO item is `/crud-todo` — it does the same
under those rules, and you can type it directly rather than describing the
change. It runs in its own worktree, so nothing lands until you finish that.
