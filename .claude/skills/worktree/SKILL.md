---
name: worktree
description: Run a piece of work in an isolated git worktree on its own branch, then merge it back into the parent branch safely. Use when Kim asks to work in a worktree, start a branch for a feature, or finish/merge/land worktree work. Covers both ends - Start creates the worktree, Finish rebases onto the parent, hunts git, notes/skills and implementation conflicts, merges, updates the vault, and removes the worktree while keeping the branch.
---

# worktree

Two phases. Kim invokes this skill; nothing here fires on its own.

| Kim says | Phase | Section |
| --- | --- | --- |
| "work on X in a worktree", "branch for X" | **Start** | [Start](#start) |
| "merge it back", "finish the worktree", "land this" | **Finish** | [Finish](#finish) |

The parent branch is **`master`**. This repo has no remote: nothing pushes, nothing
fetches, `origin/*` does not exist.

## Start

1. **Check the main checkout is clean.** `git -C /home/kim/dev/claude_harness status --short`.
   Dirty means Kim has work in progress in the main checkout. Print the file list
   and ask whether it belongs on the new branch or stays on `master`. Do not stash
   here — this is Kim's live editing surface, not a merge step.
2. **Create it with the `EnterWorktree` tool**, `name` = a short kebab-case slug for
   the work (`session-end-hook`, not `fix`). It creates
   `.claude/worktrees/<name>/` on a branch called `worktree-<name>` and switches the
   session into it.
3. **Verify the base immediately** — this repo has no `origin`, and the default
   `worktree.baseRef` is `fresh`, which means "branch from `origin/<default>`":

   ```bash
   git merge-base --is-ancestor master HEAD && echo "based on master" || echo "WRONG BASE"
   ```

   `WRONG BASE` means the branch did not start from current `master`. Fix it with
   `git rebase master` before writing a single line, and tell Kim.
4. **Say where you are** in one line: worktree path, branch name, base commit.
5. Work normally. Commit in the worktree as you go — `Finish` rebases, so a messy
   commit series is fine, but each commit message must stand alone.

## Finish

Run every step in order, in the worktree. Stop and report at the first failure.

### 1. Commit the worktree

`git status --short` must be empty before anything else. Uncommitted work in the
worktree is yours to commit — it is the work the branch exists for.

### 2. Did the parent move?

```bash
git merge-base master HEAD        # BASE - write this sha down, steps 4 and 5 need it
git log --oneline BASE..master    # what landed on master since the branch started
```

Record `BASE` as a literal sha in your reply. After step 3 rebases, the merge-base
becomes `master` itself and it is unrecoverable without the reflog.

An empty log means `master` has not moved: skip straight to step 6, no conflict
hunting needed. Say so explicitly rather than silently skipping — "master unchanged
since <sha>, no reintegration checks needed".

Non-empty is the interesting case. Everything below is about those commits.

### 3. Git conflicts — rebase

```bash
git rebase master
```

Resolve conflicts commit by commit. Never `git checkout --ours/--theirs` wholesale
on a file you have not read: this repo's conflicts are usually two real edits to
the same note or hook, both of which must survive. `git rebase --abort` and ask
Kim if a resolution needs a judgement call about the project rather than the code.

### 4. Contextual conflicts — notes and skills, always

Run this whenever step 2 was non-empty, even if the rebase was clean and even if
the branch touched no notes. Prose merges without conflicting and contradicts
anyway.

```bash
git log -p BASE..master -- notes/ .claude/skills/
```

Read what landed on `master` in `notes/` and `.claude/skills/`, then ask:

- Does a note or skill now state a rule this branch's code breaks, or vice versa?
- Did a feature note's **Open work** section, or a `notes/TODO.md` item, change meaning
  because of what this branch does?
- Did both sides edit the same skill from different directions — one adding a rule,
  the other rewriting the section it lives in?
- Did a note this branch links to get renamed on `master`? Wikilinks resolve by
  basename and `git` will not flag it.

Fix contradictions in this commit, before the merge. Report each one you found in
one line; if you found none, say "checked, none".

### 5. Implementation conflicts — overlapping code only

Only when `master` and the branch both touched the same file:

```bash
comm -12 <(git diff --name-only BASE..HEAD | sort) \
         <(git diff --name-only BASE..master | sort)
```

Run it **before** step 3 if you can, or substitute the recorded `BASE` sha after.

For each file in the overlap, read `master`'s version of the change and ask whether
the merged result is still correct — a caller whose signature moved, a hook whose
event contract changed, a test that now asserts the old shape. Clean merges hide
exactly this. Files outside the overlap get no semantic pass.

Then run the project's tests. If nothing in the overlap is testable, say so.

### 6. Merge into master

`master` may hold uncommitted changes Kim made in the main checkout. Auto-stash
them, but show them first:

```bash
cd /home/kim/dev/claude_harness
git status --short          # print this to Kim, always
git stash push -u -m "worktree-<name> merge-back autostash"
git merge --ff-only worktree-<name>
git stash pop
```

- `--ff-only` is deliberate: after step 3 the branch sits on top of `master`, so a
  fast-forward must be possible. A refusal means `master` moved during the rebase —
  go back to step 2.
- A conflict on `git stash pop` is Kim's own work colliding with what just merged.
  **Stop there.** Leave the stash in place, print `git stash list` and the conflicted
  files, and hand it to Kim. Never drop a stash you did not resolve.

### 7. Vault bookkeeping

```bash
python3 .claude/skills/notes/vault.py check
```

Non-zero exit means not finished — fix, re-run. Read the warnings too; a rename on
either side leaves dead heading anchors that do not fail the exit code.

Then move each TODO item this work completed from **Features** (or **Bugs**) into
the **To test** section of `notes/TODO.md`. **Move the line byte-for-byte** — do not
append a `[[Feature]]` link or reword it while moving. The guardrail matches item
text verbatim against the session-start snapshot, so an edited line reads as a
removal and the `Stop` hook refuses to end the turn. Never delete a
TODO item or a note — the guardrail hook will refuse to let the turn end, and
removing an item is Kim's call. See the `notes` skill for the full rules.

### 8. Remove the worktree, keep the branch

```bash
git worktree remove .claude/worktrees/<name>
```

Keep `worktree-<name>` — the branch is the record of the work. Never
`git branch -d` it. If `remove` refuses, the worktree still has untracked files:
list them for Kim rather than forcing.

### 9. Report

Five lines, no more: branch merged, commits landed, conflicts found per kind
(git / notes / implementation), TODO items moved, worktree removed.

## Gotchas

1. **No remote.** `origin/master` does not exist, so a default `EnterWorktree` base
   of `fresh` has nothing to branch from. Step 3 of Start catches it. To stop it
   recurring, set `"worktree": {"baseRef": "head"}` in `.claude/settings.local.json`.
2. **`.claude/worktrees/` accumulates.** `git worktree list` currently shows stale
   entries from finished work. Any worktree whose branch is already an ancestor of
   `master` is done — offer to remove it, do not remove it unasked.
3. **A locked worktree will not remove.** `git worktree unlock <path>` first; the
   lock usually means someone marked it as still in use.
4. **Bash cwd persists between calls.** Step 6 changes directory to the main
   checkout and stays there. Use absolute paths, or `git -C`, for anything after it.
5. **The main checkout stays on `master`.** Never `git checkout` a worktree branch
   in the main checkout — git refuses, and the error is confusing mid-merge.

## Keep this skill honest

If a step here was ambiguous, wrong, or silent on what actually happened, propose a
fix to this file in the same reply. Say what was unclear and what you changed.
