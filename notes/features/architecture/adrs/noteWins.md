---
type: decision
description: Why the `Data types` note is the single authority for shared names, and why the code is what changes when the two disagree.
feature: architecture
status: active
audience: claude
---

# The note wins, and Data types says what it says

Every name the code and the vault must agree on is listed once, in
[[dataTypes]]. When that note and the code disagree, **the note is right and
the code is what changes** — the rule [[notesStandards]] already states,
applied to something specific enough to check.
## The shape, and why it is a table

The first cell of every row is the bare identifier in backticks. That is the
whole contract a scraper needs, and it is not a new syntax:
[[unknownLogValues#How the markers print]] already has exactly that shape.

`type: guide`, not `reference`. [[notesStandards]] defines a reference note as
one that mirrors *external* docs and carries only what its reader would
otherwise get wrong. [[dataTypes]] mirrors nothing external and is deliberately
complete, which is the opposite instruction.

Frontmatter carries `mirrors:` — the code files each table governs, as a block
list. `parse_frontmatter` in `.claude/skills/notes/vault.py` parses `- item`
lists only, so the flow form `[a, b]` would be stored as a single string and
silently name no file at all.

Part of [[architecture]].
