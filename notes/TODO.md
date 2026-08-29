---
type: index
description: Cross-feature open work that belongs to no single feature, plus the index of the nine per-feature TODO files. `vault.py todo` reads all of them together, so prefer the command over opening this.
status: active
---

# TODO

Titles only. An item scoped to one feature lives in that feature's own
`<feature>TODO.md` (e.g. [[hookTODO]]) — `vault.py todo` reads all of them
together. This file holds items that don't belong to a single feature. Every
item is tagged `[bug]`, `[feat]`, `[chore]`, `[manual-test]`,
`[automated-test]` or `[manual-and-automated-test]`.

Feature TODO files: [[agentIdsTODO]] · [[architectureTODO]] ·
[[guardrailTODO]] · [[hookTODO]] · [[loggerTODO]] · [[skillsTODO]] ·
[[telemetryTODO]] · [[testingTODO]] · [[vaultDoctorTODO]]

## Bugs
- [ ] [bug] Bash(for f in "notes/Project overview.md" "notes/TODO.md" "notes/notes_management/Notes standards.md" "notes/notes_management/Vault guide.md"; do echo "########## $f"; cat "$f"; done) -> Error: This session is isolated in the worktree /home/kim/dev/claude_harness/.claude/worktrees/notes-skills-audit, but this command is too complex to verify that it stays inside the worktree. Refusing to run it — a worktree-isolated session's git operations must target its own worktree. Split it into plain, separate commands and run them from /home/kim/dev/claude_harness/.claude/worktrees/notes-skills-audit.

## To test
Answers live in: [[Notes standards]] · [[Vault guide]] · `.claude/skills/notes/SKILL.md`
- [ ] [manual-test] instructions for claude: move done items from todo to "to test" and delete the note if it was a bug item after finishing working on the task
- [ ] [manual-test] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links

## Features
Answers live in: [[Project overview]]
- [ ] [feat] rename project to `claude_playground`
- [ ] [feat] add this repo to github

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
