---
type: decision
description: Why the session panel reads the skills each agent loaded with a second query against the `logs` table instead of joining it to `file_reads`, what the join key is, and the one kind of loaded skill this can never see.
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

The two queries are returned as one tuple so the panel has one value to compare
against the last tick. A frame is redrawn when either table moved, and two
values compared separately could get out of step.

## The skill this cannot see

A skill loaded by the `SessionStart` hook in `.claude/hooks/` never produces a
`Skill Triggered` row. That hook prints a skill's ruleset straight into context
without the model calling the `Skill` tool, so the logging hook — which fires
on tool calls — never sees it. In this repo that is `i-have-adhd` and `math`
on every session; see [[ADHD skill on session start]].

So the panel's column is what each agent *reached for*, not everything that is
in its context. Making it the second thing means giving that hook a log row of
its own, which is [[Skills]]' side of the fence rather than this feature's, and
would change what a `Skill Triggered` row means for the end to end suite —
`session_lifecycle_test.py` asserts on the first such row as proof the model
chose a skill for itself, and auto-loaded rows would land ahead of it. It is
left open in [[telemetryTODO]] rather than done quietly here.

## Related
- [[Telemetry]] — the feature this belongs to
- [[A read is measured in its own table]] — why the two tables are separate in the first place
- [[The panel counts the whole table every second]] — the re-aggregate this query joins
- [[Where an agent with no parent hangs]] — where an agent seen only on a skill row is drawn
