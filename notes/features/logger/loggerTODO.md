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

## To test
Answers live in: [[Unknown log values]] · [[Data types]] · [[What each event's message carries]] · [[Agent-ids]] · [[A slash command is a skill only if one is on disk]] · [[Telemetry]] · [[Every recent session, one tree each]] · [[A loaded skill is logged by the loader]] · [[An agent is costed by the model it ran]] for the one token figure per line and where its model comes from · [[Session and agent names as columns]] · [[Neither name is on the payload]] · [[Where an agent with no parent hangs]] for the agent that has logged and read nothing
- [ ] [manual-test] every row carries a `session_name` and an `agent_name` beside the ids — check the id line still reads at a real terminal width, since the session name is cut to 20 characters and the pair separator is now a `/` three times over — [[Session and agent names as columns]]
- [ ] [manual-test] an interactive session shows its generated title in `session_name` a turn or two in, and `UNKNOWN_SESSION_NAME` before that — the e2e suite only ever sees the marker, because a headless run finishes first
- [ ] [manual-and-automated-test] show the names of the agents next to their ids + move loaded skills one line below agent id/name
- [ ] [manual-test] session is currently disappearing if it doesn't have activity for over 1 min; if it showed up on screen at least once, it must always be displayed until the script stops, even if there is no more activity from it. Keep the rule about not displaying anything older than 1 minute on startup
- [ ] [manual-test] start displaying for any update, not just skill/file reads -> refine item

## Features
Answers live in: [[What each event's message carries]] · [[What the e2e suite cannot reach]] for why a driven session never sees a permission prompt · [[Data types]] · [[Log levels]]
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied

## Cleanup

# Session panel
- [ ] [feat] when clicking on session id it must show each file read, mention partial file reads, and estimated token usage