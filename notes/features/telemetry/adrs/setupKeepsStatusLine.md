---
type: decision
description: What `/claude-panel:setup` does on a machine the plugin is installed on — registers the `statusLine` command `python3 "$HOME/.claude-panel/status_line.py"` in `~/.claude/settings.json` behind a copy in `~/.claude-panel/backups/`, asks `keep` or `skip` when another status line is registered, keeps that one running from `previous_status_line.json`, links a `claude-panel` command in `~/.local/bin`, undoes all of it with `--remove`, and turns the model week on or off with `--model-week`.
feature: telemetry
status: active
---

# The setup registers the status line and keeps the one that was there

```
/claude-panel:setup
```

is the one step an install needs after the plugin itself. It runs
`panel/setup/set_up.py`, and `/claude-panel:setup remove` runs it with
`--remove`. `/claude-panel:setup model-week on` runs it with `--model-week on`,
which turns the opt-in on and does nothing else — [[modelWeekOptIn]].

## Why the plugin cannot do it alone

A plugin's own settings take effect for `agent` and `subagentStatusLine` only,
so it cannot ship the `statusLine` that feeds the usage row
([[usageFromStatusLine]]), and its `bin/` is on the `PATH` of Claude's Bash
tool, not of a terminal. Both need a write outside the plugin, and a write to
somebody's `settings.json` is asked for, not slipped in with an install.

## The skill is three steps, the script does the work

`skills/setup/SKILL.md` carries `disable-model-invocation: true`: only a typed
`/claude-panel:setup` runs it, and its description costs no session any
context. It tells Claude to run the script, to ask the user when the script
reports `NEEDS A CHOICE`, and to relay the report. Every decision is in the
script, where a test holds it.

## What is registered

```json
"statusLine": {
  "type": "command",
  "command": "python3 \"$HOME/.claude-panel/status_line.py\""
}
```

The command names the launcher of [[launcherFollowsCode]], so an update of the
plugin changes nothing in `settings.json`. `$HOME` rather than a spelled-out
path keeps the entry right in a settings file shared between machines.

## Another status line is kept, never replaced

| `statusLine` before | Without `--status-line` | `keep` | `skip` |
| --- | --- | --- | --- |
| none | registered | registered | registered |
| the launcher, or a checkout's `panel/hook/status_line.py` | unchanged | unchanged | unchanged |
| anyone else's | unchanged, `NEEDS A CHOICE` | registered over it, and it is kept | unchanged |

Kept means its whole entry is written to
`~/.claude-panel/previous_status_line.json`, and the entry registered carries
its `padding` and `refreshInterval`. The launcher hands that command the same
stdin and prints what it prints, before it feeds the panel — so the status line
on screen is the one that was there. It goes on doing so with no copy of the
code left to run, which is what an uninstall without `remove` leaves behind. A
kept command that fails or takes over 5 seconds prints nothing and costs the
panel's rows nothing.

There is no `replace`: `panel/hook/status_line.py` prints nothing, so replacing
a status line would only blank it.

## `settings.json` is rewritten behind a copy

Only an outcome that changes the file writes it. What it held is copied first
to `~/.claude-panel/backups/settings-<UTC stamp>.json`, readable by its owner
alone since settings can hold keys, and no copy ever replaces an earlier one.
The file is swapped in whole, keeps its mode, and a settings file that is a
link stays a link. A file that does not hold a JSON object is never rewritten:
the script exits 1 and says so. `CLAUDE_CONFIG_DIR` moves the file —
[[dataTypes]].

## The command is a link, and only where a shell already looks

`~/.local/bin/claude-panel` is linked to `~/.claude-panel/panel.py` when
`~/.local/bin` is on the `PATH`. A name already taken is left to whoever took
it, and no shell start-up file is ever edited: without the link the report
names `python3 ~/.claude-panel/panel.py` instead.

## `--remove` puts back what was there

The kept status line goes back into `settings.json`, or the entry is taken out
when none was kept; a status line that is no longer the launcher is left alone.
The link is removed and the model week is turned off. The data in
`~/.claude-panel/` stays, and the report says which folder to delete.

Part of [[telemetry]].
