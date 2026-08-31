---
type: decision
description: Why a read that named no file is costed from what the call printed rather than left unmeasured, which reads those are, what the `estimate_of` column holds, and why the row is kept rather than dropped or narrowed away.
feature: telemetry
status: active
---

# The output is measured when no file was

A `file_reads` row whose `sonnet_tokens` is NULL used to be read as a
measurement that failed. Almost none of them were. They were Bash pipelines
that read no file at all — a `| tail -60` on a pytest run, a `| head -80` on
`vault.py map` — and the page said *"N of M reads were not measured"* about
calls where there was nothing to measure and nothing had gone wrong.

**What a pipeline put into the context is exactly what it printed**, and the
hook is already handed that: `tool_response` arrives on its stdin. So when no
file could be measured, the call's own output is measured instead, and the row
carries a real number rather than a NULL.

## What the database said before the change

Counted over `logger/logs_output/app.db`, 4681 rows spanning three days:

| | rows | unmeasured |
| --- | --- | --- |
| `Read` tool | 437 | **0** |
| `Bash` | 4244 | **2062 (49%)** |

2058 of those 2062 carried no `file_path` at all — 99.8%. Replaying the shell
parser over the log messages short enough not to be truncated put a floor under
the cause: 793 rows where the read-like word consumed a pipe, 21 where the
argument was a directory, 18 where it was a glob. `| head` alone accounted for
432 and `| tail` for 222. The four rows that *did* name a path were binaries —
`libvte-2.91.so`, `gnome-terminal-server`, and the 204 MB `claude` executable —
which the character count and the 8 MB guard reject as designed.

The `Read` path has never once failed to measure, and no `Grep` or `Glob` row
exists in the table: this project reaches for Bash instead.

## The rule

`file_read.measure()` asks for the file first and falls back:

| The call | What is costed | `estimate_of` |
| --- | --- | --- |
| named a file this could open | the whole file, as before | NULL |
| named none, or one that is not text, or one over the size guard | what the call printed | `output` |
| named none and handed nothing back | nothing — both estimates NULL | NULL |

The fallback measures the response's **characters** through the same
`vault_doctor/token_estimate.py` a file goes through, so a row costed this way
is comparable with the rows beside it rather than being in units of its own —
[[tokensPerCharacter]]. There is no size guard on it, because the response is
already in memory, having arrived on the hook's own stdin.

**An empty response is a real zero, not a gap.** A grep that matched nothing
put nothing in the context, and that is a thing that was measured. NULL still
means "not measured" and never "measured as nothing", which is now true of only
the last row of the table above.

## `estimate_of` says which happened

A number appearing where a NULL used to sit is worse than the NULL if nothing
says what it is a number of. So the row carries the answer, in the same shape
`read_range` uses: NULL for the file, which is the ordinary case, and `output`
otherwise. The session page prints it in the `read` column as `output only`,
beside `whole file` and the window phrases, and the sentence above that table
says what each of the three means.

This is the same discipline [[partialReadsNamedNotDeducted]] settled one column
over — state the fact and qualify it, do not adjust it — applied to a figure
whose *source* is unusual rather than whose *coverage* is.

An `output only` figure is the one on the page that is **not** an upper bound.
Every other row estimates the whole file while a window may have reached the
context; this row estimates precisely what reached it.

## What this fixes without touching it

The `unmeasured` count is `SUM(CASE WHEN sonnet_tokens IS NULL ...)` in
`file_read_store.py`, and everything that qualifies a total reads it: the
panel's `+` marker — [[panelCountsEverySecond]] — and the page's
*"N of M reads were not measured"*. Filling the estimate takes that count from
half of every Bash read down to the handful nothing could measure, so both the
marker and the sentence become true where they still appear, and disappear
where they were never earned.

The `files` count on every panel line still counts these rows. They are Bash
calls that pulled something into the context, so counting them is right; what
was wrong was calling the cost of that unmeasurable.

## The three options not taken

The alternatives were written up with the bug and are recorded here so they are
not re-proposed:

- **Drop the row** when no file is found. Cleanest counts, but it loses the fact
  that a Bash call pulled something into the context — which, now that the
  something is measured, is the most useful thing on the row.
- **Keep the row, stop calling it unmeasured**, as a third state. Removes the
  false claim without adding the number, and the number is available.
- **Narrow `is_read_like`** so a read-like word to the right of a pipe is not a
  read. Not exclusive with this one, and still open: it would stop the row being
  written rather than measure it, and the two answer different questions. Left
  alone here because measuring is the option that adds information.

## Where it lands

- `logger/hook/tool_output.py` flattens `tool_response` to text. New, and shared:
  `claude_hook.py` was already measuring the same field for the `out=` on a
  read's log line, and two modules measuring one field is how a byte count and a
  token estimate drift apart.
- `logger/hook/file_read.py` — `measure()` picks the file or the output, and
  `estimate_output()` costs the latter.
- `logger/file_read_store.py` declares `estimate_of` and owns the `output`
  spelling; it is a `later` column, so a database that predates it gains the
  column rather than being rebuilt, the same treatment `parent_agent_id` and
  `read_range` had.
- `logger/session_page_format.py` prints it in the `read` column.

**Rows written before this** hold NULL in both estimates and in `estimate_of`,
and still read as unmeasured. Nothing backfills them: the response they would
be measured from was never stored, only its byte count on the log line.

## Related
- [[partialReadsNamedNotDeducted]] — the column beside this one, and the rule it follows
- [[readInOwnTable]] — why `file_reads` is a table apart from `logs`
- [[contextMeasuredReadsEstimated]] — the one figure on the panel that is recorded rather than estimated
- [[panelCountsEverySecond]] — the `+` this un-earns
- [[dataTypes]] — the columns as the authority states them
