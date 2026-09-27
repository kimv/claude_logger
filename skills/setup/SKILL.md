---
name: setup
description: Finish installing claude-panel — register the status line that feeds the panel's usage row and link the `claude-panel` command. `remove` undoes both before an uninstall, and `model-week on` or `model-week off` turns the opt-in usage call on or off.
disable-model-invocation: true
argument-hint: "[remove | model-week on | model-week off]"
---

# Set up claude-panel

Arguments: `$ARGUMENTS`

1. Run the script. Add `--remove` when the arguments ask to remove or
   uninstall, and `--model-week on` or `--model-week off` when they ask for
   exactly that. Never add `--model-week on` otherwise: it sends the user's
   OAuth token, so it is theirs to ask for.

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/panel/setup/set_up.py"
   ```

2. If the output says `NEEDS A CHOICE`, ask the user which of the two options
   it lists, recommending `keep`, and run the script again with that
   `--status-line` value.
3. Relay what the output says: what was registered, where the copy of
   `settings.json` is, whether the model week is on, and the command that
   starts the panel. Name `--model-week on` to the user as
   `/claude-panel:setup model-week on`. Change nothing the script did not
   change.
