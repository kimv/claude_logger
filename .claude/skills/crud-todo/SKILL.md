---
name: crud-todo
description: Create, refine or delete something in the notes/ vault — a TODO item, the note behind it, or the links into it. Use whenever a task adds, changes or removes anything under notes/, including when the notes skill routes a write here. Optional argument: create, refine or delete.
argument-hint: "[create|refine|delete]"
---

# crud-todo

`/crud-todo [create|refine|delete]`. A mapper from "the notes have to change"
onto the rules that already say how; it adds no convention of its own. With no
argument, say in one line which of the three you took it as.

## Every invocation

1. **Worktree.** `git rev-parse --show-toplevel` under `.claude/worktrees/`
   means you are in one already — **stay**, since an invocation from inside
   `/todo` or `/worktree` is that skill doing its own vault write. Otherwise
   load `worktree` (`Skill` tool) and run its Start.

   **Unless the work is already in the tree.** A feature Kim asked for
   directly is built first and documented second, so this skill is often
   reached with the change already sitting uncommitted on the current branch.
   Starting a worktree then would strand it. Write the notes where the code
   already is, say so in one line, and leave the commit to Kim.

   **Unless the change is only TODO lines.** A worktree costs more than the
   edit. Write the lines on the current branch and leave the commit to Kim; a
   change that also writes or deletes a note still gets a worktree.
2. **Load `notes`** (`Skill` tool) and work under its *Write a note — 3 steps*,
   which carry `notesStandards.md` and `reference/writing-notes.md`. Nothing
   here repeats either.
3. **Stop at a clean `git status --short`** — no rebase, no merge, no
   `ExitWorktree`. Finish is Kim's, in the `worktree` skill. Neither
   exception above reaches one: the commit is Kim's there too, so stop with
   the vault write uncommitted and name the files.

## Create

**Simple.** One tagged line in `notes/features/<slug>/<slug>TODO.md`, or
`notes/TODO.md` when no feature owns it, and no `todos/` note: one line is the
default and a note is for an item that needs explaining — `notesStandards.md`
→ `todos/` holds every open item that needs a note, → Every TODO item is tagged.

**Complex** — a bug with edge cases, a spike, anything needing an argument made:

1. Ask Kim to type `/grill-with-docs`, and wait. It is
   `disable-model-invocation`, so Claude cannot invoke it —
   `notes/features/skills/adrs/skillCannotCallHidden.md`.
2. Ask which to do, more than one allowed: write down only what Kim gave you ·
   investigate it in the code · search online.
3. Tagged line, plus the detail in a `todos/` note whose glossed link lands in
   the same change — `notesStandards.md` → Every note is linked from somewhere.
4. Still unanswerable → mark it `[needs-refinement]` and stop.

**A spike already run in this session** skips steps 1 and 2: the questions
they ask have been answered. Write the `todos/` note as Refine's spike rule
says, and file the `[feat]`, `[bug]` or `[chore]` it describes. The `[spike]`
tag never lands.

## Refine

`python3 .claude/skills/notes/vault.py refine` lists what is waiting, and Kim
naming any open item refines that one whether or not it was ever flagged — an
empty refine list is not a reason to stop. Refining
writes the item's `todos/` note, or adds to the one it has, from whichever Kim
asks for: information they hand you, an investigation, a test run written up, or
a spike. Ask which to do, more than one allowed — the same three as in Create:
write down only what Kim gave you · investigate it in the code · search online.
Clear `[needs-refinement]` from the item and `status: needs-refinement`
from the note once it is answered.

**Move the item when the refine shows it belongs to another feature.** An item
is filed from a one-line hunch, and the investigation is the first thing that
knows which feature owns it. Move the line to that feature's TODO file, write
the note under its `todos/`, and say so in one line — leaving it where it was
files the answer where nobody looking for it will be.

**Split a new note out when the one it has is shared.** An item whose only note
is a report covering many findings —
`notes/features/architecture/todos/codeReviewReport.md` is the case — gets its
own `todos/` note and a link from the item, because a per-item answer bloats a
shared report and is the wrong kind of thing to put in one: a report says what
was found, not what was decided.

Kim can ask to be grilled on a refine too, and it is the same stop as in Create:
say the command and wait, because Claude cannot invoke it. The command is
`/grill-with-docs`. `grill-me` and `grill-with-docs` are two separate skills, so
`/grill-me-with-docs` resolves to neither.

A `[spike]` item is refined by running the spike, and always produces a new
`todos/` note — the deliverable `/todo` already gives one. Answering it
drops the `[spike]` tag: the question is settled, so what is left is the
`[feat]`, `[bug]` or `[chore]` the note now describes, linking it. An item
tagged only `[spike]` and answered is done, and moves to `## To test`
only if the spike built something to test.

## Delete

`vault.py links <note>` first: every backlink it prints is an edit you owe.
Remove those links, then the item, then the note. Never an `acceptanceCriteria/`
note — a regression scenario outlives its bug, `notesStandards.md` → Scenarios.

## Keep this skill honest

If a step here was ambiguous, wrong, or silent on what actually happened,
propose a fix to this file in the same reply. Say what was unclear and what you
changed.
