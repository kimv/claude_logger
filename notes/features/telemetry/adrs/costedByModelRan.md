---
type: decision
description: Why the session panel prints one token figure per agent — the sonnet_tokens or opus_tokens estimate for the model that agent actually ran — instead of both columns, where the model comes from, why the two coloured letters beside an agent's figure name its model while the footer's name the estimate column, and why an agent whose model was never recorded shows a red `??`.
feature: telemetry
status: active
---

# An agent is costed by the model it ran

Every row in `file_reads` carries two estimates of the same read,
`sonnet_tokens` and `opus_tokens`, because the hook that measures a file cannot
know who will ask — see [[tokensPerCharacter]].

The panel used to print both, side by side, on every line and in the footer.
It now prints one: the estimate for the model that agent ran, with the family
named in the unit word beside the figure.

## Two figures for one read is one bill and one number nobody paid

An agent runs one model. Only one of the two columns is what its reads actually
cost; the other is what the same reads would have cost under a model that never
read them. Printing both invited the arithmetic a panel watched against a token
budget must not make possible — adding them, or reading the larger one as the
total.

The redundancy was also literal. `opus_tokens` is `sonnet_tokens` times a
constant, so the second column carried no information the first did not, and
the panel's own width rules already dropped it first when the pane got narrow.

## The unit word carries the model, because the panel has no header

The figure is followed by `Ha`, `So`, `Op` or `Fa`, and by the effort that
agent ran at where one was observed — [[effortBesideModel]] is that half. A panel is redrawn in
place and has no header row that stays put, which is why the unit words repeat
on every line to begin with — and that is what makes a per-line model free: the
word after the figure is already there.

### Two letters and a colour of its own

`panel/model_word.py` maps each family word to two letters and one of four
colours — purple, blue, orange, pink — while every other unit on the frame
stays grey. Two reasons the word is not spelled out.

Width is the first: a unit repeated on every line is paid for on every line,
and four characters back is four characters the label keeps
([[shortFigures]] is the same trade on the figures).

The colour is the second, and it is what makes two letters enough. A frame is
scanned rather than read, and the question it is scanned for is *which of these
agents is on the expensive model* — a colour answers that before any word is
parsed, where six grey letters have to be read one line at a time. The letters
are then what disambiguates, since no one is going to remember which colour is
which; they are not carrying the identification alone.

### The word on a line is not the column the figure came from

Those were the same word at first, and it was wrong three times out of four.
Everything that is not opus is billed on one column, so a haiku agent's line
read `412,004 sonnet` and said, in the only place the panel says anything about
a model, that the agent had run a model it never ran.

So `model_family` answers two questions rather than one. `of` picks the column,
because that is what the figure is; `name` is the family word carried in the id
itself — `haiku`, `sonnet`, `opus`, `fable` — and that is what goes on the
line. An id naming no family word this knows falls back to its column, which is
the most that can honestly be said about it.

The footer keeps the column word, and the two are meant to differ. A sum is
over a column and has no single model to name — see the section below — so
`531.6k+ So` in the footer covers the `Ha` line above it. Making the footer sum
per model instead was considered and not taken: it would turn `SessionTotals`'
two fixed sides into a mapping, for a footer that already says which sides it
is summing.

## Where the model comes from

`logs.model`, folded onto the reads on `agent_id` — a third query beside the
skills, and the same shape and the same argument as [[foldInPython]]. It is
available at all because `model` is on every row rather than only on the
subagent ones.

Folding happens in `agent_claims.py`, next to the other judgements about what
an agent's rows claimed. An agent whose rows disagree — a NULL written before
the column existed, then a real name — is reduced to one model by two rules: a
row that names a model beats one that does not, however late it arrived, and
between two rows that both name one the later wins.

## A model nothing recorded shows the measurement, marked

`model_family.of` answers with SONNET, OPUS, or UNKNOWN — the last for a NULL
or an `UNKNOWN_MODEL` marker, the two halves of the distinction in
[[unknownLogValues]]. Everything that is not opus is SONNET, which is a
statement about the estimate and not about the model: there is one figure for
every tokenizer that is not opus's, so haiku, sonnet and fable read the same
column. `model_family.name` is the separate answer that goes on the
line.

UNKNOWN prints the sonnet figure under a red `??`, two of the `?` this log
already uses for a gap, filling the same two characters every other model word
gets. The figure is real — it is what the estimate measured, before opus's
constant — so blanking it would throw away a measurement, and choosing a family
silently would present a guess as a fact.

`??` says *no model was recorded* and says nothing about the column, which is
all there is to say. A grey `sonnet` with a red `?` after it said it the other
way round — the estimate column, where every other line said a model — and that
was the one line on the frame answering a different question from its
neighbours. Position is what tells the mark from the other `?`: after the id it
marks a lineage, after the figure it marks a model.

## The footer carries one sum per family, never one over both

A session's agents need not agree, and a mixed session is the ordinary shape
here — an opus main thread with sonnet and haiku subagents under it. So the
footer prints a figure for each family present: one for a session that ran one
model, two for a mixed one. They are sums over two disjoint sets of agents,
they do not add up to anything, and they are not meant to.

The footer takes the same two letters — `So`, `Op`, `??` — and none of the
colour. It is one grey line cut to the pane on its plain text, and painting
words inside it would mean building it twice; a sum has no model to identify at
a glance anyway, which is what the colour on an agent's line is for.

Each figure carries its own family's unmeasured count rather than the
session's, so the `+` that means *at least this much* appears over the reads it
is about. An unmeasured sonnet read says nothing about whether the opus total
is whole.

## What still shows both

`file_read_tail.py`. It walks raw `file_reads` rows one at a time, and a row is
a read rather than an agent — the model belongs to the agent, and the tail
never asks the `logs` table anything. It is left as it is.

## Related
- [[telemetry]] — the feature this belongs to
- [[effortBesideModel]] — the effort written into this same unit word, and why it is folded separately
- [[foldInPython]] — the fold this third query joins
- [[tokensPerCharacter]] — where the two estimates come from, and the constant between them
- [[unknownLogValues]] — the three way distinction the unrecorded case follows
- [[shortFigures]] — the same width trade, made on the figure the word sits beside
