---
type: decision
description: What the message column holds for each of the four events that do not carry the placeholder — Skill Triggered, Subagent Spawned, Permission Request and File Read — and why each was shaped that way.
feature: hook
status: active
---

# What each event's message carries

Every line [[hook]] writes carries the placeholder message, except four. Each
of the four is shaped by one constraint, recorded here so a new event can
follow the same reasoning. The marker names themselves are catalogued in
[[dataTypes]]; every reason one appears is in [[unknownLogValues]].

## `Skill Triggered`

Carries the name of the skill that was run, spelled the way it was called, so a
plugin skill keeps its `plugin:skill` prefix. Three roads write it, one
message. It comes from the `skill` parameter of the `Skill` tool call when the
model reached for the skill itself, and from the first word of the prompt when
Kim typed the skill's slash command, because a typed skill never becomes a tool
call at all: [[slashCommandIsSkill]]. The third is
the skill loader hook naming what it put into context before anybody asked —
[[loaderLogsSkill]], the one road that adds a subtitle,
because the message alone cannot say that nobody chose it. A tool call naming
no skill logs `UNKNOWN_SKILL_NAME` rather than something that reads like an
ordinary message.

## `Subagent Spawned`

Carries `model=<model> effort=<level>` about the child the `Agent` call is
starting — the one thing a message says about an agent other than the line's
own. A call naming no model, or a `fork`, which inherits the parent's, logs
`UNKNOWN_MODEL`; a child's effort is never knowable at a spawn, so it always
logs `UNKNOWN_EFFORT`.

## `Permission Request`

Carries `tool=<tool> <key>=<value>` — the tool a person is being asked about,
and the one field of its `tool_input` that says what the call would do, looked
for in the order `command`, `file_path`, `url`, `path`, `pattern`. The whole
input is unbounded, a `Write` holding an entire file, so one field is picked
and cut to 120 characters on a single line. A tool whose input names none of
them logs `tool=<tool>` alone; a payload naming no tool logs
`UNKNOWN_TOOL_NAME`.

Its payload shape was read off the Claude Code binary's own hook input schema:
the base fields every hook gets, plus `tool_name`, `tool_input` and an optional
`permission_suggestions`, with no `tool_use_id` — unlike `PreToolUse`.

`PermissionRequest` fires immediately **before** the permission prompt is
shown, so it only ever marks a call no rule, mode or sandbox already allowed.
That is what makes it a request rather than a use, and why logging every
permission a session relies on is still separate work in [[loggerTODO]]. The
same fact makes it **unreachable from `claude -p`** — see
[[e2eBlindSpots]].

## `File Read`

Carries the same `tool=<tool> <key>=<value>` shape, with the size of what came
back wedged between the two: `tool=Read out=1.2kB file_path=…`. Every call to
`Read`, `Grep` or `Glob` is a read; a `Bash` call is one only when its command
starts with something that prints a file without changing it (`cat`, `head`,
`grep`, `rg`, `sed`, …), a deliberately narrow list — mislabelling a write as a
read would be worse than missing a read it cannot see.

It is logged from `PostToolUse` rather than `PreToolUse`, because that is the
only event carrying `tool_response`, and how much came back is the thing worth
knowing about a read. It also means a call that was denied or failed writes no
line at all, which is right: nothing was read. The size is measured as the
response arrived — the JSON, for a tool that returns a structure — rather than
reached into, and it sits before the path because `log_format` cuts a message
to 50 characters from the end.

`File Read` is also the one event logged at `DEBUG` rather than the `INFO`
default, which is what lets `log_tail.py --level info` drop it — see
[[logLevels]].
