---
name: worktree
description: Run a piece of work in an isolated git worktree on its own branch, then merge it back into the branch it came from. Use when Kim asks to work in a worktree, start a branch for a feature, or finish/merge/land worktree work. Covers both ends - Start creates the worktree off whatever branch is checked out and records it as the parent; Finish rebases onto that parent, hunts git, notes/skills and implementation conflicts, squashes the branch into a single commit, fast-forward merges, updates the vault, and removes the worktree while keeping the branch.
---

# worktree

Two phases. Kim invokes this skill; nothing here fires on its own.

| Kim says | Phase |
| --- | --- |
| "work on X in a worktree", "branch for X" | [Start](#start) |
| "merge it back", "finish the worktree", "land this" | [Finish](#finish) |

## The parent branch

**The parent is whatever branch was checked out when the worktree was created.**
It is not always `master` — a worktree can branch off another worktree's branch,
a feature branch, or a release branch, and the work merges back into that same
branch. Every command below writes `$PARENT`; substitute the real name.

```bash
git config branch.worktree-<name>.parentBranch          # read
git config branch.worktree-<name>.parentBranch <parent> # write
```

**If the config key is missing, ask Kim which branch this merges into.** Never
default to `master` — merging into the wrong parent is not something a rebase
undoes cleanly.

This skill never pushes or fetches. `origin` exists and trails local branches by
whatever is unpushed, so nothing here is based on `origin/*`.

## Start

1. **Note the parent.** `git branch --show-current` in the main checkout is
   `$PARENT`. Say it out loud in your reply.
2. **Check the main checkout is clean.** `git -C /home/kim/dev/claude_harness status --short`.
   Dirty means Kim has work in progress: print the file list and ask whether it
   belongs on the new branch or stays on `$PARENT`. Do not stash here — this is
   Kim's live editing surface, not a merge step.
3. **Record the parent, then create the worktree.** Write the config key from
   the main checkout first: once `EnterWorktree` has isolated the session, the
   harness refuses any write to the shared checkout's git config. The branch
   does not exist yet, but its name is fixed as `worktree-<name>`, and git
   config does not need the branch to exist.

   ```bash
   git -C /home/kim/dev/claude_harness config branch.worktree-<name>.parentBranch $PARENT
   ```

   Then call the `EnterWorktree` tool with the same `name`, a short kebab-case
   slug for the work (`session-end-hook`, not `fix`).
4. **Verify the base:**

   ```bash
   git merge-base --is-ancestor $PARENT HEAD && echo "based on $PARENT" || echo "WRONG BASE"
   ```

   `WRONG BASE` means the branch did not start from the current tip of `$PARENT`
   (the default `worktree.baseRef` is `fresh`, which branches from
   `origin/<default-branch>`, behind `$PARENT` by every unpushed commit).
   Fix with `git rebase $PARENT` before writing a line, and tell Kim.
5. **Say where you are** in one line: worktree path, branch, parent, base commit.
6. Work normally, committing as you go. Finish squashes the branch into one
   commit, but small single-concern commits still pay: the rebase resolves
   conflicts one commit at a time, and a commit mixing three concerns is three
   conflicts at once.

## Finish

**Read `reference/finish.md` before step 2** — it holds the judgement each step
below needs. Run every step in order, in the worktree. Stop and report at the
first failure.

1. **Commit the worktree.** `git status --short` must be empty before anything else.
2. **Find the parent, and check whether it moved.** Write `BASE` down as a literal sha.

   ```bash
   git config branch.$(git branch --show-current).parentBranch   # $PARENT, or ask Kim
   git merge-base $PARENT HEAD          # BASE - steps 4-6 need it
   git log --oneline BASE..$PARENT      # empty => skip to step 6, and say so
   ```
3. **Git conflicts.** `git rebase $PARENT`, resolving commit by commit.
4. **Contextual conflicts — notes and skills, always** when step 2 was non-empty.

   ```bash
   git log -p BASE..$PARENT -- notes/ .claude/skills/
   ```
5. **Implementation conflicts — overlapping code only**, then run the tests.

   ```bash
   comm -12 <(git diff --name-only BASE..HEAD | sort) \
            <(git diff --name-only BASE..$PARENT | sort)
   ```
6. **Squash into exactly one commit.** `git log --oneline $PARENT..HEAD` to count;
   `git reset --soft $PARENT` then commit if there are two or more.
7. **Merge into the parent.** `ExitWorktree` with `action: "keep"` first — a
   worktree-isolated session cannot run git against the shared checkout.

   ```bash
   git checkout $PARENT        # only if not already on it
   git status --short          # report the result to Kim, always — say so when it is empty
   git diff --name-only $PARENT worktree-<name>   # what the merge touches
   git merge --ff-only worktree-<name>
   ```

   **Stash only when those two lists overlap.** A fast-forward cannot touch a
   file it does not change, so uncommitted work in files the merge leaves alone
   needs no stash — and this repo usually has several live worktrees sharing
   one stash stack, which makes an unnecessary stash a hazard rather than a
   precaution. The overlapping case, and how to stash it safely, is in
   `reference/finish.md`.
8. **Vault bookkeeping.** `python3 .claude/skills/notes/vault.py check`, then move
   the completed [[TODO]] items into **To test**.
9. **Remove the worktree, keep the branch.** `git worktree remove .claude/worktrees/<name>`.
10. **Report** in five lines: parent and what merged into it, final commit subject,
    conflicts found per kind (git / notes / implementation), TODO items moved,
    worktree removed.

## When something behaves unexpectedly

`reference/gotchas.md` — interactive git, the missing remote, stale and locked
worktrees, persistent bash cwd, and why `git reset --soft` cannot lose work.

## Keep this skill honest

If a step here was ambiguous, wrong, or silent on what actually happened, propose a
fix to this file in the same reply. Say what was unclear and what you changed.
