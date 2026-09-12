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
Answers live in: [[architecture]] · [[notesStandards]]
- [ ] [manual-test] add parameters and parameter hints to /todo and /crud-todo

## todo
Answers live in: [[architecture]] ·  · [[notesStandards]]
- [ ] [bug][spike] !!!!!!!!!!!! a lot of things don't survive when the agent compacts itself or when it is compacted by the user 
- [ ] [spike] what's with the path features in skills? Check online docs,  and show a list of pros and cons for whether they should be added to this specific project. 
- [ ] [chore] adr cleanup everywhere -> enforce standards to make adrs smaller
- [ ] [spike] instructions on how to search online in notes? -> replace and remove the quality research memory 

## Better notes management
- [ ] [chore] clean up [[projectOverview]] -> it's way too bloated
- [ ] [chore] clean up [[notesStandards]] -> it's way too bloated
- [ ] [bug] no need to keep a description of all tags in each todo file
- [ ] [feat] always load /notes skill
- [ ] [feat] make the notes skill always read a bare minimum ([[projectOverview]], run vault.py, Claude: give other suggestions if they are absolutely mandatory to optimize notes search by making it cheaper token-wise) 

## Code standards
- [ ] [bug] waaaaay too many docstrings: clean up docstrings + enforce smaller docstrings

## Obsidian
- [ ] [feat] stop using obsidian -> switch to real markup
- [ ] [spike] can I reference files in the notes outside of the vault -> `../panel/panel.py` ?
