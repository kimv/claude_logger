---
type: decision
description: How the panel and the status line command are started on a machine where the code's folder moves on every plugin update — `python3 ~/.claude-panel/panel.py` and `status_line.py` beside it, one launcher that `panel/hook/launcher_install.py` copies in on `SessionStart` with a `code_root` file naming the copy of the code to run — why that pointer never moves back to an earlier release, and what each launcher does when no copy is there.
feature: telemetry
status: active
---

# The launcher in the per-user folder follows the code

```bash
python3 ~/.claude-panel/panel.py
```

starts the panel on any machine, and takes every argument `panel/panel.py`
takes.

## Why a launcher

An installed plugin's code sits in a folder named after its version, and a
plugin cannot put a command on a terminal's `PATH`. The per-user folder of
[[perUserDataFolder]] does not move, so the way in is kept there.

## Written when a session starts

On `SessionStart`, after the event's rows are written,
`panel/hook/claude_hook.py` calls `panel/hook/launcher_install.py`, which keeps
two kinds of file in `~/.claude-panel/`:

| File | Holds |
| --- | --- |
| `code_root` | The root of the copy of the code whose hook just ran |
| `panel.py`, `status_line.py` | `panel/launcher.py`, as that same copy ships it, once under each name |

Each is rewritten only when what it holds differs, through a temp file renamed
over it, so a launcher starting at that moment reads the old file or the new
one. A failure writes nothing and costs the session nothing.

## The launcher imports nothing from the package

It runs from a folder holding none of the code. It reads `code_root`, picks the
script its own file name stands for — `panel/panel.py` or
`panel/hook/status_line.py` — and runs that script as `__main__`. Its own
folder comes off `sys.path` first, since a file there named `panel.py` would
answer `import panel` ahead of the package. A symlink to the launcher is
resolved to the real file before either is read.

Under the status line's name it first prints what the status line kept from
before the panel's prints — [[setupKeepsStatusLine]].

## The pointer never moves back

A session that outlives an update keeps running the release it started with,
and fires `SessionStart` again at every compaction. So the pointer moves only
when the copy it names has gone, or carries a `version` in its
`.claude-plugin/plugin.json` no later than that of the copy asking.
`panel/release.py` compares them as numbers: `0.10.0` is later than `0.9.0`.

## With no copy to run

Before the first session after an install, or once the copy named has been
removed, `panel.py` prints one line on stderr saying to start a session, and
exits 1. `status_line.py` prints nothing of its own and exits 0, since a status
line command that fails blanks the status line.

Part of [[telemetry]].
