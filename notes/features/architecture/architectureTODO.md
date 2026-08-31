---
type: index
description: Open work on the vault's own structure — classifying docs by when they should load, and shaping the notes as a checked artefact.
feature: architecture
status: active
---

# Architecture TODO

Open work on how the vault itself is structured — see [[architecture]].
Titles only, same rules as [[TODO]].

## To test
Answers live in: [[architecture]] · [[notesStandards]] · [[adrTrimReport]]
- [ ] [manual-test] clean up architecture adrs -> let's walk together through each task. Start with the first one, we will fix it together, then move on to the next item.
	- [ ] [manual-test] all historical references must go away -> there is no point in keeping around things like `[[noteWins#What made this necessary]]` around
	- [ ] [manual-test] `camelCaseNames` should be a brief 1 line mention of the convention -> delete the adr
	- [ ] [manual-test] adrs like `todosReplaceIdeas` are completely pointless. it documents an old feature that is no longer relevant without adding anything useful
	- [ ] [manual-test] explain `driftIsSuggestion` 
	- [ ] [manual-test] create an adr report with generalizations of what was removed that can be used as instructions on what to trim down further and create vault guidelines
- [ ] [chore] cleanup agentIds adrs
- [ ] [manual-test] clean up dangling todo files

# TODO
Answers live in: [[architecture]] · [[adrTrimReport]] · [[notesStandards]] · [[codeReviewReport]] — the whole-codebase review, ranked, with a reproduction per finding
- [ ] [chore] work through [[codeReviewReport]] — decide what to fix, what to accept, and which findings earn an item of their own; the guardrail bypasses and the two silent read failures are the ones to settle first
- [ ] [spike] what's with the path features in skills? Check online docs,  and show a list of pros and cons for whether they should be added to this specific project. 
- [ ] [spike] can I reference files in the notes outside of the vault -> `../logger/log_tail.py` ?
- [ ] [bug] [[scenarioNamesTest]] says `vault.py check` greps `tests/` and `vault_doctor/` for `def <name>(` — no such code exists, so the `Test:` line convention is unenforced
- [ ] [chore] [[dataTypes]] carries a `mirrors:` block no code reads — it was the input for the drift checker that was never built
- [ ] [feat] promote the [[adrTrimReport]] rules into [[notesStandards]] — what an ADR is for, and the tests for trimming one
- [ ] [chore] the given-when-then is documented only in [[pythonLogger]] -> it should live somewhere else, like [[codeStandards]]
- [ ] [chore] adr cleanup everywhere
	- [ ] [chore] delete [[skillCannotCallHidden]]
	- [ ] [chore] clean up architecture adrs
		- [ ] [chore] is [[acceptanceCriteriaFolder]] needed? Feels like it should just be a mention in [[notesStandards]]?
	- [ ] [chore] clean up logger adrs
	- [ ] [chore] clean up hook adrs
	- [ ] [chore] clean up telemetry adrs
	- [ ] [chore] clean up vault doctor adrs
	- [ ] [chore] [[notesStandards#Recorded decisions]] promotes recording historical decisions
	- [ ] [feat] create document with standards for adr to prevent adr bloating
- [ ] [spike] instructions on how to search online in notes? -> replace and remove the quality research memory 
- [ ] [chore] adrs have no color in graph
- [ ] [chore] add parameters and parameter hints to /todo and /crud-todo
- [ ] [chore] clean up [[projectOverview]] -> it's way too bloated
- [ ] [chore] clean up [[notesStandards]] -> it's way too bloated
- [ ] [bug] waaaaay too many docstrings: clean up docstrings + enforce smaller docstrings


