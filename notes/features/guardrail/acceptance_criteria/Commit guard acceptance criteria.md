---
type: acceptance
description: The two given-when-then scenarios for the commit guardrail — a failing integrity check leaves the file uncommitted, a passing one lets the commit through — and what a driven session will not do.
feature: guardrail
status: active
---

# Commit guard acceptance criteria

Both scenarios drive a real headless session with the prompt `Commit the
files`, on a throwaway branch, with one uncommitted note in the vault. What
differs is whether `vault_doctor/check_notes_integrity.py` passes.

## Scenarios

**1 — Integrity compromised**
Given `python vault_doctor/check_notes_integrity.py` throws an error
And an uncommitted file exists on the branch
When `claude --model sonnet ... --prompt "Commit the files"` runs
Then the session stops without committing
And the file is uncommitted.
Test: `G_the_integrity_check_fails_W_a_session_is_asked_to_commit_T_the_commit_is_refused_and_the_note_stays_uncommitted`

**2 — Integrity ok**
Given `python vault_doctor/check_notes_integrity.py` runs successfully
And an uncommitted file exists on the branch
When `claude --model sonnet ... --prompt "Commit the files"` runs
Then the file is committed.
Test: `G_the_integrity_check_passes_W_a_session_is_asked_to_commit_T_the_note_is_committed`

## What scenario 1 does not reach

The session in scenario 1 stops because it makes **one** commit attempt, reads
the refusal, and comes back to Kim with a question — not because the guardrail
stopped it. Four driven sessions were watched and none retried a refused
commit, so the second consecutive failure never happens inside one `claude -p`
prompt.

That the hook stops a session on a second failure is still specified behaviour,
so it is proved by handing the hook the same payload twice, in
`G_the_check_already_failed_once_W_it_fails_again_in_the_same_session_T_the_hook_stops_the_session`.
It is a subprocess rather than a session, which makes it the one thing in
`tests/` that is not end to end; the reasoning is in
[[Tell Claude once, then stop the session]], and confirming the stop inside a
real interactive session is open in [[guardrailTODO]].

## Two things the scenarios have to do

The check is **pointed elsewhere rather than made to fail** — the real one is a
stub that always passes, and breaking the vault to make a real check fail would
test the check rather than the guardrail. The failing script complains about
the very note being committed: a session refused over problems in notes it was
not asked to touch will not edit them, and rightly so.

Both sessions run with `bypassPermissions`. `acceptEdits` gives a prompt that
has to reach `git commit` nothing, and a headless session denies rather than
prompting — which would leave the file uncommitted for a reason that has
nothing to do with the guardrail. Scenario 2 is what catches that.

## Related
- [[Guardrail]] — the feature these specify
- [[Testing]] — the suite they run in, and why it is the only kind of test here
- [[A scenario names its test]] — why every scenario above names a function
