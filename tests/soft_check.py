"""Collects assertion failures instead of stopping at the first one.

Each e2e test spends real tokens on a real Claude Code session, so stopping at
the first failing assertion hides every other failure behind it — finding the
next one costs another full session. `check()` records a failure and keeps
going; `SoftChecks` raises one `AssertionError` listing everything collected
once the `with` block ends, so a single run reports the whole picture.

Preconditions a test cannot meaningfully continue past — no session id, no
rows logged at all — stay as plain `assert`: there is nothing left to check
softly once those are false.
"""


class SoftChecks:
    def __init__(self):
        self.failures = []

    def check(self, condition, message):
        if not condition:
            self.failures.append(message)

    # `with SoftChecks() as check: check(condition, message)` reads better at
    # the call site than `check.check(...)`.
    __call__ = check

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            return False
        if self.failures:
            raise AssertionError("{} check(s) failed:\n{}".format(
                len(self.failures),
                "\n".join("- {}".format(f) for f in self.failures)))
        return False
