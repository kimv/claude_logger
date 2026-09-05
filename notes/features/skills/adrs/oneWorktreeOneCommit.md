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
Part of [[skills]].
