---
type: feature
feature: hook
status: active
---

# Hook

Claude Code hooks that feed session events into the [[Logger]]. Code lives in
`logger/hook/`, wiring lives in `.claude/settings.local.json`.

Registered: `SessionStart`, `SessionEnd`, `SubagentStart`, `SubagentStop`,
`Stop`, `PermissionRequest`, `PreToolUse` on the `Skill` and `Agent` tools, and
`PostToolUse` on `Agent`, `Read`, `Grep`, `Glob` and `Bash`. `PostToolUse` on
`Agent` logs nothing — it only confirms a lineage edge; the other four are how
a file read is logged.

`Stop` fires when the main thread finishes a turn, the same moment
`SubagentStop` marks one level down, and is logged as `Main Agent Work Done`.
It shares the settings.local.json entry with `guardrail/guardrail_hook.py`,
which runs on `Stop` too but for an unrelated reason — see [[Guardrail]].

`SessionEnd` is registered without a matcher, so it fires however the session
ended — `clear`, `resume`, `logout`, `prompt_input_exit` or `other`. The reason
is on the payload and is deliberately not logged: the line carries the
placeholder message like every other lifecycle line, and no field holds a reason
yet. Claude Code gives every `SessionEnd` hook in the settings a shared 1.5
second budget and lets none of them block, so this one may only ever write its
one row.

`Stop` also runs `guardrail/guardrail_hook.py`, which guards the vault rather
than logging a session — see [[Guardrail]]. `SessionStart` and `Stop` are the
two events both hooks are wired to.

Every line still carries the placeholder message, except three. `Skill Triggered`
carries the name of the skill that was run — the `skill` parameter of the
`Skill` tool call, spelled the way it was called, so a plugin skill keeps its
`plugin:skill` prefix. A call naming no skill logs `UNKNOWN_SKILL_NAME` rather
than something that reads like an ordinary message.

`Subagent Spawned` carries `model=<model> effort=<level>` about the child the
`Agent` call is starting — the one thing a message says about an agent other
than the line's own. A call naming no model, or a `fork`, which inherits the
parent's, logs `UNKNOWN_MODEL`; a child's effort is never knowable at a spawn,
so it always logs `UNKNOWN_EFFORT`.

`Permission Request` carries `tool=<tool> <key>=<value>` — the tool a person is
being asked about, and the one field of its `tool_input` that says what the call
would do, looked for in the order `command`, `file_path`, `url`, `path`,
`pattern`. The whole input is unbounded, a `Write` holding an entire file, so
one field is picked and cut to 120 characters on a single line. A tool whose
input names none of them logs `tool=<tool>` alone; a payload naming no tool logs
`UNKNOWN_TOOL_NAME`. Its banner is orange, the one event that stopped to wait
for a person.

`File Read` carries the same `tool=<tool> <key>=<value>` shape, with the size of
what came back wedged between the two: `tool=Read out=1.2kB file_path=…`. Every
call to `Read`, `Grep` or `Glob` is a read; a `Bash` call is one only when its
command starts with something that prints a file without changing it (`cat`,
`head`, `grep`, `rg`, `sed`, …), a deliberately narrow list — mislabelling a
write as a read would be worse than missing a read it cannot see.

It is logged from `PostToolUse` rather than `PreToolUse`, because that is the
only event carrying `tool_response`, and how much came back is the thing worth
knowing about a read. It also means a call that was denied or failed writes no
line at all, which is right: nothing was read. The size is measured as the
response arrived — the JSON, for a tool that returns a structure — rather than
reached into, and it sits before the path because `log_format` cuts a message
to 50 characters from the end.

`File Read` is also the one event logged at `DEBUG` rather than the `INFO`
default, which is what lets `log_tail.py --level info` drop it — see
[[Log levels]].

`PermissionRequest` fires immediately **before** the permission prompt is shown,
so it only ever marks a call no rule, mode or sandbox already allowed. That is
what makes it a request rather than a use, and why logging every permission a
session relies on is still separate work in [[TODO]]. The same fact makes it
**unreachable from `claude -p`**: a headless session denies with "Permission
prompts are not available in this context" before consulting the hook, so this
is the one registered event with no end to end test — see [[Testing]].

Every row also carries a `model` and an `effort` **column**, describing the
agent in its own `agent_id` column and nothing else — see
[[Model and effort as columns]]. A subagent's come from the lineage map, since
no payload of its own names them
([[Model and effort come from the spawn]]); the main thread's effort is on its
own payload and its model off its transcript
([[The main thread reads its own transcript]]). A model that takes no effort
parameter reads `none`, which is an answer and not a gap.

Every reason each of those markers can appear — `UNKNOWN_PARENT_AGENT_ID`,
`UNKNOWN_MODEL`, `UNKNOWN_EFFORT`, `UNKNOWN_SKILL_NAME`, `UNKNOWN_TOOL_NAME` —
is catalogued in
[[Unknown log values]], along with the renderings that look like gaps but are
not. **When adding a new unknown marker, or on finding a new cause for an
existing one, write it into that note in the same change.**

Title banners are coloured by event: `Session Start` green, `Subagent Start` a
darker green under it, `Subagent Work Done` and `Main Agent Work Done` grey and
`Session End` black, so a log scrolls as openings first, depth reads off the
shade, and the two ends of a session are the two ends of the scale. `Skill
Triggered` is yellow and `Permission Request` orange, sitting between that
yellow and the red a `Guardrail Violation` takes. `Subagent Spawned` stays
uncoloured — it punctuates a session rather than bounding it. `File Read` takes
no colour from its title either, and falls back to its level's: light blue, for
`DEBUG`. Both the palette and the map of event to colour live in
`logger/log_format.py`, as `TITLE_COLORS` and `LEVEL_COLORS` — the table stores
no formatting, so nothing about a colour is decided here.

**When adding a new `ClaudeEvent`**, always ask Kim whether they want a
specific colour for its title banner, and suggest one — do not silently pick a
colour or leave it uncoloured by default. Base the suggestion on what the event
means: an opening event reads as a shade of green, work finishing as grey, a
problem worth finding as red, and an event that only punctuates a session
(rather than bounding one) as uncoloured, matching the scheme above.

The hook writes its row to the table and prints nothing. Claude Code reads a
hook's stdout back into the model's context, so a printed log line costs tokens at
every session start — see [[Log output spills into context]], fixed. Only a
failure is printed. `Logger` still echoes by default for anyone running it by
hand; the hook passes `echo=False`.

Agent-identity bugs (parentAgentId, main agent id vs session id) moved to
their own feature: [[Agent-ids]]. Both are fixed.

## Decisions
- [[Model and effort come from the spawn]] — why a subagent's row reads its
  model and effort out of the lineage map rather than its own payload
- [[The main thread reads its own transcript]] — why the one agent the map
  cannot answer for gets its model from a file rather than a payload, and which
  lines that still leaves unanswerable

No new unit tests get added to `logger/hook/*_test.py` — see
[[E2E over unit tests]]. New coverage goes into [[Testing]]'s e2e suite.

## Open work
See [[hookTODO]].
