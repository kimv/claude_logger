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

Reading order for a cold start: [[TODO]] → the feature entry note it points at
→ the notes that entry links down to. Three hops reaches any detail.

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

## Guide for Kim

The human-facing walkthrough is a note in the vault, not this file:
`notes/notes_management/Vault guide.md` — landing page, what each folder means,
which Obsidian features pay off here, and how to add a note by hand.

Point Kim at it rather than explaining the structure in chat.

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
- **Note filenames contain spaces.** Quote every path in shell commands.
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
| `check` reports `missing entry note` | A feature folder has no `<Feature>.md`. Create it with `type: feature` and link its notes from there. |
| `check` reports `unknown subfolder` | Only `architectural_decisions`, `ideas`, `prompts_for_claude` are allowed under a feature. Move the note or add the folder to `SUBFOLDERS` in `vault.py` and to `Notes standards.md`. |
| `vault not found` | Run from the repo root, or set `VAULT_DIR=/path/to/notes`. |
