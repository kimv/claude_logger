---
type: decision
description: Why check_notes_integrity.py imports the notes skill's vault.py instead of reimplementing its rules or shelling out to `vault.py check`, and the four-line change to vault.py that made it possible.
feature: vault-doctor
status: active
---

# The integrity check reuses vault.py

`vault_doctor/check_notes_integrity.py` puts
`.claude/skills/notes/` on `sys.path` and imports `vault`, then runs its rules
over `vault.load()`'s parsed notes. It does not carry its own frontmatter
parser, its own wikilink regex or its own tag list.

## Why not reimplement

Because then there would be two definitions of a broken link — one the reader
of the vault sees when they run `check`, another the guardrail refuses a commit
over — and nothing keeping them the same. Two authorities silently disagreeing
is the exact failure [[Vault-doctor]] exists to catch, so building it into the
checker would have been perverse. Reuse also comes with behaviour that is easy
to forget and expensive to lose: `vault.py` blanks fenced blocks before reading
links, which is the only reason [[Notes standards]] can show literal wikilink
syntax without every example becoming a broken link.

The vocabularies moved rather than being copied. `TYPES`, `STATUSES` and the
new `TAGS` all live in `vault.py`; the check reads them from there, so
documenting a new tag is one edit and both readers see it.

## Why not shell out to `vault.py check`

It looks cheaper — one subprocess, an exit code already meaning what the hook
wants. It fails on both halves of the contract:

- **Parsing printed text.** The guardrail's rule set would then be defined by a
  `print` format, and reformatting one line of `check`'s output would silently
  change what a commit is refused over.
- **The exit code is the wrong shape.** `check` exits 1 on all its errors and 0
  with warnings, and the guardrail deliberately refuses on a *subset* —
  [[Promoting a check into a refusal]] says which four findings it leaves
  behind. There is no flag that carves that subset out of an exit code.

## What it cost

Two things.

`vault.py`'s `Note` and `load` took the vault directory as a parameter instead
of reading only the module-level `VAULT` global — four lines. That is also what
makes the check testable at all: every test in
`vault_doctor/check_notes_integrity_test.py` builds a throwaway vault under
`tmp_path` and points the loader at it.

And the guardrail now depends on a file under `.claude/skills/`. That is a real
coupling and worth naming: a skill directory usually holds things a session may
or may not load, and this one is now load-bearing for every commit. It is
acceptable because `vault.py` is checked into the repo, is the vault's own
tool, and is the thing [[Notes standards]] already tells every reader to run.
If it ever moves, the import is one line and the tests fail loudly.

Part of [[Vault-doctor]].
