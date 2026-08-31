---
type: todo
description: What the three unresolved-parent markers and noAgent actually print on a log line, why boxing a marker to four characters is not the rule that boxes an id, and what each candidate fix costs — measured on the live app.db.
feature: architecture
status: open
kind: cleanup
---

# A boxed marker reads as an id tail

Refines the second item under [[codeReviewReport#5. What the vault says that the code does not]], whose section heading assumes the code is right and the note is wrong. For this one item that is the half still open: `atch` is what the code prints, and whether a four-character fragment is the wanted answer is a decision nobody has made.

## What prints, run

Against `logger/log_format.py` itself, with the escape codes stripped:

| Stored | `_SHORT_NAMES` | Printed | Colour |
| --- | --- | --- | --- |
| `UNKNOWN_PARENT_AGENT_ID` | `nullParent` | `rent` | red |
| `The claim found no match` | `noMatch` | `atch` | red |
| `The claim was contradicted` | `contradicted` | `cted` | red |
| a null `agent_id` | `noAgent` | `gent` | red |
| `---MAIN AGENT---` | — | `agt0` | none |
| a NULL parent | — | `null` | grey |

`log_format.py:318` and `:306` are the two lines that cut; `log_format_test.py:70` and `:73`–`:75` pin the four fragments. [[unknownLogValues#How the markers print]] already records them correctly — it is [[projectOverview]] and `log_format`'s own docstring that still name the intermediate short form.

**The family is four, not three.** `MISSING_AGENT_ID` is cut by the same rule from outside `_SHORT_NAMES`, so any answer here settles `gent` too.

## `last4`'s reason does not reach a marker

`field_display.last4`'s docstring gives the whole justification: *"The last four rather than the first: a generator's ids typically share a prefix, so the tail is the part that still tells two of them apart at a glance."* A marker has no generator and no siblings — there are four of them and they are constants. Cutting the tail off a constant discards the only part that identified it and keeps the part chosen to disambiguate something else.

`log_format` already legislates for exactly this case, twice, and both times against cutting:

- `MAIN_AGENT_ID` gets the fixed `agt0` because *"there is no generated tail to box down to four characters the way last4 does everywhere else — the marker reads the same however you slice it"* — see [[markingMainAgent]].
- A NULL parent prints `null` whole, four characters as a word rather than as a slice.

So [[unknownLogValues]]'s stated rule — *"a marker is rendered the way the value it stands in for is rendered"* — is already broken by the module in the two places where cutting would have destroyed meaning. The four remaining markers are the same kind of value and are the only ones that fall through to `last4`.

## What the fragment costs, measured

`logger/logs_output/app.db`, 11,268 rows:

| | Rows |
| --- | --- |
| `The claim found no match` in `parent_agent_id` | 4,229 (37.5%) |
| null or empty `agent_id` | 656 |
| `UNKNOWN_PARENT_AGENT_ID` | 29 |
| `The claim was contradicted` | 0 |

**It is not an edge case.** `atch` is on more than a third of every line the log prints — the second most common value in the column after NULL.

**The grep it endorses is mostly noise.** [[unknownLogValues#How the markers print]] says *"Grepping the log for a parent or agent cause now means grepping for that final four-character form."* Counting rows whose printable text (title, subtitle, both names, model, effort, tag, message) contains each fragment:

| Fragment | Rows where it is the marker | Rows where it is ordinary text | Noise |
| --- | --- | --- | --- |
| `gent` | 656 | 4,626 | 88% |
| `rent` | 29 | 200 | 87% |
| `atch` | 4,229 | 400 | 9% |
| `cted` | 0 | 31 | 100% |

**Red is the only thing separating a marker from a real id, and colour does not survive a pipe.** 97 of 5,521 real agent ids in this database end in four letters (1.8%), so a `sed`-stripped or colour-blind reading of the id column cannot tell `atch` from an id tail on principle.

**The three causes become one.** `rent`, `atch` and `cted` share no readable stem, so a reader cannot tell "nothing unclaimed to match" from "the claim was disproved" without a lookup — and telling those apart is the stated reason `log_values.py` keeps three markers instead of one.

**The other two renderers already refuse to print it.** `session_page_format.py:293` writes "parent unresolved — shown under the session"; `session_panel_format.py:588` appends a red ` ?` to the agent's own id. Only the log line prints a fragment, and it is the renderer read most — see [[orphanAgentPlacement]].

## Prior art: truncate generated ids, name absence in full

Three large-community tools that all truncate ids in exactly this position, none of which truncates a sentinel:

- **Git** (2.43.0, `core.abbrev`): abbreviation is a **prefix**, *"the minimum length is 4"*, and `auto` computes *"an appropriate value … enough for abbreviated object names to stay unique"*. It applies to object names only; a symbolic name is never cut.
- **Docker**: `docker ps` shows a 12-character **prefix** of the container id and `--no-trunc` means *"Don't truncate output"*. Generated ids only.
- **OpenTelemetry**: a valid TraceId is *"a 16-byte array with at least one non-zero byte"*, and absence is the all-zero id at the **same width** — a distinct full-width sentinel, not a slice of one.

The common rule is that truncation carries a uniqueness intent over generated values, and absence gets its own recognisable value at the column's width. This project cuts from the tail rather than the front, which its own reasoning justifies for real ids; what none of the three do is then apply that cut to the sentinels.

## The answer, and the two ways to reach it

**A four-character box is wanted; a four-character fragment is not.** The column alignment `last4` exists for is worth keeping — printing `noMatch` and `contradicted` whole widens the id line on 37.5% of rows in this database, which is the cost `last4` was adopted to avoid, and the id itself is only four characters wide because [[truncatedIdLinks]] made it clickable rather than readable.

So: a **fixed four-character short form per marker**, the way `MAIN_AGENT_ID` already gets one, rather than a cut. Leading `?` is the proposal — a hex tail can never contain one, so the marker survives losing its colour, and the panel already means "unresolved" by a red `?`:

| Stored | Proposed |
| --- | --- |
| `UNKNOWN_PARENT_AGENT_ID` | `?unk` |
| `The claim found no match` | `?nom` |
| `The claim was contradicted` | `?con` |
| a null `agent_id` | `?agt` |

The shape is what the argument above supports; the three letters after `?` are Kim's call.

## What changes with it

- `log_format.py:318` and `:306` stop calling `last4`. `_SHORT_NAMES` is then doing two jobs — long-to-short for `nullModel` and `unnamed`, id-box forms for these four — and `MAIN_AGENT_ID_SHORT` already sits outside it doing the second; splitting the map is part of the change, not a follow-up.
- `log_format_test.py:70` and `:73`–`:75`, which pin `gent`, `rent`, `atch` and `cted`.
- `log_format.py`'s module docstring (the id-box paragraph, and the `_SHORT_NAMES` and `MISSING_*` comment blocks), which describes the cut as the rule.
- [[unknownLogValues]] — the printed column at `:53`–`:61`, the malformed-row line at `:41`, and the paragraph at `:72` stating the rule this reverses.
- [[projectOverview]] `:50`, which becomes true again either way.
- [[dataTypes]] `:225` — its "the stored value, and what a log line prints" opener is wrong for these four rows today whichever way this goes; the column is the short form, not the printed one.
