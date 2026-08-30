---
type: feature
description: How much context and how many tokens a session actually costs. The file read log and the live session panel are built — one `file_reads` row per read with a per-model token estimate, read back as a scrolling tail or as `session_panel.py`'s self-updating agent tree, with the skills each agent loaded beside it — and the OTEL route to a real per-turn figure is still open.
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
active in the last fifteen minutes, a tree each, re-resolved on every poll —
[[Every recent session, one tree each]].

```bash
python3 logger/session_panel.py            # or <session id> for just that one
```

```
session 0ccf  notes         142 files    1,204,318 sonnet    1,605,758 opus
├─ 3f2a  greeting            31 files      412,004 sonnet      549,338 opus
│  └─ 9b71                    7 files       88,120 sonnet      117,493 opus
├─ c04d ?  todo, notes       12 files       31,455+ sonnet      41,940+ opus

4 agents · 192 files · 1,735,897 sonnet · 2,314,529 opus · 30Aug26-09:41:12
```

The root line is the session, and its numbers are the main thread's own; the
footer is every agent's summed, which is a different number. A red `?` marks an
agent whose parent could not be resolved, `+` means at least this much because
some reads were not measured, and `null` means none of them were — a NULL is
never counted as a zero. Where each agent is placed, and what the panel cannot
show, is [[Where an agent with no parent hangs]].

The names in yellow after each id are the skills that agent reached for, oldest
first, a repeated skill named once. They come from the `Skill Triggered` rows
in `logs`, folded onto the reads by `agent_id` in a second query rather than a
JOIN — with the placement rules, the narrow-pane cut, and the one kind of
loaded skill no row exists for, all in
[[Two tables, folded in Python rather than joined in SQL]].

Each four-character id is an OSC 8 hyperlink to `session-<id>.html`, written
beside the database, which spells the full ids out. **In Terminator that needs
Ctrl+click** unless single-click links are turned on —
[[A truncated id links to the page that spells it out]]. The panel takes the
alternate screen and gives it back on exit ([[A panel owns its pane]]), and
prints plain frames with no escapes when it is piped.

Two things the estimate is not. It is the *whole file*, so a truncated Read or
a line-ranged `sed` is costed at more than actually entered the context — an
upper bound, which is the right side to budget from. And it is characters
divided by a constant rather than a real tokeniser:
[[Tokens estimated per character]].

## What is still open

- **On demand, per session.** The question is "how much context is this session
  using right now", not "how much did the project burn this month". The file
  read log answers part of it; a turn boundary measurement does not exist yet.
- **OTEL as the source.** Claude Code emits `claude_code.api_request` events
  with `input_tokens`, `output_tokens` and `cache_read_tokens` when
  `CLAUDE_CODE_ENABLE_TELEMETRY` is set; aggregating those by `session_id` is
  the cheapest route to a real number rather than an estimated one.
- **A budget, not a limit.** Keeping a session under ~120k is a habit to
  measure, not something to enforce in code.

Where this touches other features: [[Hook]] owns the trigger points a turn
boundary measurement would need, and [[Logger]] owns the `logs` table this one
sits beside.

## Decisions
- [[A read is measured in its own table]] — why `file_reads` is separate from `logs`, why both rows are written, and why the parent column came later
- [[A panel owns its pane]] — the alternate screen, one write per frame, and what happens on Ctrl+C or a pipe
- [[The panel counts the whole table every second]] — a fresh connection and a full re-aggregate every poll, and why a NULL is never a zero
- [[Where an agent with no parent hangs]] — the session as the root, and the five agents that do not hang under their named parent
- [[A truncated id links to the page that spells it out]] — OSC 8, the local page it opens, and Terminator's Ctrl+click
- [[Two tables, folded in Python rather than joined in SQL]] — why the skills beside each agent are a second query and not a JOIN, and the one kind of loaded skill no row exists for
- [[Every recent session, one tree each]] — what the panel draws with no session id: the fifteen minute window, why the sessions are stacked rather than merged, and why the window picks sessions and not agents

## Open work
See [[telemetryTODO]].
