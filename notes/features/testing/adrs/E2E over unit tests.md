---
type: decision
description: Why no new unit tests are written in this project, a driven `claude` session is the default test instead, and the one exception the notes integrity check now carries.
feature: testing
status: active
---

# E2E over unit tests

No new unit tests get written in this project. [[Testing]] — driving a real
`claude` session and asserting on the rows the hooks wrote — is the default
and, from here on, the only kind of test written.

Why: [[Testing]] already named the gap a unit suite cannot close — "only a
driven session proves the wiring." The unit suites under [[Logger]] and
[[Hook]] proved code against payloads this project wrote itself; they could
never catch a real session producing something different. [[TODO]] had
carried "Tests should be more E2E" as an open idea before this settled it as
the rule.

The existing unit suites (`logger/*_test.py`, `logger/hook/*_test.py`) stay in
place and keep running — this decision does not ask anyone to delete or stop
maintaining them. The guardrail's own unit suite is gone, but that is because
the code under it was replaced wholesale, not because of this. It only changes what gets
written next: new behaviour is covered by extending [[Testing]]'s suite in
`tests/`, not by adding a unit test file.

See [[Testing]] for how to write one.

## The exception: the notes integrity check

`vault_doctor/check_notes_integrity.py` has a unit suite of its own,
`vault_doctor/check_notes_integrity_test.py`, one test per rule. Kim asked for
it directly, and the reason it does not undo the decision above is what the two
suites each prove.

The e2e suite proves the **wiring**: that a real session asked to commit a
broken vault is refused, and that nothing reaches history while the vault is
broken. That needs a real session and it costs one. The check's **rules** are
something else — pure functions of a directory tree, with no hook, no session
and no payload this project invented. Proving them through driven sessions
would cost a paid session per rule and would still not prove more than the one
wiring scenario already does, because every one of them would exercise the same
refusal path.

So the line is: **a rule that can be stated as a predicate over files gets a
unit test; anything that depends on what a real session does gets an e2e
scenario.** The concern that motivated this decision — a suite proving code
against payloads this project wrote itself — does not apply to a checker whose
whole input is a folder of notes.

Two consequences worth stating. `vault_doctor/` is now a third pytest rootdir
beside `logger/` and `tests/`. And [[A scenario names its test]] had to widen:
a `Test:` line may now resolve against `vault_doctor/` as well as `tests/`,
which that note anticipated — it said the thing to reopen would be the
e2e-only choice, not the check.

New behaviour elsewhere in the project still goes to [[Testing]]'s suite.
