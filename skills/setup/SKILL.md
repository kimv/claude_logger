---
name: setup
description: Finish installing claude-panel — register the status line that feeds the panel's usage row and link the `claude-panel` command. `remove` undoes both before an uninstall.
disable-model-invocation: true
argument-hint: "[remove]"
---

# Set up claude-panel

Arguments: `$ARGUMENTS`

1. Run the script, adding `--remove` when the arguments ask to remove or
   uninstall:

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/panel/setup/set_up.py"
   ```

2. If the output says `NEEDS A CHOICE`, ask the user which of the two options
   it lists, recommending `keep`, and run the script again with that
   `--status-line` value.
3. Relay what the output says: what was registered, where the copy of
   `settings.json` is, and the command that starts the panel. Change nothing
   the script did not change.
