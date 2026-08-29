---
type: decision
description: Why the `todo` skill creates its worktree from Kim's invocation text before reading a single file, why it added a fourth `verify` mode alongside implement, spike and plan, and why it stops short of merging.
feature: skills
status: active
audience: claude
---

# The worktree comes before the lookup

Three decisions behind the `todo` skill, which works an open item from a
feature's TODO file. The skill itself says what to do; this says why.

## The worktree is created before anything is read

Kim's rule, stated when the skill was specified: start the worktree
*immediately*, before reading any files, then look for the item, then work.

The obvious ordering is the other one — find the item, understand it, name the
branch after what it turns out to be. It was rejected for two reasons:

- **The lookup belongs on the branch that holds its result.** `vault.py`
  resolves the vault from its own location, so a lookup run in the main
  checkout reads a `notes/` the branch may not have. Every read the skill
  makes after phase 1 is of the tree it is about to edit.
- **It removes a judgement call rather than answering it.** "Is this item big
  enough to deserve a worktree?" has no good answer and had to be re-decided on
  every invocation. Making it unconditional costs one cheap worktree and buys a
  skill with one less branch in it.

What it costs is the branch name. A name can only come from Kim's words, so the
skill derives a slug from the argument text and asks Kim when fewer than two
content words survive. Asking is not reading, so the question is free at that
point; running `vault.py` to work out what Kim meant is exactly the read the
ordering exists to prevent.

## `verify` is a fourth mode, and the tag picks it

Kim named three modes — implement, spike, plan. A fourth was needed because the
vault already distinguishes work that is *done but unconfirmed*: the
`[manual-test]`, `[automated-test]` and `[manual-and-automated-test]` tags mark
an item awaiting confirmation, not implementation. Re-implementing one is the
worst outcome the skill can produce, so it gets its own row.

The signal is the **tag, never the section**. `architectureTODO.md` holds
`[feat]` items filed under `## To test`; keying on the heading would send the
skill to verify work nobody has built.

## It hands the branch back unmerged

`todo` runs the `worktree` skill's Start and stops before its Finish. Finish
rebases, squashes and fast-forward merges into the parent, and the `worktree`
skill is explicit that Kim invokes it. A skill that both starts and lands work
would merge on Kim's behalf every time an item was picked up.

One invocation is one worktree, one branch and one commit however many items it
names — [[One worktree, one commit]]. Items that do not belong in one commit
are two invocations.

Part of [[Skills]].
