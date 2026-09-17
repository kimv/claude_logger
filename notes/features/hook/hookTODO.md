---
type: index
description: Open work on the logging hooks — the `CLAUDE_PROJECT_DIR` failure awaiting confirmation, deferred trigger points, and splitting the hook script.
feature: hook
status: active
---

# Hook TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## To test
Answers live in: [[hook]] · [[hooksAreUserWide]] · [[mainThreadReadsTranscript]] · [[slashCommandIsSkill]] · [[measureWhatReachedContext]]
- [ ] [manual-test] the session line keeps its model and `ctx` right after a screenshot or another tool result past 256 KiB, and after a usage-limit notice — [[mainThreadReadsTranscript]]
- [ ] [manual-test] a project skill typed as a slash command from a directory below the project root gets its skill row — [[slashCommandIsSkill]]
- [ ] [manual-test] a multi-line Bash command that `cat`s a file on its second line, or inside a `for` loop, logs the read — [[measureWhatReachedContext]]

## Bugs
Answers live in: [[hook]]

## Features
Answers live in: [[hook]] · [[eventMessageContents]]

## Cleanup
