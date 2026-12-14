---
type: feature
description: The Claude Code skills this project ships — the ones in `.claude/skills/` that drive this repo, and `skills/setup/`, the one the `claude-panel` plugin carries to a coworker's machine — what each one is for, and the `SessionStart` hook that loads a skill without Kim invoking it.
feature: skills
status: active
---

# Skills

The Claude Code skills this project ships, in `.claude/skills/`, plus the
SessionStart hook that loads a plugin skill without Kim invoking it.

- `greeting` — replies `hello` to a greeting, and nothing else. It exists so a
  skill the model chose for itself can be seen arriving as a row, so it is kept
  as small as a skill can be: its description is context every session in this
  repo pays for.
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
- `orchestrator` — `/orchestrator <tasks>`, or Kim saying "orchestrate". One
  subagent per task, each in its own worktree off the checked-out branch; the
  session itself settles open questions, writes the briefs, re-checks every
  report and, only on Kim's word, merges the branches one at a time through
  `worktree`'s Finish. `todo` is the skill for one item or one commit.
- `release` — `/release`, on `main` with no worktree. `cut_release.py` raises
  the last number of the version in `.claude-plugin/plugin.json`, commits that
  file alone, pushes, updates this machine's installed plugin and prints the
  commits since the last release. A rerun after a failed push or update
  finishes the release already committed rather than raising the version
  again. It carries `disable-model-invocation`, because a push leaves the
  machine and is Kim's to start; [[skillCannotCallHidden]] says what the flag
  costs. Why a code change needs a release at all is [[pluginRegistersHooks]].
- `.claude/hooks/skill-loader.py` — prints one or more skills' rulesets into
  every agent's context: the main thread's at `SessionStart`, each subagent's at
  `SubagentStart`. Each name is looked up first as a
  plugin skill (`~/.claude/plugins/cache/<name>/<name>/*/skills/<name>/SKILL.md`),
  then as a project skill (`.claude/skills/<name>/SKILL.md`). The skills to
  load are arguments, and it is wired by a `SessionStart` and a `SubagentStart`
  entry in `.claude/settings.json`, both loading `notes`. It writes a
  `Skill Triggered` row per skill it loaded, because nothing else can see one:
  [[loaderLogsSkill]].

One skill lives outside `.claude/skills/`, in `skills/` at the repo root, which
is where a plugin's skills go — [[pluginRegistersHooks]] says why the ones
above are not there too:

- `setup` — `/claude-panel:setup`, typed once after the plugin is installed and
  invocable by nobody else. It runs `panel/setup/set_up.py`, which registers
  the status line and links the `claude-panel` command, and asks only when
  another status line is already registered — [[setupKeepsStatusLine]].

## Decisions
- [[skillVsNote]] — why no content moves
  between the two, and which duplication is deliberate
- [[oneWorktreeOneCommit]] — why the `worktree` skill squashes a branch into
  exactly one commit, and skips the squash when there already is one
- [[skillCannotCallHidden]] — why `crud-todo` ships without
  `disable-model-invocation`
- [[worktreeBeforeLookup]] — why `/todo` worktrees first and
  reads second, where its fourth `verify` mode came from, and why it never merges

## Open work
See [[skillsTODO]].
