---
type: decision
description: What `claude-panel --search` does — the recorded sessions listed newest first, 20 at a time and whatever `--window` says, each with its context, compactions and subagent count in colour, a number asked for on stderr, then that session drawn alone with every subagent instead of the five dearest — why only a searched session loses the cap, how a frame taller than the pane scrolls with the arrow keys, PgUp, PgDn, Home, End and the wheel while the footer stays, why the wheel arrives as the terminal's mouse report rather than as arrow keys, and why a session id beside the flag and a stdin that is not a terminal are refused.
feature: telemetry
status: active
---

# `--search` picks one session and draws it whole

```
  1  30Aug26-15:07  0ccf/notes         383.4k ctx   compacted 2×  12 subagents
  2  30Aug26-14:20  9b71                 null ctx   compacted 0×   1 subagent
  3  28Aug26-09:41  3f2a/old refactor    9.9k ctx  compacted 11×   0 subagents
Session to draw, 1 to 3 (Ctrl+C leaves): 3
```

A row says when the session last logged, then its id and name as its own line
on a frame writes them. A session Claude Code never named has its id alone.
`panel/recent_sessions.py` finds them, `panel/session_list.py` writes the rows
and `panel/session_picker.py` asks.

## Three figures, read off the tree it would draw

`recent_sessions` builds each session's tree and takes the figures from it, so
a row cannot disagree with the frame it leads to:

- **`ctx`** — the main thread's newest measured context, `null` when nothing
  measured it ([[contextMeasuredReadsEstimated]]).
- **`compacted 2×`** — the count on the session's line ([[cutAtTheCompaction]]).
  A frame leaves a zero out; a row prints `0×`, since it is one column of many.
- **`12 subagents`** — every one the tree holds, nested ones too and the main
  thread not. An agent that says nothing is not drawn and not counted
  ([[orphanAgentPlacement]]).

The colours are the frame's: the id and name green, the subagent figure the
darker green of a subagent's id, clocks, units, `null` and zeros grey. They are
written only when stderr is a terminal.

A narrow pane drops whole figures from the right, so `ctx` goes last as it does
on a frame ([[contextOutlastsReads]]). A name is cut down to a 12-character
label before a figure is dropped, and further once none is left.

## Every recorded session, 20 at a time

The window answers "what is running now", and a search is for a session that
may have ended days ago, so `--window` picks nothing here. A row in either
table counts as logging, the rule [[oneTreePerSession]] picks active sessions
by.

`session_picker.PAGE` is the 20: the page and the question fit a 24-line
terminal, with the newest still on screen when the question is asked. An empty
line lists the next 20, back to the first session recorded. One fixed length
would do one of the two jobs: every project on a machine logs here
([[hooksAreUserWide]]), so a busy evening fills 20 rows in an hour, and a list
long enough for last week pushes the newest off a short pane.

Only the watched database is listed. After a schema version is raised that is a
new, empty file ([[versionInFileName]]), and `--db` names the earlier one.
Sessions from a file older than version 3 are listed and drawn by id alone:
the names query also asks for `events.project` ([[projectAboveSession]]), and
a read of a column the file lacks comes back empty.

## Every agent, for a searched session alone

The tree is drawn nested, in its own order, with no agent left out and no
`… N more agents`, whatever the pane's height. The default panel and
`claude-panel <session id>` keep the five of [[dearestAgentsWhenOverCap]]:
they answer what is costing the most, and a search asks for one session in
full. Those two still cut a frame taller than the pane, with a count of what
they cut ([[panelOwnsPane]]).

## Taller than the pane, it scrolls

```
├─ sb04                     1 files->500 ??     null ctx
├─ sb05                     1 files->600 ??     null ctx
├─ sb06                     1 files->700 ??     null ctx
↑ 6 lines · ↓ 2 lines
13 agents · 12 files · 7.8k ?? · 05Dec26-18:12
```

A searched session's frame is drawn whole and the pane shows a window of it
(`panel/scroll.py`). The footer stays at the foot, so the totals are always
on screen. The grey line over it takes the place of the blank one between a
frame and its footer, and counts the lines above the window and below it,
each only when there are some. Everything above the footer scrolls, the usage
row included. The list of one stats group's subagents scrolls the same way,
its back line held at the top and no footer under it
([[contextClickOpensStats]]).

| Key | Moves |
| --- | --- |
| `↑` `↓`, `k` `j` | a line |
| `PgUp` `PgDn` | a window |
| `Home` `End` | to the first line, to the last window |

No key moves past either end. A new frame leaves the window where it was,
held at the new last window when the frame got shorter.

**The wheel scrolls a line a notch**, read off the terminal's mouse report
(`panel/mouse.py`): the panel turns reporting on to take clicks
([[contextClickOpensStats]]), and a terminal reporting the mouse stops
turning the wheel into arrow keys. That makes it work in every terminal that
reports, not only where VTE's alternate-scroll default does it. The panel
still never sets xterm's alternate-scroll mode, `CSI ?1007h`: turning it off
on the way out would switch it off for every program the pane runs after, in
a terminal whose default was on.

**Keys are read off stdin** with echo and line buffering off
(`panel/keys.py`) for as long as the pane is taken, and the terminal's mode
is put back as it was found however the panel ends. A search reads them, and
so does the default panel when stdin is the terminal it paints on, for the
clicks of [[contextClickOpensStats]]; the default panel's frame is cut to the pane, so
a scroll key moves nothing there. The signal keys stay on, so `Ctrl+C` still
stops the panel.
The panel waits for a key in place of sleeping out its interval, so a press
repaints at once and polling keeps its pace. Taking the terminal throws away
whatever was typed before the pane was drawn.

Where no pane holds the frame there is nothing to scroll: the frame printed
on the way out, and every frame of a piped run, holds every agent. The pages
list every agent either way — [[truncatedIdLinks]].

## Asked on a terminal, or not at all

The list and the question go to stderr, so `claude-panel --search > frames.txt`
asks on the screen and only frames go to the file.

| Given | It does |
| --- | --- |
| an empty line | lists the next 20, for as long as there are older ones |
| anything else but a number on the screen | says so and asks again |
| `Ctrl+C` or `Ctrl+D` at the question | leaves, status 0, as `Ctrl+C` on the panel does |
| a session id beside `--search` | refused by the parser: one names a session, the other asks for one |
| stdin that is not a terminal | refused, status 1: the order changes with every row written, so a number piped in can pick another session than the one meant |
| a database with no session in it | names the file it read, status 1 |

Scenarios: [[sessionSearchCriteria]]. Part of [[telemetry]].
