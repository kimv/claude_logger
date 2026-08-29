---
type: decision
description: Why given-when-then scenarios live in a fourth subfolder rather than in `ideas/` — a bug's scenarios have to outlive the bug.
feature: architecture
status: active
audience: claude
---

# Acceptance criteria get their own folder

Given-when-then acceptance criteria live in
`features/<feature>/acceptance_criteria/`, for features and bugs alike. It is
the fourth allowed subfolder, alongside `architectural_decisions/`, `ideas/`
and `prompts_for_claude/`.

## The shape

A `## Scenarios` heading, then each scenario as `**N — Title**` followed by
Given / When / Then lines. This is not invented: it is exactly what
[[Parent agent id acceptance criteria]] already does, and that note is the
pilot.

Scenario numbers are permanent ids — **append-only, never renumbered**. Also
already true in practice: the pilot numbers 1–7, then 14–16, then 8, then 9–13,
because scenarios were added as they were discovered. Writing the rule down
costs nothing and makes `N` a stable thing to point at.

## Why not ideas/

Two reasons. The second is the one that forced a new folder.

- `ideas/` means *not decided* — that is the recorded distinction between it
  and `architectural_decisions/`. A shipped feature's acceptance criteria are
  decided. And `architectural_decisions/` is the wrong home for a spec: a
  scenario is not a fork taken.
- **A bug note in `ideas/` is deleted by design.** [[Notes standards]] gives
  Claude one deletion exception: on finishing a bug item, the note documenting
  that bug is deleted in the same change. A bug's acceptance criteria must
  outlive the bug — the regression scenario is the entire reason to write it
  down. Putting them in `acceptance_criteria/` puts them outside that rule.

Without the fourth folder, "given-when-then UACs for bugs too" would mean
writing scenarios that get deleted the moment they start being useful. The
pilot survives today only because Kim kept it by hand.

## What this costs

`SUBFOLDERS` in `.claude/skills/notes/vault.py` gains `acceptance_criteria`,
and `TYPES` gains `acceptance`. Both are documented in [[Notes standards]] and
the two must stay in step — which is itself an entry in [[Data types]].

Part of [[Architecture]]. How a scenario reaches a test:
[[A scenario names its test]].
