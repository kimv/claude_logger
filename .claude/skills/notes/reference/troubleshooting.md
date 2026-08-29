# notes — troubleshooting and background

Read when something behaves unexpectedly. Nothing here is a step to take
before acting; the steps that are live in `SKILL.md` under **Gotchas that
bite first**.

## Gotchas worth knowing

Read when something behaves unexpectedly. Each one explains why a convention
exists, rather than naming a step to take.

1. **Obsidian cannot wikilink to a folder.** `[[features/logger]]` resolves to
   nothing — no note opens, no backlink, no graph edge. Hence the entry-note
   convention: each feature folder holds `<Feature>.md` and links target that.
2. **Link resolution is case-insensitive and by basename**, matching Obsidian.
   `[[hook]]` and `[[Hook]]` both reach `features/hook/Hook.md`.
3. **`vault.py` ignores fenced blocks, inline code and `%%comments%%`** when
   extracting links, matching what Obsidian actually renders. That is what lets
   the standards docs show literal `[[…]]` examples without tripping `check`.
4. **`notes/.obsidian/` is gitignored**, so vault settings — enabled core
   plugins, appearance — are local-only and do not travel with a clone.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `broken link [[X]]` | The note does not exist, or was renamed. `vault.py find X` to locate the intended target, then fix the link or create the note. |
| `no YAML frontmatter` | Prepend a frontmatter block. Appending puts it after the body, where it is inert. |
| `duplicate note name` | Two notes share a basename. Rename one; wikilinks to that name are ambiguous until you do. |
| `missing entry note` | A feature folder has no `<Feature>.md`. The expected name is the folder slug capitalized — `agent-ids` → `Agent-ids.md`. Create it with `type: feature` and link its notes from there. |
| `unknown subfolder` | Only `adrs`, `acceptance_criteria`, `ideas`, `prompts_for_claude` are allowed under a feature. Move the note, or add the folder to `SUBFOLDERS` in `vault.py` and to `Notes standards.md`. |
| `vault not found` | Run from the repo root, or set `VAULT_DIR=/path/to/notes`. |
| `Guardrail: the notes integrity check failed` on a git command | `vault_doctor/check_notes_integrity.py` exited non-zero, so `commit`/`merge`/`rebase`/`cherry-pick`/`revert`/`push` did not run. The message lists what it reported — fix those, then run the command again. A second failure in a row stops the session. |
