---
type: todo
description: Why `vault.py todo` prints `?? UNRESOLVED` and false `->` routing arrows for a wikilink written inside backticks that `check` correctly ignores, and the one-line fix that puts both commands on the same stripped text.
feature: skills
status: open
kind: bug
---

# todo reads wikilinks inside inline code

`Note.__init__` fills `self.links` from `strip_noncontent(body)`, which blanks
fenced blocks, inline code and `%%comments%%` before the `WIKILINK` regex runs,
so a link written as an example is invisible to `check` and to `links`.
`cmd_todo` calls neither: it walks the raw body and runs a private regex,
`re.findall(r"\[\[([^\]\|#]+)", title)`, over each item's text. The same
characters are a link to one command and not a link to the other.

## Two symptoms, and the quiet one is worse

**Noise.** A backticked example naming a note that does not exist prints
`?? UNRESOLVED` beside the item. This bug's own line in [[skillsTODO]] is the
live case.

**A lie.** A backticked example naming a note that *does* exist prints a real
routing arrow, so the item reads as though it links there. Live in
[[architectureTODO]]: the item about historical references quotes
`[[noteWins#What made this necessary]]` and `todo` prints
`-> features/architecture/adrs/noteWins.md`. Nothing in the output marks the
arrow as coming from a quotation, and `links noteWins` does not list that TODO
file among its backlinks — the two commands disagree about one file.

`check` reports zero errors over the vault in both cases, so nothing flags
either one.

## The fix

One line in `cmd_todo`, dropping the private regex for the shared one over
stripped text:

```python
targets = [t.strip() for _, t, _ in WIKILINK.findall(strip_noncontent(title))]
```

Stripping the title rather than the whole body keeps the printed title intact,
backticks and all. Over the vault the `todo` output diff is exactly the two
lines above; every real routing arrow is unchanged.

The shared regex also settles two smaller divergences the private one carries:
it requires the closing `]]`, and it excludes `^`, so a block reference resolves
to the note rather than to a target with a caret in it.

## What this does not fix

`cmd_todo` and `cmd_check` both parse TODO *items* off the raw body as well, so
a `- [ ]` line inside a fenced block in a TODO file would render as a real item
in both. That is a blind spot they share rather than a divergence, and no TODO
file currently carries a fence. Stripping the whole body would close it, but it
would also blank the backticks out of every printed title, so it needs its own
decision.

See [[skills]] for what these commands are for, and [[vaultDoctor]] for the
check that turns a broken link into a refused commit.
