---
type: todo
description: The aim that a compacted session's frame shows only the files and skills still in its context — what each of the panel's cumulative queries keeps that the session lost, why the `SessionStart` `source` field already delivers the boundary to a hook that is registered, and why a re-loaded skill comes back on its own.
feature: telemetry
status: open
kind: bug
---

# Show only what survived the compaction

Kim set the aim on 12 Sep 2026 — after a chat compacts, the panel shows the
files and skills the session still has, and everything the compaction dropped
comes off the frame. This note is the whole of that;
[[readsOutliveCompaction]] measures the files half and defers its column
question here.

## What a frame keeps that the session lost

Over the compacted sessions the live database holds:

| Drawn on the frame | Total | Still in context after the last compact |
| --- | --- | --- |
| skills | 8 | **0** |
| read characters | 9,991,230 | 1,102,889 (11.0%) |
| reads | 1,454 | 210 |
| agents | 203 | 48 (23.6%) |

Every skill line on a compacted session is history. Kim's aim names files and
skills, and the agent row is the same fault one level up — 155 of 203 agents
drawn last spoke before the last compact and contribute nothing to the window
still open.

## Neither query knows a compaction happened

They are one shape. `event_repository._SELECT_SKILLS_BY_AGENT` collects
`WHERE session_id = ? AND skill IS NOT NULL`, grouped by agent and skill;
`file_read_repository._SELECT_TOTALS_BY_AGENT` sums `WHERE session_id = ?`.
Both are keyed on a session id, and a compaction does not change one.

## The boundary already reaches the hook

`SessionStart` fires again after every compaction with `source` set to
`compact` — one of `startup`, `resume`, `clear`, `compact` and `fork`
([Hooks reference](https://docs.claude.com/en/docs/claude-code/hooks)). It is
already registered in `~/.claude/settings.json` ([[hooksAreUserWide]]) and
already writes an `events` row through `EVENT_ROW`, so a row lands at every
boundary today. What it does not do is say why it fired.

`HookPayload` names no `source`, and `route`'s docstring records why — v2
stores no event name, because a row says who was heard from and what it cost.
So this needs one accessor and somewhere to put the answer, and no new hook,
no new registration and no transcript re-read. That is cheaper than the
`PreCompact` route [[readsOutliveCompaction]] costs out, which is registered
nowhere.

## A re-loaded skill comes back on its own

The session-start loader writes a fresh row every time it fires
([[loaderLogsSkill]]) — `i-have-adhd` carries six rows in one session. So
cutting on the **newest** row per skill is self-healing: a skill re-injected
after a compact reappears because its latest row is past the boundary, and one
that is not stays off the frame with no special case. `GROUP BY agent_id,
skill` has to start carrying `MAX(at)` before that is askable.

Reads have no such mechanism. A file read before the compact is simply gone,
which is why the two halves are one aim but not one query.

## Undecided

1. **Where the boundary is stored.** A column on `events`, a marker in `skill`,
   or its own table. [[dataTypes]] is the authority for whichever is chosen,
   and [[readInOwnTable]] is the argument that settled the last table of this
   kind.
2. **Whether agents are dropped too.** Kim named files and skills. Dropping an
   agent whose last word predates the boundary would take 155 of 203 rows off
   the compacted frames, which is either the same fix finished or a separate
   decision about what a session tree is for.
3. **What the click-through page shows.** It lists every read dearest first —
   [[truncatedIdLinks]]. A page that hides the dropped reads loses the record
   of what a session actually spent, which is the one place the lifetime figure
   still has a reader.
