---
type: feature
description: The `PreToolUse` hook that runs the notes integrity check before Claude may run a git command that writes history, refuses the first failure and stops the session on the second. Covers which commands are guarded, what the check enforces today, and how the two refusals differ.
feature: guardrail
status: active
---

# Guardrail

Claude does not write git history until the vault has been checked. Six
commands are guarded — `commit`, `merge`, `rebase`, `cherry-pick`, `revert` and
`push` — and each one waits on `vault_doctor/check_notes_integrity.py`.

| The check | What happens |
| --- | --- |
| passes | the command runs, and the session's failure count is forgotten |
| fails, first time in a row | the command is refused; Claude is handed what the check reported and told to fix it |
| fails, second time in a row | the session stops; Kim decides what happens next |

Everything else Claude does through Bash is untouched. A command that names
none of the six never reaches the check, so the guardrail costs a session
nothing until it is about to write something down.

## What the check enforces

Four rules, and [[Vault-doctor]] owns all four:

- **Every feature folder holds a TODO note**, a file whose name ends in
  `TODO.md`. A folder without one has no first hop — its open work is invisible
  to `vault.py todo` — so a feature added without its TODO note goes into
  history with its backlog already lost.
- **Every note opens with frontmatter**, on the file's first line, carrying a
  `type`.
- **Every wikilink resolves** to a note that exists.
- **Every file conforms to the standards** that need no opinion: filename
  characters, unique basenames, the `type` and `status` vocabularies, the shape
  of a feature folder, and the tag opening every TODO item.

The last three landed together rather than one at a time, which is the
exception and not the new habit —
[[Promoting a check into a refusal]] says why they were safe to batch, and
which of `vault.py check`'s findings the guardrail still refuses to block over.
A rule that introduces a judgement nothing was making before is still added on
its own, because each one makes every commit slower and every false refusal
costlier.

## How it works

One hook, wired in `.claude/settings.local.json` alongside the logging [[Hook]]:
`PreToolUse` on the `Bash` tool → `guardrail/commit_guard_hook.py`. Every Bash
call Claude makes arrives there. The command is read for a guarded git
subcommand, and only then is the check run.

Refusing and stopping are two different mechanisms, because Claude Code gives
them two different meanings — that, and why there are two steps rather than
one, is [[Tell Claude once, then stop the session]].

The count is **consecutive failures, per session**, kept in
`guardrail/attempts/<session id>.json`. A passing check clears it, so a session
that fixes the vault and commits gets the full two steps again for its next
problem. It is a file rather than memory because a hook is a subprocess that
lives for one event and remembers nothing by itself.

Both outcomes write a red `Guardrail Violation` row to the log table: a refusal
at `WARN`, a stop at `ERROR` — see [[Log levels]].

## Design decisions worth knowing

- [[Six git commands, and the check they wait on]] — which commands are
  guarded and why those six, and what running the check actually means.
- [[Tell Claude once, then stop the session]] — the two-step escalation, the
  two mechanisms behind it, and the two things the refusal deliberately does
  not tell Claude.

## Acceptance criteria
[[Commit guard acceptance criteria]] — the two scenarios, and the tests that
drive a real session through each.

## Open work
See [[guardrailTODO]].

## Where the code is

| Path | Holds |
| --- | --- |
| `guardrail/commit_guard_hook.py` | The hook: the decision, the two refusals, the log row. |
| `guardrail/git_commands.py` | Whether a shell command runs one of the six. |
| `guardrail/attempts.py` | The per-session count of consecutive failures. |
| `vault_doctor/check_notes_integrity.py` | The check itself, and the rules it enforces — see above. |

There are no unit tests beside this code and none get added — see
[[E2E over unit tests]]. Coverage lives in [[Testing]]'s suite, in
`tests/notes_integrity_guard_test.py`.
