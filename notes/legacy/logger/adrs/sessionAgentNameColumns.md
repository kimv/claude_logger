---
type: decision
description: Why every log row carries a `session_name` and an `agent_name` column beside the ids they say again, what each holds, and why a nameless main thread stores NULL rather than a marker.
feature: logger
status: active
---

# Session and agent names as columns

Every row in the `logs` table says what the session is called and what the
agent that logged it is called, in two columns of their own: `session_name`
and `agent_name`. They sit beside `session_id` and `agent_id` and say the same
two things again, in the form a person recognises rather than the one a query
joins on.

`agent_name` describes the agent named in `agent_id` — the one the hook fired
inside — under exactly the rule [[modelEffortColumns]] sets, and never
any other agent the row happens to mention. `Subagent Spawned` is the line that
forces the choice again: it fires inside the spawner, so it carries the
spawner's name, and what the child will be called is not on the row at all.

`session_name` holds the same value at every depth, the way `session_id` does.
A subagent's `transcript_path` points at the session's transcript rather than
its own, so one read answers for every agent under it.

## Why columns rather than a lookup

An id is unique and a name is not, so the id stays the key and the name never
becomes one. What the name buys is the question the id cannot answer at a
glance: *which* session is this. A 36 character UUID tells two sessions apart
and says nothing about either, and a tail with several sessions interleaved is
where that costs the most.

Putting them on every row rather than once per session is the same argument
[[modelEffortColumns]] makes. A column that is only sometimes filled
cannot be grouped by, and a row is read on its own far more often than in
sequence.

## Where each one comes from

Not decided here — neither name is on a payload in a form this project can rely
on, and [[namesNotOnPayload]] is what each is read out of instead.

Where the rule below is *applied* is one place: `logger/hook/agent_origin.py`,
which every hook that writes a row builds its identity columns from. It was
three places once, and the three had drifted — one marked both names, one wrote
a raw agent name, and one sent neither column, so its rows read as though the
writer had nothing to say. Nobody chose that; it is what three copies of a rule
become.

## A nameless agent is NULL, an unnamed session is a marker

`agent_name` is NULL for the main thread of an ordinary session. That is the
same shape as the NULL parent of a root agent: a fact about the agent rather
than a gap in what was observed. Nothing in Claude Code gives the main thread a
name unless the session was started with `--agent`, so there is nothing to
observe and nothing to mark. A subagent always has at least an agent type to be
called by, so a subagent with no name at all is a genuine gap and reads
`UNKNOWN_AGENT_NAME`.

`session_name` has no equivalent: a session that has not been named yet will be
named, so its absence is `UNKNOWN_SESSION_NAME` rather than NULL. Both markers,
and every reason each appears, are in [[unknownLogValues]].

## An older database is migrated, not rejected

Both columns join `_LATER_COLUMNS` alongside `model` and `effort`, so a live
`app.db` gains them on the next write rather than being rejected. Rows written
before they existed keep NULL, which reads as "the writer never said" — the
three way distinction in [[unknownLogValues]].

## The id line pairs each id with its name

`log_format` joins the two with a bare `/`, the separator `model`/`effort`
already used, and gives that separator one meaning everywhere it appears: what
is on the right says what is on the left again.

```
<agent id>/<agent name> | <session id>/<session name> | <parent id> | <model>/<effort>
```

The alternative was a line of its own for the names, and it was not worth the
vertical cost: a name is only useful next to the id it belongs to. Both names
are cut to twenty characters, because a title is a sentence and an agent name
may be sixty-four, and the id line is the width the whole entry sits in — the
message under it is already cut to fit inside that same width.
