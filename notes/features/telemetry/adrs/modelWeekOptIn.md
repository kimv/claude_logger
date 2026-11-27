---
type: decision
description: Dropped 27 Nov 2026 — the opt-in that kept the usage row's Fable slot off until `/claude-panel:setup model-week on`, kept in `~/.claude-panel/options.json`, while the panel read Claude Code's OAuth token and sent it to `api/oauth/usage`; why it existed and why it no longer holds now that a headless Claude Code asks instead.
feature: telemetry
status: dropped
---

# The model week was asked for only after an opt-in

Dropped on 27 Nov 2026, when the panel stopped reading the token —
[[fableWeekFromGetUsage]] is what replaced it.

While `panel/hook/usage_endpoint.py` read Claude Code's OAuth token from
`~/.claude/.credentials.json` and sent it to
`https://api.anthropic.com/api/oauth/usage`, the call was off until its user
ran `/claude-panel:setup model-week on`, for three reasons:

- **The token is a login.** A tool that reads somebody's credentials says so
  first and waits to be asked.
- **The endpoint is undocumented.** Whether to call it from their account is
  for the account's owner to decide.
- **It was the only thing sent.** With it off, "nothing leaves this machine"
  held without an exception.

The first and third no longer apply: the panel reads no token and sends
nothing. The second applies more weakly to the control request that replaced
the call, and the README says so instead of asking for a choice.

A machine that turned it on keeps a `~/.claude-panel/options.json` nothing
reads any more. It can be deleted.

Part of [[telemetry]].
