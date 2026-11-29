---
type: todo
description: Why the panel's usage row read `Fable 30%` and `week 55%` on 29 Nov 2026 while `/usage` said 58% and 38% — the 28 Nov manual reset dropped both figures without moving `resets_at`, so the highest-under-a-reset rule kept the figure from before it, and the `/usage` body's `resets_at` wobbling a second either side of the hour stored one Fable week under three resets, the latest holding a single 30% row — with the measurements, the fix proposed for the Fable slot, and the two routes still open for `week`.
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

Left alone, both slots hold those figures until Thu 3 Dec 22:00.

## Cause 1 — a reset by hand keeps the reset time

The rule keeps the highest figure per window and reset, because a window's use
only climbs until it resets. The manual reset dropped both weekly figures and
left `resets_at` at 1796335200, so the readings from before it still win: 100%
for Fable, 55% for `week`.

The five-hour window's reset moved with it, 1795911000 → 1795918200, so *the
later reset wins* drew `session` right.

## Cause 2 — the Fable reset wobbles by a second

The `/usage` body stamps `resets_at` with a fraction, and the whole second
under it is not steady: one reply on 29 Nov carried `22:00:01.746551` for
`seven_day` and `22:00:00.746681` for Fable. `model_limits.rate_limits` cuts
it to whole seconds, so this one Fable week is stored under three resets:

| `resets_at` | Rows | Highest figure |
| --- | --- | --- |
| 1796335199 — `21:59:59` | 94 | 87% |
| 1796335200 — `22:00:00` | 330 | 100% |
| 1796335201 — `22:00:01` | 1 | 30% |

*The later reset wins* picks the single row under `22:00:01`. That row hid
cause 1: without it the slot would read 100%. The status line's own windows do
not wobble — every `five_hour` and `seven_day` reset stored is a whole minute.

## Proposed fix — the Fable slot

Two changes, neither touching the schema:

1. **A model's week draws its newest reading, not its highest.** Highest-wins
   exists for a session repeating a stale figure, and a model's week has no
   such reading: `model_limits.rate_limits` writes only from a reply carrying
   `limits`, which Claude Code leaves out when it answers from an older copy
   ([[fableWeekFromGetUsage]] → When nothing comes back). Across all 639 Fable
   rows the figure fell twice in write order — a weekly rollover and this
   reset. Newest-wins also passes over the rows already stored under the stray
   resets, which stay: rows are never deleted ([[dataTypes]]).
2. **A model's reset is rounded to the minute before it is stored.** Otherwise
   a newest reading that lands on `21:59:59` prints `↻Thu 21:59` — 94 of this
   week's 425 rows.

| File | Change |
| --- | --- |
| `panel/hook/model_limits.py` | `rate_limits` rounds `resets_at` to the nearest minute |
| `panel/repository/usage_limit_repository.py` | a second read: each window's newest live reading |
| `panel/poll.py` | `usage_readings` carries the newest readings beside the live ones |
| `panel/usage_row.py` | the Fable slot takes the newest reading; `session` and `week` keep `latest()` |
| [[usageFromStatusLine]] · [[dataTypes]] | the rule per source, and the grain of a model's reset |

Scenarios 25–27 in [[usageRowCriteria]] state the behaviour. Scenario 12
changes from *whole epoch seconds* to the minute.

**Ruled out.**

- **Rounding alone** leaves the slot at 100%.
- **Newest-wins for `session` and `week` too.** Replaying every stored row, a
  status line reading that differed from its session's previous one sat 2–18
  points under the highest so far 19 times in the two months before the reset.
  Highest-wins is doing real work for those two.

## Still open — the `week` slot

`week` and `session` need highest-wins and a way to tell a reset from a stale
session. Two routes:

| Route | How | Sees a reset | Costs |
| --- | --- | --- | --- |
| **A — cut at a fall inside one session** | A session's own figure fell under one reset 4 times in 26,330 rows: this reset, and three dips of 1–9 points. Count only the readings since the newest such fall that differ from their session's previous one. | Only when a session open across it hears again. A reset with every session closed is never seen. | A window-function query each poll. No new source. |
| **B — cut at the newest ask** | The `/usage` body carries `five_hour` and `seven_day` beside the model weeks. Store them, and count only the status line readings written since the window's newest ask reading. | Within a minute, whether a session saw it or not. Falls back to today's rule when the ask stops answering. | Ask rows must be told from status line rows — a new column raises the schema version ([[versionInFileName]]). Reverses *the body's session and week are left alone* in [[usageFromStatusLine]]. |

Recommended: B. It is Kim's call, because it leans two documented windows on
the undocumented `get_usage` request.

Part of [[telemetry]].
