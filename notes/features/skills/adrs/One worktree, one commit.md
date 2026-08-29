---
type: decision
description: Why the worktree skill's Finish phase squashes every branch into exactly one commit, replacing the one-to-five range it allowed before, and what happens when the branch already carries a single commit.
feature: skills
status: active
audience: claude
---

# One worktree, one commit

Step 6 of the `worktree` skill's Finish phase collapses the branch into
**exactly one commit**, whatever its size and however many concerns it touched.
A branch that already carries one commit is not squashed at all — it merges as
it stands, once its subject has been checked against what the branch ended up
doing.

Before this, the step allowed one commit by default and up to five when the
branch ran over roughly 400 changed lines or covered two unrelated concerns.

## Why the range went

- **It made every finish a judgement call.** "Roughly 400 changed lines, or two
  or more unrelated concerns" had to be re-decided on each branch, and the
  answer changed nothing a reader of the parent branch could act on.
- **The split was never clean anyway.** Interactive git does not run in this
  harness — no `git rebase -i`, no `git add -p` — so splitting worked at file
  granularity only. Two concerns tangled inside one file stayed in one commit
  regardless, which is the case the range was there to serve.
- **The worktree is already the unit of work.** Start creates one worktree per
  piece of work and names the branch after it, so the branch name already says
  what the commit is.

## What it costs

A large branch lands on the parent as one large diff. That is accepted because
step 9 keeps the branch: `worktree-<name>` still holds the original commit
series, so anyone who wants the work in pieces has it, and the parent's history
stays one line per piece of work.

The single-commit case is the other half of the change. It used to run
`git reset --soft` and re-commit for no reason, which rewrote a perfectly good
commit and lost its authored date. Now the only work left is reading the
subject — one written before step 3's rebase conflict fixes often no longer
describes the branch — and amending it if it no longer fits.

Part of [[Skills]].
