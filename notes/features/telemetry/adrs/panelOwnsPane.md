---
type: decision
description: Why the session panel takes the alternate screen instead of repainting in place above the prompt, how one frame is written so it does not flicker, and what it does when stdout is not a terminal.
feature: telemetry
status: active
---

# A panel owns its pane

`session_panel.py` is not a log. It shows one frame that supersedes the last,
once a second, for as long as it runs — so the question is not what to print
but what to do with the terminal it prints into.

## The alternate screen, not a cursor-up repaint

Repainting in place means writing the frame, then moving the cursor up by as
many lines as it took, then writing the next one over it. It keeps the panel in
the ordinary scroll, above whatever was in the pane before.

It was rejected because that line count has to stay right. Resize the pane and
the terminal reflows the history above the cursor: the frame that took six
lines now takes nine, the cursor goes up six, and the next frame lands three
lines low — over the tail of the old one, permanently, until the panel is
restarted. Every library that offers an in-place viewport has to re-anchor and
clamp on every resize to survive this.

The alternate screen — `CSI ?1049h`, the screen `less` and `vim` take — has no
history to reflow. A resize is a repaint at the new size and nothing else.
`CSI ?1049l` gives the pane back exactly as it was found, so an hour of
one-second redraws leaves nothing behind in the scrollback of the pane it
borrowed.

What it costs is that the panel disappears when it ends, and the numbers a
person was watching go with it. So the last frame is printed once more, plainly,
on the normal screen after the alternate screen is released. That is a line of
code and it is the whole of the cost.

## One write, drawn over rather than cleared

A frame is assembled into one string and written once. Written in pieces, the
terminal is free to repaint between them, and the panel tears.

Inside that string the order is: home, then each line followed by erase-to-end-
of-line, then erase-below at the end. Never clear first and draw after. The
clear-then-draw order is what produces the flicker usually blamed on redrawing
too fast — the pane really is empty for the gap between the two, and it is
visible on every terminal, not only some.

Two sequences are deliberately not sent. `CSI 2J` after entering the alternate
screen, because entering it already cleared it. And `CSI 3J` ever, because that
erases the scrollback buffer, which belongs to whoever was using the pane
before the panel borrowed it.

`CSI ?2026h` / `?2026l` — synchronized output — wrap each frame anyway. VTE
knows the mode and keeps it permanently reset, so under Terminator it costs
sixteen bytes and does nothing; under kitty, foot or WezTerm the same script is
tear-free for free.

## The cursor, and giving the pane back

The cursor is hidden once at startup and shown once at teardown, not per frame.
The teardown sits in a `finally`, so Ctrl+C, an unexpected exception and a
normal end all restore it; `SIGTERM` is turned into a `SystemExit` so that it
runs for that too. The mouse report a panel reading clicks turns on
([[contextClickOpensStats]]) is turned off in the same teardown, before the
keyboard's mode is put back, or every later click in the pane would type its
escape at the shell. `SIGKILL` cannot be helped and the docstring says so:
the answer is `reset`, which ends the mouse report too.

## Resize by asking, not by being told

`shutil.get_terminal_size()` at the top of every tick, rather than a `SIGWINCH`
handler. A signal handler can fire in the middle of the one write a frame is
made of, and a size one second stale is well inside what a person dragging a
window edge notices.

## Not a terminal, not a panel

Piped or redirected, there is no pane to own: no alternate screen, no cursor
hiding, no colour, no hyperlinks, and no page written beside the database. Just
plain frames with a blank line between them, so `session_panel.py <id> | head`
is text rather than text with escapes in it. `BrokenPipeError` is caught
alongside `KeyboardInterrupt`, since `| head` closing the pipe is the ordinary
way that run ends.

## Related
- [[telemetry]] — the feature this belongs to
- [[truncatedIdLinks]] — the other half of what a frame carries
- [[panelCountsEverySecond]] — where a frame's numbers come from
