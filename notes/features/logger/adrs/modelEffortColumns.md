---
type: decision
description: Why every log row carries the model and effort of the agent the hook fired inside, in two columns of their own.
feature: logger
status: active
---

# Model and effort as columns

Every row in the `logs` table says what model wrote it and at what effort, in
two columns of their own: `model` and `effort`. They describe the agent named
in `agent_id` — the one the hook fired inside — and never any other agent the
row happens to mention.

## Why columns rather than words in a message

The three subagent lines used to carry `model=… effort=…` inside their message
text, and no other line carried either. That answered "what did this subagent
run at" and nothing else. The question actually being asked of the log is
"which model wrote this, and at what effort", across a whole session and across
days — and a substring search through messages is not an answer to it, while
`WHERE model = ?` is.

Putting them on every row rather than on the subagent ones is the same
argument. A column that is only sometimes filled cannot be grouped by.

## The row's own agent, never the one it is about

`Subagent Spawned` is the line that forces the choice. It fires inside the
spawner, so its `agent_id` is the spawner's, but the interesting agent is the
child being started. Both readings were on the table and Kim chose the
spawner's: the columns line up with `agent_id` on every row without exception,
so grouping by them is grouping by agent.

The child's model is not lost. It stays in that row's message, which is where
it already was, and is now the one thing a message says about another agent:

```
columns: agent_id=---MAIN AGENT---  model=claude-opus-5  effort=xhigh
message: model=haiku effort=UNKNOWN_EFFORT   <- about the child
```

`Subagent Start` and `Subagent Work Done` went the other way. Their `agent_id`
*is* the subagent, so the columns say exactly what their messages used to, and
those messages went back to the placeholder rather than repeating it.

## An older database is migrated, not rejected

`app.db` predates both columns, and a live one is the ordinary case rather than
an error. So the step that creates the table also brings it up to date: it
ALTERs in whichever of the later columns are missing, on the same retry path a
brand new database already took. Rows written before the columns existed keep
NULL, which reads as "the writer never said" — see the three way distinction in
[[unknownLogValues]].

## Where they are shown

The log line prints the pair as `<model>/<effort>`. The session panel writes
the same pair into the unit word after its token figure, and the click-through
page gives each a column — [[effortBesideModel]].

## Where they come from

Not decided here. A subagent's come from the lineage map
([[modelEffortFromSpawn]]); the main thread's come from its own
payload and its transcript
([[mainThreadReadsTranscript]]).
