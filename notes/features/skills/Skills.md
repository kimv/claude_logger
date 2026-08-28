---
type: feature
feature: skills
status: active
---

# Skills

The Claude Code skills this project ships, in `.claude/skills/`, plus the
SessionStart hook that loads a plugin skill without Kim invoking it.

- `math` — answers `1 + 1` in binary. A worked example of a skill triggered by
  its description rather than invoked by name.
- `notes` — drives this vault; `SKILL.md` plus `vault.py`. Conventions live in
  [[Notes standards]].
- `worktree` — Kim-invoked, two phases. Start creates `.claude/worktrees/<name>/`
  on branch `worktree-<name>`, off whatever branch is checked out, and records that
  parent in git config; Finish rebases onto the recorded parent, checks for git,
  notes/skills and overlapping-code conflicts, squashes the branch into one to five
  readable commits, fast-forward merges, moves the finished [[TODO]] items to
  **To test**, then removes the worktree and keeps the branch.
- `.claude/hooks/adhd-mode-session-start.py` — prints a plugin skill's ruleset
  into context at session start. The skills to load are arguments, so more than
  one can be named; it currently runs with `i-have-adhd`. Wired in
  `.claude/settings.local.json` alongside the [[Hook]] logger hooks. The `.sh`
  beside it is the superseded first version and nothing calls it.

## Decisions
- [[What belongs in a skill and what belongs in a note]] — why no content moves
  between the two, and which duplication is deliberate

## Open work
- [[ADHD skill on session start]] — bug; the ruleset should load every session
  without a manual `/i-have-adhd`

See [[TODO]] for everything currently open.
