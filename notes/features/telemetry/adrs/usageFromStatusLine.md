---
type: decision
description: Why the panel's top usage row — `session`, `week` and `Fable` percentages each with a `↻` reset clock — is fed by Claude Code's status line command writing `rate_limits` into a `usage_limits` table, why the highest figure under a window's latest reset wins across sessions, why a window past its reset prints `null`, and why the Fable slot has no source yet.
feature: telemetry
status: active
---

# The usage row is fed by the status line

The first line of every frame is the subscription's usage — what Claude Code's
`/usage` screen calls *Current session*, *Current week (all models)* and
*Current week (Fable)* — each with the local time it resets:

```
session 23% ↻Sun 14:00 · week 41% ↻Thu 09:00 · Fable null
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
nothing, because its stdout is what the status line shows. It is registered
machine-wide in `~/.claude/settings.json` with an absolute path, like the hooks
([[hooksAreUserWide]]):

```json
"statusLine": {
  "type": "command",
  "command": "python3 \"/home/kim/dev/claude_harness/panel/hook/status_line.py\""
}
```

Claude Code runs it per session — at start, after each assistant message, after
`/compact`, and when a window's reset passes — so the row is as fresh as the
last session to hear from the API, and goes stale while none runs.

## The highest figure under the latest reset wins

Each session reports the limits as its own last response saw them, and a
session idle for an hour still runs its status line on a resume or a mode
change. The newest row would let that stale report overwrite a fresher one. A
window's use only climbs until it resets, so `usage_limits` is read back as the
highest percentage per window and reset, and `panel/usage_row.py` keeps each
window's latest reset: a later reset is a window that rolled over, and a lower
figure under the same reset is a session that has not heard since.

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

## What is still open

- **The Fable slot has no source.** The status line documents no per-model
  window. The slot reads the key `seven_day_fable`, a name no payload has
  confirmed, so it prints `null` today. `/usage` gets its per-model week from
  an undocumented OAuth endpoint (`api.anthropic.com/api/oauth/usage`, not
  verified here); calling it means reading Claude Code's OAuth token out of
  `~/.claude/.credentials.json`, which is Kim's call to make.

## Related
- [[usageRowCriteria]] — the numbered scenarios the row has to satisfy, and the test in `panel/` proving each
- [[dataTypes]] — the `usage_limits` columns and the `LimitReading` shape they read back as
- [[hooksAreUserWide]] — why the command names its script by absolute path
- [[panelCountsEverySecond]] — why a figure nothing measured prints `null` rather than a zero
