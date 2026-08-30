---
type: decision
description: Why the code standards are a rule Claude reads in every session rather than a linter or a guardrail check, and why a function body over 15 code lines is allowed when its docstring says why.
feature: architecture
status: active
audience: claude
---

# The code standards are read, not checked

[[codeStandards]] states the rules. This note holds the two forks behind them.

## Read by Claude, not run by a machine

The alternatives were a linter with a CI gate, and a [[guardrail]] hook refusing
a commit the way the vault integrity check does. Both were rejected.

Almost every line of Python here is written by Claude, so the rule is worth more
in context while the code is being written than in a report afterwards. A linter
arrives once the shape is already wrong, and the cheapest way to satisfy it is
the wrong split — a body chopped at the line count rather than at the seam. A
guardrail refusal is worse again: it cannot tell a body that is long because it
is doing too much from one that is long because it is indivisible, so it would
refuse both and train its reader to work around it.

**What this costs is real.** Nothing enforces the standards. A session that
ignores them leaves no failing check behind, and drift is found by reading.
That is accepted, because the alternative buys enforcement by making the rule
mechanical and the mechanical version is the wrong rule.

## The cap carries a written escape

15 code lines is a strong suggestion, not a cap with no way out. A body over it
is allowed when the **first line of its docstring** says why.

A hard cap forces worse code where a decision is genuinely one piece — a
placement rule with four branches over shared state, an append that must stay
atomic between capping the record and writing it. Splitting those does not make
them readable; it spreads one decision over three functions that are meaningless
apart.

The escape is a docstring line rather than a marker comment because
[[codeStandards]] rule 1 rules out inline comments, and rather than a silent
exemption because a rule with written-down exceptions can be audited by reading
while a rule with silent ones cannot. `argparse` builders and diagnostic scripts
are exempt as a class instead, since the reason is the same every time and
writing it out on each one is noise.

Part of [[architecture]].
