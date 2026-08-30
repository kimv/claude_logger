---
type: index
description: Open work on the logger — skills not logged when invoked with a slash, permission logging, file-read logging, and splitting `logger.py`.
feature: logger
status: active
---

# Logger TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Bugs
Answers live in: [[Hook]] · [[Skills]] · [[What each event's message carries]] · [[Data types]] · [[Driving a session that picks its own skill]] — none of it is in [[Logger]]
- [ ] [bug] Skills invoked by the skill loader hook should be logged

## To test
Answers live in: [[Unknown log values]] · [[Data types]] · [[What each event's message carries]] · [[Agent-ids]] · [[A slash command is a skill only if one is on disk]] · [[Telemetry]] · [[Every recent session, one tree each]]
- [ ] [manual-and-automated-test] Skills are not logged if they are manually invoked by the user with the `/` command
- [ ] [bug] missing parent agent ids result in `atch` because it's trimmed. renamed the tag. maybe increase char limit to 6
- [ ] [automated-test] Log permission requests for agents -> whenever a permission is requested, a hook must be used for that; only write tests for main agent, add a todo in tests to test subagents;
- [ ] [manual-test] Be more specific with unknown values in logs -> instead of UNKNOWN_PARENT_AGENT_ID use `The claim found no match`, `The claim was contradicted`, etc
- [ ] [manual-and-automated-test] if ran without session id argument then display all agents that had activity in the last minute, including new ones that could appear
- [ ] [automated-test] what's the parameter for how long into the past the logger looks to display initial data? is it set to 15 min?-> I need it reduced to 1 min 

## Features
Answers live in: [[What each event's message carries]] · [[What the e2e suite cannot reach]] for why a driven session never sees a permission prompt · [[Data types]] · [[Log levels]]
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied

## Cleanup
Answers live in: [[Split up the logger]]
- [ ] [chore] Split up the logger — [[Split up the logger]]

# Session logger
- [ ] [feat] don't display the estimate for both models; check which one that agent runs and show only that
- [ ] [feat] show the names of the agents next to their ids + move loaded skills one line below agent id/name
