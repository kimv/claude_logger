---
type: index
description: Open work on the vault's own structure — classifying docs by when they should load, and shaping the notes as a checked artefact.
feature: architecture
status: active
---

# Architecture TODO

Open work on how the vault itself is structured — see [[architecture]].
Titles only, same rules as [[TODO]].

# Low hanging fruit
- [ ] [chore] check for missing links in notes + dangling files -> move this to [[vaultDoctorTODO]] and check if it doesn't do it already
## To test
Answers live in: [[architecture]] · [[notesStandards]] · [[acceptanceCriteriaFolder]] · [[camelCaseNames]] · [[todosReplaceIdeas]]
- [ ] [manual-test] shorter note names where possible -> make suggestions and ask the user if he agrees with the suggestion
- [ ] [manual-test] remove the 3 hops folder limit and any mention of it from the notes
- [ ] [manual-test] camelCase for every name for everything except the TODO
- [ ] [manual-and-automated-test] folder has same name as the notes -> no more agent-ids/Agent-ids.md; it becomes agentIds/agentIds.md and agentIds/agentIdsTODO.md
- [ ] [automated-test] check integrity of the file vault when finished, no broken links, no old references, etc
- [ ] [manual-test] the change is documented is the notes
- [ ] [manual-and-automated-test] ideas concept gets replaced completely by todos 
	Some todo items might be more complex and require a note for it, documenting the task. Such todo items have their note in this new todos folder. Move existing ideas wherever it makes most sense: either the new todo folder or adrs. Ask if unsure where an item should go.
# TODO
- [ ] [spike] what's with the path features in skills? Check online docs,  and show a list of pros and cons for whether they should be added to this specific project. 
- [ ] [chore] review all addrs, trim down the fat, etc
- [ ] [spike] can I reference files in the notes outside of the vault -> `../logger/log_tail.py` ?


