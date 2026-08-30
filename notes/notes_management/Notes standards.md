---
type: guide
description: The conventions for reading and writing notes in this vault — frontmatter schema, where each kind of note goes, the reading and writing rules, and the recorded decisions behind them. Required reading before any vault write.
audience: claude
status: active
---

# Notes standards

How to read and write notes in this vault. Syntax rules live in
[[obsidian-markdown-reference]] — this note covers conventions only.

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
| `Project overview.md` | What the project is, where the code lives, how to run and test it. |
| Other top-level notes | Rare cross-feature references, e.g. [[Unknown log values]], [[Data types]]. |
| `features/<feature>/<Feature>.md` | Feature entry note: what it is, links to its notes and open work. |
| `features/<feature>/adrs/` | Architectural decision records — what was decided, and why. |
| `features/<feature>/ideas/` | Anything proposed but not decided or done. |
| `features/<feature>/acceptance_criteria/` | Given-when-then scenarios — see [[Acceptance criteria get their own folder]]. |
| `features/<feature>/prompts_for_claude/` | Prompts handed to Claude. |
| `notes_management/` | Vault meta: this note, [[Vault guide]], [[obsidian-markdown-reference]]. |

**Work that owns no feature gets no folder.** A standalone script or utility
wired to nothing else here — `tools/kgit.py` is the example — is documented by a
row in [[Project overview]]'s *Where things are* table and nothing more. A
feature folder costs an entry note, a TODO note and the ADRs to justify it; open
one only when there are decisions to record.

## Frontmatter
Frontmatter is the very first line of the file — a blank line above it silently
breaks it.

```yaml
---
type: feature | idea | decision | acceptance | prompt | guide | reference | index
description: What the note covers and when you would need it. One line.
feature: logger          # matches the folder under features/
status: open | active | done | dropped
kind: bug | cleanup | feature   # ideas only, optional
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

## Every note is reachable in three hops

`TODO` → feature entry note → the one note the gloss says you need. A note
linked from neither its feature's entry note nor its TODO file is off that path,
so nothing reaches it; `check` warns on one. A sibling link is not enough: a new
note gets its glossed link on the entry note in the same change.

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
  Triggered"` returns the row in [[Data types]] with its line number.
- **Relevance is the whole test.** A feature the task does not touch is not
  background, and neither is the next idea in the same folder.
- **Read the section, not the note** — notes are headed so a section stands
  alone. Same for code: open the file the task names, not its folder.
- **[[TODO]] → feature → note is a path, not a sweep.** Follow the one branch
  the task needs; open a skipped note later if it matters.

## Writing rules
- **Brief.** If it is already written down, link to it instead of restating it.
- **State the rule, not how it was reached.** Once a decision is written down,
  the history behind it — what a folder used to be called, which note outgrew
  its budget first — is fluff that costs context on every read.
- **Link generously.** Wikilinks are how this vault is navigated; a note with no
  links is a dead end.
- **Gloss every link the first time a note lists it**, so a reader can skip it:
  `- [[Split up the logger]] — cleanup; logger.py does too much`.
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

### TODO links to a feature entry note, not a folder
Wikilinks resolve to **notes, not folders**: a bare folder path produces no
link, backlink or graph edge. So each feature folder carries an entry note named
after it (`features/logger/Logger.md`), and TODO items link to that.

### `ideas/` holds all undecided work
Bugs, cleanups and open questions live in `ideas/` alongside feature ideas. The
distinction that matters is **decided vs not decided**: `adrs/` is settled,
`ideas/` is not. The optional `kind:` property tells them apart, rather than one
folder per type.

### The settled-decisions folder is `adrs/`
Settled decisions live in `features/<feature>/adrs/`, the industry-standard
abbreviation for *architectural decision record*. An ADR is a short note saying
what was decided and why.

### A feature's TODO file is `<feature>TODO.md`, not `TODO.md`
Names must be unique vault-wide, so a per-feature TODO file cannot also be
called `TODO.md` — every `[[TODO]]` link, one per entry note, would go ambiguous.
The slug camelCased with `TODO.md` appended (`hookTODO.md`, `agentIdsTODO.md`)
keeps basenames unique. An entry note's `## Open work` links to it rather than
repeating its items.

### A TODO section says where its answers live
Under each section heading in a TODO file sits one line:

```markdown
## Bugs
Answers live in: [[Hook]] · [[Skills]] · [[Data types]]
```

`todo` prints it beside the section, so an item arrives with its routing
attached. It exists because the feature that *owns* an item is often not the one
that *holds the answer*, and the three hops alone then land on the wrong note.
It sits under the heading, not on the item, so the section line is free to change
without touching wording that readers and tools match on.

### Every TODO item is tagged
An item's line starts with one tag right after the checkbox: `[bug]`, `[feat]`,
`[chore]`, `[manual-test]`, `[automated-test]` or `[manual-and-automated-test]`
— e.g. `- [ ] [bug] the log tail drops a row at depth 2`. The three test tags
are for an implemented item awaiting confirmation in a **To test** section; pick
whichever matches how it will be verified. The tag lets an item be judged at a
glance.

The list lives in `vault.py`'s `TAGS`, which
`vault_doctor/check_notes_integrity.py` also reads — so an undocumented tag has
its commit refused, and documenting a new one is one edit.

## Scenarios

Features and bugs are specified by numbered given-when-then scenarios in
`features/<feature>/acceptance_criteria/`, shaped as
[[Parent agent id acceptance criteria]] established:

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
  [[A scenario names its test]]. One with no resolvable test is suggested work,
  not an error.
- **Bugs get scenarios too**, kept here rather than in `ideas/` so the deletion
  rule above does not take them — a regression scenario outlives its bug.

## Check your work
Run `python3 .claude/skills/notes/vault.py check` from the repo root after
editing. It errors on broken links, missing frontmatter and structure drift, and
**warns** — without failing the exit code — on an entry note with no
`description` or past its line budget, a note nothing on the read path reaches,
and dead heading anchors. Read the warnings, not only the exit status.

`vault_doctor/check_notes_integrity.py` enforces four rules again *before a
commit*, run by the [[Guardrail]] ahead of every git command that writes
history: a TODO note in every feature folder — which `check` does not look for
at all — plus frontmatter on every note, every wikilink resolving, and the
standards above that need no opinion (filenames, unique names, the `type` and
`status` vocabularies, feature folder shape, TODO item tags). It refuses over
all of them, warnings included; what it leaves as a warning is [[Vault-doctor]].
Run `check` yourself first — it reports everything at once.
