---
type: todo
description: Cleanup, done and awaiting confirmation — the hook wiring now lives in the tracked `.claude/settings.json`, and what a fresh clone still has to prove.
kind: cleanup
feature: hook
status: open
---

# Move hook config into settings.json

Every hook registration lives in `.claude/settings.json`, which is tracked, so
the wiring travels with a clone. `.claude/settings.local.json` is tracked too
now and holds only `permissions` and `outputStyle`.

Still to confirm by hand: a fresh clone of this repo fires the hooks with no
setup beyond `git clone` — nine event keys' worth, including the
[[guardrail]]'s `PreToolUse` on `Bash` and the loader's second `SessionStart`
entry ([[adhdOnSessionStart]]). Every command in the file resolves its script
path from the repo root rather than from `CLAUDE_PROJECT_DIR`, which is what
makes that portable — [[hooksResolveRepoRoot]].
