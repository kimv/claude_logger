---
type: decision
description: Why the `Data types` note is the single authority for shared names, and why the code is what changes when the two disagree.
feature: architecture
status: active
audience: claude
---

# The note wins, and Data types says what it says

Every name the code and the vault must agree on is listed once, in
[[Data types]]. When that note and the code disagree, **the note is right and
the code is what changes** — the rule [[Notes standards]] already states,
applied to something specific enough to check.

## What made this necessary

Not duplication. The opposite: the vault did not know its own data. The eleven
`logs` columns are spelled out three times inside `logger/log_store.py` — the
`Entry` namedtuple, `_COLUMNS`, and `_CREATE_TABLE` — and appeared nowhere in
these notes at all. `CLAUDE_HARNESS_GUARDRAIL_ROOT` lives in
`guardrail/vault_state.py` and in no note. A product owner that cannot name the
data it owns is one in title only.

Where the vault *did* hold a list, it had already started to drift.
[[Unknown log values]] tabulates the markers and their short forms while the
short forms live in `_SHORT_NAMES` in `logger/log_format.py`, and
`.claude/skills/notes/vault.py` hardcodes `TYPES` and `STATUSES` under a
comment reading "keep the two in sync" — a duplication the tooling declares
about itself and then does not check.

## Why the note and not the code

Two reasons, and the second is the one that decided it.

- It is the rule the vault already runs on. Inverting it for data types alone
  would mean the vault is the product owner except where it is inconvenient.
- **A note can describe a column that does not exist yet.** That is intent, not
  a fault. If the code were authoritative, writing down where the harness is
  going would read as an error, and the only safe note would be one that
  describes the past.

## The shape, and why it is a table

The first cell of every row is the bare identifier in backticks. That is the
whole contract a scraper needs, and it is not a new syntax:
[[Unknown log values#How the markers print]] already has exactly that shape.

`type: guide`, not `reference`. [[Notes standards]] defines a reference note as
one that mirrors *external* docs and carries only what its reader would
otherwise get wrong. [[Data types]] mirrors nothing external and is deliberately
complete, which is the opposite instruction.

Frontmatter carries `mirrors:` — the code files each table governs, as a block
list. `parse_frontmatter` in `.claude/skills/notes/vault.py` parses `- item`
lists only, so the flow form `[a, b]` would be stored as a single string and
silently name no file at all.

Part of [[Architecture]]. What the check does with it: [[Drift is a suggestion, never an error]].
