---
type: decision
description: Why the session panel writes an agent's effort after its model as one `So/low` unit word cut to three letters while the click-through page gives effort a column of its own, why the effort is a query and a fold of its own rather than a widening of the models one, and why the panel drops both of the effort's absences where the page names them.
feature: telemetry
status: active
---

# Effort is written beside the model it ran at

`model` and `effort` sit on every row of `logs`, and the log line has printed
the pair as `<model>/<effort>` since. The panel printed
only the model, and the click-through page only the model. Both now carry the
effort as well.

## The panel joins the pair, the page splits it

The panel has one column for it, so the effort goes inside the unit word after
the token figure: `1.6M Op/xhi`, `412.0k Ha/non`. The `/` is `field_display`'s
`PAIR_SEPARATOR`, whose own docstring already named this pair — a model and the
effort it ran at read as one field, which is the rule the log line follows.

The page has the room, so each section's summary names `model` and `effort`
apart. Same two facts, and the split is what lets the page say something the
panel cannot; see below.

`none` is not a gap in either. It is a model observed to take no effort
parameter, which on a live panel is worth as much as a level is.

### Three letters is the whole of it

The panel writes the first three and no more: `non`, `low`, `med`, `hig`,
`xhi`. The five levels are a closed set and already part from each other inside
three letters, so nothing is ambiguous and the word stops competing for width
with the model beside it, which is itself two letters ([[costedByModelRan]]).
The page spells them out.

## The two absences part company

An effort is missing in two ways, the distinction [[unknownLogValues]] draws:
NULL is a row written before the column existed, and `UNKNOWN_EFFORT` is
something that should have observed one and did not.

**The panel prints neither.** It writes the model word alone, the way an agent
with no name gets no marker where the name would go. A fourth kind of gap in
the unit column would spend width saying that a word the frame does not need is
missing — and the panel's gaps are its figures, where a `null` stands for a
measurement that has not happened yet.

**The page writes both out** in full, uncut, because it has the room to do it
in and already spells `UNKNOWN_MODEL` out the same way. That trade is the
reason the page exists at all.

## Its own query and its own fold

`efforts_by_agent` sits beside `models_by_agent` in `log_store.py` rather than
widening it, and `agent_claims.efforts_by_agent` folds it by the same
`outranks`. A writer sets both columns from one `AgentOrigin`, so a widening
looks free — it is not.

An agent's effort is often observed a turn after its model: `Subagent Start`
says nothing has seen the child yet, and `Subagent Work Done` says what it ran
at ([[modelEffortFromSpawn]]). Grouped by `agent_id, model, effort` that agent
arrives as two rows naming one model, and the models fold picks between rows on
whether they name a **model** — so it would settle the pair on the wrong
question and drop whichever effort the loser carried. This is the answer
`_SELECT_NAMES_BY_AGENT` reached, for the same reason.

`NO_EFFORT` counts as an answer to the fold and only the marker and the NULL do
not, so `none` beats a later silence the way a named model does.

## The unit words are padded now

The token unit was never padded to its column's width, on the reasoning that a
unit is the last thing on a line. It is not: the `ctx` column follows it, and an
unpadded `Op/xhi` pushes that figure right of where a bare `So` leaves it. The
width was already reserved — `_fixed_width` counts the widest unit — so `_line`
pads every unit but the trailing one, and a column meant to be read down the
frame stops stepping in and out. [[tokensJoinToFiles]] is the other half of
that alignment: the token figure's own slack falls after this padding.

## Related
- [[costedByModelRan]] — the model half of this unit word, and why it names a model rather than the estimate column
- [[modelEffortFromSpawn]] — where a subagent's effort comes from, and why it arrives late
- [[unknownLogValues]] — the three way distinction the two absences belong to
- [[tokensJoinToFiles]] — why the figure this word follows is left-aligned, and where the column's slack goes
