---
type: todo
description: Why the `/todo` skill's phase 5 hand-off cannot commit an item whose wikilink target the work itself deleted — the byte-for-byte move rule allows only a tag edit, so the dead link survives and the guardrail refuses the commit.
feature: skills
status: open
kind: bug
---

# A byte-for-byte move keeps a dead wikilink

Phase 5.1 of the `todo` skill moves a finished item into `## To test`
"byte-for-byte", and names the tag as **the one edit allowed**. When the work
deleted a note that item's line links to, the rule preserves a link to nothing:
`vault.py check` reports it as an error and the guardrail refuses the commit.
The skill has no wording for taking the link out, so the item cannot be handed
off at all — and the retry is the second refusal that stops the session, per
[[guardrail]].

The same paragraph orders the deletion in the commonest case: an item from
`## Bugs` carrying a `todos/` note that documents the bug takes the note with
it.

## Reproduced

Both runs are over a copy of `notes/` pointed at by `VAULT_DIR`, so nothing in
the real vault moved.

**The case the skill mandates.** A `## Bugs` item glossed
`— [[tailDropsRow]]`, with that note under `features/skills/todos/`. Delete the
note, retag `[bug]` to `[automated-test]`, move the line into `## To test`
unchanged otherwise. `vault.py check` goes from `0 error(s)` to:

```
ERROR  features/skills/skillsTODO.md: broken link [[tailDropsRow]]
```

and `vault_doctor/check_notes_integrity.py` reports the same thing in its own
words, which is what the hook hands back as the reason the commit was refused.

**A live item, with no `## Bugs` clause in play.** [[architectureTODO]] carries
`- [ ] [chore] delete [[skillCannotCallHidden]]`. Doing the work deletes that
ADR and clears its gloss from [[skills]]; the byte-for-byte move then carries
the item's own link to it into `## To test`, and `check` errors on
`features/architecture/architectureTODO.md`. A `[chore]`, so the bug-note clause
never fires — the trap is the move rule alone, and any tag can hit it.

The break happens when the note is deleted, not when the line moves. What phase
5 does is forbid the one edit that would repair it.

## Three places state the rule

An answer has to land in all three, or they disagree:

- `.claude/skills/todo/SKILL.md` phase 5.1 — byte-for-byte, tag is the one edit
- `.claude/skills/notes/SKILL.md` → Write a note — 3 steps — "delete that note
  in the same cleanup"
- [[notesStandards]] → Writing rules — the same sentence

## The smallest fix, and what it waits on

Widen the allowed edit: the tag, **and** a wikilink whose target this change
deleted, which comes out of the line with it. That keeps the rule's point — the
wording is not rewritten on the way to `## To test` — while letting the line
stay valid.

It cannot be settled alone. [[skillsTODO]] already carries an open item saying
the instructions should not delete the bug note at all. If that lands, the
mandated case here disappears and only the general one is left: any wikilink the
work deleted, on any tag. Refine that item first, then fix this one against
whatever it decides.
