# Finish — the detail behind each step

Read this before running Finish. `SKILL.md` carries the step list and the
commands; this file carries the judgement each step needs.

## 2. Find the parent, and check whether it moved

Record `BASE` as a literal sha in your reply. After step 3 rebases, the
merge-base becomes the tip of `$PARENT` and the original is unrecoverable
without the reflog.

An empty `git log BASE..$PARENT` means `$PARENT` has not moved: skip the
conflict hunt and go straight to step 6. Say so explicitly rather than skipping
silently — "`$PARENT` unchanged since `<sha>`, no reintegration checks needed".

Non-empty is the interesting case. Steps 3 to 5 are about those commits.

## 3. Git conflicts — rebase

Resolve conflicts commit by commit. Never `git checkout --ours/--theirs`
wholesale on a file you have not read: this repo's conflicts are usually two
real edits to the same note or hook, both of which must survive. `git rebase
--abort` and ask Kim if a resolution needs a judgement call about the project
rather than the code.

## 4. Contextual conflicts — notes and skills, always

Run this whenever step 2 was non-empty, even if the rebase was clean and even if
the branch touched no notes. Prose merges without conflicting and contradicts
anyway.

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

## 5. Implementation conflicts — overlapping code only

Run the `comm -12` overlap command **before** step 3 if you can, or substitute
the recorded `BASE` sha after.

For each file in the overlap, read the `$PARENT` side of the change and ask
whether the merged result is still correct — a caller whose signature moved, a
hook whose event contract changed, a test that now asserts the old shape. Clean
merges hide exactly this. Files outside the overlap get no semantic pass.

Then run the project's tests. If nothing in the overlap is testable, say so.

## 6. Squash into one commit

The branch merges as **exactly one commit** — whatever its size, however many
concerns it touched. The reasoning is in
`notes/features/skills/adrs/oneWorktreeOneCommit.md`.

**Already exactly one commit** — nothing to squash. Read its message anyway: a
subject written before step 3's conflict fixes often no longer describes what
the branch ends up doing. `git commit --amend` if it doesn't, then go to step 7.

**Two or more** — collapse them with `git reset --soft $PARENT` then a fresh
commit. Nothing is lost; the reset only moves the branch pointer and leaves
everything staged. Never leave a "fix typo" or "address rebase conflict" commit
standing on its own. Folding those away is what this step is for.

Message: imperative subject under ~70 characters, saying what changed and why. A
body only when the *why* is not obvious from the subject — a branch that spans
two concerns needs one, because the subject can only name the larger.

Verify `git log --oneline $PARENT..HEAD` shows exactly one commit and
`git diff $PARENT..HEAD --stat` matches what you had before the reset.

## 7. Merge into the parent

**Leave the worktree first.** A worktree-isolated session refuses any git command
aimed at the shared checkout — both `git ...` and
`git -C /home/kim/dev/claude_harness ...` are rejected before they run. Call the
`ExitWorktree` tool with `action: "keep"`; it returns the session to the main
checkout and leaves the worktree on disk for step 9 to remove.

`$PARENT` may hold uncommitted changes Kim made in the main checkout. Report
`git status --short` to Kim first, always — a clean tree prints nothing, so say
"clean" in words rather than showing an empty block, which reads as a command
that failed. Then decide whether the changes are in the way, rather than
stashing on reflex:

```bash
git diff --name-only $PARENT worktree-<name>   # against the dirty list above
```

**No overlap — merge without stashing.** A fast-forward only writes the files
the branch changed, so uncommitted work in other files cannot collide with it
and cannot make `--ff-only` refuse. Stashing anyway costs nothing in the happy
case and something in the unhappy one: this repo normally has several worktrees
checked out at once, all sharing the single stash stack of the same repository,
so an entry pushed here can be popped by whichever session gets there first.
Say in your report that you skipped the stash and why.

**Overlap — stash, and never blind.** Push with a tag unique to this merge,
restore by sha rather than by position, and drop only the entry you pushed:

```bash
git stash push -u -m "worktree-<name> merge-back autostash"
git stash list --format='%H %gd %gs'        # find the sha for that tag
git merge --ff-only worktree-<name>
git stash apply <sha>                       # not `pop` - keeps it on failure
git stash drop <the stash@{n} that tag sits at now>
```

`apply` then `drop` rather than `pop` because the two stash indices shift under
any concurrent session, and because a failed `pop` can still consume the entry.

- `--ff-only` is deliberate: after steps 3 and 6 the branch sits on top of
  `$PARENT`, so a fast-forward must be possible. A refusal means `$PARENT` moved
  during the rebase — go back to step 2. It does **not** mean the dirty files
  are at fault; a fast-forward ignores them.
- A conflict on `git stash apply` is Kim's own work colliding with what just
  merged. **Stop there.** Leave the stash in place, print `git stash list` and
  the conflicted files, and hand it to Kim. Never drop a stash you did not
  resolve.

## 8. Vault bookkeeping

A non-zero `vault.py check` means not finished — fix, re-run. Read the warnings
too; a rename on either side leaves dead heading anchors that do not fail the
exit code.

Then move each TODO item this work completed from **Features** (or **Bugs**) into
the **To test** section of `notes/TODO.md`. **Move the line byte-for-byte** rather
than rewording it on the way past — put any new link under the section heading
instead, where it is free to change. If an item came from **Bugs** and a note file
documents that bug, that note goes with it. The rules are
`notes/notesManagement/notesStandards.md` → Writing rules; the `notes` skill is
how you apply them.

Step 7's merge is one of the six commands the guardrail guards, so a failing
`vault_doctor/check_notes_integrity.py` refuses it and hands you what it
reported. It enforces four rules: a TODO note in every feature
folder, frontmatter on every note, every wikilink resolving, and the filename
and vocabulary standards. See `notes/features/guardrail/guardrail.md`.

## 9. Remove the worktree, keep the branch

Keep `worktree-<name>` — the branch is the record of the work. Never
`git branch -d` it. If `remove` refuses, the worktree still has untracked files:
list them for Kim rather than forcing.
