---
name: worktree
description: Run a piece of work in an isolated git worktree on its own branch, then merge it back into the branch it came from. Use when Kim asks to work in a worktree, start a branch for a feature, or finish/merge/land worktree work. Covers both ends - Start creates the worktree off whatever branch is checked out and records it as the parent; Finish rebases onto that parent, hunts git, notes/skills and implementation conflicts, reshapes the branch into a few readable commits, fast-forward merges, updates the vault, and removes the worktree while keeping the branch.
---

# worktree

Two phases. Kim invokes this skill; nothing here fires on its own.

| Kim says | Phase | Section |
| --- | --- | --- |
| "work on X in a worktree", "branch for X" | **Start** | [Start](#start) |
| "merge it back", "finish the worktree", "land this" | **Finish** | [Finish](#finish) |

## The parent branch

**The parent is whatever branch was checked out when the worktree was created.**
It is not always `master`. A worktree can branch off another worktree's branch, a
long-running feature branch, or a release branch, and the work merges back into
that same branch. Every command below writes `$PARENT`; substitute the real name.

Start records it, Finish reads it back:

```bash
git config branch.worktree-<name>.parentBranch          # read
git config branch.worktree-<name>.parentBranch <parent> # write
```

**If the config key is missing, ask Kim which branch this merges into.** Never
default to `master` — merging a branch into the wrong parent is not something a
rebase undoes cleanly.

This repo has no remote: nothing pushes, nothing fetches, `origin/*` does not exist.

## Start

1. **Note the parent.** `git branch --show-current` in the main checkout — that is
   `$PARENT`. Say it out loud in your reply.
2. **Check the main checkout is clean.** `git -C /home/kim/dev/claude_harness status --short`.
   Dirty means Kim has work in progress. Print the file list and ask whether it
   belongs on the new branch or stays on `$PARENT`. Do not stash here — this is
   Kim's live editing surface, not a merge step.
3. **Create it with the `EnterWorktree` tool**, `name` = a short kebab-case slug for
   the work (`session-end-hook`, not `fix`). It creates `.claude/worktrees/<name>/`
   on a branch called `worktree-<name>` and switches the session into it.
4. **Verify the base and record the parent** — the default `worktree.baseRef` is
   `fresh`, meaning "branch from `origin/<default>`", and this repo has no `origin`:

   ```bash
   git merge-base --is-ancestor $PARENT HEAD && echo "based on $PARENT" || echo "WRONG BASE"
   git config branch.worktree-<name>.parentBranch $PARENT
   ```

   `WRONG BASE` means the branch did not start from the current tip of `$PARENT`.
   Fix it with `git rebase $PARENT` before writing a single line, and tell Kim.
5. **Say where you are** in one line: worktree path, branch name, parent, base commit.
6. Work normally, committing as you go. **Keep each commit fast to read**: one
   concern, an imperative subject line that stands alone, and no unrelated file
   riding along. Finish reshapes the series, but it can only group what you
   separated — a single commit mixing three concerns stays mixed.

## Finish

Run every step in order, in the worktree. Stop and report at the first failure.

### 1. Commit the worktree

`git status --short` must be empty before anything else. Uncommitted work in the
worktree is yours to commit — it is the work the branch exists for.

### 2. Find the parent, and check whether it moved

```bash
git config branch.$(git branch --show-current).parentBranch   # $PARENT, or ask Kim
git merge-base $PARENT HEAD          # BASE - write this sha down, steps 4-6 need it
git log --oneline BASE..$PARENT      # what landed on the parent since the branch started
```

Record `BASE` as a literal sha in your reply. After step 3 rebases, the merge-base
becomes the tip of `$PARENT` and the original is unrecoverable without the reflog.

An empty log means `$PARENT` has not moved: skip the conflict hunt and go straight
to step 6. Say so explicitly rather than skipping silently — "`$PARENT` unchanged
since `<sha>`, no reintegration checks needed".

Non-empty is the interesting case. Steps 3 to 5 are about those commits.

### 3. Git conflicts — rebase

```bash
git rebase $PARENT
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
git log -p BASE..$PARENT -- notes/ .claude/skills/
```

Read what landed on `$PARENT` in `notes/` and `.claude/skills/`, then ask:

- Does a note or skill now state a rule this branch's code breaks, or vice versa?
- Did a feature note's **Open work** section, or a `notes/TODO.md` item, change
  meaning because of what this branch does?
- Did both sides edit the same skill from different directions — one adding a rule,
  the other rewriting the section it lives in?
- Did a note this branch links to get renamed on `$PARENT`? Wikilinks resolve by
  basename and `git` will not flag it.

Fix contradictions now, before the merge. Report each one you found in one line;
if you found none, say "checked, none".

### 5. Implementation conflicts — overlapping code only

Only when `$PARENT` and the branch both touched the same file:

```bash
comm -12 <(git diff --name-only BASE..HEAD | sort) \
         <(git diff --name-only BASE..$PARENT | sort)
```

Run it **before** step 3 if you can, or substitute the recorded `BASE` sha after.

For each file in the overlap, read the `$PARENT` side of the change and ask whether
the merged result is still correct — a caller whose signature moved, a hook whose
event contract changed, a test that now asserts the old shape. Clean merges hide
exactly this. Files outside the overlap get no semantic pass.

Then run the project's tests. If nothing in the overlap is testable, say so.

### 6. Squash into readable commits

The branch now sits on top of `$PARENT`, carrying however many commits the work
took plus any conflict fixes. Collapse that into the smallest number of commits a
reader can follow.

```bash
git reset --soft $PARENT     # all branch work becomes staged changes, nothing is lost
git commit -m "<subject>"    # once, or once per concern - see below
```

**How many commits:**

- **One** by default. A single concern, however many files, is one commit.
- **Several** when the branch is large — roughly over 400 changed lines, or it
  touches two or more unrelated concerns (a hook fix *and* a notes restructure).
  Use `git reset $PARENT` (mixed, not `--soft`) so nothing is staged, then
  `git add <paths for concern 1>` and commit, one concern at a time. A plain
  `--soft` reset leaves everything staged, so the first commit would swallow the
  lot. Cap it at five commits; more than that means the worktree was doing too much.
- Never leave a "fix typo" or "address rebase conflict" commit standing on its own.
  Those are exactly what this step folds away.

**Every commit must build and pass tests on its own.** If splitting would leave an
intermediate commit broken, keep it as one commit and say why.

Messages: imperative subject under ~70 characters, saying what changed and why.
A body only when the *why* is not obvious from the subject.

Verify before moving on:

```bash
git log --oneline $PARENT..HEAD          # the shape a reader will see
git diff $PARENT..HEAD --stat            # must match what you had before the reset
```

### 7. Merge into the parent

**Leave the worktree first.** A worktree-isolated session refuses any git command
aimed at the shared checkout — both `git ...`
and `git -C /home/kim/dev/claude_harness ...` are rejected before they run. Call
the `ExitWorktree` tool with `action: "keep"`; it returns the session to the main
checkout and leaves the worktree on disk for step 9 to remove.

`$PARENT` may hold uncommitted changes Kim made in the main checkout. Auto-stash
them, but show them first:

```bash
git checkout $PARENT        # only if the main checkout is not already on it
git status --short          # print this to Kim, always
git stash push -u -m "worktree-<name> merge-back autostash"
git merge --ff-only worktree-<name>
git stash pop
```

- `--ff-only` is deliberate: after steps 3 and 6 the branch sits on top of
  `$PARENT`, so a fast-forward must be possible. A refusal means `$PARENT` moved
  during the rebase — go back to step 2.
- A conflict on `git stash pop` is Kim's own work colliding with what just merged.
  **Stop there.** Leave the stash in place, print `git stash list` and the
  conflicted files, and hand it to Kim. Never drop a stash you did not resolve.

### 8. Vault bookkeeping

```bash
python3 .claude/skills/notes/vault.py check
```

Non-zero exit means not finished — fix, re-run. Read the warnings too; a rename on
either side leaves dead heading anchors that do not fail the exit code.

Then move each TODO item this work completed from **Features** (or **Bugs**) into
the **To test** section of `notes/TODO.md`. **Move the line byte-for-byte** rather
than rewording it on the way past — put any new link under the section heading
instead, where it is free to change. If an item came from **Bugs** and a note file
documents that bug, that note goes with it. The rules are
`notes/notes_management/Notes standards.md` → Writing rules; the `notes` skill is
how you apply them.

Step 7's merge is one of the six commands the guardrail guards, so a failing
`vault_doctor/check_notes_integrity.py` refuses it and hands you what it
reported. The check is a stub today and always passes — see
`notes/features/guardrail/Guardrail.md`.

### 9. Remove the worktree, keep the branch

```bash
git worktree remove .claude/worktrees/<name>
```

Keep `worktree-<name>` — the branch is the record of the work. Never
`git branch -d` it. If `remove` refuses, the worktree still has untracked files:
list them for Kim rather than forcing.

### 10. Report

Five lines, no more: parent branch and what merged into it, the final commit
subjects, conflicts found per kind (git / notes / implementation), TODO items
moved, worktree removed.

## Gotchas

1. **Interactive git is unavailable in this harness.** `git rebase -i` and
   `git add -p` do not run. That is why step 6 squashes with `git reset --soft`
   instead, and why splitting a commit works at file granularity only — two
   concerns tangled inside one file stay in one commit.
2. **No remote.** `origin/<anything>` does not exist, so a default `EnterWorktree`
   base of `fresh` has nothing to branch from. Step 4 of Start catches it. To stop
   it recurring, set `"worktree": {"baseRef": "head"}` in `.claude/settings.local.json`.
3. **`.claude/worktrees/` accumulates.** `git worktree list` shows stale entries
   from finished work. Any worktree whose branch is already an ancestor of its
   parent is done — offer to remove it, do not remove it unasked.
4. **A locked worktree will not remove.** `git worktree unlock <path>` first; the
   lock usually means someone marked it as still in use.
5. **Bash cwd persists between calls**, including across a `cd` into a
   subdirectory earlier in the session — a later relative path then resolves
   somewhere unexpected. Use absolute paths throughout. Inside a
   worktree-isolated session `git -C` is not an escape hatch either: it is
   refused, which is why step 7 exits the worktree instead.

Two more, worth knowing rather than acting on:

- **A branch can only be checked out in one place.** If `$PARENT` is itself checked
  out in another worktree, step 7's `git checkout` fails — run the merge from
  wherever `$PARENT` already lives, with `git -C <that path>`.
- **`git reset --soft` cannot lose work**, it only moves the branch pointer and
  leaves everything staged. If step 6 goes wrong, `git reset --hard ORIG_HEAD`
  puts the old commit series back.

## Keep this skill honest

If a step here was ambiguous, wrong, or silent on what actually happened, propose a
fix to this file in the same reply. Say what was unclear and what you changed.
