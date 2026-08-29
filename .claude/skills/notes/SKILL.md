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
it: read `notes/Project overview.md` first.

**Cold on the work** — three hops reach any detail:

1. `vault.py todo`, or [[TODO]]
2. the feature entry note it points at
3. the one note that entry's gloss says you need

Take the branch the task needs.

## The five commands

Each is prefixed `python3 .claude/skills/notes/vault.py`.

| Command | Answers |
| --- | --- |
| `map` | What exists, where it lives, and **what each note covers** — a one-line `description` on every note that routes. `map --feature <slug>` adds one to every leaf of that feature; `map --full` describes all 58 |
| `todo` | What is open, which feature owns it, and **which notes hold the answers** for that section |
| `find <query>` | Which notes mention X — prints matching lines with line numbers |
| `links <note>` | What else is affected — outgoing links and backlinks, each resolved to a real path, broken ones flagged |
| `check` | Did I break anything — exit 1 on errors |

**Filter `todo` rather than reading all of it.** The whole backlog is ~55 items
across ten files; a scoped task needs one or two of them, and the rest is
distraction that measurably degrades the answer.

| Flag | Example |
| --- | --- |
| `--feature <slug>` | `todo --feature logger`, `--feature agent-ids`, `--feature root` |
| `--tag <tag>` | `todo --tag bug` — also `feat`, `chore`, `manual-test`, `automated-test` |
| `--section <name>` | `todo --section "to test"` — substring, case-insensitive |
| `--open` / `--done` | by checkbox state |

Combine them freely; unfiltered is still the default.

Start with `map`, not with `find`/`grep`: the vault is small and the map gives
you the whole shape — including what every feature is about — in one call. Once
you know the feature, `map --feature <slug>` describes each of its notes for
about 450 tokens, which is less than opening the entry note and guessing.

## Read only what the task needs

Default to **not** opening a note. `map`, `todo`, `find` and `links` answer most
questions without loading a note body: `map` prints every note's `description`,
`todo` prints the notes each TODO section's answers live in, and `find` prints
the matching lines, which is often already the answer.

Open a note when the outcome of the task depends on what is inside it. A feature
the task does not touch, the next idea down the same folder, a decision about
something else: that is not background, it is noise crowding out the notes that
do matter.

- **One branch, not the tree.** Siblings stay closed.
- **The section, not the note.** Notes are headed so a section stands on its own;
  `find` prints the line number to jump to.
- **Code the same way.** The "Where things are" table in `notes/Project
  overview.md` names the file a task needs — open that one, not its neighbours,
  and grep before opening anything you are only guessing at.
- **Re-reading is cheap.** If a note you skipped turns out to matter, open it
  then. One extra read costs less than ten pre-emptive ones.

The same rule is recorded in the vault so it holds without this skill loaded:
`Notes standards.md` → Reading rules.

## Write a note — 3 steps

1. Read `notes/notes_management/Notes standards.md` — conventions, structure,
   frontmatter schema, brevity rules, recorded decisions. Every time, before any
   vault write.
2. Make the edit. Absolute paths, and quote every filename — they contain spaces.
3. Run `python3 .claude/skills/notes/vault.py check` — it takes well under a
   second, so there is no reason to skip it. Non-zero exit means **not
   finished**.

Every note needs a `description:` in its frontmatter — one line, third person,
saying what it covers *and* when you would need it, in the literal words a
future search would use. That line is what `map` prints, so it is the only
thing standing between a reader and opening the note. `check` warns on a
feature entry note without one.

`check` errors on broken wikilinks, missing or misplaced frontmatter, illegal
filename characters, duplicate names, unknown subfolders and missing feature
scaffolding. It also emits **warnings that do not fail the exit code** — dead
heading anchors (`[[Note#Gone]]`), dead block refs, undocumented `type`/`status`
values. Read the output, not just the status. That matters most after deleting or
renaming a heading other notes link into.

**Never remove a TODO item or delete a note file.** Both are Kim's job: they
say a piece of work is no longer worth tracking, which is a call about the
project rather than the code. If an item looks stale or already done, say so and
leave it. Ticking an item off (`- [x]`), moving one to another section and adding
new items are all yours to do.

**Exception — finishing a TODO item.** The moment you finish working on a TODO
item: move it (don't just tick it) from wherever it was into `## To test`. If it
came from `## Bugs` and there is a note file documenting that bug, delete that
note file as part of the same cleanup — the note existed to describe a bug that
no longer needs describing once the fix is in. This is the one case where
deleting a note file is yours to do, not Kim's; it is scoped to bug notes tied to
an item you just finished, never to a note you merely judge stale.

This is enforced outside `check`, by the guardrail hooks in `guardrail/`: the
vault is snapshotted at `SessionStart` and compared at every `Stop`, and a
removal exits 2, which lands back in your context and refuses to let the turn
end until you restore it. See `notes/features/guardrail/Guardrail.md`.

`Notes standards.md` is authoritative and this file does not restate it. The four
rules that get violated most:

- **Frontmatter is line 1.** A blank line above `---` silently voids it. Prepend
  it to an existing note; never append.
- **Brief, and link out.** If it is already written down, link to it.
- **Fence literal syntax.** Unfenced `[[…]]` in a doc becomes a real link, and
  `![[…]]` becomes an embed.
- **Names are unique vault-wide.** Links resolve by basename, so a duplicate name
  makes every link to it ambiguous.

Look up `notes/notes_management/obsidian-markdown-reference.md` only when a
specific syntax question comes up — not as a matter of course. It covers just the
Obsidian behaviours that are easy to get wrong: property quoting, deprecated key
names, tag and filename rules, rendering divergences. Ordinary Markdown is plain
CommonMark + GFM; write it without consulting anything.

## Gotchas that bite first

Read before your first vault edit. Each one is a step to take, and skipping it
breaks the edit you are making.

1. **Filenames contain spaces.** Quote every path, and never let an unquoted
   `$(find ...)` expand into a command — word-splitting turns `Notes
   standards.md` into two nonexistent files. To sweep the vault:

   ```bash
   find notes -name '*.md' -print0 | while IFS= read -r -d '' f; do ... done
   ```

   Run `awk` per file, never over many at once: state persists across files, so a
   frontmatter toggle like `/^---$/{f=!f}` desynchronises after the first file
   and silently miscounts.
2. **Bash tool cwd persists between calls.** A relative `cd notes` after a call
   that ended inside `notes/features` lands somewhere else and writes files to
   the wrong directory. Use absolute paths for vault edits.
3. **A wikilink cannot wrap across a line break.** Brevity and an ~80 column
   habit make it tempting to break inside `[[Parent lineage without the
   sidecar]]`, but neither Obsidian nor `check` resolves a link with a newline in
   it — it is reported as broken. Let the line run long.
4. **Renaming a note breaks every wikilink to it.** Obsidian's own rename fixes
   links; `git mv` or `mv` does not. Run `links <name>` before renaming to see
   the blast radius, `check` after. `Backlog.md` → `TODO.md` broke an inbound
   link from a frontmatter `note:` field — easy to miss because it is metadata
   rather than body text.
5. **Multi-word feature slugs force a hyphenated entry-note filename.** `check`
   expects the slug capitalized, so `features/agent-ids/` must hold
   `Agent-ids.md`, not the more natural `Agent ids.md`. Put the readable form in
   the body heading (`# Agent ids`); only the filename carries the hyphen.
   Single-word slugs (`hook` → `Hook.md`) are unaffected.

## When something behaves unexpectedly

`reference/troubleshooting.md`, next to this file — a symptom-to-fix table for
every error `check` prints, plus why the conventions are shaped the way they
are (folders cannot be wikilinked, resolution is by basename, fenced blocks are
ignored, `notes/.obsidian/` is gitignored). Read it on an error or a surprise,
not as a matter of course.

## When Kim asks how the vault works

Point at `notes/notes_management/Vault guide.md` — landing page, what each folder
means, which Obsidian features pay off here, how to add a note by hand. Do not
re-explain the structure in chat.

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
to `Notes standards.md` in the same reply** — do not just work around it. Say
what was unclear and what you changed. The skill is meant to improve every time
it is used.
