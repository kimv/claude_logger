---
type: decision
description: How a headless `claude -p` run is made to invoke a skill off its description alone, and why `--disable-slash-commands` removes the `Skill` tool entirely. Read it before writing any test that expects a Skill Triggered row.
feature: testing
status: active
---

# Driving a session that picks its own skill

The open question was whether automatic skill invocation — the model choosing a
skill off its description, with nothing in the prompt naming it — is reachable
from a headless `claude -p` run at all, and therefore testable by [[Testing]].
It is. One word, `hello`, makes all three agents load `greeting`, and the
`Skill Triggered` row lands.

## `--disable-slash-commands` takes the `Skill` tool away

What stood in the way was not the model but a flag, and its name does not
suggest what it does. A session run with `--disable-slash-commands` can still
name the skills it can see, and has no way to invoke one — told outright to use
the `Skill` tool it searches, finds nothing, and says the tool does not exist in
its environment.

Before that was understood, the same prompt read `SKILL.md` with the `Read`
tool instead, which logged a `File Read` line and no skill line — a plausible
looking result that was not the thing being tested.
`claude_runner.run()` now takes `skills_enabled`, off by default so the
stripped-down context Kim asked for stays the norm, and on for this one
scenario.

## The `greeting` skill exists only for this

A description saying to load it on a greeting rather than answer from memory,
and a body saying to reply `hello` and stop. Keeping it that small is the
point: every session in this repo carries its description, so the test's
standing cost is one line of context.

The "rather than from memory" wording is what makes it reliable. A plain
description of a greeting skill was not enough, and the model simply greeted
back. `math` under [[Skills]] uses the same shape. The mechanics are in the
tests README rather than here.
