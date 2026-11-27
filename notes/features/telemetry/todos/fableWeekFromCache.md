---
type: todo
description: Spike answer for filling the usage row's Fable slot without reading or sending the OAuth token or spending a model call — Claude Code's own copy of the `/usage` body under `cachedUsageUtilization` in `~/.claude.json`, the account check it needs, when Claude Code rewrites it and how stale it runs, why the status line payload and the `seven_day_overage_included` response header were ruled out, and what replacing `panel/hook/usage_endpoint.py` with it would change, with the opt-in dropped and a reading shown with its age until it is an hour old.
feature: telemetry
status: open
kind: feature
---

# The Fable week is in Claude Code's own cache

Spiked 27 Nov 2026 against Claude Code 2.1.332 on Linux, by reading its bundled
source and Kim's own files. The question: can the Fable slot fill without the
panel reading or sending the OAuth token ([[modelWeekOptIn]]), and without a
model call? Yes. The one thing it costs is freshness.

## Where it is

Whenever Claude Code asks `api/oauth/usage` itself, it keeps the body in
`.claude.json`:

```json
"cachedUsageUtilization": {
  "fetchedAtMs": 1795738151303,
  "accountUuid": "…",
  "utilization": {
    "five_hour": {"utilization": 25, "resets_at": "…"},
    "seven_day": {"utilization": 4, "resets_at": "…"},
    "limits": [{"kind": "weekly_scoped", "percent": 7,
                "resets_at": "2026-12-03T22:00:00.199956+00:00",
                "scope": {"model": {"id": null, "display_name": "Fable"},
                          "surface": null}}]
  }
}
```

- **`utilization` is the endpoint's body unchanged.** `model_limits.rate_limits`
  read it as it stands and gave `seven_day_fable` at 7%.
- **The file is `~/.claude.json`**, in the home folder rather than `~/.claude/`,
  so `panel/claude_config.py`'s `path()` does not reach it. With
  `CLAUDE_CONFIG_DIR` set it is expected inside that folder, which was not
  checked.
- **The account has to match.** Claude Code discards the cache when its
  `accountUuid` is not `oauthAccount.accountUuid` in the same file, and a reader
  has to do the same.
- **The same file holds `oauthAccount.emailAddress` and `fullName`.** A reader
  takes those two keys and keeps nothing else from it.
- **No Keychain is involved**, so the slot would fill on macOS as well.

## How stale it runs

Claude Code rewrites the cache only when it fetches the endpoint, which happens
when:

- someone opens the `/usage` screen;
- someone opens the usage summary that begins "You are currently using your
  subscription to power your Claude Code usage";
- an Agent SDK client sends the `get_usage` control request;
- a background promo-credit check, behind a feature flag, runs on its timer.

A reply does not trigger a fetch. The cache seen in the spike was written 244 ms
after a `/usage` in `~/.claude/history.jsonl`, and 17 minutes of replies later it
had not changed. Claude Code skips the write while the cache is under 60 s old
and stops trusting it for itself after an hour.

A window's percentage only climbs until it resets, so an old reading is still a
floor under the true figure ([[usageFromStatusLine]] → the highest figure under
the latest reset wins).

## Ruled out

- **The status line payload.** Its `rate_limits` holds `five_hour`, `seven_day`
  and, behind a gateway, `spend_limit` — nothing per model. Read from the
  payload's builder in 2.1.332.
- **The response headers.** Every reply carries the Fable week as
  `seven_day_overage_included`, which Claude Code itself labels "Fable limit".
  It stays in memory and reaches only an Agent SDK client's rate-limit event,
  under fields marked internal. No hook or status line sees it. Asking Anthropic
  to add it to the status line's `rate_limits` would give a fresh figure after
  every reply.

## What building it changes

- `panel/hook/usage_endpoint.py`, the panel's one network module, is replaced by
  a reader of the cache. `model_limits.py` keeps `rate_limits` and loses the
  once-a-minute stamp, since nothing is asked any more. The file was 198 KiB on
  Kim's machine, read once per status line run.
- **The opt-in goes.** [[modelWeekOptIn]] rests on three reasons — the token is
  a login, the endpoint is undocumented, and it is the only thing sent — and
  none holds for a local read. Kim decided on 27 Nov 2026 to drop it: the
  `model_week` option and `/claude-panel:setup model-week` go, and the slot
  fills wherever the cache is there.
- **A reading shows its age, and is `null` past an hour.** The slot prints the
  reading with how long ago Claude Code fetched it — the spike proposed
  `Fable ≥7% (19m)` — and `null` once that is over an hour, the limit Claude
  Code applies to itself. The age is the cache's `fetchedAtMs`, not the time
  the status line stored the row. Kim decided this on 27 Nov 2026.
- `panel/privacy_test.py`, `panel/readme_test.py`, the README's *What is stored
  and what is sent*, [[usageFromStatusLine]], [[modelWeekOptIn]] and
  [[usageRowCriteria]] change with it.

About 2 hours with the tests and the notes.

## What the spike cost

No model call and no network request. The session that ran it peaked at 158k
context tokens (`events.context_tokens`), most of it the minified source printed
from the binary.
