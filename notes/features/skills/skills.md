---
type: feature
description: The Claude Code skills this project ships in `.claude/skills/`, what each one is for, and the `SessionStart` hook that loads a skill without Kim invoking it.
feature: skills
status: active
---

# Skills

The Claude Code skills this project ships, in `.claude/skills/`, plus the
SessionStart hook that loads a plugin skill without Kim invoking it.

- `greeting` — replies `hello` to a greeting, and nothing else. It exists so
  [[testing]] can assert that a skill the model chose for itself is logged, so
  it is kept as small as a skill can be: its description is context every
  session in this repo pays for.
- `notes` — drives this vault; `SKILL.md`, `vault.py`, and a `reference/` folder
  for writing notes and for troubleshooting. Conventions live in
  [[notesStandards]].
- `crud-todo` — `/crud-todo [create|refine|delete]`, and the one skill here the
  `notes` skill routes to rather than Kim invoking it. Maps a vault change onto
  the rules that already state it: which file a new item goes in, when it earns
  a `todos/` note, what refining a `[needs-refinement]` or `[spike]` item
  produces, and what has to be unlinked before anything is deleted. It states no
  convention of its own — [[notesStandards]] holds all of them.
- `todo` — Kim-invoked, `/todo <feature> <item(s)>`. Creates the worktree from
  Kim's words before reading anything, finds the item in that feature's TODO
  file, picks a mode — implement, spike, plan or verify — does the work, moves
  or annotates the item, and stops without merging. Why it is ordered that way
  is [[worktreeBeforeLookup]].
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
  load are arguments; it currently runs with `i-have-adhd`. Wired in
  `.claude/settings.json` alongside the [[hook]] logger hooks — see
  [[adhdOnSessionStart]] for how that wiring came about. It writes a
  `Skill Triggered` row per skill it loaded, because nothing else can see one:
  [[loaderLogsSkill]].

## Decisions
- [[skillVsNote]] — why no content moves
  between the two, and which duplication is deliberate
- [[oneWorktreeOneCommit]] — why the `worktree` skill squashes a branch into
  exactly one commit, and skips the squash when there already is one
- [[skillCannotCallHidden]] — why `crud-todo` ships without
  `disable-model-invocation`, and why `/grill-with-docs` has to be typed by hand
- [[worktreeBeforeLookup]] — why `/todo` worktrees first and
  reads second, where its fourth `verify` mode came from, and why it never merges

## Open work
See [[skillsTODO]].
