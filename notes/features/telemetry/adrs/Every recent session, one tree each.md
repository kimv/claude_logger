---
type: decision
description: Why `session_panel.py` run with no session id draws every session active in the last minute as a stack of separate trees rather than one merged tree, why the window selects whole sessions rather than individual agents, and why the set is resolved on every poll.
feature: telemetry
status: active
---

# Every recent session, one tree each

`session_panel.py` used to require a session id, and said why in its own
docstring: *a tree of every session at once would not be a tree*. That reason
still holds. What changed is the conclusion drawn from it — the panel now runs
with no session id and draws every recently active session, because refusing to
draw more than one tree is not the same as refusing to draw more than one
session.

```bash
python3 logger/session_panel.py                 # every session active in the last minute
python3 logger/session_panel.py <session id>    # just that one, busy or not
python3 logger/session_panel.py --window 60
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

## The window selects sessions, and each is then drawn whole

A session is drawn when it read a file or reached for a skill in the last
minute. One minute because the panel answers "what is running now", and the
tighter the window the more literally it answers it: a session that has touched
nothing for a minute is not what the reader is watching. The cost is accepted
rather than avoided — a session thinking for longer than a minute blinks out and
returns on its next read. `--window` buys the slower view back for anyone who
wants the last hour on one frame.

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

## Both tables decide "active", and reads sort first

Activity is a read in `file_reads` **or** a `Skill Triggered` row in `logs`,
because the panel draws from both: an agent that reached for a skill and read
nothing is still a node on the tree. That is the same asymmetry
[[Two tables, folded in Python rather than joined in SQL]] handles one level
down, per agent.

The two lists are concatenated — sessions seen in `file_reads` first, then any
seen only in `logs` — rather than interleaved. Each table orders its own by
`MIN(id)`, and an id from one sequence says nothing about where it falls in the
other. Sorting the unplaceable ones last is the rule
[[Where an agent with no parent hangs]] already applies to a branch whose start
time cannot be compared.

## The order has to hold while the frame redraws

Within each table the window is tested with `HAVING MAX(read_at) >= ?` over the
group, never with a `WHERE` over the rows, so `ORDER BY MIN(id)` is the id of
the session's first activity *ever* rather than its first inside the window.
Under a `WHERE` that id would climb as the window slid forward and the sessions
would reorder underneath whoever was reading them, once a second. It is the
same reason the agents inside one tree are ordered by first read and never by
most recent.

Neither query uses an index. That is the bet
[[The panel counts the whole table every second]] already makes, and this one
runs once per poll rather than once per session drawn.

## Resolved every poll, not once at startup

The set of sessions is asked for again on every tick. A session that starts
while the panel is running appears on the next frame, and one that goes quiet
for a minute drops off it — which is what makes the no-argument panel
worth leaving open. The session ids are part of the value the redraw loop
compares against the last tick, so a session entering or leaving redraws the
frame even when every remaining session's rows are unchanged.

When nothing has been active, the panel prints why rather than an empty frame:
an empty frame reads like a panel that has lost its database.

## Pages stay one per session

Each session still gets its own `session-<id>.html` beside the database, and a
frame holding three sessions writes the three files three single-session panels
would have. A shared page could not use a bare agent id as its anchor — an
agent id is only unique inside the session that spawned it — so sharing one
would mean a two-part anchor for no gain. See
[[A truncated id links to the page that spells it out]].
