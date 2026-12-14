---
type: feature
description: How much context and how many tokens a session actually costs. `panel/` is the whole of it — one `file_reads` row per read measured in characters, an `events.context_tokens` column read off the transcript, a `usage_limits` row per subscription limit the status line reports, a `compactions` row per compaction with the context either side of it, and `panel/panel.py`'s self-updating agent tree drawing lineage, context and read cost per agent under a row of those limits. The OTEL route to a per-turn cost is still open.
feature: telemetry
status: active
---

# Telemetry

How much context and how many tokens a session actually costs. The `panel/`
package is the whole of it: [[hook]] scripts and a status line command feeding
four tables and one panel reading them back — [[projectOverview]] has the file
map, [[dataTypes]] the columns.

## What is built: the file read log

Every file read a session makes writes a row to the `file_reads` table, beside
`events` in the same database, carrying the session id, the agent id of
whoever read, the tool, the file, and how many characters were read. Why it is
a second table and not more columns on the event row is [[readInOwnTable]].

The read is recognised by the hook that already sees it — [[hook]]'s
`PostToolUse` on Read, Grep, Glob and Bash — so nothing new fires.
`panel/hook/file_read.py` gets the file out of the call and measures what the
call handed back: the characters that actually reached the context, counted per
response shape, with the file on disk as the fallback for a call that returned
nothing ([[measureWhatReachedContext]]). The token figure is derived at render,
per model family, characters over a constant ([[tokensPerCharacter]]), and
`read_range` names which part of the file the row is about.

Every row also carries `parent_agent_id`, what the panel builds its tree from.

## The session panel

`panel/panel.py` answers the question a scrolling log cannot: how much has this
session spent so far, and which agent spent it. It polls once a second, redraws
one non-scrolling frame, and takes an optional session id: that one session, or
every session that has written anything in the last minute — one tree each, the
active ones first, and none of them ever leaves — [[oneTreePerSession]]. It is
started as `python3 ~/.claude-panel/panel.py` — [[launcherFollowsCode]].

```
session 23% ↻Sun 14:00 · week 41% ↻Thu 09:00 · Fable 30% ↻Thu 09:00
claude_harness/panel-search
0ccf/notes compacted 2×          3 files->2.0M Op/xhi        383.4k ctx
  notes
├─ 3f2a/Explore compacted 1×     1 files->400.0k Ha/non       40.1k ctx
│    ⌂ agent-ae817c5c6029dba2d
│  └─ 9b71/helper                1 files->87.5k So/low          9.9k ctx
└─ c04d ?/runner                 2 files->30.0k ??/hig           null ctx
     todo, notes

4 agents · 7 files · 517.5k+ So · 2.0M Op · 01Sep26-10:49
```

The root line is the session, and its numbers are the main thread's own; the
footer is every agent's summed, a different number. One token figure per line,
not two — an agent runs one model, and the two coloured letters after it name
that model and the effort it ran at ([[effortBesideModel]]), while the footer
names the family each sum is billed in ([[costedByModelRan]]). Every figure is
cut to one decimal past a thousand ([[shortFigures]]), and the `->` ties a
token figure to the files it cost ([[tokensJoinToFiles]]). A red `?` after an
id is a parent that could not be resolved ([[orphanAgentPlacement]]), a red
`??` where the model word goes is an agent that never said what it ran, `+` is
at least this much because some reads were not measured, and `null` is none
measured — never a zero ([[panelCountsEverySecond]]). The top line is the
subscription's usage and when each window resets — [[usageFromStatusLine]].

A session holding more than five agents draws its five dearest alone, flat and
most expensive first, over a grey `… N more agents` — [[dearestAgentsWhenOverCap]].
The footer counts and sums every agent, drawn or not. `--search` draws all of
a picked session's agents, scrolled when taller than the pane — [[searchPicksSession]].

The yellow line under an agent names the skills it reached for, oldest first,
each once, folded onto the reads by `agent_id` — [[foldInPython]], which also
covers the narrow-pane cut and which loaded skills the panel can and cannot see.

The third column, `ctx`, is recorded rather than estimated, adds to nothing,
and the footer never sums it ([[contextMeasuredReadsEstimated]]); a pane too
narrow for all three columns shows it alone ([[contextOutlastsReads]]). A
compaction cuts the skills and the token figure too, and a grey `compacted 2×` after the session's name, or a subagent's, counts that agent's own — [[cutAtTheCompaction]].

The panel owns the pane ([[panelOwnsPane]]), prints plain frames when piped,
and has a saved Terminator layout in [[panelInTerminator]].

Every id on a frame is an OSC 8 link into `session-<id>.html`, written beside
the database from the same tick that drew the frame: a section per agent, its
full id, and every read it made spelled out — [[truncatedIdLinks]].

## What is still open

- **OTEL as the source.** Claude Code emits `claude_code.api_request` events
  with `input_tokens`, `output_tokens` and `cache_read_tokens` when
  `CLAUDE_CODE_ENABLE_TELEMETRY` is set; aggregating those by `session_id` is
  the cheapest route to a real number rather than an estimated one.
- **A budget, not a limit.** Keeping a session under ~120k is a habit to
  measure — `ctx` is the figure to measure it against — not one to enforce.

Where this touches other features: [[hook]] owns the trigger points a turn
boundary measurement would need, and [[agentIds]] owns the parent column the
tree hangs on.

## Decisions
- [[readInOwnTable]] — why `file_reads` is separate from `events`, and why both rows are written
- [[panelOwnsPane]] — the alternate screen, one write per frame, and what happens on Ctrl+C or a pipe
- [[panelCountsEverySecond]] — a fresh connection and a full re-aggregate every poll, and why a NULL is never a zero
- [[orphanAgentPlacement]] — the session as the root, and the five agents that do not hang under their named parent
- [[foldInPython]] — why the skills under each agent are a second query and not a JOIN, and which kind of loaded skill it can and cannot see
- [[dearestAgentsWhenOverCap]] — the five-agent cap, what ranks the survivors, why they are drawn flat, and how the cap's count and the pane's become one line; and [[searchPicksSession]] — `--search`: which sessions it lists, the figures and colours on each row, how it asks, why only a searched session is drawn with every agent, how it scrolls when taller than the pane, and when it refuses
- [[oneTreePerSession]] — what the panel draws with no session id: the one minute window, why the sessions are stacked rather than merged, and why the window picks sessions and not agents; and [[projectAboveSession]] — the `<project>/<worktree>` line above each session, the `events.project` column behind it, and the `⌂` line under a subagent in a worktree of its own
- [[costedByModelRan]] — why each line shows one token figure rather than both estimates, where the model comes from, and what an agent that never said what it ran prints
- [[effortBesideModel]] — why the panel writes the effort into that same word as `So/low`, and why it is a query and a fold of its own
- [[shortFigures]] — why every figure past a thousand is cut to `1.0k`, `2.0M` or `1.0B`, and what keeps the whole number
- [[tokensJoinToFiles]] — why the `->` replaces a gutter between the files count and what they cost, and what it does to the alignment
- [[contextMeasuredReadsEstimated]] — where the `ctx` figure comes from, why the hook reads it rather than the panel, why it must not be compared with the token estimate beside it, and why the footer carries no total of it
- [[contextOutlastsReads]] — why a narrow pane drops the `files->tokens` pair and keeps `ctx` alone
- [[measureWhatReachedContext]] — why `chars` counts what the call handed back rather than the file it read, how each response shape is counted, and what `read_range` and `estimate_of` mean now
- [[truncatedIdLinks]] — OSC 8, the local page each id opens, why it is a file rather than a server, and Terminator's Ctrl+click; and [[contextClickOpensStats]] — a click on a session's `ctx` swapping the pane for its subagents by model and effort, each group's contexts as a box plot on one scale, a click on a group's row listing its subagents largest context first, and the mouse report that carries the click, scenarios in [[contextStatsCriteria]]
- [[cutAtTheCompaction]] — why the skills and the token figure are cut at a session's last compaction, where the boundary is stored, why the agent rows are not cut, and why the page still lists the dropped reads
- [[compactionsInOwnTable]] — the page's `before -> after` context per compaction: why a `compactions` table fed from the transcript's boundary record rather than the `events` rows, what each figure measures, and which compactions get no row
- [[usageFromStatusLine]] — the top usage row: why Claude Code's status line feeds it, which reading of a window wins across sessions and where the newest ask cuts it, why a spent window prints `null`, and why a headless Claude Code is asked for the Fable week and the session and week beside it; and [[fableWeekFromGetUsage]] — how that slot is asked of a headless Claude Code once a minute, so the panel reads no token and sends nothing itself, and why there is no opt-in
- [[perUserDataFolder]] — where the database, the pages and the lineage files are kept: `~/.claude-panel/` for an installed copy, `panel/db` for a checkout that keeps one; [[ownerOnlyFolder]] — why that folder and every directory in it is made `0700`, and one already there keeps its mode; and [[versionInFileName]] — the schema version a changed column raises, the `panel-v3.db` it names, and the panel's line while another version is being written
- [[launcherFollowsCode]] — `python3 ~/.claude-panel/panel.py`: the launcher a session start copies in, the `code_root` file it follows, and why that pointer never moves back to an earlier release
- [[setupKeepsStatusLine]] — `/claude-panel:setup`: the status line it registers in `settings.json` behind a copy, the `keep` or `skip` asked when another is registered, and the `claude-panel` command it links

## Open work
See [[telemetryTODO]].
