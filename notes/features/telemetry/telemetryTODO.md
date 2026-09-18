---
type: index
description: Open work on measuring context and token usage — the OTEL spike, per-feature token tracking, and the file read log, session panel and context column awaiting their first check.
feature: telemetry
status: active
---

# Telemetry TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[telemetry]] · [[dearestAgentsWhenOverCap]] · [[truncatedIdLinks]] · [[shortFigures]] · [[tokensJoinToFiles]] · [[cutAtTheCompaction]] · [[usageFromStatusLine]] · [[orphanAgentPlacement]] · [[modelEffortFromSpawn]] · [[contextOutlastsReads]]
- [ ] [manual-test] every figure above a thousand reads as `1.0k`, `383.4k` or `2.0M`, the model is two coloured letters with a red `??` for one nothing recorded, the effort is three letters, and `->` joins the files count to what it cost
- [ ] [manual-test] the panel draws only the five dearest agents of a session and counts the rest
- [ ] [manual-test] clicking an id on the panel opens a page of every file that agent read and what each one cost, dearest read first
- [ ] [manual-test] after a chat compacts the frame still shows the files and skills the session lost — [[cutAtTheCompaction]]
	- [ ] [manual-test] the files and token figures count the reads the compaction dropped — [[cutAtTheCompaction]]
- [ ] [manual-test] a session running background subagents draws only its real agents, none reading `? null files->null ?? null ctx`, and the footer counts only those — [[orphanAgentPlacement]]
- [ ] [manual-test] a page opened from an id keeps reloading as the session reads more, and names the agent's model, effort and why a red `?` was drawn — [[truncatedIdLinks]]
- [ ] [manual-test] a `Workflow` agent's line shows its model letters instead of a red `??` — [[modelEffortFromSpawn]]
- [ ] [manual-test] once the status line is registered, the panel's top row shows `session`, `week` and `Fable` usage with when each resets, and a window past its reset shows `null` — [[usageFromStatusLine]]
- [ ] [manual-test] give the usage row's Fable slot a real source, since the status line documents no per-model window — [[usageFromStatusLine]]
- [ ] [manual-test] a panel pane narrowed below about 50 columns shows each line's `ctx` alone, without the files count or token figure — [[contextOutlastsReads]]

## Features
Answers live in: [[telemetry]] · [[dataTypes]] · [[usageFromStatusLine]] · [[cutAtTheCompaction]]
- [ ] [feat] show how many times a session has compacted — [[cutAtTheCompaction]]
- [ ] [feat] clicking that count shows the context size before and after each compaction, e.g. `343k -> 35k` — [[cutAtTheCompaction]]
- [ ] [feat] log what an mcp tool call costs the context — [[mcpContextCost]]
- [ ] [feat] keep track of how many tokens Claude uses per feature build relative to complexity of feature
- [ ] [feat] try to keep the context under 120k -> nothing active to do for now on this except log things
- [ ] [feat] show the project name above each session on the panel — [[projectAboveSession]]
