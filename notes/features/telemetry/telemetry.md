---
type: feature
description: How much context and how many tokens a session actually costs. The file read log, the live session panel and the measured context figure are built — one `file_reads` row per read with a per-model token estimate, a `logs.context_tokens` column read off the transcript, and `session_panel.py`'s self-updating agent tree drawing all three — and the OTEL route to a per-turn cost is still open.
feature: telemetry
status: active
---

# Telemetry

How much context and how many tokens a session actually costs. The feature
exists because several items in [[TODO]] were all asking the same question from
different angles, and none of them belonged to [[logger]], which records *what
happened* rather than *what it cost*.

## What is built: the file read log

Every file read a session makes writes a row to the `file_reads` table, beside
the `logs` table in the same database, carrying the session id, the agent id of
whoever read, the tool, the file, and an estimate of the file's cost in Sonnet
and in Opus tokens. Why it is a second table and not two more columns on the
log row is [[readInOwnTable]].

The read is recognised by the hook that already logs one — [[hook]]'s
`PostToolUse` on Read, Grep, Glob and Bash — so nothing new fires. What is new
is `logger/hook/file_read.py`, which gets the file out of the call (a field for
Read, Grep and Glob; a cautious tokenisation of the command for Bash) and
prices it with `vault_doctor/token_estimate.py`, the same estimator
[[vaultDoctor]] reports note costs with. A read whose file cannot be measured
— a Glob, a Grep across a directory, a command this cannot pick a file out of —
records the read with NULL for both estimates rather than a guess.

Every row also carries `parent_agent_id`, resolved the same way the log line's
is. That is the column the panel below builds its tree from — why it came later
and how the database is migrated for it is in
[[readInOwnTable#The parent agent id came later]].

Reading it back is `logger/file_read_tail.py`, which polls the way
`log_tail.py` does but prints a row as its values joined by `" | "` and nothing
else. The session id is optional: naming one narrows the tail to that session,
and naming none shows every session the table holds. Either way the session id
is a column of its own, printed in full — the rows interleave when no session
is named, and a trimmed id could not be pasted back as the argument that
unmixes them. `--main-only` narrows to the main thread's own reads, with or
without a session:

```bash
python3 logger/file_read_tail.py                  # every session
python3 logger/file_read_tail.py <session id>     # just that one
python3 logger/file_read_tail.py --from-start --main-only
```

### The session panel

`logger/session_panel.py` is the other reader over the same table, and answers
the question a scrolling list cannot: how much has this session spent so far,
and which agent spent it. It polls once a second, redraws one non-scrolling
frame, and takes an optional session id: that one session, or every session
that has logged anything since it opened — one tree each, the active ones
first, and none of them ever leaves — [[oneTreePerSession]].

```bash
python3 logger/session_panel.py            # or <session id> for just that one
```

```
session 0ccf  notes         142 files  1,605,758 opus/xhigh
├─ 3f2a  greeting            31 files    412,004 haiku/none
│  └─ 9b71                    7 files     88,120 sonnet/low
├─ c04d ?  todo, notes       12 files    31,455+ sonnet/high

4 agents · 192 files · 531,579+ sonnet · 1,605,758 opus · 30Aug26-09:41:12
```

The root line is the session, and its numbers are the main thread's own; the
footer is every agent's summed, a different number. One token figure per line,
not two — an agent runs one model, and the word after it names that model and
the effort it ran at ([[effortBesideModel]]), while the footer's names the
estimate column ([[costedByModelRan]]). A red `?` is a parent that could not be
resolved ([[orphanAgentPlacement]]), `+` is at least this much because some
reads were not measured, and `null` is none measured — never a zero.

The names in yellow after each id are the skills that agent reached for, oldest
first, a repeated skill named once. They come from the `Skill Triggered` rows
in `logs`, folded onto the reads by `agent_id` rather than joined — with the
placement rules, the narrow-pane cut, and the skills the harness loads that
nobody reached for, all in
[[foldInPython]].

The third column, `ctx`, is the one figure here that is recorded rather than
estimated, the only one that falls on a compaction, and not the token column in
other units — it adds to nothing: [[contextMeasuredReadsEstimated]].

Each four-character id is an OSC 8 hyperlink to `session-<id>.html` beside the
database, spelling the full ids out and listing every read behind each count —
**Ctrl+click in Terminator** ([[truncatedIdLinks]]). The panel owns the pane
([[panelOwnsPane]]), prints plain frames when piped, and sits beside `log_tail.py` in the saved layout [[panelInTerminator]] carries.

The token estimate is the *whole file*, characters over a constant, so it is a bound and not a count ([[tokensPerCharacter]]) — and a partial read names its window while keeping that figure ([[partialReadsNamedNotDeducted]]). A call that named no file is costed from what it printed instead ([[outputMeasuredWhenNoFile]]).

## What is still open

- **OTEL as the source.** Claude Code emits `claude_code.api_request` events
  with `input_tokens`, `output_tokens` and `cache_read_tokens` when
  `CLAUDE_CODE_ENABLE_TELEMETRY` is set; aggregating those by `session_id` is
  the cheapest route to a real number rather than an estimated one.
- **A budget, not a limit.** Keeping a session under ~120k is a habit to
  measure — `ctx` is the figure to measure it against — not one to enforce.

Where this touches other features: [[hook]] owns the trigger points a turn
boundary measurement would need, and [[logger]] owns the `logs` table this one
sits beside.

## Decisions
- [[readInOwnTable]] — why `file_reads` is separate from `logs`, why both rows are written, and why the parent column came later
- [[panelOwnsPane]] — the alternate screen, one write per frame, and what happens on Ctrl+C or a pipe
- [[panelCountsEverySecond]] — a fresh connection and a full re-aggregate every poll, and why a NULL is never a zero
- [[orphanAgentPlacement]] — the session as the root, and the five agents that do not hang under their named parent
- [[truncatedIdLinks]] — OSC 8, the local page it opens, and Terminator's Ctrl+click
- [[foldInPython]] — why the skills under each agent are a second query and not a JOIN, and which kind of loaded skill it can and cannot see
- [[oneTreePerSession]] — what the panel draws with no session id: the one minute window, why the sessions are stacked rather than merged, and why the window picks sessions and not agents
- [[costedByModelRan]] — why each line shows one token figure rather than both estimates, where the model comes from, and what an agent that never said what it ran prints
- [[effortBesideModel]] — why the panel writes the effort into that same word as `sonnet/low` while the page gives it a column, why it is a query and a fold of its own, and why only the page names the two ways an effort can be missing
- [[contextMeasuredReadsEstimated]] — where the `ctx` figure comes from, why the hook reads it rather than the panel, why it is a `logs` column, why it must not be compared with the token estimate beside it, and why the footer carries no total of it
- [[partialReadsNamedNotDeducted]] — why a partial read is named in a `read_range` column rather than having its estimate scaled down, which calls count as partial, and why Claude Code's own truncation is not among them
- [[outputMeasuredWhenNoFile]] — why a read that named no file is costed from what the call printed rather than left unmeasured, what `estimate_of` holds, and the counts showing 99.8% of unmeasured rows were pipelines

## Open work
See [[telemetryTODO]].
