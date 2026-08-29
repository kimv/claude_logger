---
type: index
description: Open work on checking the vault beyond `vault.py check` — stale-note detection, standards conformance, and the empty-folder rules.
feature: vault-doctor
status: active
---

# Vault doctor TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]` or
`[automated-test]`. Detail lives in the linked note. See [[TODO]] for
vault-wide and cross-feature items.

## To test
Answers live in: [[Vault-doctor]] · [[Notes standards]] · [[Tokens estimated per character]]
- [ ] [manual-test] no more .gitkeep in empty folder + do not enforce the existence of empty folders
- [ ] [manual-test] token_estimate.py reports a sonn and opus figure for every note in the vault
- [ ] [automated-test] check_notes_integrity.py refuses a commit when a feature folder has no TODO note, and passes when every folder has one

## Features
Answers live in: [[Vault-doctor]] · [[Notes standards]] · [[Drift is a suggestion, never an error]] · [[Guardrail]] for what is waiting on the integrity check
- [ ] [feat] todo come up with useful features for vault doctor
- [ ] [feat] a second rule for check_notes_integrity.py — it enforces the TODO note per feature folder and nothing else, so pick the next rule worth refusing a commit over
- [ ] [feat] notes_integrity_check.py new tests must be kept out of the e2e tests using claude directly. Updates to this script must be followed by unit tests

## Cleanup
Answers live in: [[Vault-doctor]] · [[Notes standards]] · [[Vault guide]]
- [ ] [chore] Script to check for files that do not adhere to the vault's standards
- [ ] [chore] check comments don't duplicate notes
- [ ] [chore] check for stale notes
