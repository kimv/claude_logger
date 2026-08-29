---
type: decision
description: Why the notes integrity check went from one rule to four in a single change despite the one-rule-at-a-time doctrine, and which of `vault.py check`'s findings are still not worth refusing a commit over.
feature: vault-doctor
status: active
---

# Promoting a check into a refusal

`vault_doctor/check_notes_integrity.py` gained three rules at once —
frontmatter, links resolve, standards conformance — against the standing rule
that rules are added **one at a time** because each one makes every commit
slower and every false refusal costlier.

The doctrine held for what it was written about, and this was not that. A new
rule is expensive because nobody knows how often it will fire, so it has to be
paid for one at a time. These had already been running for months, as findings
`vault.py check` reports — broken links, missing or misplaced frontmatter and
illegal filenames as **errors**; duplicate basenames, unknown `type` and
`status` values and stray feature-root notes as **warnings** — and the vault
passes clean on both counts, `0 error(s), 0 warning(s) over 61 notes` on the
day they landed. So the false-refusal rate was measured rather than guessed,
and it was zero. What changed was not what gets checked but **when**: from when
someone remembers to before every commit.

One rule is not covered by that argument. The TODO item tag check is new —
`vault.py` gained it in the same change, where it warns — so its zero is one
run old rather than months. It rode along because the vocabulary it reads,
`TAGS`, is the same list [[Notes standards]] documents, which makes the set of
accepted tags a lookup rather than a judgement.

That is the test to reuse. A rule that only moves an existing, already-green
finding earlier can land with its siblings. A rule that introduces a judgement
nothing was making before still lands alone, and still has to be worth a
refused commit on its own.

## What is still only a warning

Four of `check`'s findings were deliberately left behind, and the guardrail
does not refuse over any of them:

| Finding | Why it stays a warning |
| --- | --- |
| An entry note with no `description` | The description is the routing layer, and whether one is good enough is a read, not a predicate. |
| An entry note past `ENTRY_MAX_LINES` | The budget is house style, not a measured threshold — see [[Notes standards]]. |
| A leaf nothing on the read path reaches | Worth fixing, and the fix is a judgement about which hub should link it. |
| A dead heading anchor | Objective, but it breaks a jump rather than the note, so it is not worth a refused commit. |

Each needs an opinion, and
[[Drift is a suggestion, never an error]] settled that a judgement is not a
failure. The consequence, stated rather than left implicit: **`vault.py check`
and the guardrail now answer different questions.** `check` reports everything
it can see with a severity attached, for a person deciding what to do next. The
guardrail refuses on the subset that needs no decision. A finding can be a
warning in one and silence in the other without either being wrong.

## What it cost

The rules are read off `vault.py` rather than reimplemented, so the two cannot
drift apart on what a broken link is — [[The integrity check reuses vault.py]].
Each rule has a test of its own, which is the exception
[[E2E over unit tests]] now carries.

Part of [[Vault-doctor]].
