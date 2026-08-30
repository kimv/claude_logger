---
type: todo
description: What the architecture ADR cleanup removed, generalized into five tests for judging any ADR, plus the named candidates left to trim and the rules proposed for promotion into Notes standards.
feature: architecture
status: open
kind: cleanup
audience: claude
---

# What the ADR trim removed, as rules

The architecture feature's ADRs went from six notes to three, 231 lines deleted
against 44 written. `camelCaseNames`, `todosReplaceIdeas` and
`driftIsSuggestion` are gone; [[noteWins]], [[acceptanceCriteriaFolder]] and
[[scenarioNamesTest]] were trimmed. Nothing operational was lost — every rule
those notes carried is still stated, in [[notesStandards]].

The five tests below are what the removals had in common. They are written to
be applied to any ADR in this vault, not only these. Each one names what it
caught, so it can be argued with.

## 1. An ADR that restates a standard is not an ADR

**The test:** find the same rule in [[notesStandards]]. If it is there, the ADR
is worth one line or nothing.

An ADR earns its place by recording **the fork** — the option not taken, and
why. The rule that won is a convention, and conventions live in
[[notesStandards]] where they are read once and applied everywhere. A note that
holds both is read twice and can disagree with itself.

Caught `camelCaseNames` (47 lines, almost entirely a second copy of
[[notesStandards]] → Every name is camelCase, and short) and
`todosReplaceIdeas` (42 lines against → `todos/` holds every open item that
needs a note).

## 2. Delete the archaeology, keep the rule

**The test:** does the sentence describe a state that no longer exists? Then
deleting it changes nothing a reader has to do.

[[notesStandards]] → Writing rules already says this — *state the rule, not how
it was reached* — and it was being ignored, so it needs teeth rather than
restating. The tells are literal: *used to*, *the old rule*, *was added*, *the
first version said*, *has since been retired*, *what happened to*.

Caught the whole `## What made this necessary` section in [[noteWins]], the
story of which scenarios were numbered in what order in
[[acceptanceCriteriaFolder]], and a `### vault_doctor/ was added to the set`
section in [[scenarioNamesTest]] that narrated a rule changing instead of
stating the rule.

**Sharpened, because one place costs more than the rest:** history in
`description:` is the worst case. `map` prints that line on every read, so a
delta framing there is paid for by every reader who never opens the note.

## 3. Change-log verbs mean the note is dated

**The test:** rewrite the sentence in the present indicative — *has*, *carries*,
*holds*. If it survives unchanged in meaning, the delta framing was decoration.

*Gains*, *now carries*, *is now* frame the current state as a difference from a
previous one. The note then reads as a diff against a version the reader never
saw, and it rots the moment the next change lands.

Caught `driftIsSuggestion` ("`vault.py check` **gains** a third output bucket")
and [[acceptanceCriteriaFolder]] ("`SUBFOLDERS` **gains** `acceptanceCriteria`").

## 4. A snapshot count is a future lie

**The test:** would this number be wrong after one commit? Then state the shape,
not the count.

Caught two in [[scenarioNamesTest]]: "the names already exist, 240 of them" and
"`tests/` holds exactly one `def G_` function today". Both were load-bearing for
no argument — the sentences make the same point without them, and neither number
survives contact with the next test written.

## 5. An ADR may not claim a mechanism exists until the code does

**The test:** for every present-tense claim about code, grep for it. If it is
not there, the note is a spec, and a spec belongs in `todos/` with
`status: open` — not in `adrs/`, which means settled.

This is the one that did real damage. `driftIsSuggestion` said "`vault.py check`
has a third output bucket beside `errors` and `warns`" in the present tense;
`cmd_check` in `.claude/skills/notes/vault.py` declares `errors, warns = [], []`
and has never had a third. No code reads the `mirrors:` block that [[dataTypes]]
carries for that checker either. Because the note sat in `adrs/`, five other
notes cited it as settled precedent, and the fiction propagated into two
acceptance-criteria notes before anyone checked.

`adrs/` is a claim about reality. `todos/` is a claim about intent. Filing a
spec as a decision is how a vault starts lying to its own tooling.

## What is left to trim, ranked

1. **[[scenarioNamesTest]] has the same disease as the note just deleted.** It
   says `check` greps `tests/*_test.py` and `vault_doctor/*_test.py` for
   `def <name>(`. No such code exists in `vault.py`, so the whole `Test:` line
   convention is unenforced. Rule 5 — decide whether to build it or demote the
   note.
2. **`features/telemetry/adrs/` is the largest concentration left** — ten ADRs,
   about 1,020 lines, three of them over 150. `oneTreePerSession.md:50` carries
   a "used to be a filter applied on every poll" (rule 2). Nothing there has
   been audited against rules 1 to 5.
3. **History in `description:`, two known cases** —
   `skills/adrs/oneWorktreeOneCommit.md:3` ("replacing the one-to-five range it
   allowed before") and `logger/adrs/tableNotLogFile.md:3` ("and what that
   changed"). Rule 2, sharpened.
4. **`skills/adrs/skillVsNote.md`** — a `## Duplication that had already
   drifted` section, and "that rule has since been retired along with the hooks
   that enforced it" at line 56. Rule 2.
5. **`guardrail/adrs/tellOnceThenStop.md:53`** — "The first version said so."
   Rule 2, one sentence.

## What should become a standard

Rules 1, 3, 4 and 5 are not in [[notesStandards]] in any form. Rule 2 is, at
Writing rules, but stated as a preference rather than as something to check —
which is why three ADRs carried history past it.

Promoting them is a decision, not a cleanup, so it is not done here. The
cheapest shape is one subsection under [[notesStandards]] → Recorded decisions
saying what an ADR is *for* — the fork, not the rule — with rules 2 to 5 as its
tests. Rule 5 is the one worth enforcing mechanically, and there is no obvious
way to: it needs a reader who greps.

Part of [[architecture]]. Raised by [[architectureTODO]].
