---
type: guide
description: The human-facing landing page for the vault — where to start, what each folder means, which Obsidian features pay off here, and how to add a note by hand. Written for Kim rather than for Claude.
audience: kim
status: active
---

# Vault guide

How to get around your own notes. Conventions are in [[Notes standards]].

## Start here
- `vault.py todo` — every open item in one list. Narrow it with
  `--feature logger`, `--tag bug`, `--section "to test"`, `--open`.
- `vault.py map` — every note with a one-line description. The fastest answer to
  "which note was that in". Both live in `.claude/skills/notes/`.
- [[TODO]] — items no single feature owns. Feature-scoped work lives in that
  feature's own file: [[agentIdsTODO]] · [[architectureTODO]] ·
  [[guardrailTODO]] · [[hookTODO]] · [[loggerTODO]] · [[skillsTODO]] ·
  [[telemetryTODO]] · [[testingTODO]] · [[vaultDoctorTODO]]. Claude keeps them
  current — see [[Notes standards]] → Writing rules.
- [[Project overview]] — what the code does, where it lives, how to run it.
- Every item points at a feature entry note — [[Logger]], [[Hook]],
  [[Agent-ids]], [[Skills]], [[Guardrail]], [[Testing]], [[Architecture]],
  [[Telemetry]], [[Vault-doctor]] — which links into its own folders.

The path to any detail: **TODO → feature → note**. Three hops, max.

## What the folders mean
- `adrs/` — settled decisions: *why* something is the way it is.
- `ideas/` — not settled: bugs, cleanups, open questions and ideas, separated by
  the `kind:` property.
- `acceptance_criteria/` — numbered given-when-then scenarios, kept apart from
  `ideas/` so a bug's scenarios survive the fix.
- `prompts_for_claude/` — what was asked for.
- `notes_management/` — the vault's own docs. You are reading one.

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
   `ideas/`).
2. Frontmatter on line 1, with at least `type:` and `description:` — that
   description is what `map` prints. Schema in [[Notes standards]].
3. Link it from the feature entry note, with a gloss — nothing reaches an
   unlinked note, and a bare link makes me open it to find out if I needed it.
4. If it is work to be done, add a tagged title line to that feature's
   `<feature>TODO.md`; [[TODO]] is only for work no one feature owns. Each
   section there carries an `Answers live in:` line, often pointing at another
   feature.

Breaking one of the four rules in [[Vault-doctor]] — no TODO note in the feature
folder, no frontmatter, a dead link, a filename or `type` off standard — gets
Claude's next commit refused; `vault.py check` says the same without it.

## Asking me to do it instead
Say "add a note about X" or "what's open on the logger" and I use the `notes`
skill, which follows [[Notes standards]] and keeps [[TODO]] in sync.
