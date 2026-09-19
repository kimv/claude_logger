---
type: decision
description: Why the main thread's model and effort are read off the transcript file rather than the hook payload, which never carries them.
feature: hook
status: active
---

# The main thread reads its own transcript

The main thread's model is on no hook payload, so it is read off the transcript
file every payload points at. Its effort is on most payloads, and the same
transcript answers the ones it is missing from.

## What the payloads actually carry

Checked against Claude Code 2.1.250 by dumping real payloads, not from the
docs. The docs agree, and are the reason the check was worth running:
`SessionStart` is the only event with a documented `model` field, it is "not
guaranteed to be present", and there is no `$CLAUDE_MODEL` environment
variable.

| Payload | Says |
| --- | --- |
| `SessionStart` | `session_id`, `hook_event_name`, `source`. No model, no effort. |
| `SessionEnd` | no effort |
| `PreToolUse`, `PostToolUse`, `Stop`, `SubagentStop` | `effort.level`, the firing agent's own |

An absent effort on one of those four is itself an answer — this agent's model
takes no effort parameter — and is recorded as `NO_EFFORT`. On any other event
it is only silence, and reads `UNKNOWN_EFFORT`. Collapsing the two would claim
a fact about a model from a fact about an event.

Nothing about the main thread's model appears anywhere. A subagent's is on the
`Agent` call that started it; the main thread was started by nobody, so
[[modelEffortFromSpawn]] has nothing to answer with.

## The transcript is the only place the model is written down

Every payload carries `transcript_path`, and each assistant record in that file
names both the model that wrote it and the effort it wrote at:

```
{"type":"assistant","isSidechain":false,"effort":"xhigh",
 "message":{"role":"assistant","model":"claude-opus-5",...}}
```

So the answer is the last assistant record. `transcript_path` is a documented
field pointing at a file whose format is not, so every read is wrapped and
answers nothing rather than raising — a changed format costs two columns their
value and costs a session nothing. This is a weaker guarantee than a payload
field, and it is taken deliberately: the alternative was `UNKNOWN_MODEL` on
every main thread line forever, which was Kim's call to reject.

Not to be confused with the undocumented sidecar Claude Code writes beside each
*subagent* transcript, which nothing here opens — scenario 9 of
[[parentAgentIdCriteria]]. That one exists only for a subagent that got its own
transcript, and most never do; `transcript_path` is on every payload of every
event.

### Read fresh, not cached

Only the tail of the file is read — the last 256 KiB — so the cost does not
grow with a long session, and reading it on every line is what makes a `/model`
or `/effort` mid-session show up in the log. The window doubles, up to 8 MiB,
only while it holds no assistant record: one tool result longer than the window
— a screenshot runs past a megabyte — otherwise left every reader answering
nothing for a session that had a model. The one reader that looks further back
is the compaction's, which searches the last 8 MiB for the boundary's bytes —
[[compactionsInOwnTable]].

A record whose model is `<synthetic>` is Claude Code's own notice, a usage limit
or an API error, with a usage block of zeros. It is passed over like a
sidechain, or the session line would read a red `??` and `0 ctx` until the next
real turn. A value cached at session start would go
quietly stale, which is worse than a read that costs a seek.

### Sidechains are skipped

A subagent's turns land in the same transcript with `isSidechain: true`, and a
subagent is often on another model. So the last assistant record *overall* is
not necessarily the main thread's, and the ones marked sidechain are passed
over.

## The first tool call of a session cannot be answered

The assistant record for a turn is not on disk when that turn's first hook
fires; it lands a moment later. So in a fresh session the first `Skill
Triggered` or `Subagent Spawned` line reads `UNKNOWN_MODEL`, and every line
after it reads the model. Measured, two spawns in one session:

```
Subagent Spawned  ---MAIN AGENT---  UNKNOWN_MODEL    xhigh
Subagent Spawned  ---MAIN AGENT---  claude-sonnet-5  xhigh
Session End       ---MAIN AGENT---  claude-sonnet-5  xhigh
```

`Session Start` is unanswerable for the same reason and always will be: it
fires before anything has been written. Both causes are in
[[unknownLogValues]].
