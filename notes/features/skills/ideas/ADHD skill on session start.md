---
type: idea
description: How the i-have-adhd ruleset is applied to every session in this project through a second `SessionStart` hook entry.
feature: skills
status: open
kind: bug
---

# ADHD skill on session start

The i-have-adhd ruleset should apply to every session for this project without
Kim typing `/i-have-adhd` first.

Wired as a second `SessionStart` entry in `.claude/settings.local.json` calling
`.claude/hooks/adhd-mode-session-start.py`, which reads each named skill's
`SKILL.md` (a plugin skill under `~/.claude/plugins/cache/`, or falling back to
a project skill under `.claude/skills/`), strips the frontmatter and prints the
body. The skills to load are arguments, so the hook is not tied to this one —
it currently runs with `i-have-adhd math`. That hook is registered with an
absolute path rather than a `${CLAUDE_PROJECT_DIR}`-relative one, which is what
the logger hooks use — see
[[Hook script not found via CLAUDE_PROJECT_DIR]].

Observed firing on both the `startup` and `fork` matchers in a session on
2026-08-27, after the hook was committed. Left open because this note was filed
*after* that commit: confirm whether it still misses in some launch context
(worktree, different project dir) before closing it.

Part of [[Skills]].
