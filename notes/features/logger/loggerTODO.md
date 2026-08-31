---
type: index
description: Open work on the logger — permission logging, session panel breakdowns, and the architecture refactor that brings `logger/` up to the code standards.
feature: logger
status: active
---

# Logger TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Bugs
Answers live in: [[hook]] · [[skills]] · [[eventMessageContents]] · [[dataTypes]] · [[sessionPicksOwnSkill]] — none of it is in [[logger]]
- [ ] [bug] name sometimes doesn't appear in session logger
	- [ ] [feat] If session has no name yet use the prompt that was given to it as a placeholder. Trim the tail
- [ ] [feat] refine the output when clicking session details -> prototype with me
- [ ] [spike] how does the initial context cache work when starting a session? am I being inefficient by loading skills via the hook instead of CLAUDE.md? Does adding stuff to CLAUDE.md automatically get added to the cache?
- [ ] [chore] rename vault to brain :)

## To test
Answers live in: [[codeStandards]] · [[suggestionNotLint]] · [[storesAreRepositories]] · [[loggerRefactorPlan]] — every wave step in detail · [[loggerRefactorTODO]] — the wave checklist · [[nullParentReadsAsUnplaced]] — the one decision wave C had to make · [[sessionAgentNameColumns]] — the rule wave D found three copies of · [[costedByModelRan]] — why a panel line names the model it ran and the footer names the estimate column · [[contextMeasuredReadsEstimated]] — the two layouts a subagent's own transcript is written in, and why only one of them can be constructed · [[outputMeasuredWhenNoFile]] — why a read that named no file is costed from its output, and what `estimate_of` holds · [[effortBesideModel]] — why the panel writes an agent's effort into the word after its token figure and the page gives it a column
- [x] [manual-and-automated-test] haiku model shows up as sonnet
- [ ] [manual-and-automated-test] the session page reports a lot of unmeasured reads — [[outputMeasuredWhenNoFile]]: 99.8% of them were Bash pipelines that read no file, now costed from what the call printed
- [ ] [manual-test] the 15 code-line cap is written down — confirm Claude honours it in new code, and that an over-length body arrives with its docstring reason
- [x] [manual-and-automated-test] each subagents should display its own total context -> right now the context is always null
- [ ] [manual-and-automated-test] Logger refactor — waves A through D, nineteen steps, checklist in [[loggerRefactorTODO]]
- [ ] [manual-and-automated-test] display effort in session logger

## Features
Answers live in: [[eventMessageContents]] · [[e2eBlindSpots]] for why a driven session never sees a permission prompt · [[dataTypes]] · [[logLevels]]
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied

# Session panel
- [ ] [feat] breakdown of which files were read by each agent?
- [ ] [feat] breakdown of stats
- [ ] [feat] max subagents displayed -> scale back to fit window better; subagents with biggest context are shown first; always show number of subagents, total file reads for subagents, and total token usage by subagents for each session
- [ ] [feat] token cost breakdown per feature ->agentIds, architecture, guardrail, etc
- [ ] [feat] token cost breakdown per note type -> todos, main note, ...
- [ ] [bug] all subagents show up as sonnet? double check
- [ ] [bug] if session is compacted the panel still shows old data

# Cleanup
