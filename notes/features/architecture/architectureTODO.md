---
type: index
description: Open work on the vault's own structure — classifying docs by when they should load, and shaping the notes as a checked artefact.
feature: architecture
status: active
---

# Architecture TODO

Open work on how the vault itself is structured — see [[Architecture]].
Titles only, same rules as [[TODO]].

## To test
Answers live in: [[Architecture]] · [[Notes standards]] · [[Acceptance criteria get their own folder]]
- [ ] [feat] classify docs as loadAlways and onDemand
- [ ] [manual-test] every note carries a `description:` and `vault.py map` prints it — check the wording actually lets a note be ruled out without opening it, and that `map` is now worth running before anything else
- [ ] [manual-test] `vault.py todo` takes `--feature`, `--tag`, `--section` and `--open`/`--done` — check a scoped task reads one section instead of all ~55 items
- [ ] [manual-test] each TODO section carries an `Answers live in:` line that `vault.py todo` prints — check the pointers land on the notes that really hold the answers, especially [[loggerTODO]] → Bugs
- [ ] [manual-test] `vault.py check` warns past a 120-line entry note and on a note nothing on the read path links to — [[Hook]] and [[Testing]] were split to clear it, and four orphans were linked
- [ ] [manual-test] `vault.py` ignores `notes/local.md`, so Kim's scratch file stops erroring on every `check`
- [ ] [manual-test] the `notes` skill's troubleshooting and background moved to `.claude/skills/notes/reference/troubleshooting.md`, one hop deep — check nothing needed on the way in went with it
- [ ] [manual-test] every feature's `architectural_decisions/` folder is now `adrs/` — check Obsidian reopens without dead tabs, since `notes/.obsidian/workspace.json` and `graph.json` still hold the old paths
- [ ] [feat] spike: refactor the notes to have a more programmatic setup to reflect software architecture -> data types section with one source of truth, suggest todos when the code doesn't adhere to the standards, notes contain given-when-then UACs for both features and bugs(Claude expand here). Use sonnet subagents running on high effort to search online for top-rated repositories that do something similar. Have the subagents report back to you with a summary of their findings. Force the subagents to use /i-have-adhd. Then come up with a plan. The plan must be simple, no complicated findings, just 3-5 architectural decisions meant for a small to medium sized project.
- [ ] [chore] move all todos from this file to a new TODO.md file in their respective feature folder. make it a vault standard. leave the ones that don't belong in a general category in this file; inside the TODO.md file group the todo items if it makes sense; mark all todo items as [bug], [feat], or [chore], [manual-test], [automated-test]

## TODO now
Answers live in: [[Data types]] · [[The note wins, and Data types says what it says]] · [[Notes standards]] · [[Vault guide]]
- [ ] [feat] split data types and move to each feature
- [ ] [feat] 
- [ ] [chore] Kim's call, and it conflicts with the item above: the recommendation is to keep [[Data types]] as one authority and enter it with `vault.py find`, which returns the exact table row without loading the note. It now carries a `What is in here` table of contents. Splitting it across nine features turns one place to look into nine and leaves the drift check with no single target. Resolve one way or the other and drop the loser.

# note names updates 
- [ ] [feat] shorter note names where possible
- [ ] [feat] remove the 3 hops folder limit
- [ ] [feat] camelCase for everything except the TODO
- [ ] [feat] folder has same name as the notes -> no more agent-ids/Agent-ids.md; it becomes agentIds/agentIds.md and agentIds/agentIdsTODO.md
