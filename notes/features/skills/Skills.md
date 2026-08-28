---
type: feature
feature: skills
status: active
---

# Skills

The Claude Code skills this project ships, in `.claude/skills/`, plus the
SessionStart hook that loads a plugin skill without Kim invoking it.

- `hello` — greets and asks about the agenda.
- `notes` — drives this vault; `SKILL.md` plus `vault.py`. Conventions live in
  [[Notes standards]].
- `worktree` — Kim-invoked, two phases. Start creates `.claude/worktrees/<name>/`
  on branch `worktree-<name>`; Finish rebases onto `master`, checks for git,
  notes/skills and overlapping-code conflicts, fast-forward merges, moves the
  finished [[TODO]] items to **To test**, then removes the worktree and keeps the
  branch.
- `.claude/hooks/adhd-mode-session-start.sh` — prints the i-have-adhd plugin's
  ruleset into context at session start. Wired in `.claude/settings.local.json`
  alongside the [[Hook]] logger hooks.

## Open work
- [[ADHD skill on session start]] — bug; the ruleset should load every session
  without a manual `/i-have-adhd`

See [[TODO]] for everything currently open.
