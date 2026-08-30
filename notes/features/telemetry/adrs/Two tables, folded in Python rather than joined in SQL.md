---
type: decision
description: Why the session panel reads the skills each agent loaded — and everything else it wants off `logs`, five queries now — with separate statements instead of joining that table to `file_reads`, what the join key is, and which kind of loaded skill it can and cannot see.
feature: telemetry
status: active
---

# Two tables, folded in Python rather than joined in SQL

The panel draws one line per agent. Two of the things on that line come from
two different tables: what the agent read is in `file_reads`, and which skills
it reached for is in `logs`, on the rows whose `title` is `Skill Triggered`.

The question this settles is whether the database puts them together or the
code does.

## The link already exists — it is `agent_id`

Nothing had to be added to either table. Both carry `session_id` and
`agent_id`, written by the same hook from the same resolved lineage, so
`(session_id, agent_id)` names the same agent in both. `file_read_store` says
as much already: the ids are there "so a read is traceable to the session it
happened in and to the exact agent that made it, without a lookup". The same
sentence is what makes the skills reachable.

So there is no new column, no new table, and no new index — `logs_by_session`
already covers the lookup, the same way `file_reads_by_session` covers the
other one. What is new is one statement, `log_store.messages_by_agent`, and
one more query per poll.

## Why not a JOIN

Four reasons, and the first is on its own decisive.

**An agent can be in either table without being in the other, in both
directions.** An agent that read files and triggered no skill is the ordinary
case. An agent that triggered a skill and read nothing is rare but real: the
`Skill` tool loads `SKILL.md` itself rather than going through `Read`, so a
subagent that invoked a skill and then only wrote would appear in `logs` and
nowhere else. Keeping both means a FULL OUTER JOIN, which SQLite did not have
before 3.39 and which is a `UNION` of two outer joins when written by hand.

**A join multiplies before it sums.** One agent with five reads and three
skills is fifteen rows out of the join. Every `SUM` and `COUNT` in
`_SELECT_TOTALS_BY_AGENT` would then be three times too large, so both sides
would have to be aggregated in subqueries first and joined after — which is
two queries with a join written around them, and no simpler than two queries.

**The tables are owned by two features.** `logs` belongs to [[Logger]] and
`file_reads` to [[Telemetry]], which is the whole reason
[[A read is measured in its own table]] separated them. A statement naming
both would have to live in one of the two stores and reach into the other's
table. Two statements each stay where their table is declared.

**Folding is where the judgements already are.** `session_tree.py` exists
because arranging these agents takes rules that SQL cannot express — which
parent claim wins, where an unresolvable parent hangs, what a NULL means. The
skills are folded there, on `agent_id`, next to those rules and under the same
docstring.

## What this costs

One extra query per poll, against a table indexed by session, re-aggregated in
full every second. That is the same bargain
[[The panel counts the whole table every second]] already took and for the same
reason: the rows for one session are few, and a count recomputed from the rows
cannot drift from them.

Every later thing the panel wanted off `logs` was another query on the same
terms, and there are five of them now beside the one over `file_reads`: the
skills, the model each agent ran ([[An agent is costed by the model it ran]]),
what each is called ([[Session and agent names as columns]]), how full its
context was ([[Context is measured, the reads are estimated]]), and which
agents exist at all with the parent each claimed
([[Where an agent with no parent hangs]]). A join was rejected once for the
skills and each of these would have needed the same one, so the decision paid
five times over rather than once.

The six queries are returned as one tuple so the panel has one value to compare
against the last tick. A frame is redrawn when any of them moved, and six
values compared separately could get out of step.

## The skill this could not see, and now can

A skill loaded by the `SessionStart` hook in `.claude/hooks/` used to produce no
`Skill Triggered` row at all. That hook prints a ruleset straight into context
without the model calling the `Skill` tool, so the logging hook — which fires on
tool calls — never saw it, and in this repo that is `i-have-adhd` on
every session; see [[ADHD skill on session start]].

The loader hook now writes those rows itself, because it is the only thing that
can see them — [[A loaded skill is logged by the loader]]. They fold in here on
`agent_id` like any other, so the panel's column is what is in an agent's
context and not only what it reached for, from the moment the session opens.

The two consequences that were predicted here both landed. A row nobody chose
needs telling apart from one the model picked, which is what that ADR's subtitle
is for. And `session_lifecycle_test.py` could no longer ask for "the first `Skill
Triggered` row" as proof the model chose a skill, because the auto-loaded rows
land ahead of it — its scenarios now name the skill they mean.

## Related
- [[Telemetry]] — the feature this belongs to
- [[A read is measured in its own table]] — why the two tables are separate in the first place
- [[The panel counts the whole table every second]] — the re-aggregate this query joins
- [[Where an agent with no parent hangs]] — where an agent seen only on a skill row is drawn
