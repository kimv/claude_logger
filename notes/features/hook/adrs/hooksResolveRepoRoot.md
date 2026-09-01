---
type: decision
description: Why every hook command in `.claude/settings.json` resolves the repo root with `git rev-parse --show-toplevel` rather than trusting `CLAUDE_PROJECT_DIR` to be the root, and what broke before it did.
feature: hook
status: active
---

# Hook commands resolve the repo root themselves

Every registered command in `.claude/settings.json` builds its script path
from the repo root it computes, not from `CLAUDE_PROJECT_DIR` directly:

```
python3 "$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel)/panel/hook/claude_hook.py"
```

`CLAUDE_PROJECT_DIR` is the directory the session was started in, which is not
always the repo root. A session started in the vault folder resolved it to
`claude_harness/notes`, so every hook ran
`python3 .../notes/logger/hook/claude_hook.py`, failed with `No such file or
directory`, and the session logged nothing.

`git rev-parse --show-toplevel` walks up from any directory inside the working
tree, so a project directory of `notes/` — or any other subfolder — lands on the
same root. Inside a git worktree it returns that worktree's own root, which is
what a session working there should run. `v2` keeps the prefix for that second
reason as much as the first: a session started inside the `v2` worktree runs
that worktree's hook and writes that worktree's `panel/db/panel.db`.

The `${CLAUDE_PROJECT_DIR:-.}` fallback covers the case where the variable is
unset: `git -C .` then resolves from the process's own working directory.

Part of [[hook]].
