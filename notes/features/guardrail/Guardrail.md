---
type: feature
description: The `SessionStart` and `Stop` hooks that stop Claude removing a TODO item or deleting a note file. Covers what is protected, how the snapshot comparison works, and the known false positives.
feature: guardrail
status: active
audience: claude
---

# Guardrail

Stops Claude removing work Kim owns from this vault. Two things are protected:
an item on [[TODO]] or a feature's own `<feature>TODO.md`, and a note file.
Everything else about a note is Claude's to edit.

## What Claude may and may not do

| Allowed | Not allowed |
| --- | --- |
| Tick an item off (`- [x]`) | Remove an item from [[TODO]] |
| Move an item to another section | Delete a note file |
| Add items, edit note bodies | — |

One exception is written into the `notes` skill and [[Notes standards]]: the
note documenting a **Bugs** item Claude has just finished is Claude's to delete,
in the same change that moves the item to **To test**. The hook does not
implement it — the deletion is caught like any other and the turn is blocked.
Until that is reconciled, the skill asks for something the guardrail refuses.

Removing an item or deleting a note says a piece of work is no longer worth
tracking. That is a judgement about the project's direction, so it is Kim's.
The same rule is stated for a reader in [[Notes standards]] → Writing rules;
this note is about the thing that enforces it.

## How it works

A hook pair, wired in `.claude/settings.local.json` alongside the logging
[[Hook]]:

- `SessionStart` → `guardrail/guardrail_hook.py` snapshots the vault to
  `guardrail/snapshots/<session id>.json`: the text of every TODO item, and the
  path of every note. Written **once** per session — `SessionStart` fires again
  on `/clear` and on a resume, and a second write would overwrite the baseline
  with a state that has already lost an item.
- `Stop` → the same script rebuilds that state and compares. Anything in the
  snapshot that is not in the vault is a violation: it exits 2, which hands the
  message back to Claude and refuses to let the turn end until the item is
  restored. A red `Guardrail Violation` line also goes to the log table.

An item is identified by its text with whitespace collapsed. The checkbox is
stripped and the section is not recorded, which is why ticking and moving are
allowed without being special cased — the comparison simply cannot see them.
Editing an item's words does read as a removal, deliberately: rewriting an item
until it means something else is how a removal would otherwise be spelled.

A renamed note also reads as a deletion, since only paths are compared. Say so
in the reply and let Kim decide.

## Design decisions worth knowing

- [[Stop rather than SessionEnd]] — only `Stop` can refuse a turn, so only
  `Stop` can make a removal get undone; and how it avoids trapping a session.
- [[A snapshot rather than a git diff]] — why the baseline is the vault as
  Claude found it, why it is written once, and the one false positive that
  stays.

Both are downstream of the same history: the rule was written in [[Vault guide]]
first, a page the notes skill tells Claude not to read; then in `vault.py check`,
a command Claude had to remember to run; and only then in something that runs by
itself. A rule aimed at Claude has to sit where Claude actually reads, and be
enforced by something Claude does not have to invoke.

## Open work
See [[guardrailTODO]].

## Where the code is

`guardrail/guardrail_hook.py` (the two hooks), `guardrail/vault_state.py` (what
a state is and what is missing from it), `guardrail/*_test.py`. Run them with
`cd guardrail && python3 -m pytest`.

No new unit tests get added to `guardrail/*_test.py` — see
[[E2E over unit tests]]. New coverage goes into [[Testing]]'s e2e suite.
