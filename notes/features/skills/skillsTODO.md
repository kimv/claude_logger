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

# Features
- [ ] [feat] clean up /notes skill
	- [ ] [chore] I don't like the `cold` terminology at the start of the skill. Claude must first explain to the user what it means. The user then decides whether to keep it or remove it
	- [ ] [feat] the skill is currently suggesting to open all adrs -> this will increased token context unnecessarily
	- [ ] [bug] the instructions are currently to move the todo item to # In test and delete the todo bug file -> it should not delete the bug file
- [ ] [feat] clean up /worktree skill
	- [ ] [chore] it's big and feels bloated given how many reference docs it has
	- [ ] [spike] check online for similar skills -> compare -> review
- [ ] [feat] clean up /crud-todo
	- [ ] [chore] /grill-with-docs is not callable -> it's mentioned in the skill but can't be used
	- [ ] [chore] add actions (Refine, Create, Delete) as arguments+hints to the skill frontmatter 
- [ ] [feat] clean up the /todo skill
	- [ ] [feat] add arguments+hint to the frontmatter: feature, todo item(s) or section

# Bugs
Answers live in: [[skills]] · [[vaultDoctor]] · [[notesStandards]]
- [ ] [bug] `vault.py todo` resolves wikilinks without stripping inline code, unlike `check` — a backticked `[[name]]` passes `check` and prints `?? UNRESOLVED` — [[todoLinksInCode]]
- [ ] [bug] `/todo`'s phase 5 moves an item byte-for-byte, with no answer for a wikilink the work itself deleted — the move leaves a broken link and the commit is refused — [[moveKeepsDeadLink]]
