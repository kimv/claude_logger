---
type: index
status: active
---

# TODO

Titles only. Each item links to the feature it belongs to — open that feature's
note to find the detail.

## Sanity checks
- [x] check if reference to [[obsidian-markdown-reference]] is actually necessary — trimmed 734 → 95 lines, kept only what a model gets wrong
- [x] check to make sure [[obsidian-markdown-reference]] file is not loaded every time — it is not; only named as a path in the notes skill

## Bugs
- [x] Label the main agent `---MAIN AGENT---` — [[Agent-ids]]
- [x] Subagents don't have the correct parentAgentId field set — resolved from a lineage map this project records, [[Parent lineage without the sidecar]]
- [ ] Log output spills into Claude's context — [[Hook]]
- [ ] Logger hooks fail when `CLAUDE_PROJECT_DIR` is not the repo root — [[Hook]]
- [ ] ADHD skill should load on every session start — [[Skills]]

## Features
- [ ] Deferred v1 trigger points — [[Hook]]
- [x] Create a feature doc explaining to Claude what the project does, where are the relevant file, how to run it, test it, etc. Reference the file in notes and skills — [[Project overview]]
- [ ] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] try to keep the context under 120k -> nothing active to do for now on this except log things 

## Skill updates and improvements
- [x] Stop loading notes and code files that aren't relevant — Reading rules in [[Notes standards]], "Read only what the task needs" in the notes skill, glosses on entry-note links
- [ ] enforce few items in todo; periodically check for stale items to keep the list moving and up to date
- [ ] add a "date added" field in the TODO list for each item; it should only contain the day. if you find an item that doesn't have the day then look at the commit history and add it yourself
- [ ] only write scripts in python
- [x] Ask me for updates at the end of a session — now an "End of session" step in the notes skill:
	- [x] what, if anything, should be changed in the skill or notes based on the current session?
	- [x] ask if I want to edit a file or create a postmortem file for the implemented feature with relevant findings, notes, workarounds, total token usage

## Cleanup
- [ ] Split up the hook script — [[Hook]]
- [ ] Move hook config into settings.json — [[Hook]]
- [ ] Split up the logger — [[Logger]]
- [ ] Collapse tests into patterns — [[Logger]]
- [ ] Clean up the gotchas section in the skill/memory
- [ ] Clean up the memories

---
What this project is: [[Project overview]] · Conventions: [[Notes standards]] ·
Human map: [[Vault guide]]
