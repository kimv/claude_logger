---
type: decision
description: Where the panel's database, session pages and lineage files are kept — `~/.claude-panel/` for an installed copy, `panel/db` and `panel/lineage` for a checkout that already keeps a `panel/db` — how `panel/config.py` tells the two apart, why neither the plugin's code folder nor `${CLAUDE_PLUGIN_DATA}` holds them, and why every test runs under a `HOME` of its own.
feature: telemetry
status: active
---

# An installed copy keeps its data in the per-user folder

`panel/config.py` has one rule for where the data root is:

| The copy of `panel/` | Data root |
| --- | --- |
| keeps a `db` directory beside `config.py` | that `panel/` directory |
| keeps none | `~/.claude-panel/` |

The database is in `db/` under the root, as `panel.db` or the name a later
schema version gives it — [[versionInFileName]]. The session pages sit beside
it, and the lineage files are in `lineage/`. `CLAUDE_HARNESS_LOGS_ROOT` and
`CLAUDE_HARNESS_LINEAGE_ROOT` still move either directory — [[dataTypes]].

## A checkout keeps its `panel/db`

A `panel/db` that is already there is used, so the machine the panel is
developed on keeps the one database every session on it writes —
[[hooksAreUserWide]]. The directory is gitignored: a fresh clone has none, and
uses the per-user folder until `panel/db` is made by hand.

## The plugin's code folder cannot hold it

Claude Code installs each version of a plugin into a folder of its own, so a
database inside the code would be left behind by every update —
[[pluginRegistersHooks]]. That copy is made from the repo, where `panel/db` is
never committed, which is why it keeps none and the rule above sends it to the
per-user folder.

## Nor can `${CLAUDE_PLUGIN_DATA}`

Claude Code gives a plugin a data folder that survives updates, names it to
the plugin's hook processes and to nothing else, and removes it with the plugin
unless `--keep-data` is passed. The panel is started from a terminal and the
status line command from `settings.json`, and neither is told where that folder
is. `~/.claude-panel/` is a path all three can work out from the home directory
alone.

## Tests never see the real folder

`panel/conftest.py` gives every test a `HOME` of its own, so a hook a test runs
writes its per-user folder under pytest's temp directory.

Part of [[telemetry]]. The launcher kept in the same folder is
[[launcherFollowsCode]], and the mode the folder is made with is
[[ownerOnlyFolder]].
