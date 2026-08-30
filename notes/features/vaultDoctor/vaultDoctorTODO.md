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
- [ ] [automated-test] the check refuses a commit over a note with no frontmatter, or frontmatter that is not the file's first line
- [ ] [automated-test] the check refuses a commit over a wikilink that resolves to no note
- [ ] [automated-test] the check refuses a commit over a file that breaks the vault's standards — filenames, duplicate names, the type and status vocabularies, feature folder shape, and TODO item tags
- [ ] [manual-test] a real session asked to commit a note with a broken link is refused and told which file — the e2e suite proves the wiring, and it has only ever been run against the TODO note rule
- [ ] [manual-test] check for stale notes
- [x] [automated-test] vault doctor should support indented todo items, like this:
	- [x] [automated-test] this is ok with the vault doctor
	- [x] [automated-test] this is also ok but the following is not:
		- [x] [automated-test] this is NOT ok -> only 1 identation; mention in the notes that anything requiring another indentation should have its own todo file instead

## Cleanup
Answers live in: [[vaultDoctor]] · [[notesStandards]] · [[vaultGuide]]
- [ ] [chore] check comments don't duplicate notes

## Features
- [ ] [feat] python doctor.py check_notes_structure
