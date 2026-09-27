---
type: todo
description: What is left before a coworker can run the panel from the `claude-panel` plugin installed from `kimv/claude_logger` — a data folder that outlives an update, a `setup` skill for the status line and the `claude-panel` command, a schema version, an opt-in for the OAuth usage call — and the manual rollout after them. Open it before building any of those or installing the plugin on a second machine.
feature: hook
status: open
kind: feature
---

# Ship the panel to coworkers as a plugin

The goal is a coworker on macOS or Linux going from nothing to a live panel in
three commands, with no checkout and no hand-edited JSON. The manifests and the
hook registrations are built — [[pluginRegistersHooks]].

## Left to build

1. **A data folder that outlives an update.** The plugin's code folder moves on
   every update, so `panel/db` inside it is left behind. `panel/config.py`
   defaults to a per-user folder, and a checkout that keeps a `panel/db` keeps
   using it.
2. **A `setup` skill.** A plugin cannot ship a `statusLine` or put a command on
   the user's `PATH`. The skill registers the status line behind a backup,
   keeps a status line the user already has running, and links a
   `claude-panel` command.
3. **A schema version.** A column added to a table makes every insert into an
   older database fail silently — [[dataTypes]] says such a database is
   replaced by hand, which a coworker cannot be asked to do.
4. **An opt-in for the OAuth usage call**, a README that says what is stored
   and sent, and a licence.

## Rollout

1. Raise `version` in `.claude-plugin/plugin.json`, commit and push `main`.
2. On a second machine: `/plugin marketplace add kimv/claude_logger`, then
   `/plugin install claude-panel@claude-panel`, then start a session and the
   panel. One `events` row per hook event and one `file_reads` row per read.
3. This machine keeps its hand-written registrations. Switching it to the
   plugin means deleting the `"hooks"` block of `~/.claude/settings.json`
   first, or every event writes two rows — [[pluginRegistersHooks]].
