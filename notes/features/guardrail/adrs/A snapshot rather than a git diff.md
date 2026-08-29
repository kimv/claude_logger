---
type: decision
description: Why the guardrail's baseline is a file written at `SessionStart` rather than git `HEAD`.
feature: guardrail
status: active
---

# A snapshot rather than a git diff

The baseline the guardrail compares against is a file written at
`SessionStart`, not `HEAD`.

The rule lived in `vault.py check` first, where it diffed the vault against
`HEAD`. That had two faults. It only ran when someone remembered to run the
command, which is the same weakness as writing the rule down and hoping — see
[[Guardrail]] for the full escalation. And `HEAD` is not Claude's baseline: every
edit Kim made since the last commit read as Claude's work, so Kim removing an
item was reported as a violation.

A snapshot per session — `guardrail/snapshots/<session id>.json`, holding TODO
item texts and note paths — is the state at the moment Claude arrived, which is
exactly what Claude is answerable for.

It is written **once**. `SessionStart` fires again on `/clear` and on a resume,
and a second write would overwrite the baseline with a state that has already
lost an item, laundering the removal. `O_EXCL` rather than an `exists()` check,
so two hooks firing at the same moment cannot both win.

One case stays wrong, and is accepted: Kim removing an item mid-session reads as
a violation on the next `Stop`, because nothing in a hook payload says who
edited the file. Restoring it is not the answer — say so and let Kim decide.
