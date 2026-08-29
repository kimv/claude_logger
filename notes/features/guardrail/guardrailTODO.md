---
type: index
feature: guardrail
status: active
---

# Guardrail TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[manual-test]` or
`[automated-test]`. Detail lives in the linked note. See [[TODO]] for
vault-wide and cross-feature items.

## TODO
- [ ] [feat] refactor this so it enforces everything properly without breaking the workflow
## Bugs
- [ ] [manual-and-automated-testing] of the entire thing
- [ ] [bug] Guardrail blames Claude for Kim's own edits: the snapshot is written once per session, so anything Kim removes or rewords after it (a `/clear` does not refresh it) reads as a removal at the next Stop
- [ ] [bug] Guardrail blocks the one note deletion the notes skill asks for: finishing a Bugs item should let Claude delete that bug's note, but the hook sees any missing note path as a violation
- [ ] [bug] Nothing stops Claude from deleting its own session snapshot under `guardrail/snapshots/` to silence the Stop check for the rest of a session — Claude has filesystem access to the one file the guardrail trusts as ground truth. Used once already, with Kim's explicit go-ahead, after a mass retag made every item in [[TODO]] read as removed; there is currently no mechanism that would have stopped the same deletion happening without asking.
