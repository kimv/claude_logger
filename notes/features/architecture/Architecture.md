---
type: feature
description: How the vault reflects the software and what keeps the two honest — one place per shared name, drift reported as suggestions, and given-when-then acceptance criteria. This one is about the notes themselves rather than about the harness.
feature: architecture
status: active
---

# Architecture

How this vault reflects the software, and what keeps the two honest. Every
other feature note describes a part of the harness; this one describes the
notes themselves as a checked artefact rather than as prose.

[[Notes standards]] says the vault is the product owner: when a note and the
code disagree, the note states the intent and the code is what changes. That
was a rule nothing enforced. The decisions below make it mechanical — one
place each name is written down, one command that reports where the code has
drifted from it, and one shape for acceptance criteria so a feature or a bug is
defined before it is built.

## Decisions
- [[The note wins, and Data types says what it says]] — one note lists every
  name the code and the vault must agree on, and it is the authority
- [[Drift is a suggestion, never an error]] — `vault.py check` prints pastable
  TODO lines and never writes one, never blocks
- [[Acceptance criteria get their own folder]] — the fourth subfolder, and why
  a bug's scenarios have to outlive the bug
- [[A scenario names its test]] — given-when-then traces to `tests/`, and an
  untraced scenario becomes suggested work

## Related
- [[Data types]] — the tables the decisions above are about
- [[Notes standards]] — the conventions these decisions extend

## Open work
See [[architectureTODO]].
