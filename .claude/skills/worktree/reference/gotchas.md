# Worktree gotchas

Read on a surprise or a refused command, not as a matter of course.

1. **Interactive git is unavailable in this harness.** `git rebase -i` and
   `git add -p` do not run. That is why Finish step 6 squashes with
   `git reset --soft` rather than an interactive rebase.
2. **The remote trails.** A default `EnterWorktree` base of `fresh` branches from
   `origin/<default-branch>`, which lacks every unpushed commit and is the wrong
   branch when the parent is not the default. Step 4 of Start catches it. To stop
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
   refused, which is why Finish step 7 exits the worktree instead.

Two more, worth knowing rather than acting on:

- **A branch can only be checked out in one place.** If `$PARENT` is itself checked
  out in another worktree, Finish step 7's `git checkout` fails — run the merge from
  wherever `$PARENT` already lives, with `git -C <that path>`.
- **`git reset --soft` cannot lose work**, it only moves the branch pointer and
  leaves everything staged. If step 6 goes wrong, `git reset --hard ORIG_HEAD`
  puts the old commit series back.
