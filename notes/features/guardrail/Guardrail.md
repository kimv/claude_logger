---
type: feature
feature: guardrail
status: active
audience: claude
---

# Guardrail

Stops Claude removing work Kim owns from this vault. Two things are protected:
an item on [[TODO]], and a note file. Everything else about a note is Claude's
to edit.

## What Claude may and may not do

| Allowed | Not allowed |
| --- | --- |
| Tick an item off (`- [x]`) | Remove an item from [[TODO]] |
| Move an item to another section | Delete a note file |
| Add items, edit note bodies | — |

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
  restored. A red `Guardrail Violation` line also goes to the daily log.

An item is identified by its text with whitespace collapsed. The checkbox is
stripped and the section is not recorded, which is why ticking and moving are
allowed without being special cased — the comparison simply cannot see them.
Editing an item's words does read as a removal, deliberately: rewriting an item
until it means something else is how a removal would otherwise be spelled.

A renamed note also reads as a deletion, since only paths are compared. Say so
in the reply and let Kim decide.

## Design decisions worth knowing

- **`Stop`, not `SessionEnd`.** `SessionEnd` cannot stop anything; by the time
  it runs there is nothing left to correct. `Stop` is the only end-of-turn hook
  that can put the violation back in front of Claude.
- **A snapshot, not `git diff HEAD`.** The guard used to live in
  `vault.py check` and diff against `HEAD`, which flagged Kim's own removals and
  only ran when someone remembered to run it.
- **A payload carrying `stop_hook_active` is never blocked again**, so a
  violation Claude cannot fix reports itself instead of trapping the session.
- **Never disrupts.** Every failure is caught and exited from with status 0,
  and stdout stays empty because Claude Code feeds it into the model's context.

## Where the code is

`guardrail/guardrail_hook.py` (the two hooks), `guardrail/vault_state.py` (what
a state is and what is missing from it), `guardrail/*_test.py`. Run them with
`cd guardrail && python3 -m pytest`.
