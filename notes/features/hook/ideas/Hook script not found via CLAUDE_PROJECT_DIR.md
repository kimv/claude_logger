---
type: idea
description: Bug — every logger hook fails when `CLAUDE_PROJECT_DIR` does not point at the repo root, and the session logs nothing.
feature: hook
status: open
kind: bug
---

# Hook script not found via CLAUDE_PROJECT_DIR

Every logger hook in `.claude/settings.local.json` runs
`python3 "${CLAUDE_PROJECT_DIR}/logger/hook/claude_hook.py"`. When
`CLAUDE_PROJECT_DIR` does not point at the repo root, the command fails and the
event goes unlogged:

```
PreToolUse:Skill hook error: [python3 "${CLAUDE_PROJECT_DIR}/logger/hook/claude_hook.py"]: python3: can't open file '/home/kim/dev/claude_harness/notes/logger/hook/claude_hook.py': [Errno 2] No such file or directory
```

The failing path is repo root + `notes/` + the relative path, so
`CLAUDE_PROJECT_DIR` resolved to `claude_harness/notes` — the session was
started with the vault folder as its project directory. The script itself is at
`logger/hook/claude_hook.py` and is fine.

The ADHD SessionStart hook avoids this by registering an absolute path; the
logger hooks do not. A shared fix belongs with
[[Move hook config into settings.json]].

Part of [[Hook]].
