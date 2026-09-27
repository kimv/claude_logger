---
type: todo
description: The manual rollout still owed before a coworker runs the panel from the `claude-panel` plugin installed from `kimv/claude_logger` — what to type on a second machine and what has to be seen there — after the five parts that are built. Open it before releasing a version or installing the plugin on a second machine.
feature: hook
status: open
kind: feature
---

# Ship the panel to coworkers as a plugin

The goal is a coworker on macOS or Linux going from nothing to a live panel in
three commands, with no checkout and no hand-edited JSON. Everything it needs
is built, and `README.md` is what the coworker reads:

- the manifests and the hook registrations — [[pluginRegistersHooks]]
- a data folder that outlives an update — [[perUserDataFolder]] — and that only its owner's account can open — [[ownerOnlyFolder]]
- a launcher that starts the panel from that folder — [[launcherFollowsCode]]
- `/claude-panel:setup`, for the status line and the `claude-panel` command — [[setupKeepsStatusLine]]
- a schema version, so an update that changes a table starts a database of its own — [[versionInFileName]]
- the OAuth usage call off until its user turns it on — [[modelWeekOptIn]]
- a README that says what is stored and sent, and the MIT licence

What is left is to see it work on a machine that has no checkout.

## Rollout

1. Raise `version` in `.claude-plugin/plugin.json`, commit and push `main`.
2. On a second machine: `/plugin marketplace add kimv/claude_logger`, then
   `/plugin install claude-panel@claude-panel`, then `/claude-panel:setup`,
   then start a session and run `claude-panel`. One `events` row per hook
   event and one `file_reads` row per read, in `~/.claude-panel/db/panel.db`,
   and the `session` and `week` slots filled in after the first reply.
   `ls -ld ~/.claude-panel ~/.claude-panel/*/` prints `drwx------` on every
   line — [[ownerOnlyFolder]].
3. On that machine, with a status line of its own registered first:
   `/claude-panel:setup` asks, `keep` leaves that status line on screen, and
   `/claude-panel:setup remove` puts `settings.json` back as it was.
4. On that machine the `Fable` slot prints `null` and there is no
   `~/.claude-panel/options.json`. After `/claude-panel:setup model-week on`
   the slot fills within a minute of the next reply on Linux, and stays `null`
   on macOS — [[modelWeekOptIn]].
5. This machine keeps its hand-written registrations. Switching it to the
   plugin means deleting the `"hooks"` block of `~/.claude/settings.json`
   first, or every event writes two rows — [[pluginRegistersHooks]].
