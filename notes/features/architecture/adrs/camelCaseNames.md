---
type: decision
description: Why every note and folder is camelCase and two to four words long, why a feature folder and its entry note share one name, and what the short name gives up in exchange.
feature: architecture
status: active
---

# Every name is camelCase, and short

Vault filenames and folders are camelCase with a lower-case first letter, and
carry the two to four words that identify the note rather than the whole
sentence. `TODO.md` and the per-feature `<slug>TODO.md` are the only
upper-case names, kept that way so the backlog stands out in a listing.

A feature folder and its entry note share one name: `features/agentIds/` holds
`agentIds.md` and `agentIdsTODO.md`.

## Why

**A name is read far more often than the file is opened.** It appears in every
wikilink pointing at it, in `map`, in `todo` and in every path in a diff. Names
made of whole sentences —
`A truncated id links to the page that spells it out.md` — were writing the
decision out again in the one place that has no room for it.

**Nothing is actually lost by shortening.** The note's `# H1` heading still
states the decision as a sentence, and `description:` still says when you would
need it, so both readings survive where there is room for them. The filename
only has to *identify* the note.

**One name per feature removes a transform.** The old rule capitalized a
hyphenated slug into an entry-note filename, so `agent-ids` had to become
`Agent-ids.md` — a shape nobody would write by hand, and one `vault.py` and
`check_notes_integrity.py` each had to reproduce. Now `entry_name` and
`todo_name` in `vault.py` are string concatenation, and the answer is guessable
without reading either.

## The cost

Shortening is a judgement, so two notes can shorten onto the same name — and
links resolve by basename, which makes a collision ambiguous rather than merely
untidy. When two names would collide, the word that separates them is the word
to keep: [[splitLogger]] and [[splitHookScript]], not two `splitUp` notes.

`vault.py check` reports a duplicate basename, and the [[Guardrail]] refuses the
commit, so a collision is caught before it lands rather than discovered later
through a link that goes to the wrong note.
