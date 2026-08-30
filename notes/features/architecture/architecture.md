---
type: feature
description: How the vault and the code are shaped and what keeps the two honest — one place per shared name, given-when-then acceptance criteria, and why the code standards are read by Claude rather than checked by a machine.
feature: architecture
status: active
---

# Architecture

How this vault reflects the software, and what keeps the two honest. Every
other feature note describes what a part of the harness does; this one describes
the shape of the notes and of the code that goes with them.

[[notesStandards]] says the vault is the product owner: when a note and the
code disagree, the note states the intent and the code is what changes. The
decisions below make that mechanical — one place each name is written down, and
one shape for acceptance criteria so a feature or a bug is defined before it is
built.

## Decisions
- [[noteWins]] — one note lists every
  name the code and the vault must agree on, and it is the authority
- [[acceptanceCriteriaFolder]] — the fourth subfolder, and why
  a bug's scenarios have to outlive the bug
- [[scenarioNamesTest]] — given-when-then traces to `tests/`, and an
  untraced scenario becomes suggested work
- [[suggestionNotLint]] — why the code standards are a rule Claude reads
  rather than a linter, and why the 15-line cap has a written escape

## Related
- [[dataTypes]] — the tables the decisions above are about
- [[notesStandards]] — the conventions these decisions extend, including the
  camelCase two-to-four-word naming rule
- [[codeStandards]] — the same thing for the Python: no inline comments, the
  15 code-line cap, one job per file
- [[adrTrimReport]] — what the ADR cleanup removed, as five tests for judging
  any ADR, and which ADRs are still owed one

## Open work
See [[architectureTODO]].
