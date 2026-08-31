---
type: todo
description: Why the end to end test agents are not run under an output token cap - there is no --max-tokens flag, CLAUDE_CODE_MAX_OUTPUT_TOKENS is the only lever, a cap low enough to save anything fails the run after the input is already paid for, and output is under one percent of a session's tokens. Names --max-budget-usd as the flag that does bound a run.
feature: testing
status: open
kind: feature
---

# Output token cap

**Do not cap the test agents' output.** Three findings, each on its own below:
the flag does not exist, a cap tight enough to save anything breaks the run,
and output is not where the suite's tokens go. What to do instead is at the
bottom.

Measured against Claude Code 2.1.251 on 2026-08-31, one headless haiku session
per row, logs pointed at a throwaway root.

## There is no `--max-tokens`

`claude --help` offers no output-length flag at any name. The only lever is the
`CLAUDE_CODE_MAX_OUTPUT_TOKENS` environment variable, which
`claude_runner.run()` already has a route for — `extra_env` exists for exactly
this shape of variable, so wiring it would be a one line change if it were
worth making.

The variable is also not applied to a subagent's API calls, which are pinned at
32,000 — [anthropics/claude-code#25569](https://github.com/anthropics/claude-code/issues/25569).
The lineage scenario is three of the twelve sessions and every one of them
spawns twice, so a cap would miss the agents that generate the most output.

## A useful cap fails the run

| Cap | One word reply | A turn that must emit a tool call |
| --- | --- | --- |
| `1` | fails | — |
| `64` | passes | **fails** |
| `512` / `1024` | passes | passes |
| `4096` / unset | passes | passes |

So the answer to "can I set it to 1" is no: the session exits 1 with
`is_error: true` and the result string `API Error: Claude's response exceeded
the 1 output token maximum`. Every scenario here asserts on rows that a tool
call caused, so any cap that bites truncates the call itself and the run has
nothing to assert on.

A failed run costs more than a passing one, not less. The capped tool-call
attempt spent 92,164 cache-read and 3,498 cache-write input tokens before the
error — the context is sent and billed before the model writes its first token,
and a cap can only stop it after that.

## Output is not where the tokens go

The same tool-calling turn, uncapped, spent 44,333 cache-read input tokens
against 158 output tokens. Output is roughly a third of one percent of the
session. Capping it perfectly would save nothing measurable, because the cost
is the context each session sends: this repo's `CLAUDE.md`, the settings and
the system prompt, re-sent every turn. That is a consequence of running against
the real `.claude/settings.json`, which is deliberate — `claude_runner.py`'s
module docstring says why `--bare` is not an option.

## What to bound instead

`--max-budget-usd <amount>` is a real flag and works with `--print`, which
`build_command` already passes. It caps spend rather than length, which is what
"stop a runaway session" actually means, and it cannot truncate a tool call
into an unassertable half. Untested here — a run under it is the next step if
this is worth doing at all.

Note that a budget stop is still a failed run for the suite's purposes, so
whatever number is chosen sits above a normal run rather than near it. The same
reasoning that gives `RUN_TIMEOUT_SECONDS` its value applies: well above what
the work takes, well below leaving a person waiting.

Related: [[testing]] · [[testsInReleasedWorktree]] · [[e2eOverUnit]]
