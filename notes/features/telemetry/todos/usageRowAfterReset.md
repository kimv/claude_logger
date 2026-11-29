---
type: todo
description: Why the panel's usage row read `Fable 30%` and `week 55%` on 29 Nov 2026 while `/usage` said 58% and 38% — the 28 Nov manual reset dropped both figures without moving `resets_at`, so the highest-under-a-reset rule kept the figure from before it — with the measurements, where the Fable slot's fix landed, and the two routes still open for the `week` slot.
feature: telemetry
status: open
kind: bug
---

# The usage row misreads a week reset by hand

On 29 Nov 2026 at 12:10 UTC the row read `Fable 30%` and `week 55%`. `/usage`
said 58% and 38%. Two assumptions behind [[usageFromStatusLine]]'s *highest
figure under the latest reset* rule failed. `session` was drawn right.

## What happened

| When (UTC) | Event | Fable slot | `week` slot |
| --- | --- | --- | --- |
| 28 Nov 21:13 | Manual reset: Fable 100 → 0, week 55 → 5, both still resetting Thu 3 Dec 22:00 | 100% | 55% |
| 29 Nov 02:33 | One Fable reading lands under reset `22:00:01`, at 30% | 30% | 55% |
| 29 Nov 12:10 | `/usage` says Fable 58%, week 38% | 30% | 55% |

Left alone, `week` holds its figure until Thu 3 Dec 22:00.

## Cause 1 — a reset by hand keeps the reset time

The rule keeps the highest figure per window and reset, because a window's use
only climbs until it resets. The manual reset dropped both weekly figures and
left `resets_at` at 1796335200, so the readings from before it still win: 100%
for Fable, 55% for `week`.

The five-hour window's reset moved with it, 1795911000 → 1795918200, so *the
later reset wins* drew `session` right.

## Fixed — the Fable slot

The `/usage` body's `resets_at` wobbles a second either side of the hour, so
this one Fable week was stored under three resets — 94, 330 and 1 rows — and
*the later reset wins* drew the single 30% row. The Fable slot now draws its
newest reading, with its reset rounded to the minute before it is stored —
[[usageFromStatusLine]] → A model's week draws its newest reading.
Scenarios 25–27 in [[usageRowCriteria]].

## Still open — the `week` slot

`week` and `session` need highest-wins and a way to tell a reset from a stale
session. Newest-wins is ruled out for them: replaying every stored row, a
status line reading that differed from its session's previous one sat 2–18
points under the highest so far 19 times in the two months before the reset.
Two routes:

| Route | How | Sees a reset | Costs |
| --- | --- | --- | --- |
| **A — cut at a fall inside one session** | A session's own figure fell under one reset 4 times in 26,330 rows: this reset, and three dips of 1–9 points. Count only the readings since the newest such fall that differ from their session's previous one. | Only when a session open across it hears again. A reset with every session closed is never seen. | A window-function query each poll. No new source. |
| **B — cut at the newest ask** | The `/usage` body carries `five_hour` and `seven_day` beside the model weeks. Store them, and count only the status line readings written since the window's newest ask reading. | Within a minute, whether a session saw it or not. Falls back to today's rule when the ask stops answering. | Ask rows must be told from status line rows — a new column raises the schema version ([[versionInFileName]]). Reverses *the body's session and week are left alone* in [[usageFromStatusLine]]. |

Recommended: B. It is Kim's call, because it leans two documented windows on
the undocumented `get_usage` request.

Part of [[telemetry]].
