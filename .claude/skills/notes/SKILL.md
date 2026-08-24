---
name: notes
description: Read, write, navigate and organize the Obsidian vault at notes/, which is this project's source of truth. Use whenever the task touches notes, the TODO list, feature documentation, architectural decisions, ideas, or prompts — adding or editing a note, finding what work is open, checking links, or restructuring the vault.
---

# notes

The Obsidian vault at `notes/` is the **product owner** for this project. Read
the relevant note before implementing; when a note and the code disagree, the
note states the intent and the code is what changes.

Paths below are relative to the repo root. The vault is driven with
`.claude/skills/notes/vault.py` (stdlib Python 3, no install step).

## Read only what the task needs

Default to **not** opening a note. `map`, `todo`, `find` and `links` report what
exists, where it lives and whether it is open without loading a single note
body — and `find` prints the matching lines, which is often already the answer.

Open a note when the outcome of the task depends on what is inside it. A feature
the task does not touch, the next idea down the same folder, a decision about
something else: that is not background, it is noise crowding out the notes that
do matter.

- **One branch, not the tree.** [[TODO]] → the feature entry note → the note its
  gloss says you need. Siblings stay closed.
- **The section, not the note.** Notes are headed so a section stands on its
  own; `find` prints the line number to jump to.
- **Code the same way.** The "Where things are" table in
  `notes/Project overview.md` names the file a task needs — open that one, not
  its neighbours, and grep before opening anything you are only guessing at.
- **Re-reading is cheap.** If a note you skipped turns out to matter, open it
  then. One extra read costs less than ten pre-emptive ones.

The same rule is recorded in the vault so it holds without this skill loaded:
`Notes standards.md` → Reading rules.

## Navigate

Start with the map, not with `find`/`grep` — the vault is small and the map
gives you the whole shape in one call.

```bash
python3 .claude/skills/notes/vault.py map          # every note: path, type, status
python3 .claude/skills/notes/vault.py todo         # open items and which feature they belong to
python3 .claude/skills/notes/vault.py links Hook   # outgoing links + backlinks for one note
python3 .claude/skills/notes/vault.py find agentId # case-insensitive search across note bodies
```

`links` is the fastest way to answer "what else is affected by this note" — it
resolves each wikilink to a real path and flags broken ones.

Cold on the project itself — what it does, where the code lives, how to run
and test it — read `notes/Project overview.md` first.

Cold start path: [[TODO]] → the feature entry note it points at → the note that
entry's gloss says you need. Three hops reaches any detail — take the one branch
the task needs, not every branch.

## Read / write

**Always read before writing to the vault** — conventions, structure,
frontmatter schema, brevity rules, recorded decisions:
`notes/notes_management/Notes standards.md`

**Look up only when a specific syntax question comes up** — do not read it as a
matter of course: `notes/notes_management/obsidian-markdown-reference.md`. It
covers only the Obsidian behaviours that are easy to get wrong (property
quoting, deprecated key names, tag and filename rules, rendering divergences).
Ordinary Markdown is plain CommonMark + GFM; write it without consulting
anything.

The standards note is authoritative; this file does not restate it. The rules
that get violated most:

- **Frontmatter is line 1.** A blank line above `---` silently voids it. When
  adding frontmatter to an existing note, prepend — never append.
- **Brief, and link out.** If it is already written down, link to it.
- **Fence literal syntax.** Unfenced `[[…]]` in a doc becomes a real link, and
  `![[…]]` becomes an embed.
- **Names are unique vault-wide.** Links resolve by basename, so a duplicate
  name makes every link to it ambiguous.

After any edit:

```bash
python3 .claude/skills/notes/vault.py check
```

Exits 1 on errors. It catches broken wikilinks, missing or misplaced
frontmatter, illegal filename characters, duplicate names, unknown subfolders
and missing feature scaffolding. Treat a non-zero exit as "not finished".

Dead heading anchors (`[[Note#Gone]]`), dead block refs and undocumented
`type`/`status` values are reported as **warnings**, so they do not fail the
exit code — read the output, not just the status. This matters most after
deleting or renaming headings in a note that others link into.

## Guide for Kim

The human-facing walkthrough is a note in the vault, not this file:
`notes/notes_management/Vault guide.md` — landing page, what each folder means,
which Obsidian features pay off here, and how to add a note by hand.

Point Kim at it rather than explaining the structure in chat.

## End of session

Before wrapping up a session that touched the vault, ask Kim two things:

1. What, if anything, should change in this skill or in the notes based on what
   just happened?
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

## Gotchas

- **Renaming a note breaks every wikilink to it.** Obsidian's own rename fixes
  links; a `git mv` or `mv` does not. Run `links <name>` before renaming to see
  the blast radius, then `check` after. Renaming `Backlog.md` → `TODO.md` broke
  an inbound link from a frontmatter `note:` field, which is easy to miss
  because it is metadata rather than body text.
- **Obsidian cannot wikilink to a folder.** `[[features/logger]]` resolves to
  nothing — no note opens, no backlink, no graph edge. Hence the entry-note
  convention: each feature folder holds `<Feature>.md` and links target that.
- **`vault.py` ignores fenced blocks, inline code and `%%comments%%`** when
  extracting links, matching what Obsidian actually renders. This is what lets
  the standards docs show literal `[[…]]` examples without tripping `check`.
- **Link resolution is case-insensitive and by basename**, matching Obsidian.
  `[[hook]]` and `[[Hook]]` both reach `features/hook/Hook.md`.
- **`notes/.obsidian/` is gitignored**, so vault settings (enabled core plugins,
  appearance) are local-only and do not travel with a clone.
- **A wikilink cannot be wrapped across a line break.** Brevity and an ~80
  column habit make it tempting to break a long line inside `[[Parent lineage
  without the sidecar]]`, but neither Obsidian nor `check` resolves a link with
  a newline in it — it is reported as broken. Let the line run long instead.
- **Note filenames contain spaces.** Quote every path, and never let an
  unquoted `$(find ...)` expand into a command — word-splitting turns
  `Notes standards.md` into two nonexistent files. To sweep the whole vault,
  use a null-delimited loop:

  ```bash
  find notes -name '*.md' -print0 | while IFS= read -r -d '' f; do ... done
  ```

  Also beware handing many notes to a single `awk`: state persists across
  files, so a frontmatter toggle like `/^---$/{f=!f}` desynchronises after the
  first file and silently miscounts. Run it per file.
- **Multi-word feature slugs force a hyphenated entry-note filename.**
  `check` expects the slug capitalized, so `features/agent-ids/` must hold
  `Agent-ids.md`, not the more natural `Agent ids.md`. Put the readable form in
  the body heading (`# Agent ids`); only the filename carries the hyphen.
  Single-word slugs (`hook` → `Hook.md`) are unaffected.
- **Git does not track empty directories.** A feature scaffolded with an empty
  `architectural_decisions/` loses that folder on a fresh clone, and `check`
  then reports it missing. Drop a `.gitkeep` in any subfolder you create empty.
- **Bash tool cwd persists between calls.** A relative `cd notes` after a call
  that already ended inside `notes/features` silently lands somewhere else and
  writes files to the wrong directory. Use absolute paths for vault edits.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `check` reports `broken link [[X]]` | The note does not exist, or was renamed. `vault.py find X` to locate the intended target, then fix the link or create the note. |
| `check` reports `no YAML frontmatter` | Prepend a frontmatter block. Appending puts it after the body, where it is inert. |
| `check` reports `duplicate note name` | Two notes share a basename. Rename one; wikilinks to that name are ambiguous until you do. |
| `check` reports `missing entry note` | A feature folder has no `<Feature>.md`. The expected name is the folder slug capitalized — `agent-ids` → `Agent-ids.md`. Create it with `type: feature` and link its notes from there. |
| `check` reports `unknown subfolder` | Only `architectural_decisions`, `ideas`, `prompts_for_claude` are allowed under a feature. Move the note or add the folder to `SUBFOLDERS` in `vault.py` and to `Notes standards.md`. |
| `vault not found` | Run from the repo root, or set `VAULT_DIR=/path/to/notes`. |
