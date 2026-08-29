---
type: decision
description: Why drift between `Data types` and the code prints as pastable TODO lines, and never blocks or writes anything itself.
feature: architecture
status: active
audience: claude
---

# Drift is a suggestion, never an error

`vault.py check` gains a third output bucket beside `errors` and `warns`.
Drift between [[Data types]] and the code prints as pastable, correctly tagged
TODO lines under a `-- suggested TODO items --` footer. **Nothing is ever
written to a TODO file, and drift never changes the exit code** — only
structure and link errors still exit 1.

## The tag says which side owes

| Drift | Means | Tag |
| --- | --- | --- |
| In the note, not in the code | The code owes the note | `[feat]` |
| In the code, not in the note | Undocumented, or should not exist | `[chore]` |
| A scenario names no test | Unproven behaviour | `[automated-test]` |

The direction follows from [[The note wins, and Data types says what it says]]:
a name in the note the code has not built yet is a feature to build, not a
mistake to fix.

## Why it suggests instead of writing

Because a script that can add but never remove can only accumulate. The
[[Guardrail]] is a ratchet — items may be added and ticked, never removed —
so a wrongly filed item is permanent and Kim's alone to clear. [[TODO]] already
carries a pasted worktree error message and two duplicated lines that nobody
else may touch. Printing costs nothing and puts the decision in a person's
hands, which is what "suggest" meant in the original ask.

## Why it never blocks

A check that goes red for something nobody agreed was wrong trains its reader
to ignore red. Suggestions are the bucket for facts that need a judgement, and
a judgement is not a failure. `check` still exits 1 on a broken link or missing
frontmatter, so the exit code keeps meaning exactly what it meant before.

## Why in vault.py and not a pytest doc-test

The obvious move is a test that imports the enum and diffs it against the note.
[[E2E over unit tests]] bans new unit test files outright, and pytest runs from
inside `logger/` with its own `pytest.ini` and knows nothing about `notes/`.
One command, one output stream, one exit code — and the one command is already
the one a reader of this vault runs.

**Consequence, unresolved:** that same rule means the new checker code has no
test of its own. `tests/` drives real sessions and cannot reach it. Running
`check` against the real vault is the only evidence there is.

## What the scrapers must not do

Three narrow extractors, not one greedy regex: column names inside the
`_CREATE_TABLE` string, members inside `class ClaudeEvent(Enum):`, and the
marker constants by name. A pattern like `^[A-Z_]+ = "` over
`logger/log_store.py` also catches `MAIN_AGENT_ID = "---MAIN AGENT---"`, which
is not a marker — a false positive on the first run, in the bucket whose whole
value is that a reader trusts it.

Part of [[Architecture]].
