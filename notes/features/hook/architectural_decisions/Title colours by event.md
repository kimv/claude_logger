---
type: decision
description: The colour each event's title banner takes and the scale behind the choices, plus the standing rule to ask Kim for a colour whenever a new ClaudeEvent is added.
feature: hook
status: active
---

# Title colours by event

Title banners are coloured by event: `Session Start` green, `Subagent Start` a
darker green under it, `Subagent Work Done` and `Main Agent Work Done` grey and
`Session End` black, so a log scrolls as openings first, depth reads off the
shade, and the two ends of a session are the two ends of the scale. `Skill
Triggered` is yellow and `Permission Request` orange, sitting between that
yellow and the red a `Guardrail Violation` takes. `Subagent Spawned` stays
uncoloured — it punctuates a session rather than bounding it. `File Read` takes
no colour from its title either, and falls back to its level's: light blue, for
`DEBUG` — see [[Log levels]].

Both the palette and the map of event to colour live in
`logger/log_format.py`, as `TITLE_COLORS` and `LEVEL_COLORS`. The table stores
no formatting, so nothing about a colour is decided in the row itself — see
[[A table rather than a log file]].

**When adding a new `ClaudeEvent`**, always ask Kim whether they want a
specific colour for its title banner, and suggest one — do not silently pick a
colour or leave it uncoloured by default. Base the suggestion on what the event
means: an opening event reads as a shade of green, work finishing as grey, a
problem worth finding as red, and an event that only punctuates a session
(rather than bounding one) as uncoloured, matching the scheme above.
