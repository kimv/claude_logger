---
type: decision
description: Why given-when-then scenarios live in a fourth subfolder rather than in `todos/` — a bug's scenarios have to outlive the bug.
feature: architecture
status: active
audience: claude
---

# Acceptance criteria get their own folder

Given-when-then acceptance criteria live in
`features/<feature>/acceptanceCriteria/`, for features and bugs alike. It is
the fourth allowed subfolder, alongside `adrs/`, `todos/` and
`promptsForClaude/`.

## The shape

A `## Scenarios` heading, then each scenario as `**N — Title**` followed by
Given / When / Then lines — the shape [[parentAgentIdCriteria]] is written in.

Scenario numbers are permanent ids — **append-only, never renumbered** — so `N`
stays a stable thing to point at.
