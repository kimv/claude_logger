---
type: decision
description: Why the panel's top usage row — `session`, `week` and `Fable` percentages each with a `↻` reset clock — is fed by Claude Code's status line command writing `rate_limits` into a `usage_limits` table, why each window draws the highest figure under its latest reset among the readings since its newest asked one (the `asked` column), why a window past its reset prints `null`, and why a headless Claude Code is asked for its `/usage` body at most once a minute — the Fable week no status line names, and the session and week whose reset by hand it shows at once.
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

## The highest figure since the newest ask wins

Each session reports the limits as its own last response saw them, and a
session idle for an hour still runs its status line on a resume or a mode
change. The newest row would let that stale report overwrite a fresher one. A
window's use only climbs until it resets, so `usage_limits` is read back as the
highest percentage per window and reset, and `panel/usage_row.py` keeps each
window's latest reset: a later reset is a window that rolled over, and a lower
figure under the same reset is a session that has not heard since.

A reset by hand breaks the climb: it drops the figure and leaves `resets_at`
where it was ([[usageRowAfterReset]]). So the highest is taken only over the
readings written since the window's newest asked one — the ask's own figure
and every status line figure after it. An ask is never stale, so a reset by
hand shows at the next ask, within a minute. The `asked` column says which
source wrote a reading; `usage_limit_repository.live_readings` makes the cut.

- **A window nothing asked keeps the highest ever under its reset**, so the
  row falls back to the status line alone when the ask stops answering.
- **A model's week is only ever asked**, so the reading drawn is its newest,
  whatever its reset and figure.
- **A stale session writing after the ask** wins only with a higher figure, and
  only until the next ask.
- **Newest-wins is ruled out for the status line's windows**: replaying the
  stored rows, a status line figure sat 2–18 points under the highest so far
  19 times in two months.

The body's `resets_at` wobbles a second either side of the minute, so
`panel/hook/model_limits.py` rounds it to the nearest one before it is stored.
The status line's own resets fall on the minute, so an ask and a status line
reading of one window share a reset. Without the rounding one week lands under
three resets, and *the later reset wins* draws whichever figure sits under the
stray one.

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

## A headless Claude Code is asked for its `/usage` body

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

The body also carries the session and the week under the status line's own
names, `five_hour` and `seven_day`, each a `utilization` and a `resets_at`.
`panel/hook/model_limits.py` reshapes all of them as status line windows —
every model's week under `seven_day_<model>`, each figure as
`used_percentage`, each reset rounded to the minute — and `status_line.py`
checks and stores them as it does its own, marked `asked`.

- **Only after a payload carrying limits** — a subscriber session that has
  heard from the API.
- **At most once a minute across every session**, by the mtime of
  `usage_ask.stamp` beside the database. A failure writes nothing, and the
  slot keeps its last reading until its reset.
- **Undocumented means it can change.** A body without the entry writes
  nothing. The Fable slot turns `null` at its reset rather than showing a
  guess, and `session` and `week` fall back to the status line alone.

## Related
- [[usageRowAfterReset]] — the bug that set the cut at the newest ask: a reset by hand dropped the `week` and Fable figures without moving their reset, with the measurements behind the rule
- [[fableWeekFromGetUsage]] — how the Fable week is asked of a headless Claude Code over its `get_usage` control request, so the panel reads no token and sends nothing itself, and the sources ruled out
- [[modelWeekOptIn]] — dropped; the opt-in the slot had while the panel read the OAuth token itself
- [[usageRowCriteria]] — the numbered scenarios the row has to satisfy, and the test in `panel/` proving each
- [[dataTypes]] — the `usage_limits` columns and the `LimitReading` shape they read back as
- [[hooksAreUserWide]] — why the command names its script by absolute path
- [[setupKeepsStatusLine]] — how an installed copy gets the command registered, and what happens to a status line that was there first
- [[panelCountsEverySecond]] — why a figure nothing measured prints `null` rather than a zero
