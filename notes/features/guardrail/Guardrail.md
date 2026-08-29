---
type: feature
description: The `PreToolUse` hook that runs the notes integrity check before Claude may run a git command that writes history, refuses the first failure and stops the session on the second. Covers which commands are guarded, what the check is, and that the check itself is not implemented yet.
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

## The check is not implemented yet

`vault_doctor/check_notes_integrity.py` exists, is wired in, and **checks
nothing**. It exits zero every time, so today every commit is allowed through
and no commit is evidence that the vault is sound. That is staged on purpose:
the hook and its escalation are the part being built first, and a check that
always passes is what let the wiring be proved end to end without also settling
what "sound" means.

Filling it in is [[Vault-doctor]]'s work — the open item is in
[[vaultDoctorTODO]], under **Features**. Until it is done the guardrail is real
and the thing behind it is a stub.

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
| `vault_doctor/check_notes_integrity.py` | The check itself — a stub, see above. |

There are no unit tests beside this code and none get added — see
[[E2E over unit tests]]. Coverage lives in [[Testing]]'s suite, in
`tests/notes_integrity_guard_test.py`.
