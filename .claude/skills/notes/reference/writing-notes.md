# Writing a note

Read this before any vault write, together with
`notes/notesManagement/notesStandards.md`, which is authoritative. This file
does not restate the standards; it carries the parts that get violated most and
the mechanics that break an edit before it lands.

## Every note needs a `description:`

One line, third person, saying what the note covers *and* when you would need
it, in the literal words a future search would use. That line is what `map`
prints, so it is the only thing standing between a reader and opening the note.
`check` warns on a feature entry note without one.

## The four rules that get violated most

- **Frontmatter is line 1.** A blank line above `---` silently voids it. Prepend
  it to an existing note; never append.
- **Brief, and link out.** If it is already written down, link to it.
- **Fence literal syntax.** Unfenced `[[…]]` in a doc becomes a real link, and
  `![[…]]` becomes an embed.
- **Names are unique vault-wide.** Links resolve by basename, so a duplicate name
  makes every link to it ambiguous.

## Read `check` output, not just its exit code

`check` errors on broken wikilinks, missing or misplaced frontmatter, illegal
filename characters, duplicate names, unknown subfolders and missing feature
scaffolding. It also emits **warnings that do not fail the exit code** — dead
heading anchors (`[[Note#Gone]]`), dead block refs, undocumented `type`/`status`
values. That matters most after deleting or renaming a heading other notes link
into.

## Before you commit, the guardrail runs

`git commit`, `merge`, `rebase`, `cherry-pick`, `revert` and `push` all wait on
`vault_doctor/check_notes_integrity.py`. A failing check refuses the command and
hands you what it reported; a second failure in a row stops the session. It
enforces four rules — a TODO note in every feature folder, frontmatter on
every note, every wikilink resolving, and the standards that need no opinion
— so a feature folder you add needs its TODO note in the same change, and one
dead link is enough on its own to refuse the commit. See `notes/features/guardrail/guardrail.md`.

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
   habit make it tempting to break inside `[[nullParentReadsAsUnplaced]]`, but
   neither Obsidian nor `check` resolves a link with a newline in it — it is
   reported as broken. Let the line run long.
4. **Renaming a note breaks every wikilink to it.** Obsidian's own rename fixes
   links; `git mv` or `mv` does not. Run `links <name>` before renaming to see
   the blast radius, `check` after. `Backlog.md` → `TODO.md` broke an inbound
   link from a frontmatter `note:` field — easy to miss because it is metadata
   rather than body text.
5. **Names are camelCase and short — two to four words.** `truncatedIdLinks.md`,
   not `aTruncatedIdLinksToThePageThatSpellsItOut.md`. The sentence lives in the
   note's `# H1` heading, which stays readable prose (`# Agent ids`). A feature
   folder and its entry note share one name, so `features/agentIds/` holds
   `agentIds.md` and `agentIdsTODO.md`. `TODO.md` and `<slug>TODO.md` are the
   only upper-case names. See `notesStandards.md` → Every name is camelCase.

## Obsidian syntax questions

Look up `notes/notesManagement/obsidianMarkdown.md` only when a
specific syntax question comes up — not as a matter of course. It covers just the
Obsidian behaviours that are easy to get wrong: property quoting, deprecated key
names, tag and filename rules, rendering divergences. Ordinary Markdown is plain
CommonMark + GFM; write it without consulting anything.
