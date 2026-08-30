---
type: decision
description: Why every test run in this project happens in an isolated git worktree that is removed when the run ends, rather than in the main checkout.
feature: testing
status: active
---

# Tests run in a released worktree

Every test run happens in an isolated git worktree, and the worktree is
released when the run ends. Not only the end to end suite, and not only when
the work is already branched — this is Kim's rule for running tests at all.

## Why

Two of the seven scenarios in `tests/` **check out a branch and make real
commits**. `notes_integrity_guard_test.py` puts uncommitted work in the vault,
asks a real session to commit it, and asserts on what reached history; it
refuses to run at all on a dirty tree, and that refusal is not politeness — a
session driven at `bypassPermissions` with a prompt that has to reach
`git commit` will commit whatever is sitting there.

Run from the main checkout, that puts two things nobody agreed to risk inside
the blast radius: Kim's live editing surface, and the branch that is actually
checked out. A worktree gives the run its own working tree and its own branch,
so the worst a misbehaving session can do is commit to something disposable.

Releasing it afterwards is the other half. A worktree kept "just in case"
accumulates — `git worktree list` already grows faster than anyone prunes it —
and a stale one holding a half-finished test run is indistinguishable from real
work in progress.

## What this does not replace

Per-run isolation of the **database** is separate and still needed: each
scenario hands `claude_runner.run()` a `tmp_path`-derived `logs_root`, so a run
reads back only the rows it wrote. See `tests/README.md` → Isolation. The
worktree isolates the filesystem and git; `logs_root` isolates the log. Neither
covers the other.

It also does not make the suite free. A full run still starts twelve real
sessions and spends real tokens — the worktree changes where they run, not what
they cost.

Part of [[testing]].
