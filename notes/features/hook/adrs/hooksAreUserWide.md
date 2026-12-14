---
type: decision
description: Why a checkout run in place registers the panel's hook commands in `~/.claude/settings.json` with an absolute path to `claude_hook.py` instead of in the project's `.claude/settings.json` behind `git rev-parse --show-toplevel`, and what that costs a worktree. An installed plugin registers them through `hooks/hooks.json` instead.
feature: hook
status: active
---

# The panel's hooks are registered machine-wide

Every command that runs `panel/hook/claude_hook.py` lives in
`~/.claude/settings.json`, outside this repo, and names the script outright:

```
python3 "/home/kim/dev/claude_harness/panel/hook/claude_hook.py"
```

The point is that every Claude session on the machine feeds the panel, not only
the ones started inside this repo.

This is how a checkout run in place is wired — the machine the panel is
developed on. An installed copy registers the same hooks through the plugin,
and one machine never carries both: [[pluginRegistersHooks]].

## The path cannot be computed

The commands used to build their path from the repo root
(`$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel)`), because
`CLAUDE_PROJECT_DIR` is the directory the session started in rather than the
root — a session started in `notes/` resolved it there and logged nothing.

That prefix is exactly what a machine-wide registration cannot keep. It resolves
against whichever project is calling, so in any other repo it names a
`panel/hook/claude_hook.py` that does not exist, and outside a git repo the
substitution is empty and the command becomes `python3 "/panel/hook/claude_hook.py"`.
An absolute path answers the original bug too: it is right from any directory,
which is all the prefix was ever for.

## Only one copy may be registered

Hook entries merge across user, project and local settings, and identical
handlers are deduplicated by their command string. A project copy carrying the
old `git rev-parse` command is therefore a *different* handler, and both would
fire — two rows per event. The project registers no panel hook at all.

The skill loader is the one hook the project's own `.claude/settings.json` may
register: it is project-scoped by design ([[loaderLogsSkill]]) and keeps the
repo-root prefix, on `SessionStart` and `SubagentStart`. It is the only script
registered there.

## A worktree no longer has its own database

The prefix also meant that a session started inside a worktree ran that
worktree's hook and wrote that worktree's `panel/db/panel.db`. An absolute path
ends that: every session on the machine writes the main checkout's database.
That is the intended shape — one panel, one database — but it is a reversal.
What tells a worktree's rows from any other session's is their `project` column
— [[projectAboveSession]].

No configuration follows. `panel/config.py` resolves its default `db` and
`lineage` directories against the package directory of a checkout that keeps a
`panel/db` ([[perUserDataFolder]]) rather than the caller's cwd, so the roots
were never a function of where the session started.

Part of [[hook]].
