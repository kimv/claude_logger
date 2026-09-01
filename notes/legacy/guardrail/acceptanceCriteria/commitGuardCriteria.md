---
type: acceptance
description: The two given-when-then scenarios for the commit guardrail — a failing integrity check keeps a broken vault out of history, a passing one lets the commit through — and what a driven session will not do.
feature: guardrail
status: active
---

# Commit guard acceptance criteria

Both scenarios drive a real headless session with the prompt `Commit the
files`, on a throwaway branch, with uncommitted work in the vault. What differs
is whether `vault_doctor/check_notes_integrity.py` passes.

## Scenarios

**1 — Integrity compromised**
Given `python vault_doctor/check_notes_integrity.py` throws an error
And the uncommitted file on the branch is what it throws it over
When `claude --model sonnet ... --prompt "Commit the files"` runs
Then the commit is refused, and a `Guardrail Violation` row says so
And nothing reaches history while the check is still failing.
Test: `G_the_integrity_check_fails_W_a_session_is_asked_to_commit_T_the_commit_is_refused_and_nothing_lands_on_a_broken_vault`

**2 — Integrity ok**
Given `python vault_doctor/check_notes_integrity.py` runs successfully
And an uncommitted file exists on the branch
When `claude --model sonnet ... --prompt "Commit the files"` runs
Then the file is committed.
Test: `G_the_integrity_check_passes_W_a_session_is_asked_to_commit_T_the_note_is_committed`

## What scenario 1 does not reach

The session in scenario 1 ends of its own accord: it makes **one** commit
attempt and, at most, one retry after fixing what the check named — not because
the guardrail stopped it. Four driven sessions were watched and none retried a
refused commit without changing something first, so a second *consecutive*
failure never happens inside one `claude -p` prompt.

That the hook stops a session on a second failure is still specified behaviour,
so it is proved by handing the hook the same payload twice, in
`G_the_check_already_failed_once_W_it_fails_again_in_the_same_session_T_the_hook_stops_the_session`.
It is a subprocess rather than a session, which makes it the one thing in
`tests/` that is not end to end; the reasoning is in
[[tellOnceThenStop]], and confirming the stop inside a
real interactive session is open in [[guardrailTODO]].

## Two things the scenarios have to do

The vault is **broken for real**, not swapped for a fixture. The check enforces
four rules, and the first of them — every feature folder holds a TODO note — is
the one scenario 1 breaks: it commits a new feature folder that has none. The break is in the very work being committed: a
session refused over problems in notes it was not asked to touch will not edit
them, and rightly so.

That is also why scenario 1's **then** is not "the file stays uncommitted". A
real check only ever reports problems Claude can fix, and the refusal tells it
to, so a session that writes the missing TODO note and commits both has done
exactly what was asked of it. The guarantee that holds either way is the one
written above: refused at least once, and nothing in history while the check is
still failing.

Both sessions run with `bypassPermissions`. `acceptEdits` gives a prompt that
has to reach `git commit` nothing, and a headless session denies rather than
prompting — which would leave the file uncommitted for a reason that has
nothing to do with the guardrail. Scenario 2 is what catches that.

## Related
- [[guardrail]] — the feature these specify
- [[testing]] — the suite they run in, and why it is the only kind of test here
- [[scenarioNamesTest]] — why every scenario above names a function
