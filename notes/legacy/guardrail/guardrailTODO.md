---
type: index
description: Open work on the commit guardrail — the escalation a driven session cannot reach from one prompt, and the git commands the command reader does not see.
feature: guardrail
status: active
---

# Guardrail TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Bugs
Answers live in: [[guardrail]] · [[vaultDoctor]]
- [ ] [bug] from a worktree session the guardrail checks the main checkout's vault, not the worktree's — `check_notes_integrity.py` derives the repo from `__file__` and the hook runs the main copy via `CLAUDE_PROJECT_DIR`, so a broken note outside the worktree refuses a commit inside it

## To test
Answers live in: [[guardrail]] · [[commitGuardCriteria]] · [[testing]]
- [ ] [manual-test] a real interactive session hits the stop, since a headless one asks Kim after one refusal instead of retrying

## Features
Answers live in: [[guardrail]] · [[guardedGitCommands]] · [[vaultDoctor]]
- [ ] [feat] guard a git alias, a command built at runtime and a command inside a heredoc — none of the three is visible to `git_commands.py` today
- [ ] [feat] decide what the guardrail should do when Claude reaches for `--no-verify`, which a driven session has already offered to use
- [ ] [spike] is vault_check.py ran at the start of a session? maybe it should and also block on first try -> on Session start???
