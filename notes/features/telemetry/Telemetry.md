---
type: feature
description: How much context and how many tokens a session actually costs. The file read log, the live session panel and the measured context figure are built — one `file_reads` row per read with a per-model token estimate, a `logs.context_tokens` column read off the transcript, and `session_panel.py`'s self-updating agent tree drawing all three — and the OTEL route to a per-turn cost is still open.
feature: telemetry
status: active
---

# Telemetry

How much context and how many tokens a session actually costs. The feature
exists because several items in [[TODO]] were all asking the same question from
different angles, and none of them belonged to [[Logger]], which records *what
happened* rather than *what it cost*.

## What is built: the file read log

Every file read a session makes writes a row to the `file_reads` table, beside
the `logs` table in the same database, carrying the session id, the agent id of
whoever read, the tool, the file, and an estimate of the file's cost in Sonnet
and in Opus tokens. Why it is a second table and not two more columns on the
log row is [[A read is measured in its own table]].

The read is recognised by the hook that already logs one — [[Hook]]'s
`PostToolUse` on Read, Grep, Glob and Bash — so nothing new fires. What is new
is `logger/hook/file_read.py`, which gets the file out of the call (a field for
Read, Grep and Glob; a cautious tokenisation of the command for Bash) and
prices it with `vault_doctor/token_estimate.py`, the same estimator
[[Vault-doctor]] reports note costs with. A read whose file cannot be measured
— a Glob, a Grep across a directory, a command this cannot pick a file out of —
records the read with NULL for both estimates rather than a guess.

Every row also carries `parent_agent_id`, resolved the same way the log line's
is. That is the column the panel below builds its tree from — why it came later
and how the database is migrated for it is in
[[A read is measured in its own table#The parent agent id came later]].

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
first, and none of them ever leaves — [[Every recent session, one tree each]].

```bash
python3 logger/session_panel.py            # or <session id> for just that one
```

```
session 0ccf  notes         142 files    1,605,758 opus
├─ 3f2a  greeting            31 files      412,004 sonnet
│  └─ 9b71                    7 files       88,120 sonnet
├─ c04d ?  todo, notes       12 files       31,455+ sonnet

4 agents · 192 files · 531,579+ sonnet · 1,605,758 opus · 30Aug26-09:41:12
```

The root line is the session, and its numbers are the main thread's own; the
footer is every agent's summed, which is a different number. One token figure
per line, not two — an agent runs one model, and the word after the figure
names it ([[An agent is costed by the model it ran]]). A red `?` is a parent
that could not be resolved ([[Where an agent with no parent hangs]]), `+` is at
least this much because some reads were not measured, and `null` is none of
them measured — never a zero.

The names in yellow after each id are the skills that agent reached for, oldest
first, a repeated skill named once. They come from the `Skill Triggered` rows
in `logs`, folded onto the reads by `agent_id` rather than joined — with the
placement rules, the narrow-pane cut, and the skills the harness loads that
nobody reached for, all in
[[Two tables, folded in Python rather than joined in SQL]].

The third column, `ctx`, is the one figure here that is recorded rather than
estimated, the only one that falls on a compaction, and not the token column in
other units — it adds to nothing: [[Context is measured, the reads are estimated]].

Each four-character id is an OSC 8 hyperlink to `session-<id>.html`, written
beside the database, which spells the full ids out — **in Terminator that needs
Ctrl+click** ([[A truncated id links to the page that spells it out]]). The
panel takes the alternate screen and gives it back on exit
([[A panel owns its pane]]), and prints plain frames when piped.

The token estimate is the *whole file* and is characters over a constant, so it
is an upper bound rather than a count: [[Tokens estimated per character]].

## What is still open

- **OTEL as the source.** Claude Code emits `claude_code.api_request` events
  with `input_tokens`, `output_tokens` and `cache_read_tokens` when
  `CLAUDE_CODE_ENABLE_TELEMETRY` is set; aggregating those by `session_id` is
  the cheapest route to a real number rather than an estimated one.
- **A budget, not a limit.** Keeping a session under ~120k is a habit to
  measure — `ctx` is the figure to measure it against — not one to enforce.

Where this touches other features: [[Hook]] owns the trigger points a turn
boundary measurement would need, and [[Logger]] owns the `logs` table this one
sits beside.

## Decisions
- [[A read is measured in its own table]] — why `file_reads` is separate from `logs`, why both rows are written, and why the parent column came later
- [[A panel owns its pane]] — the alternate screen, one write per frame, and what happens on Ctrl+C or a pipe
- [[The panel counts the whole table every second]] — a fresh connection and a full re-aggregate every poll, and why a NULL is never a zero
- [[Where an agent with no parent hangs]] — the session as the root, and the five agents that do not hang under their named parent
- [[A truncated id links to the page that spells it out]] — OSC 8, the local page it opens, and Terminator's Ctrl+click
- [[Two tables, folded in Python rather than joined in SQL]] — why the skills under each agent are a second query and not a JOIN, and which kind of loaded skill it can and cannot see
- [[Every recent session, one tree each]] — what the panel draws with no session id: the one minute window, why the sessions are stacked rather than merged, and why the window picks sessions and not agents
- [[An agent is costed by the model it ran]] — why each line shows one token figure rather than both estimates, where the model comes from, and what an agent that never said what it ran prints
- [[Context is measured, the reads are estimated]] — where the `ctx` figure comes from, why the hook reads it rather than the panel, why it is a `logs` column, why it must not be compared with the token estimate beside it, and why the footer carries no total of it

## Open work
See [[telemetryTODO]].
