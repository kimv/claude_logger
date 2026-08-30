---
type: decision
description: Why every hook command in `.claude/settings.local.json` resolves the repo root with `git rev-parse --show-toplevel` rather than trusting `CLAUDE_PROJECT_DIR` to be the root, and what broke before it did.
feature: hook
status: active
---

# Hook commands resolve the repo root themselves

Every registered command in `.claude/settings.local.json` builds its script path
from the repo root it computes, not from `CLAUDE_PROJECT_DIR` directly:

```
python3 "$(git -C "${CLAUDE_PROJECT_DIR:-.}" rev-parse --show-toplevel)/logger/hook/claude_hook.py"
```

`CLAUDE_PROJECT_DIR` is the directory the session was started in, which is not
always the repo root. A session started in the vault folder resolved it to
`claude_harness/notes`, so every logger and guardrail hook ran
`python3 .../notes/logger/hook/claude_hook.py`, failed with `No such file or
directory`, and the session logged nothing.

`git rev-parse --show-toplevel` walks up from any directory inside the working
tree, so a project directory of `notes/` — or any other subfolder — lands on the
same root. Inside a git worktree it returns that worktree's own root, which is
what a session working there should run.

The `${CLAUDE_PROJECT_DIR:-.}` fallback covers the case where the variable is
unset: `git -C .` then resolves from the process's own working directory.

The `SessionStart` hook for [[ADHD skill on session start]] escaped the original
bug by registering an absolute `/home/kim/...` path. It uses this form too now,
which drops a hardcode that would have stopped the wiring being shared — see
[[Move hook config into settings.json]].

Part of [[Hook]].
