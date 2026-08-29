---
type: decision
description: Which git commands trip the guardrail and why those six rather than every git command, and what the hook does when one of them is seen — run `vault_doctor/check_notes_integrity.py` and read its exit code.
feature: guardrail
status: active
---

# Six git commands, and the check they wait on

Two decisions that only make sense together: what makes the hook fire, and what
it does when it fires. Splitting them would leave two notes each holding half a
sentence.

## The trigger: six commands, not every git command

The hook is registered on `PreToolUse` for the `Bash` tool, so every Bash call
Claude makes reaches it. What it looks for is one of six git subcommands:

| Command | Why |
| --- | --- |
| `commit` | puts the vault's current state into the record |
| `merge`, `rebase`, `cherry-pick`, `revert` | the other four ways commits land on a branch |
| `push` | publishes them |

The line is **writing history**, not touching git. `checkout`, `switch`,
`stash` and `reset` change what is on disk rather than what is recorded, and
guarding them would stop a session mid-navigation for nothing. `status`, `log`
and `diff` say nothing at all.

`push` fires against nothing today — this repo has no remote — and is guarded
anyway, because "add this repo to github" is an open item in [[TODO]] and the
day it lands is not the day to remember this.

Reading a shell command for a subcommand is a heuristic, the same kind the
logging [[Hook]] uses to decide whether a Bash call was a read. `shlex` does
the tokenising, which is what keeps `git commit -m "then git push"` a commit
and an `echo "git commit"` nothing at all — a regex over the raw string gets
both wrong. What it does not see is a git alias, a command another program
builds at runtime, and anything inside a heredoc; all three are open in
[[guardrailTODO]]. Missing a command is the safe direction to be wrong in,
because a false refusal costs a turn.

## The action: run the check, read the exit code

When one of the six is seen, `vault_doctor/check_notes_integrity.py` runs as a
subprocess and its **exit code is the whole answer**. Zero and the command goes
ahead; non-zero and it does not. Whatever the check printed, on either stream,
is handed back verbatim as the thing to fix — so a check writes one line per
problem, and which stream it chose is not something Claude should have to know
about.

A script rather than a function is what makes the check runnable by hand, by
`vault.py`, or by anything else, without importing a hook. There is one path to
it and nothing that points the hook elsewhere: a test that wants a failing
check breaks the vault, which is possible now that the check enforces real
rules.

The check that is missing is not treated as a check that passed. A hook failure
proper — an unparseable payload, a check that hangs past its timeout — allows
the command through, which is this repo's rule for every hook. But a check
script that is *absent* makes python exit non-zero, and that reads as a failure
and refuses the command. Failing open there would mean the guardrail could be
switched off by deleting one file.

## Related
- [[Guardrail]] — the feature, and the rule the check enforces today
- [[Tell Claude once, then stop the session]] — what happens on a failure
- [[Vault-doctor]] — whose check this is
