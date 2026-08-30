---
type: decision
description: Why `session_panel.py` run with no session id draws every session that has logged anything in the last minute as a stack of separate trees rather than one merged tree, why the window admits a session and never removes one, why the active sessions are drawn above the quiet ones, and why the window selects whole sessions rather than individual agents.
feature: telemetry
status: active
---

# Every recent session, one tree each

`session_panel.py` used to require a session id, and said why in its own
docstring: *a tree of every session at once would not be a tree*. That reason
still holds. What changed is the conclusion drawn from it — the panel now runs
with no session id and draws every session it has seen running, because refusing to
draw more than one tree is not the same as refusing to draw more than one
session.

```bash
python3 logger/session_panel.py                 # every session that logged in the last minute, and then every one that logs while it runs
python3 logger/session_panel.py <session id>    # just that one, busy or not
python3 logger/session_panel.py --window 60     # a wider net at startup
```

## Stacked, not merged

The sessions have no common root. Merging them would mean inventing one — a
node standing for "everything running", which is not a thing that spawned
anything — and the tree's whole claim is that the line above yours is the agent
that started you. So each session keeps its own root line and its own subtree,
and they are stacked with a blank line between neighbours.

What is shared is the frame, not the tree: the number columns are measured
across every row on it, because a column that changed width halfway down is not
a column, and two figures a reader cannot compare by eye are worth less than
the few characters the widest one costs. One footer covers the lot, and gains a
leading session count only when the frame holds other than one session — so the
single-session panel, the ordinary case and the one that has to fit 80 columns,
keeps exactly the footer it had. See [[A panel owns its pane]] for the frame it
all goes into.

## The window admits a session and never removes one

A session joins the frame when it has logged anything in the last minute. One
minute because the panel answers "what is running now" when it opens, and the
tighter the window the more literally it answers it: a session that has said
nothing for a minute was not started by whoever just opened this panel.
`--window` widens what a fresh panel starts with, for anyone who wants the last
hour on one frame.

Once a session is on the frame it stays there until the panel stops. The window
used to be a filter applied on every poll, and a session thinking for longer
than a minute blinked out and came back on its next read. That cost was
accepted here once and is not accepted now: the moment a session goes quiet
mid-thought is the moment the reader is most likely to be watching it, and a
panel that answers "what is running now" by erasing what was running a second
ago answers a worse question than it looks like it is answering.

Nothing evicts a session, so the list only grows, and a frame taller than the
pane is cut by `_fit_height` with a count of what did not fit. That is the
accepted cost now, and the ordering below is what makes it the right one to
pay. A session that has ended is still on the frame with its final totals,
which is the same thing a panel pointed at one named session has always done.

"Until the panel stops" means one run. `ShownSessions` is held for the life of
the process and a new panel starts empty, so the window seeds it again — which
is what keeps the one-minute answer to "what is running now" on the frame a
person just opened.

## The window selects sessions, and each is then drawn whole

The window is applied per session, never per agent. Drawing only the agents
that were themselves busy inside it would cut branches out of the middle of a
tree — a quiet parent whose subagent is still reading — and leave a shape that
no longer says who spawned whom, which is the one thing the tree is for. It
would also make each agent's totals answer a different question from the
footer's. So the window decides *which* sessions, and each selected session is
then drawn in full, exactly as the single-session panel draws it.

A session named on the command line ignores the window entirely. A panel
pointed at one session must keep showing its totals when that session goes
quiet — that is precisely the question the footer's clock exists to answer.

## Both tables decide "active", and any row counts

Activity is a read in `file_reads` **or** any row in `logs` naming both a
session and an agent, because the panel draws from both. `file_reads` is still
asked because a read is recorded there and not in `logs`, so a session whose
only recent activity is reading is only visible on that side.

The `logs` side used to count `Skill Triggered` and nothing else, and the panel
inherited that filter's blind spot: a session that had started, been given a
prompt and begun working showed nothing at all until it happened to read a file
or reach for a skill. Waiting for a particular event to decide a session is
alive is a claim that the other events mean less, and none of them does. Any
row is a session doing something.

A row has to name both ids to count. Without a session id there is no session
to draw, and without an agent id there is nothing for the tree under it to hang
— the same predicate the per-agent queries already apply, and the same one
[[Where an agent with no parent hangs]] uses one level down to decide which
agents get a line. A row missing either is malformed rather than quiet: see
[[Unknown log values]].

The two lists are concatenated — sessions seen in `file_reads` first, then any
seen only in `logs` — rather than interleaved. Each table orders its own by
`MIN(id)`, and an id from one sequence says nothing about where it falls in the
other. Sorting the unplaceable ones last is the rule
[[Where an agent with no parent hangs]] already applies to a branch whose start
time cannot be compared.

## The active sessions are drawn above the quiet ones

The frame is in two groups: every session still active this poll, then every
session that has gone quiet, each group in the order the panel first drew its
members. First-seen order alone is what a reader comparing figures down a
column wants, and it is what holds inside each group — but a frame that never
sheds a session eventually outgrows the pane, and the cut takes the bottom.
The sessions worth the room are the ones still running, so the groups decide
which end of the frame each session is at and first-seen decides everything
below that.

The cost is real and is the one this trades for: a session crossing between
the groups reorders the frame under whoever is reading it. It happens at most
once a minute per session, against the once a second a sliding window would
have cost, and it is the price of the sticky list above.

Within each table the window is still tested with `HAVING MAX(read_at) >= ?`
over the group, never with a `WHERE` over the rows, so `ORDER BY MIN(id)` is
the id of the session's first activity *ever* rather than its first inside the
window. Under a `WHERE` that id would climb as the window slid forward and the
order inside a group would shift for a reason that has nothing to do with
whether the session is running. It is the same reason the agents inside one
tree are ordered by first read and never by most recent.

Neither query uses an index. That is the bet
[[The panel counts the whole table every second]] already makes, and this one
runs once per poll rather than once per session drawn.

## Resolved every poll, not once at startup

The set of active sessions is asked for again on every tick, and the drawn set
is that answer merged into what has been drawn already. A session that starts
while the panel is running appears on the next frame — which is what makes the
no-argument panel worth leaving open — and one that goes quiet moves down the
frame rather than off it. The session ids and their order are part of the value
the redraw loop compares against the last tick, so a session arriving or
changing group redraws the frame even when every session's rows are unchanged.

The frame printed on the way out of the alternate screen is drawn from the same
`ShownSessions` the loop was using, not from a fresh window. Resolved from the
window alone it would drop every quiet session — the disappearance this whole
note now argues against, on the one frame that stays on the pane afterwards.

When nothing has been active, the panel prints why rather than an empty frame:
an empty frame reads like a panel that has lost its database.

## Pages stay one per session

Each session still gets its own `session-<id>.html` beside the database, and a
frame holding three sessions writes the three files three single-session panels
would have. A shared page could not use a bare agent id as its anchor — an
agent id is only unique inside the session that spawned it — so sharing one
would mean a two-part anchor for no gain. See
[[A truncated id links to the page that spells it out]].
