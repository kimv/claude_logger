"""How many times in a row this session has been refused, and where that is kept.

The guardrail refuses a first failed check and stops the session on a second,
so it has to remember something between two separate hook processes. A hook is
a subprocess that lives for one event: nothing is carried in memory from the
refusal to the retry, and the payload says nothing about what happened before
it. So the count goes on disk, one small file per session, under
`guardrail/attempts/<session id>.json`.

It counts **consecutive failures**, not attempts. A check that passes clears
the file, so a session that fixes the vault, commits, and later hits a second,
unrelated problem gets the full escalation again rather than being stopped on
what is really its first failure of that problem. Two failures in a row is the
thing worth stopping for; two failures with a good commit between them is a
session working normally.

The count is per session and nothing outlives one: a file is written under the
session id Claude Code puts on every payload, and a new session starts at zero
without anything having to clear the old file. Stale files are harmless and are
not swept — the directory is gitignored, and a sweep would be one more thing
that can fail inside a hook.

Nothing here may raise into the hook: a counter that cannot be read is treated
as zero, which errs towards telling Claude what is wrong rather than towards
stopping a session over a missing file. `commit_guard_hook.py` is where that is
enforced, so these functions stay simple.
"""

import json
import os
import re

# Where the per-session files go, and the environment variable that moves them.
# Same shape and the same name as the guardrail root the deleted snapshot
# implementation used, so notes/Data types.md keeps one row for it.
_ROOT_ENV = "CLAUDE_HARNESS_GUARDRAIL_ROOT"
_DEFAULT_ROOT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "attempts")

_FAILURES_KEY = "failures"
_FILE_SUFFIX = ".json"

# A session id is a uuid, but it arrives from a payload rather than from this
# code, and it is about to become a filename. Anything outside this set is
# replaced so that a malformed id can only ever produce a harmless filename in
# the attempts directory, never a path reaching out of it.
_UNSAFE_IN_A_FILENAME = re.compile(r"[^A-Za-z0-9._-]")


def root_path(root=None):
    """Where the counters live: the argument, the environment, then the default."""
    return root or os.environ.get(_ROOT_ENV) or _DEFAULT_ROOT


def failures(session_id, root=None):
    """How many checks this session has failed in a row. Zero when unknown.

    Unknown covers a first failure, a session whose file was cleared by a pass,
    and a file that cannot be read or parsed. All three mean the same thing to
    the caller — this is not yet a second failure — so they are not told apart.
    """
    try:
        with open(_path(session_id, root), encoding="utf-8") as handle:
            return int(json.load(handle).get(_FAILURES_KEY, 0))
    except Exception:
        return 0


def record_failure(session_id, root=None):
    """Count one more consecutive failure and return the new total."""
    total = failures(session_id, root) + 1
    path = _path(session_id, root)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({_FAILURES_KEY: total}, handle)
    return total


def clear(session_id, root=None):
    """Forget this session's failures, because the check just passed."""
    try:
        os.remove(_path(session_id, root))
    except FileNotFoundError:
        pass


def _path(session_id, root=None):
    return os.path.join(
        root_path(root),
        _UNSAFE_IN_A_FILENAME.sub("_", str(session_id)) + _FILE_SUFFIX)
