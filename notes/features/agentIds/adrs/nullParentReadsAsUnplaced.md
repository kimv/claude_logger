---
type: decision
description: What a NULL `parent_agent_id` means on a row that is not the main thread's, and why the log and the panel had been drawing that row two different ways. Read it before changing how any renderer indents or places an agent.
feature: agentIds
status: active
---

# A NULL parent reads as unplaced, not as the root

A `parent_agent_id` of NULL on a row whose `agent_id` is **not**
`MAIN_AGENT_ID` says nothing about lineage. It is read exactly as one of the
[[unknownLogValues]] parent markers is read: the agent has a parent, nothing
here names it, and the agent is placed under the session and marked.

Only `agent_id == MAIN_AGENT_ID` makes a row the root. Never a NULL parent, and
never the two together — see [[markingMainAgent]].

## Why this needed deciding

Two renderers implemented this from the same note and disagreed.
`log_format._depth` read the parent column alone: NULL meant depth zero, so such
a row was indented flush left, like the main thread's, with nothing marking it.
`session_tree` read the same NULL as unplaceable, hung the agent under the
session one level in, and painted the red `?` that says a placement was guessed
at. Same row, same session; whether it looked like the main thread or like an
orphan depended on which window you happened to be reading.

Neither owned the rule. Both cited [[unknownLogValues]], which is the authority
on what each marker *means* and had never been asked what a NULL means beside
them. [[orphanAgentPlacement]] had already answered for the panel — "a
pre-migration NULL parent on an agent that is not the main thread says the same
thing, in a different way, and is treated the same way" — so the vault had half
a decision and the log had never been told.

## Why the panel's answer wins

The reading is not symmetric, and that is the whole point.

- **NULL on the main thread's row is a fact.** It has no parent, the way a root
  agent has none. The column is right and there is nothing to mark.
- **NULL on any other row is an absence of information.** It is a row written
  before `file_reads` had the column, or a hand-written entry. Something spawned
  that agent; this row does not say what.

Drawing the second like the first claims the agent *is* the main thread, which
is a stronger statement than the row supports and the one thing a reader of
either window must not be told wrongly. Drawing it under the session with a
mark says the true thing: this agent exists, and where it hangs was guessed.

The cost of being wrong runs one way. A genuine root drawn one level in is a
cosmetic error; a subagent drawn as the main thread makes a session look like it
had two.

## Which rows actually reach this

Few, and fewer over time. The hook substitutes `MAIN_AGENT_ID` or one of the
three markers whenever it resolves a parent at all, so a NULL in that column now
means a row from before the column existed, or one written by hand. That is why
this sat undecided: the disagreement was real and almost never visible.

It is still worth settling rather than deleting. Old rows are the reason the
table is a table — [[tableNotLogFile]] — and a question a person can ask about
last month has to get one answer.

## Where the rule lives

`logger/agent_lineage.py` — `depth_of(agent_id, parent_agent_id)`,
`is_main_thread` and `is_unplaceable`. It takes **both** columns, which is what
the two renderers could not do while each read the parent alone. `log_format`,
`file_read_tail` and `session_tree` all ask it; none of them tests either column
by hand any more.

## Related
- [[markingMainAgent]] — why the main thread has a label at all, and why its
  id is the only thing that identifies it
- [[orphanAgentPlacement]] — where the panel hangs an agent it cannot place,
  and the four other cases that reach the same code
- [[unknownLogValues]] — what each parent marker means, cause by cause
- [[loggerRefactorPlan]] — step 13, which asked for this decision rather than
  letting the move make it silently
