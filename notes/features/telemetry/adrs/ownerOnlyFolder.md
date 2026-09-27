---
type: decision
description: Which mode the panel makes its directories with — `~/.claude-panel/` and the `db/`, `lineage/` and `backups/` in it are made `0700`, open to the account that owns them and nobody else — what `panel/private_folder.py` does that `os.makedirs` does not, why a directory that is already there keeps its mode, which directories are not the panel's to decide, and which tests fail when a module makes a directory itself.
feature: telemetry
status: active
---

# The panel's directories are made for their owner alone

```
drwx------  ~/.claude-panel/
drwx------  ~/.claude-panel/db/
drwx------  ~/.claude-panel/lineage/
drwx------  ~/.claude-panel/backups/
```

`make` in `panel/private_folder.py` makes every directory the panel keeps
something in, with mode `0700`. No module makes one any other way.

## Why the owner alone

The database names every file a session read and the title of every session,
and the copies in `backups/` can hold keys — [[dataTypes]]. None of it is for
another account on the same machine, and a coworker installing a plugin is not
asked to run `chmod` to make that so.

## Every level, whichever is written first

Any of these can be the first thing written on a machine, and each one makes
`~/.claude-panel/` on its way:

| Written first | By | Makes |
| --- | --- | --- |
| a row | `panel/repository/sqlite.py` | `db/` |
| the usage call's stamp | `panel/hook/model_limits.py` | `db/` |
| a spawn or an edge | `panel/hook/lineage_repository.py` | `lineage/` |
| the launcher | `panel/hook/launcher_install.py` | the folder alone |
| an option | `panel/options.py` | the folder alone |
| the status line from before | `panel/setup/status_line_setting.py` | the folder alone |
| a copy of `settings.json` | `panel/setup/settings_file.py` | `backups/` |

`os.makedirs(path, mode=0o700)` gives that mode to the last directory only:
the ones it makes above it get the account's default. `make` makes each
missing level itself, so the folder is `0700` also when the first thing
written is a row two levels down. A umask takes permissions away and never
adds any, so the mode is the same under `002`, `022` and `077`.

Two processes making the same directory at once is no failure: the one that
loses finds it made.

## A directory already there is left as it is

The mode is given when a directory is made, and never afterwards. One that is
already there was made by somebody, and is theirs to decide: a link to another
disk, a folder opened to a group on purpose. The XDG Base Directory
Specification, version 0.8, asks the same of any application writing a file:

> If, when attempting to write a file, the destination directory is
> non-existent an attempt should be made to create it with permission `0700`.
> If the destination directory exists already the permissions should not be
> changed.

`chmod 700 ~/.claude-panel` closes one that is open, and `README.md` says so.
A file where the directory goes, or a link to nothing, raises
`FileExistsError`, and nothing is made through it.

## Not the panel's to decide

| Directory | Made in | Mode |
| --- | --- | --- |
| `~/.claude/`, when Claude Code has not made it | `panel/setup/settings_file.py` | the account's default |
| `~/.local/bin/` | `panel/setup/command_link.py` | the account's default |
| a checkout's `panel/db` | by hand — [[perUserDataFolder]] | whatever it was made with |

A directory that `CLAUDE_HARNESS_LOGS_ROOT` or `CLAUDE_HARNESS_LINEAGE_ROOT`
names is the panel's: when it is missing it is made `0700` like the rest.

## The files are not closed one by one

`options.json`, `previous_status_line.json` and the copies in `backups/` are
`0600`, because each can hold a key or a login's choice. The database, the
pages, the lineage files and the launcher are not: the directory above them is
what keeps another account out.

## Tests keep it to one module

| Test file | Fails when |
| --- | --- |
| `panel/privacy_test.py` | a module other than `private_folder.py` and the two above names `makedirs`, `mkdir`, `mkdtemp` or `copytree` |
| `panel/per_user_folder_test.py` | anything in the first table, the setup, or the plugin's hook run from a copy with no `db`, leaves a directory that is not `0700` under a umask of `0` |
| `panel/private_folder_test.py` | `make` gives another mode, changes a directory that is there, or fails on a race |
| `panel/readme_test.py` | the README names another mode than `private_folder.MODE` |

Part of [[telemetry]]. Where the folder is and what is kept in it is
[[perUserDataFolder]], and the setup that writes `backups/` is
[[setupKeepsStatusLine]].
