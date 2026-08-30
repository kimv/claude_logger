---
type: guide
description: The Terminator profile and layout that opens session_panel.py in a pane beside log_tail.py — the saved layout, why exit_action and scrollback_lines and disable_mousewheel_zoom are set, why use_custom_command must stay False, and the remotinator hsplit for a window already open.
status: active
audience: kim
---

# The panel in Terminator

[[telemetry]]'s `logger/session_panel.py` is meant for a pane of its own next to
`logger/log_tail.py`: the panel holds the running totals, the tail scrolls the
lines. This is the Terminator setup that opens the two together. It is operator
documentation with no code behind it, which is why it is here rather than in the
script's docstring.

## A saved layout

Split Horizontally builds a `VPaned`, so a saved layout for the two is:

```ini
[profiles]
  [[monitor]]
    scrollback_lines = 200
    disable_mousewheel_zoom = True
    exit_action = hold
    use_custom_command = False
[layouts]
  [[agents]]
    [[[window0]]]
      type = Window
      parent = ""
    [[[child1]]]
      type = VPaned
      parent = window0
      order = 0
      ratio = 0.5
    [[[terminal1]]]
      type = Terminal
      parent = child1
      order = 0
      profile = monitor
      command = python3 logger/session_panel.py <session id>
    [[[terminal2]]]
      type = Terminal
      parent = child1
      order = 1
      profile = monitor
```

Launch it with `terminator -l agents`.

## Why those profile keys

- `exit_action = hold` keeps the pane open when the command dies. A layout
  command replaces the shell, so without it the pane closes and takes the
  traceback with it.
- `scrollback_lines` is small because a redrawing panel has no history worth
  keeping — the panel owns its pane and leaves nothing behind
  ([[panelOwnsPane]]).
- `disable_mousewheel_zoom` stops a stray Ctrl+wheel changing the cell grid
  mid-redraw.
- **Never set `use_custom_command = True`** in a profile a layout uses. The
  profile's command wins over the layout's, and both panes silently run the
  same thing.

## While it is running

Ctrl+Shift+X zooms a pane. Ctrl+Shift+Z scales the font instead, which reflows
the frame. A truncated id needs **Ctrl+left-click** to open its page unless
*Preferences → Global → "Open links with a single click"* is on
([[truncatedIdLinks]]).

To split a window that is already open:

```bash
remotinator hsplit -x python3 logger/session_panel.py <session id>
```

That does not work in a window launched from a saved layout, which is not on the
DBus session.
