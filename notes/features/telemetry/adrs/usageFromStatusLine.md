---
type: decision
description: Why the panel's top usage row — `session`, `week` and `Fable` percentages each with a `↻` reset clock — is fed by Claude Code's status line command writing `rate_limits` into a `usage_limits` table, why the highest figure under a status line window's latest reset wins across sessions while a model's week draws its newest reading with its reset rounded to the minute, why a window past its reset prints `null`, and why the Fable slot alone is asked of a headless Claude Code for its `/usage` body, at most once a minute.
feature: telemetry
status: active
---

# The usage row is fed by the status line

The first line of every frame is the subscription's usage — what Claude Code's
`/usage` screen calls *Current session*, *Current week (all models)* and
*Current week (Fable)* — each with the local time it resets:

```
session 23% ↻Sun 14:00 · week 41% ↻Thu 09:00 · Fable 30% ↻Thu 09:00
```

## The status line is the only documented source

No hook payload carries the limits. The status line command's stdin JSON does,
as `rate_limits.five_hour` and `rate_limits.seven_day`: each a
`used_percentage` from 0 to 100 and a `resets_at` in epoch seconds
([statusline docs](https://code.claude.com/docs/en/statusline)). Both appear
only for Pro and Max subscribers and only after a session's first API response,
and either can be absent on its own.

`panel/hook/status_line.py` is that command. It writes one `usage_limits` row
per window the payload names, under the payload's own key — so `spend_limit`,
or a window added later, lands whether or not the row draws it — and prints
nothing, because its stdout is what the status line shows. A checkout run in
place registers it machine-wide in `~/.claude/settings.json` with an absolute
path, like the hooks ([[hooksAreUserWide]]):

```json
"statusLine": {
  "type": "command",
  "command": "python3 \"/home/kim/dev/claude_harness/panel/hook/status_line.py\""
}
```

An installed copy registers a launcher instead, through `/claude-panel:setup`,
which also keeps a status line that was already there showing —
[[setupKeepsStatusLine]].

Claude Code runs it per session — at start, after each assistant message, after
`/compact`, and when a window's reset passes — so the row is as fresh as the
last session to hear from the API, and goes stale while none runs.

## The highest figure under the latest reset wins

This is the rule for the status line's own windows, `session` and `week`.
Each session reports the limits as its own last response saw them, and a
session idle for an hour still runs its status line on a resume or a mode
change. The newest row would let that stale report overwrite a fresher one. A
window's use only climbs until it resets, so `usage_limits` is read back as the
highest percentage per window and reset, and `panel/usage_row.py` keeps each
window's latest reset: a later reset is a window that rolled over, and a lower
figure under the same reset is a session that has not heard since.

## A model's week draws its newest reading

A model's week has no stale session to guard against: a reply that Claude Code
answers from an older copy carries no `limits` and writes nothing
([[fableWeekFromGetUsage]]). A lower figure under the same reset is then a real
fall — a reset by hand drops the figure without moving `resets_at` — so the
Fable slot draws the last reading written, whatever its reset and figure.
`poll.usage_readings` reads both ways off one snapshot, as `UsageReadings`,
and `panel/usage_row.py` picks per slot.

The body's `resets_at` wobbles a second either side of the hour, so
`panel/hook/model_limits.py` rounds it to the nearest minute before it is
stored. Without that one week lands under three resets, and a newest reading
on `21:59:59` prints `↻Thu 21:59`.

`session` and `week` keep highest-wins: replaying the stored rows, a status
line figure sat 2–18 points under the highest so far 19 times in two months
([[usageRowAfterReset]]).

## A window past its reset prints `null`

A reading whose `resets_at` has passed describes a window that no longer
exists, and what its successor holds is unknown until a session hears. The
query leaves it out, so the slot prints a grey `null` and never a `0%` — a
figure nothing measured is never a zero ([[panelCountsEverySecond]]). Dropping
out changes the tick's readings, so the frame repaints without waiting for
other activity.

## The row's shape

`↻` means *resets*, and `@` stands in where the pane cannot encode it. The
clock is local `Ddd hh:mm`: every window drawn resets within seven days, which
a weekday names without a date, and the row fits 70 columns. A narrower pane
cuts it from the right, as it cuts the footer. The labels are `/usage`'s own
words, so `session` is the five-hour window, not a Claude Code session.

## The Fable slot is asked of a headless Claude Code

The status line names no per-model window. `/usage` gets *Current week
(Fable)* from Anthropic's `api/oauth/usage`, and a headless Claude Code hands
the panel that same body over its `get_usage` control request —
[[fableWeekFromGetUsage]] says how, and why that source. A model's week is the
entry of the body's `limits` list whose `kind` is `weekly_scoped` and whose
scope names the model:

```json
{"kind": "weekly_scoped", "percent": 30,
 "resets_at": "2026-09-24T22:00:00.379661+00:00",
 "scope": {"model": {"id": null, "display_name": "Fable"}, "surface": null}}
```

`panel/hook/model_limits.py` reshapes every such entry as a status line window
under `seven_day_<model>` — `percent` as `used_percentage`, the reset rounded
to the minute — and `status_line.py` checks and stores it as it does its
own. The body's session and week are left alone: they are the status line's
windows, and a reset one second later would let the body's older figure win
under the rule above.

- **Only after a payload carrying limits** — a subscriber session that has
  heard from the API.
- **At most once a minute across every session**, by the mtime of
  `usage_ask.stamp` beside the database. A failure writes nothing, and the
  slot keeps its last reading until its reset.
- **Undocumented means it can change.** A body without the entry writes
  nothing, and the slot turns `null` at its reset rather than showing a guess.

## Related
- [[usageRowAfterReset]] — open bug: a reset by hand drops the `week` figure without moving its reset, so highest-wins keeps the figure from before it, and the two routes to seeing the reset
- [[fableWeekFromGetUsage]] — how the Fable week is asked of a headless Claude Code over its `get_usage` control request, so the panel reads no token and sends nothing itself, and the sources ruled out
- [[modelWeekOptIn]] — dropped; the opt-in the slot had while the panel read the OAuth token itself
- [[usageRowCriteria]] — the numbered scenarios the row has to satisfy, and the test in `panel/` proving each
- [[dataTypes]] — the `usage_limits` columns and the `LimitReading` shape they read back as
- [[hooksAreUserWide]] — why the command names its script by absolute path
- [[setupKeepsStatusLine]] — how an installed copy gets the command registered, and what happens to a status line that was there first
- [[panelCountsEverySecond]] — why a figure nothing measured prints `null` rather than a zero
