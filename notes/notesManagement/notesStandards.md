---
type: guide
description: The conventions for reading and writing notes in this vault — frontmatter schema, where each kind of note goes, the reading and writing rules, and the recorded decisions behind them. Required reading before any vault write.
audience: claude
status: active
---

# Notes standards

How to read and write notes in this vault. Syntax rules live in
[[obsidianMarkdown]] — this note covers conventions only.

## The vault is the product owner
These notes are the source of truth. Read the relevant note before implementing.
When a note and the code disagree, the note states the intent and the code is
what changes.

That also settles Claude's own persistent memory (`~/.claude/...`, separate from
this vault): if the vault states a rule, do not copy it there. Memory is for
standing preferences no project doc carries.

## Where things go

| Path | Holds |
| --- | --- |
| `TODO.md` | Titles of open work no one feature owns — one line each, no detail. |
| `features/<feature>/<feature>TODO.md` | The same, scoped to that feature. Naming rule below. |
| `projectOverview.md` | What the project is, where the code lives, how to run and test it. |
| Other top-level notes | Rare cross-feature references, e.g. [[unknownLogValues]], [[dataTypes]]. |
| `features/<feature>/<feature>.md` | Feature entry note: what it is, links to its notes and open work. |
| `features/<feature>/adrs/` | Architectural decision records — what was decided, and why. |
| `features/<feature>/todos/` | Anything proposed but not decided or done. |
| `features/<feature>/acceptanceCriteria/` | Given-when-then scenarios — see [[acceptanceCriteriaFolder]]. |
| `features/<feature>/promptsForClaude/` | Prompts handed to Claude. |
| `notesManagement/` | Vault meta: this note, [[vaultGuide]], [[obsidianMarkdown]]. |

**Work that owns no feature gets no folder.** A standalone script or utility
wired to nothing else here — `tools/kgit.py` is the example — is documented by a
row in [[projectOverview]]'s *Where things are* table and nothing more. A
feature folder costs an entry note, a TODO note and the ADRs to justify it; open
one only when there are decisions to record.

## Frontmatter
Frontmatter is the very first line of the file — a blank line above it silently
breaks it.

```yaml
---
type: feature | todo | decision | acceptance | prompt | guide | reference | index
description: What the note covers and when you would need it. One line.
feature: logger          # matches the folder under features/
status: open | active | done | dropped | needs-refinement
kind: bug | cleanup | feature   # todos only, optional
audience: claude | kim          # optional
verified: 2026-08-23            # reference notes only
mirrors:                        # code files this note is authoritative for
  - logger/log_store.py         # block list only — a flow list is not parsed
---
```

`type` is required, the rest optional. `check` warns on a `type` or `status`
outside these lists, so a typo surfaces rather than sitting silently.

### `description` is the routing layer

`vault.py map` prints every note's `description`, so it is all that stands
between a reader and opening the note to find out what it is about. `check`
warns on an entry note without one. Write it as a skill description:

- **Third person, both halves** — what it covers *and* when you would need it.
  "The four log levels" is half an answer; name the column, its values and the
  flag that filters on them.
- **The literal words a search would use** — the constant, the column, the flag,
  the file. Someone searching "PermissionRequest" should not have to infer it
  from "the permission event".
- **One line, no wikilinks, no `: ` sequence.** The parser splits on the first
  colon-space, and a wikilink in frontmatter resolves nowhere.

## Entry notes stay routers

An entry note says what the feature is and points at the notes holding the
detail. The moment a section could stand alone, move it into its own note under
`adrs/` and leave a glossed link behind.

`check` warns past **120 body lines** (`ENTRY_MAX_LINES`) — house style rather
than a measured threshold, but the cheapest way to notice the drift.

## Every note is linked from somewhere

A note nothing links to is a dead end — nothing routes a reader to it and
nothing tells them what it is for. So a new note gets its glossed link in the
same change, on whichever note a reader would be holding when they need it:
usually the feature entry note, sometimes the ADR or TODO note it belongs to.

There is no limit on how many links deep a note may sit. An entry note that
routes through an intermediate note is fine when that is the honest shape of
the material; what is not fine is a note with no inbound link at all.

## Reading rules
The vault is read on demand, never wholesale. `vault.py map`, `todo`, `find`
and `links` answer without opening anything; open a note only when the outcome
depends on what is inside it.

- **`map` says what each note covers**, not just that it exists. Once the
  feature is known, `map --feature <slug>` describes every leaf under it for
  less than the entry note costs to read.
- **Filter `todo`** — `--feature`, `--tag`, `--section`, `--open`/`--done`
  combine freely. A scoped task needs one section of one of ten files; the rest
  measurably degrades the answer.
- **A big reference note is entered by search, not read** — `find "Skill
  Triggered"` returns the row in [[dataTypes]] with its line number.
- **Relevance is the whole test.** A feature the task does not touch is not
  background, and neither is the next idea in the same folder.
- **Read the section, not the note** — notes are headed so a section stands
  alone. Same for code: open the file the task names, not its folder.
- **[[TODO]] → feature → note is a path, not a sweep.** Follow the one branch
  the task needs; open a skipped note later if it matters. The path can run
  longer than three notes — follow it as far as the task needs, no further.

## Writing rules
- **Brief.** If it is already written down, link to it instead of restating it.
- **State the rule, not how it was reached.** Once a decision is written down,
  the history behind it — what a folder used to be called, which note outgrew
  its budget first — is fluff that costs context on every read.
- **Link generously.** Wikilinks are how this vault is navigated; a note with no
  links is a dead end.
- **Gloss every link the first time a note lists it**, so a reader can skip it:
  `- [[splitLogger]] — cleanup; logger.py does too much`.
- **On finishing a TODO item, move it into `## To test`** rather than only
  ticking it. If it came from **Bugs** and a note documents that bug, delete
  that note too.
- Show literal Obsidian syntax inside code fences, or the example becomes a real
  link or embed.
- Filenames: no `* " \ / < > : | ? # ^ [ ]`. Names are unique vault-wide —
  resolution is by basename, so a duplicate makes every link to it ambiguous.

## Reference notes mirror external docs — sparingly

A note describing something documented elsewhere (`type: reference`) carries
**only what its reader would otherwise get wrong** and links to the source for
the rest: upstream URLs in `source:`, date last checked in `verified:`.

The reader is Claude, so that means version-specific, counterintuitive or
post-training-cutoff behaviour — never the basics, which cost context on every
read and go stale unnoticed.

## Recorded decisions

### Every name is camelCase, and short
Files and folders are camelCase, lower-case first letter, with no spaces or
hyphens: `dataTypes.md`, `notesManagement/`, `features/agentIds/adrs/`. The one
exception is `TODO.md` and the per-feature `<feature>TODO.md`, which stay
upper-case so the backlog is obvious in a file listing.

A name carries the **two to four words that identify the note**, not the whole
sentence: `truncatedIdLinks.md`, not
`aTruncatedIdLinksToThePageThatSpellsItOut.md`. Articles and filler come out.
Nothing is lost, because the note's `# H1` heading still states the decision as
a sentence and `description:` still says when you would need it — the short name
is for the filename and the wikilinks that carry it, which are read far more
often than the file is opened.

Names remain unique vault-wide: links resolve by basename, so two
`splitUp.md` notes would make every `[[splitUp]]` ambiguous. When shortening
would collide, keep the word that separates them
(`splitLogger.md`, `splitHookScript.md`).

### A feature folder and its entry note share one name
`features/agentIds/` holds `agentIds.md`, and `features/hook/` holds `hook.md`.
The folder name, the entry note and the TODO note all fall out of the slug, so
`vault.py` derives them (`entry_name`, `todo_name`) rather than transforming a
hyphenated slug into a capitalized filename. Multi-word features are camelCase
throughout — `agentIds`, `vaultDoctor` — with the readable form kept in the
note's `# H1` heading (`# Agent ids`).

### TODO links to a feature entry note, not a folder
Wikilinks resolve to **notes, not folders**: a bare folder path produces no
link, backlink or graph edge. So each feature folder carries an entry note named
after it (`features/logger/logger.md`), and TODO items link to that.

### `todos/` holds every open item that needs a note
Bugs, cleanups and open questions live in `todos/`. The distinction that matters
is **decided vs not decided**: `adrs/` is settled, `todos/` is not. The optional
`kind:` property tells them apart, rather than one folder per type.

Most TODO items are one line in a TODO file and need nothing more. An item
complex enough to need explaining gets a note here, and the TODO line links to
it. There is no separate `ideas/` folder — a proposal that nobody has committed
to is an open item like any other, and splitting the two only raised the
question of which folder a given note belonged in.

### The settled-decisions folder is `adrs/`
Settled decisions live in `features/<feature>/adrs/`, the industry-standard
abbreviation for *architectural decision record*. An ADR is a short note saying
what was decided and why.

### A feature's TODO file is `<feature>TODO.md`, not `TODO.md`
Names must be unique vault-wide, so a per-feature TODO file cannot also be
called `TODO.md` — every `[[TODO]]` link, one per entry note, would go ambiguous.
The slug with `TODO.md` appended (`hookTODO.md`, `agentIdsTODO.md`) keeps
basenames unique. An entry note's `## Open work` links to it rather than
repeating its items.

### A TODO section says where its answers live
Under each section heading in a TODO file sits one line:

```markdown
## Bugs
Answers live in: [[hook]] · [[skills]] · [[dataTypes]]
```

`todo` prints it beside the section, so an item arrives with its routing
attached. It exists because the feature that *owns* an item is often not the one
that *holds the answer*, and the entry note alone then routes to the wrong place.
It sits under the heading, not on the item, so the section line is free to change
without touching wording that readers and tools match on.

### Every TODO item is tagged
An item's line starts with one tag right after the checkbox: `[bug]`, `[feat]`,
`[chore]`, `[spike]`, `[manual-test]`, `[automated-test]` or
`[manual-and-automated-test]` — e.g. `- [ ] [bug] the log tail drops a row at
depth 2`. The three test tags are for an implemented item awaiting confirmation
in a **To test** section; pick whichever matches how it will be verified. The
tag lets an item be judged at a glance.

`[spike]` is a question rather than a piece of work, so it is the one tag whose
deliverable is fixed: answering it always produces a note under that feature's
`todos/` saying what was tried, what the answer is and what it cost, and never a
code change on its own. Both the `todo` and `crud-todo` skills hand back that
note — [[skills]].

The list lives in `vault.py`'s `TAGS`, which
`vault_doctor/check_notes_integrity.py` also reads — so an undocumented tag has
its commit refused, and documenting a new one is one edit.

### Markers say something about an item's state
A marker sits after the kind tag — `- [ ] [feat] [needs-refinement] refine the
session panel output` — and says something about the item's **state** rather
than its kind. An item can carry more than one marker, in any order, each in
its own brackets: `- [ ] [bug] [needs-refinement] [quick-win] the log tail
drops a row at depth 2`.

- **`[needs-refinement]`** — written down but not thought through. It exists so
  an item can be captured the moment it is thought of and answered later,
  without either half being lost. It is not exclusive to TODO items: a note
  carries the same thing as `status: needs-refinement`, in place of `open`. One
  command finds both, and it is where the `crud-todo` skill starts:

  ```bash
  python3 .claude/skills/notes/vault.py refine
  ```

  Clear the marker once the item is answered — an item that keeps it after the
  answer lands is worse than one that never carried it.
- **`[quick-win]`** — thought through, small, and low-risk to fix: the kind of
  item worth grabbing between other work rather than scheduling.

`todo --tag <marker>` filters on either like any other tag. Markers live in
`vault.py`'s `MARKERS`, read by the same two readers as `TAGS`, so an
undocumented one has its commit refused.

### A TODO item nests one level deep
A line indented one tab under an item is its sub-item, tagged the same way and
rendered nested by `todo`. A second level of indentation means the item has
outgrown a TODO line — split it into its own note under `todos/` instead of
nesting deeper. `vault.py check` warns when it finds one.

## Scenarios

Features and bugs are specified by numbered given-when-then scenarios in
`features/<feature>/acceptanceCriteria/`, shaped as
[[parentAgentIdCriteria]] established:

```markdown
## Scenarios

**3 — Another subagent spawned it**
Given subagent `A` called the `Agent` tool
When a line is written for subagent `B`, which started from that call
Then `parentAgentId` is `A`'s agent id, at any depth.
Test: `G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner`
```

- **Numbers are append-only** — never reused or renumbered, so `N` is stable to
  point at.
- **`Test:` names a function in `tests/`**, and only there —
  [[scenarioNamesTest]]. One with no resolvable test is suggested work,
  not an error.
- **Bugs get scenarios too**, kept here rather than in `todos/` so the deletion
  rule above does not take them — a regression scenario outlives its bug.

## Check your work
Run `python3 .claude/skills/notes/vault.py check` from the repo root after
editing. It errors on broken links, missing frontmatter and structure drift, and
**warns** — without failing the exit code — on an entry note with no
`description` or past its line budget, a note nothing on the read path reaches,
and dead heading anchors. Read the warnings, not only the exit status.

**A judgement is not a failure.** Which bucket a finding lands in follows from
whether anyone has agreed it is wrong: a broken link is an error, and a fact
that still needs a human call is a warning. A check that goes red for something
nobody agreed was wrong trains its reader to ignore red, so anything short of a
settled rule stays soft and the exit code keeps meaning what it means.

`vault_doctor/check_notes_integrity.py` enforces four rules again *before a
commit*, run by the [[guardrail]] ahead of every git command that writes
history: a TODO note in every feature folder — which `check` does not look for
at all — plus frontmatter on every note, every wikilink resolving, and the
standards above that need no opinion (filenames, unique names, the `type` and
`status` vocabularies, feature folder shape, TODO item tags). It refuses over
all of them, warnings included; what it leaves as a warning is [[vaultDoctor]].
Run `check` yourself first — it reports everything at once.
