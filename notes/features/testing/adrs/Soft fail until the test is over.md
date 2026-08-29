---
type: decision
description: Why a test scenario collects every failed check and reports them together instead of stopping at the first failing assert.
feature: testing
status: active
---

# Soft fail until the test is over

A scenario in [[Testing]] collects every check and reports all the failures
together, instead of stopping at the first `assert` that fails.

Why: every scenario under `tests/` drives a real `claude` session, which costs
real tokens and real wall-clock time — and the spawning one drives three turns
rather than one. A hard `assert` stops the test at the first mismatch — fixing
that one and rerunning to find the next costs another full session per round
trip. Collecting every failure in one run means one session buys the whole
picture.

`tests/soft_check.py` holds `SoftChecks`, a small context manager written for
this rather than pulling in `pytest-check`: `with SoftChecks() as check:
check(condition, message)` records failures and raises one `AssertionError`
listing all of them when the block exits. A real exception raised inside the
block (a crash, not a failed check) still propagates untouched.

This only applies to checks that can meaningfully run independently of each
other. A precondition the rest of the test depends on — no session id, no rows
logged at all — stays a plain `assert`: there is nothing left to check softly
once that is false.

See [[Testing]] for how a scenario is structured.
