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
These notes are the source of truth for the project. Read the relevant note
before implementing. When a note and the code disagree, the note states the
intent and the code is what changes.

This also settles what belongs in Claude's own persistent memory (the
`~/.claude/...` memory files, separate from this vault): before saving a
memory about a rule specific to this project, check whether the vault already
states it. If it does, do not duplicate it into memory — the vault is the
source of truth and will be read fresh next session; memory is only for
standing preferences and corrections that would otherwise be lost between
sessions and that no project doc already carries.

## Where things go

| Path | Holds |
| --- | --- |
| `TODO.md` | Titles of open work that doesn't belong to one feature. One line each. No detail. |
| `features/<feature>/<feature>TODO.md` | Titles of open work scoped to that feature. Same rules as the root `TODO.md`. Filename is the feature slug camelCased (`agent-ids` → `agentIdsTODO.md`) with `TODO.md` appended, no separator. |
| `Project overview.md` | What the project is, where the code lives, how to run and test it. |
| Other top-level notes | Cross-feature references no single feature owns, e.g. [[Unknown log values]], [[Data types]]. Rare — belonging to one feature is the default. |
| `features/<feature>/<Feature>.md` | Feature entry note. What it is, links to its notes and open work. |
| `features/<feature>/adrs/` | Architectural decision records — decisions already made, and why. |
| `features/<feature>/ideas/` | Anything proposed but not decided or done. |
| `features/<feature>/acceptance_criteria/` | Given-when-then scenarios for a feature or a bug — see [[Acceptance criteria get their own folder]]. |
| `features/<feature>/prompts_for_claude/` | Prompts handed to Claude. |
| `notes_management/` | Vault meta: this note, [[Vault guide]], [[obsidian-markdown-reference]]. |

## Frontmatter
Every note starts with frontmatter. It must be the very first line of the file —
a blank line above it silently breaks it.

```yaml
---
type: feature | idea | decision | acceptance | prompt | guide | reference | index
description: What the note covers and when you would need it. One line.
feature: logger          # slug, matches the folder under features/
status: open | active | done | dropped
kind: bug | cleanup | feature   # ideas only, optional
audience: claude | kim          # optional; who the note is written for
verified: 2026-08-23            # reference notes only, see below
mirrors:                        # code files this note is the authority for
  - logger/log_store.py         # block list only — a flow list is not parsed
---
```

`type` is required on every note. Everything else is optional. `vault.py check`
warns on a `type` or `status` outside the lists above, so a typo surfaces instead
of sitting there silently.

### `description` is the routing layer

`vault.py map` prints every note's `description`, so it is the only thing
standing between a reader and opening the note. A note without one gets opened
just to find out what it is about — which is the read the map exists to
prevent. `check` warns on a feature entry note that has none.

Write it the way a skill description is written, because it does the same job:

- **Third person, and say both halves** — what it covers *and* when you would
  need it. "The four log levels" is half an answer; "The four values the `tag`
  column holds, which event writes each one, and how `--level` filters on them"
  lets a reader rule it in or out.
- **Use the literal words a search would use.** Name the constant, the column,
  the flag, the file. A reader matching "PermissionRequest" should not have to
  infer it from "the permission event".
- **One line, no wikilinks, no `: ` sequence.** The frontmatter parser splits on
  the first colon-space, and a wikilink in frontmatter resolves nowhere.

## Entry notes stay routers

A feature entry note says what the feature is and points at the notes that hold
the detail. It does not hold the detail itself. The moment a section of it could
stand alone, it should: pull it into its own note under `adrs/` and leave a
glossed link behind.

`vault.py check` warns past **120 body lines** (`ENTRY_MAX_LINES`). The number
is house style rather than a measured threshold — no published source gives an
experiment behind any file-size limit — but the discipline behind it is well
attested, and a warning is the cheapest way to notice the drift. Two entry
notes had already crossed it before the check existed, and both had stopped
routing: one held 1,900 tokens of per-event message contracts, the other held
more prose than every note it linked to combined.

## Every note is reachable in three hops

`TODO` → feature entry note → the one note the gloss says you need. A note
linked from neither its feature's entry note nor its feature's TODO file cannot
be found by following that path, so nothing reaches it and it may as well not
exist. `vault.py check` warns on one.

Linking it from a sibling note is not enough. The entry note is the hub, and a
new note under a feature gets its glossed link there in the same change that
creates it.

## Reading rules
The vault is read on demand, never loaded wholesale. `vault.py map`, `todo`,
`find` and `links` say what exists and where without opening anything; open a
note only when the outcome of the task depends on what is inside it.

- **`map` says what each note covers**, not just that it exists. By default it
  describes the notes that route — top level and feature entry notes; once the
  feature is known, `map --feature <slug>` describes every leaf under it for
  less than the entry note costs to read.
- **Filter `todo`.** `--feature`, `--tag`, `--section`, `--open`/`--done`
  combine freely. The whole backlog is ten files; a scoped task needs one
  section of one of them, and reading the rest measurably degrades the answer.
- **A big reference note is entered by search, not read.** [[Data types]] is
  one note on purpose — one authority, one target for the drift check — and
  `find "Skill Triggered"` returns the exact table row with its line number
  without loading it. Its `What is in here` table says which section to jump to.

- **Relevance is the whole test.** Notes belonging to a feature the task does
  not touch are not background, and neither is the next idea in the same folder.
- **Read the section, not the note.** Notes are headed so a section stands on
  its own. The same goes for code — open the file the task names, not its
  folder.
- **[[TODO]] → feature → note is a path, not a sweep.** Follow the one branch
  the task needs; a note skipped now can be opened later if it turns out to
  matter.

The writing rules below serve this: brevity and a gloss on every link are what
let a reader skip a note without opening it.

## Writing rules
- **Brief.** If something is already written down, link to it instead of
  restating it.
- **Link generously.** Wikilinks are how this vault is navigated; a note with no
  links is a dead end.
- **Gloss every link the first time a note lists it.** A few words after the
  link saying what is behind it, so a reader can decide not to open it:
  `- [[Split up the logger]] — cleanup; logger.py does too much` beats a bare
  link. This is what makes the reading rules above possible.
- **Never remove an item or delete a note.** Removing a line from
  [[TODO]], and deleting a note file, are Kim's job: both say a piece of work is
  no longer worth tracking, which is a call about the project rather than the
  code. If an item looks stale, say so and leave it. Ticking an item off
  (`- [x]`), moving one to another section **or into another TODO file**, and
  adding new ones are all fine. The [[Guardrail]] hooks enforce this — a
  removal is caught at the end of the turn that made it. It pools item text
  across every TODO file before comparing, which is what makes a move between
  files invisible to it; it also *counts* duplicates, so two identical items
  stay two identical items until Kim deletes one.
- **One exception: the note behind a bug item Claude just finished.** On
  finishing a [[TODO]] item, Claude moves it into **To test**; if it came from
  **Bugs** and a note file documents that bug, Claude deletes that note in the
  same change — the note existed to describe a bug that no longer needs
  describing. This is scoped to a bug note tied to an item just finished, never
  to a note merely judged stale. The [[Guardrail]] does not know about this
  exception yet and will block the turn, so say what you deleted and why.
- **Do not reword an existing TODO item, not even to add a link.** The
  [[Guardrail]] compares item *text*, so an edited item reads as one removed
  and one added, and the stop is blocked. This catches out the gloss rule
  above, which otherwise invites appending `— [[Some note]]` to an item on the
  way past. Leave the wording alone and put the link in the feature's entry
  note instead.
- Show literal Obsidian syntax inside code fences, otherwise the example becomes
  a real link or embed.
- Filenames: no `* " \ / < > : | ? # ^ [ ]`. Keep names unique across the whole
  vault — resolution is by basename, so two notes with the same name make every
  link to that name ambiguous.

## Reference notes mirror external docs — sparingly

A note whose job is to describe something documented elsewhere (`type:
reference`) carries **only what its reader would otherwise get wrong**, and links
to the source for everything else. Put the upstream URLs in a `source:` list and
the date last checked in `verified:`.

The reader is Claude, so "would otherwise get wrong" means version-specific,
counterintuitive, or post-training-cutoff behaviour — not the basics. Anything a
competent practitioner already knows is noise that costs context on every read
and goes stale without anyone noticing.

The brevity rule above is about not repeating *other notes*; this is the same
rule pointed outward, and it is the one that slips, because copying a public doc
in wholesale never trips any single guideline.

## Recorded decisions

### TODO links to a feature entry note, not a folder
Obsidian wikilinks resolve to **notes, not folders** — a link to a bare folder
path does not open anything and produces no backlink or graph edge. So each
feature folder carries an entry note named after the feature
(`features/logger/Logger.md`), and TODO items link to that. It is the closest
thing to "link to the folder" that Obsidian actually supports.

### `ideas/` holds all undecided work
Bugs, cleanups and open questions live in `ideas/` alongside feature ideas. The
distinction that matters is **decided vs not decided**, not what kind of work it
is: `adrs/` is settled, `ideas/` is not. Use the optional
`kind:` property to tell them apart. This keeps the three subfolders as
originally specified rather than growing a folder per work type.

### The settled-decisions folder is `adrs/`
Each feature's settled decisions live in `features/<feature>/adrs/` — ADR is the
industry-standard abbreviation for *architectural decision record*, and it is
what the notes and this vault's tooling call the folder. The folder was named
`architectural_decisions/` until Kim renamed it: the long name cost a line in
every path, every `map` listing and every `SUBFOLDERS` error message, and bought
nothing a reader did not already know from the note's `type: decision`. The
notes inside it did not change — an ADR here is still a short note saying what
was decided and why.

### A feature's TODO file is `<feature>TODO.md`, not `TODO.md`
Wikilinks resolve by basename, and names must be unique vault-wide — so a
per-feature TODO file cannot also be called `TODO.md`, or every `[[TODO]]` link
in the vault (there are many, one in every entry note) becomes ambiguous
between the root file and whichever feature's file the index happened to list
first. `<feature>TODO.md` — the feature slug camelCased, `TODO.md` appended
directly, e.g. `hookTODO.md`, `agentIdsTODO.md` — keeps every basename unique.
An entry note's `## Open work` section links to it rather than repeating its
items.

### A TODO section says where its answers live
Under each section heading in a TODO file sits one line:

```markdown
## Bugs
Answers live in: [[Hook]] · [[Skills]] · [[Data types]]
```

`vault.py todo` prints it beside the section, so an item arrives with its
routing already attached. It exists because the feature that *owns* an item is
often not the feature that *holds the answer*: the open item "Skills are not
logged when invoked with `/`" lives in `loggerTODO`, and [[Logger]] does not
mention skills once — the knowledge is in [[Hook]], [[Skills]] and
[[Data types]]. Following the three hops honestly landed on the wrong note.

It sits under the heading rather than on the item because the [[Guardrail]]
compares item *text*: appending a link to an item reads as one removed and one
added. The section line is free to change.

### Every TODO item is tagged
Whichever TODO file an item lives in, its line starts with one tag right after
the checkbox: `[bug]`, `[feat]`, `[chore]`, `[manual-test]` or
`[automated-test]` — e.g. `- [ ] [bug] Guardrail blames Claude for Kim's own
edits`. `manual-test` and `automated-test` are for an item already implemented
and sitting in a **To test** section awaiting confirmation; pick whichever
matches how it will be verified. The tag is what lets an item be judged at a
glance without opening the feature it belongs to.

### The guardrail protects every TODO file, not just the root one
[[Guardrail]] pools item text from `notes/TODO.md` and every
`features/*/<feature>TODO.md` before comparing snapshots, so an item is
protected the same way regardless of which TODO file it lives in — see
`guardrail/vault_state.py`'s `_is_todo_file`.

### Adding the mandatory tag to an existing item trips the guardrail, expectedly
[[Guardrail]] matches an item by its exact text, so prepending `[bug]` etc. to
an item that predates this convention reads as the old line removed and a new
one added — the same false positive documented for a renamed note. Do it
anyway; say so in the reply, the way a rename does, rather than leaving the
item untagged to dodge the check.

## Scenarios

A feature or a bug is specified by numbered given-when-then scenarios in
`features/<feature>/acceptance_criteria/`. The shape, which
[[Parent agent id acceptance criteria]] established and this only writes down:

```markdown
## Scenarios

**3 — Another subagent spawned it**
Given subagent `A` called the `Agent` tool
When a line is written for subagent `B`, which started from that call
Then `parentAgentId` is `A`'s agent id, at any depth.
Test: `G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner`
```

- **Numbers are append-only.** A new scenario takes the next free number; none
  is ever reused or renumbered, so `N` is a stable thing to point at.
- **`Test:` names a function in `tests/`**, and only there —
  [[A scenario names its test]]. A scenario with no resolvable test is
  suggested work, not an error.
- **Bugs get scenarios too**, and they live here rather than in `ideas/`
  precisely so the deletion rule above does not take them: the regression
  scenario has to outlive the bug.

## Check your work
Run `python3 .claude/skills/notes/vault.py check` from the repo root after
editing. It errors on broken links, missing frontmatter and structure drift,
and **warns** — without failing the exit code — on an entry note with no
`description`, an entry note past its line budget, a note nothing on the read
path reaches, and dead heading anchors. Read the warnings, not just the exit
status; each one names a note that is about to cost a reader more than it
should.
