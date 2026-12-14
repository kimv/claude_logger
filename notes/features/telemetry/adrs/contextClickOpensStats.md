---
type: decision
description: What a click on a session line's `ctx` figure does — the pane swaps to that session's subagents counted by model family and effort, each group's contexts drawn as a box plot (whiskers to the smallest and largest, the box from quartile to quartile, the median marked) on one shared scale, labelled at 0, its midpoint and its maximum, a grey tick wherever 200k or 1M tokens fall inside that scale and the box plot leaves the cell blank, labelled in the header too, since no subagent's context window is recorded, beside its five figures, a group with one measured context printing it once under `med`, a `read` column after `max` giving the group's share of the characters the session's reads handed back, the main thread's in the whole and none cut by a compaction, `<1%`, `>99%`, `0%` and grey `null` at its edges, a row ending in grey `N compacted` for the group's subagents that compacted, whose contexts understate how full they ran, with `← back to the panel` on line 0 to return, and a click on a group's row listing its subagents largest context first, each id an OSC 8 link to its section of the session's page and each context in one column, under `← back to the stats`, scrolled like `--search` with that back line kept at the top — how the click reaches the panel through xterm's mouse report (modes 1000 and 1006, `panel/mouse.py`), why only a plain left press counts and Ctrl+click is left to the terminal's links, why the wheel is read off the same report, and what a narrow or short pane drops.
feature: telemetry
status: active
---

# A click on a session's context opens its subagent stats

The session line's `ctx` is the main agent's own context. Clicking it
swaps the pane for that session's subagents, grouped by model and effort.
The question it answers is what the main agent's delegation looked like,
how full each kind of subagent ran and how much of the session's reading
each kind did. Clicking a group's row lists that group's subagents, and
clicking the first line of either view goes back one.

```
← back to the panel
0bf3/MozartRun1  171.7k ctx
294 subagents

             0                 126.6k     200.0k 253.2k     min      q1     med      q3     max  read
Op/max  131         ├────████┃██───────────────┤          42.2k   75.9k   95.8k  109.9k  213.0k   28%
Op/xhi   19           ├───██┃██────────┤     ┊            55.8k   78.5k   95.3k  103.9k  160.1k    7%
Op/hig   28        ├──███┃█────┤             ┊            35.6k   53.3k   71.2k   79.5k  110.7k    9%
Op        1  null                                                                                  0%  1 null
Fa/xhi   32            ├─────██┃███───┤      ┊            62.9k   99.8k  109.9k  126.6k  156.9k   14%
Fa/hig   83          ├────██┃████─────────────────────┤   48.3k   78.2k   92.2k  114.5k  253.2k   40%          4 compacted
```

`panel/subagent_stats.py` groups the subagents, `panel/stats_format.py`
draws the view, `panel/stats_bar.py` draws each group's bar and the labels
over it, `panel/group_list_format.py` draws a group's list, and
`panel/views.py` decides which of the three displays the pane shows.

## What is clicked, and what goes back

The target is the `ctx` figure and its unit on a session's own line, every
cell of the column, its padding included. It is not the whole line, because
the id and the name are already the links into the page
([[truncatedIdLinks]]). A subagent's `ctx` opens nothing. A session line the
pane cut off, or a pane too narrow to print the column
([[contextOutlastsReads]]), has no target.

`panel_format.laid_out` returns the frame with a `Target` per session line
naming those cells. They are measured from the same column widths the line
is drawn with, so the click and the drawing cannot disagree. `panel.drawn`
moves them down past the usage row and the version notices, and on a
`--search` frame taller than the pane `Scroll.line_at` says which frame line
a screen row shows.

In the stats view, line 0 is always `← back to the panel`, at every height,
and a click anywhere on that line goes back. Every cell of a group's row,
from its label to its last drawn cell, lists that group's subagents.
`stats_format.laid_out` returns a `GroupTarget` per row left on the view,
measured off the row as it is fitted to the pane, so here too the click and
the drawing cannot disagree, and a row the pane cut has none. A click on the
session line, the count, a blank, the header or past a row's end does
nothing.

## What the view shows

- **The count** is every subagent the tree holds, nested ones included and
  the main thread not: the same count `--search` lists ([[searchPicksSession]]).
- **A group** is a model family, as `model_family.name` words it, plus the
  effort. No effort and `UNKNOWN_EFFORT` are one group, whose label is the
  model word alone. Groups are ordered Opus, Sonnet, Haiku, Fable, then
  unknown, and within a family from the highest effort down, with no effort
  last. Labels and colours are the frame's own `Op/xhi`
  ([[effortBesideModel]]).
- **The box plot** draws the group's five figures. The whiskers `├─` and
  `─┤` reach the smallest and the largest subagent context, the box `█`
  runs from the lower quartile to the upper, and `┃` marks the median in
  it. A quartile in the same cell as an extreme covers that whisker's end,
  and a group with one measured context draws the median mark alone. The
  ASCII set draws `|-`, `=` and `#`. Every row shares one scale, from 0 at
  the left to the largest subagent context in the view at the right, so the
  rows compare by length. The main agent's own context does not set the
  scale, since it is not one of the subagents being compared.
- **The whiskers reach the extremes.** They are not cut at 1.5 times the
  box's length with the rest drawn as outliers. The largest subagent is the
  one nearest the context limit, so it stays on the whisker, where it
  cannot be mistaken for a stray cell.
- **The header labels the scale** in grey: `0` over the bar's first cell,
  the largest context ending over its last, the figure of each context
  window inside the scale centred over its tick, and half the largest
  context, rounded to a
  whole token as the figures are, centred over the cell a context of that
  size is drawn in. That cell is the box plot's own, so the labels and the
  rows cannot disagree about where the middle or a window is. A scale of 0, every
  context measured at nothing or none measured at all, has no midpoint
  label: the box plot draws every context in the first cell, which the `0`
  already labels.
- **The context windows are ticked.** A grey `┊`, `:` in ASCII, marks
  where 200,000 and 1,000,000 tokens fall on every drawn bar, in the cell a
  context of that size is drawn in, for each of the two the scale reaches.
  The box plot's marks win: a tick shows only in a cell the box plot leaves
  blank, before its low whisker or after its high one, and a row drawn as
  grey `null` has none. A window on the bar's last cell, a scale of exactly
  200k, still ticks every row that ends short of it.
- **The windows are fixed, not each model's own**, because no subagent's
  window is recorded anywhere. A model is stored as `claude-opus-5-5`, the
  `[1m]` suffix that names a 1M window turned up only in an older database
  and never in `panel-v3.db`, and subagents have run past 200k, up to 265k,
  so no 200k limit can be assumed either. Kim chose the two fixed ticks over
  a per-model window the panel cannot know.
- **The five figures** are `min`, `q1`, `med`, `q3` and `max`, in columns
  under those heads. A quartile is read on the straight line between the
  two contexts it falls between, as `statistics.quantiles` does with
  `method="inclusive"`, and each figure is rounded to a whole token. There
  is no mean: one very large subagent drags a mean away from the middle of
  its group, and the median stays there.
- **One measured context prints once.** A group with a single measured
  context, a lone subagent or one beside unmeasured ones, has five equal
  figures, so the row prints that context once, right-aligned under `med`,
  and leaves the `min`, `q1`, `q3` and `max` cells blank. Its share,
  its `N null`, its `N compacted` and every other row keep their columns.
- **Each group's share of the session's reading** is right-aligned under
  a grey `read` head after `max`, a whole percent: the characters its
  subagents' reads handed back ([[measureWhatReachedContext]]) over the
  characters every agent of the session read, the main thread included.
  The main thread is in no group, so the shares add up to less than 100%
  and the rest is the main thread's. A subagent's reads count once, in its
  own group, and a nested subagent's are never added to its parent's.
  Characters add across model families where token estimates do not, so
  one share is taken over opus and sonnet reads alike, and the rule of
  [[costedByModelRan]] that the two estimates are never added still holds.
- **The share counts every read the session made**, the ones its last
  compaction dropped included, unlike the frame's figures
  ([[cutAtTheCompaction]]). The view counts every subagent the session ran,
  so its reading is every read they made: taken after the cut, a group
  whose subagents all ran before it would read `0%`.
- **A share's edges.** A share that rounds to 0% or 100% without being it
  prints `<1%` or `>99%`, so a `0%` or a `100%` is exact. A group whose
  subagents read nothing, or read only responses measured at nothing,
  prints `0%`. A group whose every read went unmeasured prints grey
  `null`, never `0%` ([[panelCountsEverySecond]]). A group with only some
  reads unmeasured is given its share of the measured characters, unmarked:
  the unmeasured reads sit on both sides of the fraction, so they could move
  it either way, and a `+` would claim a direction. A view where no group
  has a share to print, because the session's reads handed back no measured
  character or every group's reads went unmeasured, has no `read` column.
- **Unmeasured contexts** count toward the group but stay out of all five
  figures, and a grey `N null` follows the figures and the share. A group
  with nothing measured draws grey `null` where its bar would be. A NULL is
  never a zero ([[panelCountsEverySecond]]).
- **Compacted subagents are counted** at the end of the row, in a grey
  `N compacted` after any `N null`: how many of the group's subagents
  compacted at least once, each counted once however often it compacted. A
  subagent's context is how full it was when last measured
  ([[contextMeasuredReadsEstimated]]), and a compaction throws most of it
  away, so a compacted subagent's context understates how full it ran. Its
  figure is a floor, and it pulls its group's box plot and figures low. The
  count says how many of a group's contexts are floors. Each subagent's
  count is its own `compact` rows, never the session's or its parent's
  ([[cutAtTheCompaction]]). A row where none compacted prints nothing there.
  The count has a column of its own past the widest `N null`, so it starts
  in the same place on every row that has one, nulls or not.

The view is drawn again from each tick's poll, as the frame is, so it
follows the session while it runs. If the session drops out of the polls,
the pane shows the panel again.

A narrow pane drops the figure columns, the share and the grey counts
after them first, then the bar once it would be under ten cells, leaving
the label and the count. A label over the bar needs a blank between it and
each label already placed: the two ends go first, then each window's
figure, then the midpoint. A bar too narrow for a window's figure or the
midpoint goes without it, a window's figure wins where it and the midpoint
would collide, and the narrowest bars read `0` and the maximum alone. A
window's tick stays on the rows when its figure goes. A short pane cuts
rows from the foot. The stats view does not scroll, and the scroll
keys do nothing while it shows.

## A group's subagents, listed

```
← back to the stats
0bf3/MozartRun1  171.7k ctx
Op/max  131 subagents, largest context first

8ed8/Plan step 8 work packages       213.0k ctx
de72/Build P5b outlet-levels doc     165.8k ctx
2caa/Build P6b, text and JSON        159.1k ctx
c624/Draft 2 of the table of outle…  153.1k ctx
↓ 127 lines
```

A click on a group's row swaps the stats for that group's subagents. The
question it answers is which of them ran fullest, and which ones those were.

- **The lines.** Line 0 is `← back to the stats`, `<- back to the stats` in
  ASCII. Then come the session line as the stats view draws it, the group's
  label as its row writes it with `N subagents, largest context first`, a
  blank, and a line per subagent of the group, nested ones included.
- **Largest context first.** Ties keep the tree's drawing order. An
  unmeasured context sorts after every measured one and prints grey `null`,
  never a zero ([[panelCountsEverySecond]]).
- **A subagent's line is the frame's label**, drawn by
  `panel_format.agent_label` with no connectors: the four-character id, its
  `/name` cut at `NAME_LIMIT` and nothing for one never named, a red `?` for
  a parent the rows never settled, and grey `compacted N×` after the name
  for one that compacted, whose context is then a floor. Its context and grey
  `ctx` follow, right-aligned in one column past the widest label.
- **Each id links to its page** as the frame's own id does
  ([[truncatedIdLinks]]): an OSC 8 link carrying the full id, to that
  subagent's section of the session's page. The frame carries the pages its
  ids link into (`Frame.pages`), so the list links into the same file, and a
  session the panel wrote no page for, or a run with `--hyperlink never`,
  links nothing. A plain click on an id does nothing, and Ctrl+click is the
  terminal's.
- **Back.** A click on line 0 goes back to the stats, not to the panel, and
  from there `← back to the panel` goes back as before. A click on any other
  line of the list does nothing.
- **It scrolls** as a `--search` frame does ([[searchPicksSession]]), with
  `panel/scroll.py`: `↑` `↓`, `PgUp` `PgDn`, `Home` `End` and the wheel. The
  back line stays at the top so it can always be clicked, and the grey count
  of the lines out of sight takes the bottom line, since the list has no
  footer. A list opened again starts at its top.
- **Each tick redraws it** from the tick's poll. If the session drops out of
  the polls, the pane shows the panel. If the session no longer holds a
  subagent of that group, it shows the stats.
- **A narrow pane** cuts each name first, as the frame does, keeping a
  compaction count whole beside the id while it fits. The context column
  stays until it would leave less than an id's four cells beside it, and
  then each label prints alone, cut to the pane. A pane too short for a line
  of the list under the back line shows the back line alone.

## How a click reaches the panel

xterm's mouse report: `CSI ?1000h` has the terminal report each press and
release, and `CSI ?1006h` writes each report as decimal
`ESC [ < button ; column ; row M`, so a cell past column 223 still arrives.
VTE, and so Terminator, speaks both. `panel/mouse.py` reads a report out of
whatever `panel/keys.py` read off stdin.

- **Only a plain left press counts.** Releases, the middle and right
  buttons, drags, and any press with Shift, Alt or Ctrl held are consumed
  and ignored. Terminator opens an OSC 8 link on Ctrl+click and then still
  passes the press on, so VTE reports it with the Ctrl bit set. Ignoring
  modifiers keeps Ctrl+click on an id opening its page and nothing else.
- **The wheel comes through the same report.** A terminal reporting the
  mouse stops turning the wheel into arrow keys, so a notch up or down is
  read as `↑` or `↓`, and `--search` still scrolls ([[searchPicksSession]]).
- **Reporting is on only while someone can click.** The panel turns it on
  whenever it reads the keyboard: for `--search`, and for the default panel
  when stdin is the terminal the frames are painted on and the panel holds
  its foreground. A panel started with `&` would otherwise be stopped by
  `SIGTTOU` as it took the terminal, and one painting on another terminal
  would leave that terminal reporting clicks nobody reads. Reporting goes off
  in the teardown before the keyboard's mode is put back, however the panel
  ends ([[panelOwnsPane]]), and any report still unread is thrown away then,
  so none reaches the shell. A piped run neither reads keys nor asks for
  reports.
- **The older report format is swallowed.** A terminal without mode 1006
  sends `ESC [ M` and three raw bytes. That report is taken whole and means
  nothing: no click registers there, and its bytes never read as `j` or `k`.
- **Selecting text takes Shift** while the panel runs. That is the cost of
  any program that reads the mouse.

An OSC 8 link cannot do this. Its URI goes to the browser, never back to
the program that printed it.

## Related
- [[telemetry]]: the feature this belongs to
- [[contextStatsCriteria]]: the scenarios, and the test proving each
- [[cutAtTheCompaction]]: where each subagent's own compaction count comes
  from, and the cut the read share does not take
- [[costedByModelRan]]: why token estimates are never added across model
  families, which the share, counted in characters, leaves standing
- [[panelOwnsPane]]: the teardown that also ends the mouse report
