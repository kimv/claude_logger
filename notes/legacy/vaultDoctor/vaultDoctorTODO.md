---
type: index
description: Open work on checking the vault beyond `vault.py check` — what the notes integrity check still has to prove in a real session, and the standards conformance left unenforced on purpose.
feature: vaultDoctor
status: active
---

# Vault doctor TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[vaultDoctor]] · [[integrityCheckCriteria]] · [[checkIntoRefusal]] · [[checkReusesVaultPy]] · [[testsInReleasedWorktree]] · [[notesStandards]]
- [ ] [automated-test] check_notes_integrity.py has a unit suite of its own, one test per rule, kept out of the paid e2e sessions
- [ ] [automated-test] the check refuses a commit over a file that breaks the vault's standards — filenames, duplicate names, the type and status vocabularies, feature folder shape, and TODO item tags
- [ ] [manual-test] check for stale notes

## Cleanup
Answers live in: [[vaultDoctor]] · [[notesStandards]] · [[vaultGuide]]
- [ ] [chore] check comments don't duplicate notes

## Features
