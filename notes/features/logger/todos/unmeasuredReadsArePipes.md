---
type: todo
description: Why the session page says "N of M reads were not measured" — nearly every unmeasured row is a Bash pipeline that read no file at all, not a measurement that failed, with the counts from the real database and the four rows that are genuine failures.
kind: bug
feature: logger
status: open
---

# Unmeasured reads are pipes

**Almost nothing that reports as unmeasured is a read.** A `file_reads` row with
`sonnet_tokens` NULL is overwhelmingly a Bash call that named no file — a
`| tail -60` on a pytest run, a `| head -80` on `vault.py map`, a `grep -rn` over
a directory. There was no file to measure, so the estimate is honestly NULL; the
bug is that a row was written at all and that the page calls it a failed
measurement.

## What the database says

Counted over `logger/logs_output/app.db`, 4681 `file_reads` rows spanning
2026-08-29 to 2026-08-31:

| | rows | unmeasured |
| --- | --- | --- |
| `Read` tool | 437 | **0** |
| `Bash` | 4244 | **2062 (49%)** |

**2058 of the 2062 unmeasured rows carry no `file_path` at all** — 99.8%. The
`Read` path has never once failed to measure. No `Grep` or `Glob` row exists in
the table, so neither is implicated; this project reaches for Bash instead.

Replaying `bash_read.BashRead` over the 2319 log messages whose command was not
truncated puts a floor under the cause:

| why no file was found | rows | share |
| --- | --- | --- |
| the read-like word consumes a **pipe**, not a file | 793 | 34% |
| the argument is a **directory** (`grep -rn … logger/`) | 21 | 0.9% |
| the argument is a **glob or regex**, not a path | 18 | 0.8% |

`| head` alone accounts for 432 of them and `| tail` for 222. It is a floor
rather than a total because a log message is cut at about 130 characters and the
3168 truncated ones — longer, so more pipes — were left out.

## The two halves disagree, and nothing stops the row

[[dataTypes]] is right that NULL means unmeasured. The problem is upstream of it,
in `logger/hook/bash_read.py` and `logger/hook/file_read.py`:

1. `BashRead.is_read_like()` is true when **any** token in the line is one of
   `READ_LIKE_COMMANDS`, wherever it sits. `pytest … 2>&1 | tail -60` contains
   `tail`, so `claude_hook` calls the whole thing a read.
2. `file_read.resolve_read()` then tries each read-like word's arguments against
   the disk, finds nothing — `tail`'s only argument is `-60`, a flag — and
   returns `(None, None, None)`.
3. `file_read.record()` writes the row anyway, with a NULL path and, from
   `estimate_tokens(None)`, two NULL estimates.

The module docstring already predicts this: *"a Grep across a whole directory
really did not read one file, and saying so is more useful than naming the
directory."* That reasoning covers the directory case. It was never extended to
a read-like word on the right of a pipe, which reads a **stream** and where the
right answer is that no file read happened.

## The four rows that are genuine failures

Every unmeasured row that does name a path is a binary:
`libvte-2.91.so`, `gnome-terminal-server`, and the 204 MB `claude` executable.
`token_estimate.characters` raises `UnicodeDecodeError` on the first two and the
8 MB guard in `estimate_tokens` catches the third. All three behave as designed.

## So three things are wrong, in order

1. **A non-read is stored as a read.** The row inflates every `files` count on
   the panel and the page by roughly the 49% above.
2. **The page's wording asserts a failure that did not happen.**
   `session_page_format._gloss` prints *"N of M reads were not measured"*, which
   reads as *we tried and could not*. For a pipeline the truth is *nothing was
   read from a file*.
3. **The `+` on a total is misleading for the same reason.**
   [[panelCountsEverySecond]] and [[costedByModelRan]] mark a total *at least
   this much* when an unmeasured read sits under it. A pipeline contributes no
   file tokens, so the qualifier is attached to a total that is in fact complete.

## What is not wrong

The NULL itself, and the decision behind it. Both estimates going NULL together
is right, [[contextMeasuredReadsEstimated]] and
[[partialReadsNamedNotDeducted]] are unaffected, and no measurement is being
silently lost.

## Undecided: where the cut goes

Four shapes, not yet chosen between:

- **Drop the row** when `resolve_read` finds no file. Cleanest counts; loses the
  fact that a Bash call read *something*.
- **Keep the row, stop calling it unmeasured.** A pathless row becomes a third
  state, distinct from a measurement that failed.
- **Measure the output instead.** `claude_hook` already computes the response
  byte count for the `out=` field of the log line, so what a pipeline actually
  put into the context is in hand — it would turn a third of Bash rows from NULL
  into a real number. This is the only option that adds information rather than
  removing a row.
- **Narrow `is_read_like`.** A read-like word to the right of a pipe is reading a
  stream, and could be excluded at the syntax layer.

The third and fourth are not exclusive. See [[logger]] for the feature.
