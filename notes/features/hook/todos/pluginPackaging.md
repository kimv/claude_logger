---
type: todo
description: What is left before a coworker can run the panel from the `claude-panel` plugin installed from `kimv/claude_logger` — a schema version, an opt-in for the OAuth usage call, a README and a licence — and the manual rollout after them. Open it before building any of those or installing the plugin on a second machine.
feature: hook
status: open
kind: feature
---

# Ship the panel to coworkers as a plugin

The goal is a coworker on macOS or Linux going from nothing to a live panel in
three commands, with no checkout and no hand-edited JSON. Built so far:

- the manifests and the hook registrations — [[pluginRegistersHooks]]
- a data folder that outlives an update — [[perUserDataFolder]]
- a launcher that starts the panel from that folder — [[launcherFollowsCode]]
- `/claude-panel:setup`, for the status line and the `claude-panel` command — [[setupKeepsStatusLine]]

## Left to build

1. **A schema version.** A column added to a table makes every insert into an
   older database fail silently — [[dataTypes]] says such a database is
   replaced by hand, which a coworker cannot be asked to do.
2. **An opt-in for the OAuth usage call**, a README that says what is stored
   and sent, and a licence.

## Rollout

1. Raise `version` in `.claude-plugin/plugin.json`, commit and push `main`.
2. On a second machine: `/plugin marketplace add kimv/claude_logger`, then
   `/plugin install claude-panel@claude-panel`, then `/claude-panel:setup`,
   then start a session and run `claude-panel`. One `events` row per hook
   event and one `file_reads` row per read, in `~/.claude-panel/db/panel.db`,
   and the usage row filled in after the first reply.
3. On that machine, with a status line of its own registered first:
   `/claude-panel:setup` asks, `keep` leaves that status line on screen, and
   `/claude-panel:setup remove` puts `settings.json` back as it was.
4. This machine keeps its hand-written registrations. Switching it to the
   plugin means deleting the `"hooks"` block of `~/.claude/settings.json`
   first, or every event writes two rows — [[pluginRegistersHooks]].
