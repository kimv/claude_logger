---
type: decision
description: Why no new unit tests are written in this project, and a driven `claude` session is the default test instead.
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
