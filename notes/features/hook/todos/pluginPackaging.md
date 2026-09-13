---
type: todo
description: The plan to make this repo a Claude Code plugin with a private GitHub marketplace — `.claude-plugin/plugin.json` and `marketplace.json`, a `hooks/hooks.json` replacing the twelve hand-written hooks in `~/.claude/settings.json`, the notes, crud-todo, todo and worktree skills moved to `skills/`, and a `data_dir` userConfig option keeping `panel/db/panel.db` in the checkout. Open it before packaging, installing or publishing the plugin.
feature: hook
status: open
kind: feature
---

# Make the repo a Claude Code plugin

Planned 13 Sep 2026, not started. The panel's twelve hook registrations are
hand-written in `~/.claude/settings.json`, outside version control —
[[hooksAreUserWide]] says why they are machine-wide and name the script
absolutely. The vault skills exist only inside this repo, and the repo has no
remote. The goal is one private GitHub repo that is both a marketplace and a
single plugin, so hooks and skills are versioned with the code and install on
any machine.

## Decided with Kim

- **Audience** — a private GitHub repo, existing history pushed as-is.
- **Contents** — the panel hooks plus the `notes`, `crud-todo`, `todo` and
  `worktree` skills, invoked as `claude-harness:<skill>`. `greeting`, `unslop`
  and the skill loader hook stay project-only; [[skills]] says what each is for.
- **This machine** — loads the checkout in place: a symlink in `~/.claude/skills/`
  makes it `claude-harness@skills-dir` in every session.
- **Database** — stays at `panel/db/panel.db` in the checkout. An installed copy
  runs from a cache replaced on every update, so it is pointed back at the
  checkout through a `data_dir` option.

## What Claude Code 2.1.270 offers

Checked against the binary and `claude plugin --help` on 13 Sep 2026.

- `--plugin-dir <path>` loads a plugin in place for one session. A plugin under
  `~/.claude/skills/<name>/` auto-loads as `<name>@skills-dir`, hooks included
  (`claude plugin init --with hooks`).
- `userConfig` options take `type` (`string`, `number`, `boolean`, `directory`,
  `file`), `title`, `description`, `required`, `default` and `sensitive`. A hook
  sees each as `CLAUDE_PLUGIN_OPTION_<KEY>`, key uppercased. A shell-form hook
  command naming `${user_config.KEY}` is refused.
- Hooks get `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA`
  (`~/.claude/plugins/data/<id>/`, deleted on uninstall unless `--keep-data`).
  Skill text expands `${CLAUDE_SKILL_DIR}`.
- A manifest without `version` versions by git SHA, as skill-creator does.
- `claude plugin validate --strict` checks a plugin; `claude plugin details`
  prints its always-on token cost. `gh` is not installed on this machine.

## Target layout

```text
.claude-plugin/plugin.json        name claude-harness, no version, userConfig.data_dir
.claude-plugin/marketplace.json   name claude-harness, one plugin, source "./"
hooks/hooks.json                  the twelve registrations, via ${CLAUDE_PLUGIN_ROOT}
skills/{notes,crud-todo,todo,worktree}/   moved from .claude/skills/
README.md                         load in place or install, data_dir, run the panel, tests
```

Work on a plain branch off `v2_temp` in the main checkout, not a worktree: the
`worktree` skill is one of the things being moved.

## 1. Manifests and hooks — 30 min

- `plugin.json` — `name`, `description`, `author`, `repository`, and
  `userConfig.data_dir` as a `directory` titled "Panel data directory", described
  as holding `db/panel.db` and `lineage/` and left empty when the checkout loads
  in place. The default `skills/` and `hooks/hooks.json` load without being listed.
- `marketplace.json` — the shape the i-have-adhd and mattpocock-skills repos use:
  `$schema`, `name`, `owner`, and one plugin whose `source` is `./`.
- `hooks/hooks.json` — exactly today's events and per-tool matchers, one entry
  per tool so matching cannot drift, each running
  `python3 "${CLAUDE_PLUGIN_ROOT}/panel/hook/claude_hook.py"` with timeout 10.
  `claude_hook.py` already finds its repo root from `__file__`.

## 2. Database follows `data_dir` — 30 min

- `panel/config.py` — `CLAUDE_HARNESS_LOGS_ROOT`, then
  `$CLAUDE_PLUGIN_OPTION_DATA_DIR/db`, then the package-relative `db`; lineage
  the same way. An empty option counts as unset.
- `panel/config_test.py` — option set, env beats option, empty option. The
  existing no-env tests also clear the option.

## 3. Move the four skills — 1.5 h

1. `git mv` them from `.claude/skills/` to `skills/`.
2. `vault.py` climbs three directories from `__file__` to find `notes/`, which
   breaks after the move and would read the plugin's vault from other projects.
   Resolve it from `git rev-parse --show-toplevel` of the working directory
   instead; `VAULT_DIR` still wins, and a worktree still reads its own `notes/`.
3. Every `python3 .claude/skills/notes/vault.py` in skill text becomes
   `python3 "${CLAUDE_PLUGIN_ROOT}/skills/notes/vault.py"`.
4. The hard-coded `/home/kim/dev/claude_harness` in the `worktree` and `todo`
   skills becomes "the first path `git worktree list` prints".
5. The "no remote" lines in `worktree` (`SKILL.md`, `reference/gotchas.md`) and
   `todo` are rewritten, and `.claude/settings.json` gains
   `"worktree": {"baseRef": "head"}` so a worktree branches from local HEAD
   rather than `origin/main`.
6. Every `/notes`, `/todo`, `/worktree`, `/crud-todo` and `skill: crud-todo`
   mention — skills, `CLAUDE.md`, notes — takes the `claude-harness:` form, and
   the `vault.py check` allow rule in `.claude/settings.local.json` follows.

## 4. The panel still logs a typed plugin skill — 30 min

`panel/hook/skill_command.py` looks in three places — [[slashCommandIsSkill]] is why a typed slash command counts as a skill only when a `SKILL.md` is on disk.
A skills-dir plugin keeps its skills at
`~/.claude/skills/<plugin>/skills/<skill>/SKILL.md`, so a typed
`/claude-harness:notes` logs nothing until that glob is added, with a found and
a not-found test in `skill_command_test.py`.

## 5. Vault — 45 min

- A new ADR saying the repo is the plugin; [[hooksAreUserWide]] goes to
  `status: dropped`, pointing at it.
- [[hook]] — the feature's entry note: its wiring paragraph, and its registered
  list, which names `SessionEnd` and `PermissionRequest` though nothing registers them.
- [[slashCommandIsSkill]] — four locations, and its stale `logger/hook/` path.
- [[skills]], [[projectOverview]] (where things are, run it) and [[dataTypes]]
  (skill paths and a `CLAUDE_PLUGIN_OPTION_DATA_DIR` row), plus every
  `.claude/skills` or `vault.py` path in the other notes that name one.
- A manual-test item in [[TODO]]'s To test section: install from GitHub on a second machine.

## 6. Switch this machine over — 15 min, one restart

1. Merge the branch into `v2_temp`.
2. Back up `~/.claude/settings.json`, then delete its whole `"hooks"` block. It
   holds only the panel's entries, and those beside the plugin would write two
   rows per event.
3. `ln -s /home/kim/dev/claude_harness ~/.claude/skills/claude-harness`
4. Restart Claude Code. Asked for `data_dir`, leave it empty or give
   `/home/kim/dev/claude_harness/panel`.

If the symlink is not picked up, install instead with
`claude plugin marketplace add /home/kim/dev/claude_harness` and
`claude plugin install claude-harness@claude-harness --config data_dir=/home/kim/dev/claude_harness/panel`.

## 7. Private GitHub — 10 min, Kim pushes

1. Create an empty private `claude_harness` repo on github.com.
2. `git remote add origin git@github.com:<user>/claude_harness.git`
3. `git push -u origin v2_temp:main` — the `worktree-*` branches stay local.
4. Put the user name into `plugin.json`'s `repository` and the README; commit
   and push.

Another machine then runs `/plugin marketplace add <user>/claude_harness` and
`/plugin install claude-harness@claude-harness`, and sets `data_dir`. A private
repo needs git credentials there, and background auto-update needs
`GITHUB_TOKEN`.

## Verification

1. `claude plugin validate /home/kim/dev/claude_harness --strict` passes.
2. `python3 -m pytest panel -q` is green; `vault.py check` exits 0.
3. After the restart, `claude plugin details claude-harness@skills-dir` lists
   four skills and the hooks. Expect about 400 always-on tokens: the four skill
   descriptions now load in every session on the machine, not only this repo's.
4. With `python3 panel/panel.py` running, a new session under `/tmp` that reads
   one file writes exactly one `file_reads` row and one events row per hook.
5. A typed `/claude-harness:notes` writes a skill row and its `vault.py map`
   runs. If `${CLAUDE_PLUGIN_ROOT}` is not expanded in skill text, use
   `${CLAUDE_SKILL_DIR}` instead.

About 4–5 hours in all, most of it steps 3 and 5.
