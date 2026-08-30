---
type: feature
description: The Claude Code skills this project ships in `.claude/skills/`, what each one is for, and the `SessionStart` hook that loads a skill without Kim invoking it.
feature: skills
status: active
---

# Skills

The Claude Code skills this project ships, in `.claude/skills/`, plus the
SessionStart hook that loads a plugin skill without Kim invoking it.

- `math` — answers `1 + 1` in binary. A worked example of a skill triggered by
  its description rather than invoked by name.
- `greeting` — replies `hello` to a greeting, and nothing else. It exists so
  [[Testing]] can assert that a skill the model chose for itself is logged, so
  it is kept as small as a skill can be: its description is context every
  session in this repo pays for.
- `notes` — drives this vault; `SKILL.md`, `vault.py`, and a `reference/` folder
  for writing notes and for troubleshooting. Conventions live in
  [[Notes standards]].
- `todo` — Kim-invoked, `/todo <feature> <item(s)>`. Creates the worktree from
  Kim's words before reading anything, finds the item in that feature's TODO
  file, picks a mode — implement, spike, plan or verify — does the work, moves
  or annotates the item, and stops without merging. Why it is ordered that way
  is [[The worktree comes before the lookup]].
- `worktree` — Kim-invoked, two phases. Start creates `.claude/worktrees/<name>/`
  on branch `worktree-<name>`, off whatever branch is checked out, and records that
  parent in git config; Finish rebases onto the recorded parent, checks for git,
  notes/skills and overlapping-code conflicts, squashes the branch into a single
  commit, fast-forward merges, moves the finished [[TODO]] items to
  **To test**, then removes the worktree and keeps the branch.
- `.claude/hooks/adhd-mode-session-start.py` — prints one or more skills'
  rulesets into context at session start. Each name is looked up first as a
  plugin skill (`~/.claude/plugins/cache/<name>/<name>/*/skills/<name>/SKILL.md`),
  then as a project skill (`.claude/skills/<name>/SKILL.md`). The skills to
  load are arguments; it currently runs with `i-have-adhd math`. Wired in
  `.claude/settings.local.json` alongside the [[Hook]] logger hooks — see
  [[ADHD skill on session start]] for how that wiring came about. It writes a
  `Skill Triggered` row per skill it loaded, because nothing else can see one:
  [[A loaded skill is logged by the loader]].

## Decisions
- [[What belongs in a skill and what belongs in a note]] — why no content moves
  between the two, and which duplication is deliberate
- [[One worktree, one commit]] — why the `worktree` skill squashes a branch into
  exactly one commit, and skips the squash when there already is one
- [[The worktree comes before the lookup]] — why `/todo` worktrees first and
  reads second, where its fourth `verify` mode came from, and why it never merges

## Open work
See [[skillsTODO]].
