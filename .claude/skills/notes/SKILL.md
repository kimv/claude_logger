---
name: notes
description: Read, write, navigate and organize the Obsidian vault at notes/, which is this project's source of truth. Use whenever the task touches or reads notes, the TODO list, feature documentation, ADRs (architectural decision records), ideas, or prompts — adding or editing a note, finding what work is open, checking links, or restructuring the vault.
---

# notes

Start here, before opening any note:

```bash
python3 .claude/skills/notes/vault.py map
```

That prints every note's path, type and status without loading a single body.
Then open the one note the task needs.

`notes/` is the **product owner** for this project.

**Cold on the project** — what it does, where the code lives, how to run and test
it: read `notes/projectOverview.md` first.

**Cold on the work** — follow the links to any detail: `vault.py todo` → the
feature entry note it points at → the one note that entry's gloss says you need.

## The six commands

Each is prefixed `python3 .claude/skills/notes/vault.py`.

| Command | Answers |
| --- | --- |
| `map` | What exists, where it lives, and **what each note covers** — a one-line `description` on every note. `map --feature <slug>` describes every leaf of one feature; `map --full`, every one |
| `todo` | What is open, which feature owns it, and **which notes hold the answers** for that section |
| `find <query>` | Which notes mention X — prints matching lines with line numbers |
| `links <note>` | What else is affected — outgoing links and backlinks, each resolved to a real path, broken ones flagged |
| `check` | Did I break anything — exit 1 on errors |
| `refine` | What is waiting on me — TODO items marked `[needs-refinement]`, and notes whose `status:` says the same |

**Filter `todo` rather than reading all of it.** The whole backlog is ~55 items
across ten files; a scoped task needs one or two of them, and the rest is
distraction that measurably degrades the answer.

| Flag | Example |
| --- | --- |
| `--feature <slug>` | `todo --feature logger`, `--feature agentIds`, `--feature root` |
| `--tag <tag>` | `todo --tag bug` — also `feat`, `chore`, `spike`, `manual-test`, `automated-test`, and the `needs-refinement` marker |
| `--section <name>` | `todo --section "to test"` — substring, case-insensitive |
| `--open` / `--done` | by checkbox state |

Combine them freely; unfiltered is still the default.

Start with `map`, not `find`/`grep`: the vault is small and the map gives the
whole shape in one call. Once you know the feature, `map --feature <slug>` costs
about 450 tokens — less than opening the entry note and guessing.

## Read only what the task needs

Default to **not** opening a note. `map`, `todo`, `find` and `links` answer most
questions without loading a body — `find` prints the matching lines, which is
often already the answer. Open a note only when the outcome depends on what is
inside it.

- **Changing how something behaves is one of those times.** Before proposing
  or writing a change to a feature's behaviour, open that feature's entry note
  and the ADR it glosses. The request may reverse a decision the vault already
  recorded — and then the notes, the module docstring and the TODO item that
  state the old one all change with the code, which is usually the larger half
  of the work. `find` will not show you this: it prints the line, not the
  decision behind it.
- **One branch, not the tree.** Siblings stay closed.
- **The section, not the note.** Notes are headed so a section stands on its own;
  `find` prints the line number to jump to.
- **Code the same way.** The "Where things are" table in
  `notes/projectOverview.md` names the file a task needs — open that one, not its neighbours.
- **Re-reading is cheap.** If a note you skipped turns out to matter, open it
  then. One extra read costs less than ten pre-emptive ones.

The same rule is recorded in the vault so it holds without this skill loaded:
`notesStandards.md` → Reading rules.

## Write a note — 3 steps

**Adding, changing or deleting a TODO item, or the note behind one, is
`/crud-todo`** — load it (`Skill` tool, `skill: crud-todo`) and it maps the
action onto these three steps and onto `notesStandards.md`. The steps below stay
authoritative; that skill routes to them rather than restating them.

1. Read `notes/notesManagement/notesStandards.md` — authoritative — **and**
   `reference/writing-notes.md` next to this file, which carries the frontmatter
   and `description:` rules, the four most-violated conventions, the guardrail,
   and the gotchas that break an edit before it lands. Every time, before any
   vault write.
2. Make the edit. Absolute paths; every filename is camelCase with no spaces.
3. Run `python3 .claude/skills/notes/vault.py check` — it takes well under a
   second, so there is no reason to skip it. Non-zero exit means **not
   finished**, and the warnings matter even when the exit code is 0.

**Finishing a TODO item.** The moment you finish one: move it (don't just tick
it) into `## To test`. If it came from `## Bugs` and a note file documents that
bug, delete that note in the same cleanup — it existed to describe a bug that no
longer needs describing.

## When something behaves unexpectedly

`reference/troubleshooting.md` — a symptom-to-fix table for every error `check`
prints, plus why the conventions are shaped the way they are. Read it on an
error, not as a matter of course.

## When Kim asks how the vault works

Point at `notes/notesManagement/vaultGuide.md` — what each folder means, which
Obsidian features pay off here, how to add a note by hand. Do not re-explain the
structure in chat.

## End of session

Before wrapping up a session that touched the vault, ask Kim two things:

1. What should change in this skill or in the notes, based on what just happened?
2. Do they want a postmortem note for the feature that was built — findings,
   workarounds, token usage — or an edit to an existing note?

Do not skip this because the work went smoothly; the useful changes usually come
from small frictions rather than outright failures.

## Keep this skill honest

If an action taken under this skill fails because these instructions were
ambiguous, wrong, or silent on the case at hand, **propose a fix to this file or
to `notesStandards.md` in the same reply** — do not just work around it. Say
what was unclear and what you changed. The skill is meant to improve every time
it is used.
