---
type: index
description: Open work on the project's own skills. Nothing is open right now.
feature: skills
status: active
---

# Skills TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[skills]]
- [ ] [manual-test] review [[skillVsNote]]
- [ ] [manual-test] create a /note-editor skill — shipped as `/crud-todo`
- [ ] [manual-test] cite [[worktreeBeforeLookup]] from `todo`'s SKILL.md — both skills ADRs stay

# Features
- [ ] [feat] add /grill-me skill from mattpocock
- [ ] [chore] `/todo`'s mode table has no row for an item whose verb is explain, review or describe — the deliverable is a written answer and a decision from Kim, not an edit

# Bugs
- [ ] [bug] `vault.py todo` resolves wikilinks without stripping inline code, unlike `check` — a backticked `[[name]]` passes `check` and prints `?? UNRESOLVED`
- [ ] [bug] `/todo`'s phase 5 moves an item byte-for-byte, with no answer for a wikilink the work itself deleted — the move leaves a broken link and the commit is refused
