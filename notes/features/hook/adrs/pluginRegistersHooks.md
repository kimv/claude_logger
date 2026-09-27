---
type: decision
description: Why the repo root is both a Claude Code marketplace and the one `claude-panel` plugin it lists, why `hooks/hooks.json` registers the panel's twelve hooks through `${CLAUDE_PLUGIN_ROOT}`, why `plugin.json` carries an explicit `version`, why the vault skills are left out of the plugin, and why a machine runs the plugin or the hand-written registrations but never both.
feature: hook
status: active
---

# The plugin registers the hooks

An installed copy — a coworker's machine — gets its hooks from the plugin and
from nothing else:

```
/plugin marketplace add kimv/claude_logger
/plugin install claude-panel@claude-panel
```

Nothing is written into anyone's `settings.json`, and removing the plugin
removes every registration with it.

## The repo is the marketplace and the plugin

`.claude-plugin/marketplace.json` lists one plugin whose `source` is `./`, and
`.claude-plugin/plugin.json` beside it names that plugin `claude-panel`. Claude
Code copies the whole repo, without `.git`, into
`~/.claude/plugins/cache/claude-panel/claude-panel/<version>/` and runs the
hooks from that copy. The folder is a new one for every version, so what the
hooks write is kept outside it ([[perUserDataFolder]]) and the panel is started
through a launcher that follows it ([[launcherFollowsCode]]).

## `hooks.json` names the script through the plugin root

`hooks/hooks.json` registers the twelve event and tool pairs [[hook]] lists,
one entry per tool so matching cannot drift, each running

```
python3 "${CLAUDE_PLUGIN_ROOT}/panel/hook/claude_hook.py"
```

with a 10 second timeout. `claude_hook.py` finds the rest of the package from
its own `__file__`, so the command needs nothing else.

## The version is explicit

`plugin.json` carries `version`, and Claude Code treats it as the update key: a
coworker's copy changes only when the number does. Left out, the version is the
commit, and every commit on `main` — where unfinished work lands — would be an
update. Raising the number is the release.

## The vault skills stay out

`notes`, `crud-todo`, `todo` and `worktree` drive this repo's vault. Shipped in
the plugin, their descriptions would load into every session on a coworker's
machine — about 400 tokens, always on — for a vault that machine does not
have. They stay in `.claude/skills/`, where a clone of the repo finds them:
[[skills]]. The plugin ships one skill of its own, `skills/setup/`, which only
a typed `/claude-panel:setup` invokes and which therefore costs no session any
context — [[setupKeepsStatusLine]].

## One machine, one registration

A handler written in two settings files runs once, but "a plugin's or skill's
copy of the same handler stays separate"
([hooks docs](https://code.claude.com/docs/en/hooks)). A machine carrying both
the hand-written registrations of [[hooksAreUserWide]] and the enabled plugin
therefore writes two rows per event. A checkout run in place keeps the
hand-written ones; an installed copy has only the plugin's.

## What checks it

`claude plugin validate .claude-plugin/plugin.json` passes. With `--strict` it
fails on one warning, that `CLAUDE.md` at the plugin root is not loaded as
plugin context, which is intended: that file is this repo's project
instructions and ships nothing. `panel/hook/hooks_json_test.py` holds the
twelve registrations and their command, and `panel/plugin_manifest_test.py`
the version and the marketplace entry.

Part of [[hook]].
