---
type: decision
description: Why the usage row's Fable slot — each model's week, read from the undocumented OAuth usage endpoint with Claude Code's own OAuth token — stays off until the user runs `/claude-panel:setup model-week on`, where that choice is kept in `~/.claude-panel/options.json`, what `--model-week off` and `--remove` do to it, which tests hold the README's promise that nothing else is sent, and why the slot stays `null` on macOS.
feature: telemetry
status: active
---

# The model week is asked for only after an opt-in

```
/claude-panel:setup model-week on
/claude-panel:setup model-week off
```

The model week is the one thing the panel sends anywhere, and it is off on
every machine until its user turns it on.

## What is off

The call [[usageFromStatusLine]] describes last: `panel/hook/usage_endpoint.py`
reading Claude Code's OAuth token and sending it to
`https://api.anthropic.com/api/oauth/usage`. While it is off the credentials
file is not opened, nothing is sent, `usage_endpoint.stamp` is not written, and
the `Fable` slot prints `null`.

The `session` and `week` slots need no opt-in. Claude Code hands those figures
to the status line command, so nothing is read or sent to get them.

## Why it is the user's to turn on

- **The token is a login.** A tool that reads somebody's credentials says so
  first and waits to be asked.
- **The endpoint is undocumented.** Whether to call it from their account is
  for the account's owner to decide, not for whoever installed a plugin.
- **It is the only thing sent.** With it off, "nothing leaves this machine" is
  true without an exception to explain.

## Where the choice is kept

`~/.claude-panel/options.json`, readable by its owner alone:

```json
{
  "model_week": true
}
```

`panel/options.py` reads it. An option is on only while the file says `true`
under its name: a file that is missing, cannot be read, or says `"true"`, `1`
or anything else leaves it off. The file is always in the per-user folder,
also for a checkout that keeps its database in `panel/db`
([[perUserDataFolder]]): the choice is a person's, not a copy of the code's.

## One caller asks, and a test keeps it at one

`main` in `panel/hook/status_line.py` asks the option before it calls
`panel/hook/model_limits.py`, and nothing else calls it. `panel/privacy_test.py`
fails when:

| A module | Does |
| --- | --- |
| other than `panel/hook/usage_endpoint.py` | imports anything that reaches the network |
| other than `panel/hook/status_line.py` | imports `model_limits` |
| other than `model_limits.py` and `panel/setup/model_week.py` | imports `usage_endpoint` |

`model_week.py` imports it for the address its report prints, and the test
holds it to reading `URL` alone. A module that has to send something sends it
from `usage_endpoint.py`, behind an option, and the README's *What is stored
and what is sent* changes with it. `panel/readme_test.py` holds the README's
commands, paths and address to the ones the code uses.

## The setup turns it on and off

`panel/setup/set_up.py` takes `--model-week on` and `--model-week off`, and
`panel/setup/model_week.py` writes the option and words the report.

| Command line | What happens |
| --- | --- |
| `--model-week on` | the option is written on, the report says what is read and sent where, and nothing else changes |
| `--model-week off` | the option is written off, and nothing else changes |
| neither | a setup, whose report says whether the model week is on and, while it is off, how it is turned on |
| `--remove` | the option is turned off with the rest, so a later install starts from the default |

`--remove` and `--model-week` together are refused with exit 2.
`skills/setup/SKILL.md` adds `--model-week on` only when the arguments ask for
exactly that, and never on its own.

## macOS keeps the token in the Keychain

Claude Code stores its credentials in the macOS Keychain, and writes
`.credentials.json` there only when the Keychain refuses the write
([authentication docs](https://code.claude.com/docs/en/authentication)). The
panel reads the file and never the Keychain, so on macOS the slot stays `null`
with the option on. Linux keeps the file, and the slot fills within a minute of
the next reply.

Part of [[telemetry]]. The call itself is [[usageFromStatusLine]], and the
rest of the setup is [[setupKeepsStatusLine]].
