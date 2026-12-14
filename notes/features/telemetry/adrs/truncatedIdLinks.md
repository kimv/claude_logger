---
type: decision
description: Why the session panel makes each four-character id, and the session line's name beside its id, an OSC 8 hyperlink to a local HTML page rather than a server or a printed full id, why the page is headed by the session's full id and name alone, the three details that make the escape sequence actually work, why the page lists an agent's reads dearest first, and why Terminator needs Ctrl+click.
feature: telemetry
status: active
---

# A truncated id links to the page that spells it out

Every id on the panel is boxed to four characters, because that is what makes
the columns line up and it is what the log has always done — see
[[dataTypes]] and `log_format.last4`. Four characters cannot be pasted into
anything. So each one is a hyperlink.

## OSC 8, and nothing else

The escape sequence `ESC ] 8 ; params ; URI ST` makes a run of text clickable
without changing what it looks like. Terminator is VTE-based, and turns VTE's
`allow-hyperlink` on unconditionally, so it works here with no configuration at
all.

The alternative in Terminator is its `URLHandler` plugin system — a regex over
the rendered text, and a callback turning a match into a URL. It was rejected
twice over. It only ever sees what is on screen, so it would have to reconstruct
a full id from four characters through some side channel; and a regex narrow
enough to match a four-character id would also match the token counts, the
timestamps and half the file names on the same frame. It is also not a fallback
for OSC 8: Terminator opens an OSC 8 URI with `prepare=False`, which bypasses
every `url_handler` plugin.

## Three details, without which it nearly works

**`id=` carries the full agent id.** Without one, VTE invents an id per
emission, so the underline that groups a link on hover breaks apart on every
redraw — once a second. With a stable id, an agent's whole link highlights
together and survives the frame being repainted.

**The link is closed explicitly.** An SGR reset does not close it: VTE clears
the hyperlink attribute in three places and a colour change is not one of them.
A link left open makes every glyph after it — connectors, numbers, the footer —
clickable to the last id. This is also why `paint()` goes *inside* the
hyperlink and never around it.

**Both sequences end with ST**, not BEL, which is what the specification asks
for.

**Only `[A-Za-z0-9_-]` of an id reaches `id=`, and the fragment is
percent-encoded.** A session id comes from argv, and a `;` or `:` in it splits
the escape's parameters while an ESC ends it early.

## A local file, not a server and not a printed id

The link opens an HTML page written beside the database, one per session,
giving each agent a section of its own: the full id, the summary the panel
prints, and under it one row per read naming the file, the part of it that was
asked for and what that cost. The id's link carries the fragment naming that
agent's section, so a four-character id on the panel opens straight into the
list behind it.

## The session line links its name too

The session line is its id and name and nothing else, so both are the link: a
four-character id alone is a small thing to aim a click at. The two are wrapped
apart under one `id=`, so they highlight as one run, and a name cut to the pane
is wrapped again after the cut. The page is headed by the session's full id and
its name, with no word in front of either, as the line it opens from is.

## The dearest read first, not the first read

An agent's rows are sorted by what each read cost, largest at the top. The
question the page is opened with is which reads spent the context, and a list
in log order answers it only by being read to the end — on an agent with a
hundred rows, that buries the answer under the cheap greps that happened to run
early. It is the same ranking [[dearestAgentsWhenOverCap]] makes between
agents, one level down: an unmeasured read ranks below every figure rather than
as a zero ([[panelCountsEverySecond]]), and ties keep the order the reads were
logged in.

Ranking is on the characters, unlike the agent leaderboard, because every read
row of one agent prints its tokens through that agent's one family constant —
the model that ran is an agent's property, not a read's ([[costedByModelRan]])
— so the measurement and the printed figure rank identically. The sort lives in `panel/page.py`
rather than in the query, because the reads ride a poll shared with the totals
and that poll's order is what keeps `first_id` stable ([[foldInPython]]).

A small HTTP server would give tidier URLs and live data, and would put a
socket and a thread inside a script that is otherwise a poll loop — and the
link would stop working the moment the panel was closed. A `data:` URL would
need no file at all, but Firefox refuses to navigate to one from the command
line. A `file://` URL is what `xdg-open` hands to the browser, and it keeps
working after the panel is gone.

Simply printing the full id instead was the other option. It costs 36 columns
on every line of a panel whose whole point is that the numbers line up, so
`--hyperlink never` prints the same four characters, unlinked.

The page is rewritten only when the aggregate rows change. It is derived
entirely from those rows, so "the rows are equal" and "the page is identical"
are the same statement, and the panel already has both to compare. The
individual reads ride on the same poll for exactly that reason: a page that
queried for its own list could show a read the count above it had not caught up
to, and `render` would no longer be a function of its arguments. It is
written to a temporary name and `os.replace`d, so a browser reading it mid-write
gets the old page or the new one; the temporary name carries the process id, so
two panels on one database never write through each other's file. It reloads
itself every five seconds from a script, so a tab left open follows the session
rather than freezing at the moment it was clicked. A meta refresh cannot do
that: every link opens the page at a `#fragment`, and Chromium treats a refresh
to the same URL with a fragment as a jump to the anchor, never a reload.

The frame the panel prints on its way out keeps its links, since the pages
outlive the panel. Each section's summary spells out what the frame abbreviates
— the model and the effort as stored, markers included, and for a red `?` the
parent value the rows hold, which names the cause
([[orphanAgentPlacement]], [[effortBesideModel]]).

The file is named after the session id, which came from argv, so the name is
reduced to characters that cannot traverse a path and the resolved path is
checked to still sit in the directory it was meant for.

## Clicking it, in practice

**Terminator needs Ctrl+left-click** unless *Preferences → Global → "Open links
with a single click"* is turned on. There is no right-click "Open link" for
these — Terminator's popup menu is built from its regex matcher and never
consults the hyperlink — so Ctrl+click is otherwise the only gesture.

The panel's own mouse report ([[contextClickOpensStats]]) leaves this as it
was. Terminator opens the link on Ctrl+click before VTE sees the press, then
VTE reports it with the Ctrl bit set, and the panel ignores every press with
a modifier held. A plain click on an id reaches the panel and does nothing.
What the report does change is selection: while the panel runs, dragging
selects text only with Shift held.

No terminal can be asked whether it understands OSC 8; the specification says
so outright. So `--hyperlink` follows `ls --hyperlink`: `auto` means whenever
stdout is a terminal, `always` for the cases that guess gets wrong, and `never`
turns off both the escapes and the page. The page path is in `--help`, so it can
always be opened by hand.

## Related
- [[telemetry]] — the feature this belongs to
- [[panelOwnsPane]] — the rest of what the panel does to a terminal
- [[orphanAgentPlacement]] — the causes the page spells out that the frame only marks
