---
type: decision
description: Why a partial file read is named in a `read_range` column on the session page rather than having its token estimate scaled down, which calls count as partial, and why the estimate stays the whole file's cost.
feature: telemetry
status: active
---

# Partial reads are named, not deducted

Wherever the two token columns in `file_reads` estimate a file, they estimate
the **whole** of it. A `Read` given an offset, a `head`, a `tail`, a line-ranged
`sed` and a grep of any kind all put a fraction of that into the context, and
until now a row saying `18,000` for a twenty-line window was indistinguishable
from one that really did read the file.

(A row that names no file is costed from the call's own output instead, and
says so in `estimate_of` — [[outputMeasuredWhenNoFile]]. Nothing below applies
to those: there is no file, so there is no window into one.)

The fix is a column that says which part was asked for, not a smaller number.
`file_reads.read_range` holds a short phrase — `lines 40-99`, `first 20 lines`,
`matching lines only` — and NULL when the call asked for the whole file, which
is what most calls do. The session panel's click-through page prints it in a
`read` column beside each read's estimate, and one sentence above that table
says what the pairing means.

## Why the estimate is not scaled down

Scaling `sonnet_tokens` by the fraction of lines asked for would be a second
guess stacked on the first. The estimate is already characters divided by a
constant rather than a tokeniser — [[tokensPerCharacter]] — and lines are not
equal in length, so a twenty-line window of a file is not a twentieth of its
cost. Two approximations multiplied read as more precise than either.

The whole-file figure is also the number worth budgeting against. It is an
upper bound, and an upper bound that is sometimes loose is more useful than a
point estimate that is always wrong. Naming the window is what lets a reader
see when the bound is loose, which is the part that was missing.

This is the same rule the two estimates already follow for the model that was
never recorded — [[costedByModelRan]] prints the sonnet figure under a label
saying the model is unknown rather than inventing a number. State the fact and
qualify it; do not adjust it.

## What counts as partial

Only what the call itself states. The window comes out of the tool input, never
out of the file:

| Call | `read_range` |
| --- | --- |
| `Read` with `offset` and `limit` | `lines 40-99` |
| `Read` with one of the two | `from line 40`, `first 60 lines` |
| `Grep`, and `grep`/`rg`/`ag` in Bash | `matching lines only` |
| Bash `head` / `tail`, counted or bare | `first 20 lines`, `last 10 lines` |
| Bash `sed -n '1,50p'` | `lines 1-50` |
| Everything else | NULL — the whole file |

A bare `head` gets `first 10 lines` because ten is what the command does when
given no count; a bare `sed` gets NULL because it streams the whole file past.
A grep names no range and is partial for a reason no argument states, so it
gets the phrase instead of numbers.

**Claude Code's own truncation of a long `Read` is not detected.** The payload
does not say whether it happened, and guessing from the file's line count would
put a claim in the column that the call never made. That read still shows as
the whole file, which is the same upper bound it always was.

The window is read in the same pass that finds the path — one Bash line can
hold two read-like words, and the count on a `head` that named nothing on disk
is not the window of the `sed` further along that did.

## Where it lands

- `logger/hook/file_read.py` resolves the window beside the path.
- `logger/file_read_store.py` stores it, as a `_LATER_COLUMNS` addition so a
  database that predates it gains the column rather than being rebuilt — the
  same treatment `parent_agent_id` had.
- `logger/session_page.py` prints it. The panel does not: a panel line has room
  for a count and not for a hundred windows.

See also:

- [[readInOwnTable]] — why `file_reads` exists apart from `logs`
- [[outputMeasuredWhenNoFile]] — the other column qualifying these figures, for
  a read that had no file to window into
- [[costedByModelRan]] — which of the two estimates a read is costed on
- [[contextMeasuredReadsEstimated]] — why the context figure beside these must
  not be compared with them
- [[dataTypes]] — the column as the authority states it
