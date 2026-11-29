---
type: decision
description: How the usage row's Fable slot fills on its own, with no `/usage` run by anyone, no OAuth token read by the panel and no model call — the status line claims the minute and starts a detached child that asks a headless `claude -p --safe-mode` for the `get_usage` control request with `skip_behaviors`; what the reply holds, what one ask costs, why `--safe-mode` is needed, what comes back when nothing can, why there is no opt-in, which tests hold the README's promise that the panel sends nothing itself, and why the `cachedUsageUtilization` copy in `~/.claude.json`, the status line payload and the `seven_day_overage_included` header were ruled out.
feature: telemetry
status: active
---

# The Fable week is asked of a headless Claude Code

The status line names no per-model window, so the panel has Claude Code ask
for it, with Claude Code's own login. The panel opens no credentials file,
reads no token and sends nothing itself. Measured against Claude Code 2.1.332
on Linux, 27 Nov 2026.

## How it is asked

Claude Code answers a `get_usage` control request, the one its own usage meters
send. A headless process takes it on stdin with no prompt:

```
claude -p --safe-mode --no-session-persistence \
  --input-format stream-json --output-format stream-json --verbose
```

```json
{"type": "control_request", "request_id": "claude-panel-usage",
 "request": {"subtype": "get_usage", "skip_behaviors": true}}
```

The answer is the `control_response` line carrying the same `request_id`.
Its `response.response.rate_limits` is the `api/oauth/usage` body, whose
`limits` list holds the Fable week:

```json
{"kind": "weekly_scoped", "percent": 9,
 "resets_at": "2026-12-03T22:00:00.687941+00:00",
 "scope": {"model": {"id": null, "display_name": "Fable"}, "surface": null}}
```

- **No prompt, so no model call.** `total_cost_usd` is 0 and `model_usage`
  empty.
- **stdin closes right after the request.** Claude Code still answers, then
  exits 0, so one `subprocess.run` with a timeout is the whole ask.
- **`skip_behaviors` skips a scan** of every transcript of the last seven days,
  which the request otherwise runs.
- **`--safe-mode` is required.** Without it the process fires `SessionStart`,
  so the panel's own hook would log a session per ask. With it no hook runs.
  Sign-in still works under it; under `--bare` it does not.
- **`--no-session-persistence`** leaves no transcript and no `history.jsonl`
  line.

## How the panel runs it

| Module | Does |
| --- | --- |
| `panel/hook/status_line.py` | after a payload carrying limits, claims the minute and starts the child in a session of its own, without waiting |
| `panel/hook/model_limits.py` | `claim()`: the mtime of `usage_ask.stamp` beside the database, moved before anyone asks; `payload()`: the body's session, week and model weeks as status line windows |
| `panel/hook/model_week_ask.py` | the child: asks, stores what comes back, prints nothing |
| `panel/hook/headless_usage.py` | runs the command above and reads the reply out of its stdout |

- **The status line does not wait.** An ask takes about a second, and Claude
  Code cancels a status line command still running when the next update
  arrives. The child is in a new session, so that cancel does not reach it.
- **At most once a minute across every session.** The stamp moves before the
  child starts, so a failing ask is tried no more often than a working one.
  Claude Code also answers from its own copy while that is under 60 s old.
- **Which `claude`.** `CLAUDE_CODE_EXECPATH` when set, else `claude` on the
  `PATH`. Claude Code sets that variable for its Bash tool only, so a status
  line takes the `PATH` one.
- **The body's session and week are stored too**, marked asked, and cut
  each window's readings so a reset by hand shows at the next ask —
  [[usageFromStatusLine]] → The highest figure since the newest ask wins.

## What one ask costs

| | Measured over three asks |
| --- | --- |
| Reply after the process starts | 0.36–0.65 s |
| Process gone after stdin closes | 0.9–1.3 s |
| CPU | 0.45 s |
| Peak memory | 228 MB |

## When nothing comes back

The slot shows `null` at its reset rather than a guess, since a reply without
the entry writes nothing:

- **No subscription or signed out.** `rate_limits_available` is `false` and
  `rate_limits` is `null`.
- **The endpoint fails or answers 429.** Claude Code fills the reply from its
  copy when that is under an hour old, and leaves `limits` out of it.
- **No `claude` to run, or an older one.** `--safe-mode` arrived in 2.1.169;
  no changelog says which release added `get_usage`. The ask times out after
  20 s and writes nothing.
- **The request changes.** `get_usage` is in neither Agent SDK reference, and
  its schema in the binary calls it experimental.

## Why there is no opt-in

Kim decided on 27 Nov 2026 to drop the `model_week` option and
`/claude-panel:setup model-week`. [[modelWeekOptIn]] rested on three reasons:
the panel read a login, called an undocumented endpoint, and that was the one
thing it sent. The panel now reads no login and sends nothing. What remains —
an undocumented control request, and Claude Code asking once a minute where it
would otherwise ask only on `/usage` — the README says in *The model week*.

`panel/privacy_test.py` fails when a module of the package imports anything
that reaches the network, names `.credentials.json`, or reaches the ask by any
path but status line → `model_limits` → `headless_usage`.
`panel/readme_test.py` holds the README's command and interval to the code's.

## Ruled out

- **Claude Code's cached copy.** `cachedUsageUtilization` in `~/.claude.json`
  holds the same body, but Claude Code rewrites it only when someone opens
  `/usage` or the subscription summary, an Agent SDK client sends `get_usage`,
  or a flagged promo-credit check runs. A reply does not, and the slot has to
  fill with nobody running a command. Reading it also needs the
  `oauthAccount.accountUuid` check, from a file that holds the account's email
  address.
- **The status line payload.** Its `rate_limits` holds `five_hour`, `seven_day`
  and, behind a gateway, `spend_limit` — nothing per model
  ([statusline docs](https://code.claude.com/docs/en/statusline)).
- **The response headers.** Every reply carries the Fable week as
  `seven_day_overage_included`. It stays in memory and reaches only an Agent
  SDK client's rate-limit event. No hook or status line sees it. Asking
  Anthropic to add it to the status line's `rate_limits` would make every
  process here unnecessary.

Part of [[telemetry]]; the row it fills is [[usageFromStatusLine]], and its
scenarios are [[usageRowCriteria]].
