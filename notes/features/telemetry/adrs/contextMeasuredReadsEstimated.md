---
type: decision
description: Why the session panel's context figure is read off the transcript by the hook and stored in a `logs` column rather than fetched live by the panel, what the number is made of, why it must not be compared with the token estimate beside it, and why no total of it reaches the footer.
feature: telemetry
status: active
---

# Context is measured, the reads are estimated

The panel now carries a third number column, `ctx`: how full that agent's
context window was the last time anything measured it. It is the only figure on
the frame that was recorded rather than estimated, and the only one that can go
down.

The open question this settles was written on the TODO item itself — *save to
db or just get dynamically?*

## What the number is

Every `assistant` record in a Claude Code transcript carries a `usage` block,
and three of its fields are the prompt that was sent:

```json
"usage": {"input_tokens": 2, "cache_creation_input_tokens": 195,
          "cache_read_input_tokens": 383215, "output_tokens": 1405}
```

Their sum — 383,412 — is the context. The three are alternatives rather than
parts: a token is uncached, being cached, or read from cache, and every token
sent is exactly one of them. `output_tokens` is left out, because it is what
came back rather than what went, and it is already inside the next call's
input.

Nothing has to notice a compaction. The figure is one call's prompt and not a
running total, so a compacted window simply reports a smaller prompt next time.

## The hook reads it, because the hook is the one handed the path

`transcript_path` is on every hook payload. The panel has no session-to-
transcript mapping at all: to fetch the figure live it would have to rebuild
`~/.claude/projects/-home-kim-dev-claude-harness` out of a `cwd` by Claude
Code's own directory-mangling rule, then re-read a 256 kB tail once a second
for every session on the frame.

It would also break what `session_panel.py` is. The panel is a reader over the
database and nothing else, which is what makes `--db` and `--env test` mean
something; a column that came from somewhere else would silently ignore both.

The hook, meanwhile, gets it for nothing. `transcript.py` already reads the tail
of that file on every event to answer the model, the effort and the two names,
and memoises it for the life of the process — so the context is one dict lookup
on a record already parsed.

## A column on `logs`, not a table of its own

[[readInOwnTable]] draws the line: `file_reads` exists to
keep an *estimate* out of a table that holds only what the harness observed
directly. A context size is observed directly, so the line puts it in `logs`.

It is the fifth column added to that table for a fact read out of the
transcript about the agent that wrote the row, after the two in
[[modelEffortColumns]] and the two in
[[sessionAgentNameColumns]], and it migrates onto an existing
database the same way they did. It is the first of them that is not TEXT:
`_LATER_COLUMNS` became a mapping of name to type so the column could be
declared `INTEGER`, because SQLite would otherwise have stored a number in a
text column and compared it as text.

Writing it on every row rather than only at `Stop` and `SubagentStop` is what
makes the panel live. The figure refreshes on every tool call, and costs
nothing extra to write.

## The store folds this one; the tree folds the others

`context_by_agent` hands back one row per agent, already reduced. That is the
opposite of what `models_by_agent` and `names_by_agent` do, and the reason is
that they are answering a different kind of question. A model or a name is a
fact about the agent, so two values are two claims and picking between them is
a judgement — which is why [[foldInPython]] keeps those judgements together, in `agent_claims.py`. A context size is a
measurement repeated on every line: the newest supersedes the one before it
rather than disagreeing with it, so there is nothing to settle, and handing over
every distinct value would be one row per tool call.

A row whose `context_tokens` is NULL never wins that fold. A `File Read` written
before the turn reached the disk would otherwise blank a figure that the next
poll brings back, and a number blinking in and out of a frame redrawn once a
second is worse than a number a few rows stale.

## A subagent's context is in another file

`transcript_path` names the session's transcript at every depth — the same fact
[[namesNotOnPayload]] rests on — and a subagent's turns are not in
it. They are written under a directory derived from that path, in one of two
layouts:

```
<session transcript without .jsonl>/subagents/agent-<agent id>.jsonl
<session transcript without .jsonl>/subagents/workflows/<run id>/agent-<agent id>.jsonl
```

where the id is byte for byte the `agent_id` on the payload. The first is what
the `Agent` tool writes; the second is what the `Workflow` tool writes, keeping
one run's agents together beside that run's own `journal.jsonl`. Verified
against 334 session transcripts: of the 25 sessions that have both a
`subagents/` directory and rows in the live database, every id in that
directory was one the database already knew.

**Only the first layout can be constructed.** Nothing on the payload names the
run id, so the workflow file is found by searching `subagents/workflows/*/` for
the agent's name rather than by building a path to it. The search runs only
when the constructed path misses, which is the common case for an ordinary
subagent and never costs it a directory listing.

**The sidechain flag inverts between the two files.** In the session's own
transcript a record flagged `isSidechain: true` is some subagent's turn and must
be skipped, which is what `transcript.resolve` already does for the model. In a
subagent's own file *every* record carries the flag, so the same test would
reject the entire file. The two readers therefore differ in exactly that one
condition, and both sides of it are covered in `transcript_test.py`.

Only 58 of those 334 sessions have a `subagents/` directory at all. The agents
without one are the ones Claude Code starts internally — the population
[[parentAgentIdCriteria]] already measured from the other end,
where 44 of 47 `Subagent Work Done` lines belonged to agents no registerable
hook ever saw spawn. Those read `null`, and that is honest rather than missing.

**That first measurement counted only the constructible layout, and reading it
as the whole population was the bug.** A second pass over 380 transcripts found
256 workflow agent files against 124 ordinary ones, so most of the agents this
was willing to call internal had a transcript all along, one directory below
where it looked. Of the 696 subagents the live database knows, the single
layout could answer 64; both layouts answer 323. The rest genuinely have no
file. The lesson is narrower than the fix: a `null` this module writes is
evidence about *where it looked*, and it is only evidence about Claude Code
once every layout is known.

## `ctx` and the token figure beside it are not comparable

They sit next to each other and measure different things.

| | Token column | `ctx` |
| --- | --- | --- |
| Source | `vault_doctor/token_estimate.py`, characters over a constant | the API's own `usage` |
| Covers | whole files this agent read | the entire prompt last sent |
| Direction | only ever grows | falls when the window is compacted |

An agent can show a token figure far larger than its context. That is not a
contradiction: it has read more than it is still carrying. Adding or subtracting
the two is the arithmetic [[costedByModelRan]] exists to
prevent, one column further over, so the panel's docstring says so outright
rather than trusting the units to imply it.

## No context total in the footer

Contexts do not add up. Every agent has a window of its own, and a sum over
several is a number nobody ever paid — the same argument that decision makes
for one token figure per line, one level up. So the footer carries none, and
the click-through page's `whole session` row leaves the cell empty.

The session line carries the main thread's own, which is the window a person
watching a budget is watching, and the one the standing "keep it under 120k"
item in [[telemetryTODO]] is about.

## What a `null` means

Nothing has measured this agent yet. Three ways to get there, none an error: its
first turn is not on disk when the hook fires, Claude Code started it internally
and gave it no transcript, or the row predates the column. A zero would claim a
window with nothing in it, so the panel prints the same `null` it prints for an
unmeasured read — and `ctx` never carries a `+`, because a context is one
reading rather than a sum with a part missing.

## Related
- [[readInOwnTable]] — the line this decision is on the other side of
- [[costedByModelRan]] — the same argument about a figure nobody paid, one column over
- [[modelEffortColumns]] · [[sessionAgentNameColumns]] — the four columns this is the fifth of
- [[tokensPerCharacter]] — what the column beside it actually measures
