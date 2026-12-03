---
name: orchestrator
description: Orchestrate several pieces of work at once, one subagent per task, each in its own git worktree, then check every branch and merge them back when Kim says so. Use when Kim says "orchestrate", asks for one agent per task or item, or hands over several TODO items to be built in parallel. One item, or several that belong in one commit, is the todo skill.
argument-hint: "[items, a TODO section, or the commits that filed them]"
---

# orchestrator

`/orchestrator <tasks>`. This session plans, briefs, checks and merges; the
subagents write the code. Kim is told the state, `n of m done`, at every turn end.

## 1. Settle the tasks

1. Pin each task to its real line. "The new items" of a commit is
   `git show <sha> -- notes/`; a feature or section is
   `python3 .claude/skills/notes/vault.py todo --feature <slug> --open`. Open the
   note each one links to.
2. **An item that needs another unbuilt one takes it along**: one agent builds
   both, and Kim is told. Two tasks that rewrite the same code are one task.
3. **Open questions**, from `[needs-refinement]` or the note's own text. Decide the
   ones with an obvious answer and say so. Ask Kim the rest in one
   `AskUserQuestion`, with a preview when the answer is how something looks.
   Launch the tasks that are not waiting on an answer first.

## 2. One worktree per task

Create them here, off the checked-out branch, which is `$PARENT`. An agent's own
`isolation: "worktree"` names the branch after the agent and records no parent.

```bash
M=/home/kim/dev/claude_harness
git -C $M status --short     # dirty → worktree skill, Start step 2
git -C $M config branch.worktree-<slug>.parentBranch $PARENT
git -C $M worktree add -b worktree-<slug> $M/.claude/worktrees/<slug> $PARENT
```

**Never `cd` into one.** The `cd` moves this session there, and a session cannot
remove the worktree it stands in. Use `git -C`, absolute paths, or a subshell:
`(cd "$WT" && python3 -m pytest panel -q)`. Run the tests once now: that count is
the baseline the briefs quote.

## 3. Brief and launch

All unblocked agents in one message, `general-purpose`. An agent knows only its
brief, so each one carries:

- the item quoted word for word, and Kim's answers to its open questions
- the worktree's absolute path and branch: edit nowhere else, no `EnterWorktree`
- what to read: `CLAUDE.md`, `notes/codeStandards.md`, the item's note, and the
  `todo` skill's phases 4 and 5, which are how it tests, moves the item and
  hands off
- what done means, as behaviour somebody could watch
- claims in the note that look stale or unproven, to check rather than trust
- what the other agents are changing, so it stays out of those files
- run it for real against a throwaway database: the live one is shared by every
  project on this machine
- commit with the session's attribution lines, then stop: no merge, rebase, push
- report the sha, choices made, exact test and `check` output, what it saw when
  running it, and everything not done or not verified

## 4. Check each report

A report is a claim. In that worktree, re-run the tests and `vault.py check`, see
that `git status --short` is empty, and read the code diff. Something missing goes
back to the same agent with `SendMessage`. Then give Kim the result in a few lines.

**Without Kim's word to merge, stop here** with every branch committed and unmerged.

## 5. Merge, when Kim says so

The `worktree` skill's Finish, once per branch, with these differences:

1. Order: the branch that changes no schema or shared contract first.
2. **Before merging anything the live panel runs from, tell Kim what breaks and
   wait.** The status line runs from the main checkout and the hooks from the
   installed plugin, so raising `schema_version.py` splits them across two
   databases until a release.
3. Rebase each next branch onto the moved `$PARENT`, keeping both sides of every
   conflict. Then use the merged features **together** for real: each agent only
   ever saw its own.
4. This session is in no `EnterWorktree` worktree, so skip `ExitWorktree` and merge
   with `git -C $M merge --ff-only worktree-<slug>`.
5. Delete scratch copies of the live database the agents left behind.

Report: what now works per commit, conflicts and how they were settled, what is
left for Kim, and one next action first.
