---
type: decision
description: Why `file_reads.chars` counts the characters a call handed back rather than the size of the file it read, how each `tool_response` shape is counted as the model saw it, what `read_range` and `estimate_of` mean once the figure is no longer an upper bound, and why the database has two eras.
feature: telemetry
status: active
---

# A read is measured as what reached the context

`file_reads.chars` is how many characters the call put in front of the model.
Not the file's size. A twenty-line window of a three-thousand-line file costs
twenty lines, and the row says twenty lines.

The measurement is the call's own response, which arrives on the hook's stdin
beside the event. The file on disk is only the fallback, for a call that handed
nothing back. A response of nothing is a real `0`; NULL still means "not
measured" and never "measured as nothing".

## The response is counted as the model saw it, not as it arrived

A response is a different size from the text it stood for, in both directions,
so each shape is counted for what was actually shown:

| Response | Counted as | Why the field as it arrives is wrong |
| --- | --- | --- |
| `file.content` — the Read tool | the slice behind its line numbers | the model is shown a line number and a tab in front of every line, about 8% more than the slice |
| `stdout` and `stderr` — Bash | the two streams joined | the metadata keys around them were never shown |
| `persistedOutputPath` present | the preview that stood in for the output | Claude Code caps the streams at 30,000 characters and shows a two-kilobyte preview naming a file, so the stream is more than ten times what was read |
| a `file` that is not text — an image | nothing; the row stays unmeasured | the encoding is an order of magnitude more than an image is charged as, and characters are the wrong unit for one |
| anything else | its JSON | nothing better is available; Grep and Glob have no recorded shape here |

Measured by replaying every `Read`- and `Bash`-shaped `toolUseResult` in this
machine's transcripts against the `tool_result` text the model was actually
shown beside it — 9,934 calls — this lands on the exact length for 96% of them,
and its mean ratio to the truth is 0.97. Counting the JSON of the whole
response, which is what the fallback used to do, averages 2.8× the truth on
Bash, because JSON counts its own syntax, doubles every newline in escaping and
includes keys that were never shown. The worst single ratio is 96×, but that is
a small denominator rather than a large error: it is a command that printed one
character. The excess is bounded by the metadata, not by the output.

## What the two qualifying columns mean now

`read_range` no longer keeps a loose figure honest, because the figure is no
longer loose. It stays because a reader still wants to know which part of the
file the row is about, and it is now read off the **response** rather than the
request: the response names the lines that actually came back, so a file Claude
Code truncated of its own accord names its window instead of passing as whole.
The call's own arguments could never say that. The request is still what names
the window for a Bash read, where there is no such answer to read.

`estimate_of` still says which text was counted: NULL for a file's own content,
`output` for what a command printed. A Bash `cat` of a file counts as `output`,
because what was counted is what the command printed — which is the honest
answer, and the same number.

The two columns are one cell on the click-through page, because a reader wants
both facts at once and neither replaces the other: a window with `· output`
after it is which part of the file was read and that the figure counted what
the command printed of it. `output only` is what is left when the command named
a part of no file — the figure is real, and there is no window to name.

## What names a window

A `Read` takes its window off the response. Everything else takes it off the
call, because nothing comes back that could say otherwise:

| Call | `read_range` |
| --- | --- |
| `Read`, any window or none | the lines the response says came back, NULL when they were all of them |
| `Grep`, and `grep`/`rg`/`ag` in Bash | `matching lines only` |
| Bash `head` / `tail`, counted or bare | `first 20 lines`, `last 10 lines` |
| Bash `tail -n +5` | `from line 5` |
| Bash `head -c 600` / `tail -c 600` | `first 600 bytes`, `last 600 bytes` |
| Bash `sed -n '1,50p'` | `lines 1-50` |
| Everything else | NULL — the whole file |

A bare `head` gets `first 10 lines` because ten is what the command does when
given no count; a bare `sed` gets NULL because it streams the whole file past.
A grep names no range and is partial for a reason no argument states, so it gets
the phrase instead of numbers. A newline outside quotes ends a command as a semicolon does, a heredoc's body
is its command's input and never a command, and a `do` or `then` is not the
command word after it. The window is read in the same pass that finds
the path — one Bash line can hold two read-like words, and the count on a `head`
that named nothing on disk is not the window of the `sed` further along that did.

## The 8 MiB guard now only guards the fallback

`file_chars` still refuses to open a file past the cap rather than spend a
hook's budget on it. Nothing guards the response, which is already in memory
by the time the hook runs.

## The database has two eras

Every row written before this holds the file's size, and nothing in the schema
tells it apart from a row written after. Every total the panel and the page show
is a `SUM(chars)` that cannot see the difference, so a database spanning the
change mixes the two into a figure that is neither. There is no backfill — the
response those rows would be measured from was never stored — so the database is
replaced rather than migrated, as [[dataTypes]] says of every schema change.

## What this supersedes

- [[partialReadsNamedNotDeducted]] — named a partial read and kept the whole
  file's figure. Its argument was against *scaling* a figure by a fraction of
  lines, stacking a second guess on the first, and that argument still holds:
  this measures rather than scales. Its claim that Claude Code's own truncation
  of a long `Read` cannot be detected is simply wrong — the response carries
  `truncatedByTokenCap`, and its line counts say the same thing.
- [[outputMeasuredWhenNoFile]] — measured what the call printed only when no
  file could be opened. That fallback is now the rule, and the file is the
  fallback. Its open alternative survives untouched: narrowing `is_read_like`
  so a read-like word to the right of a pipe is not a read would stop the row
  being written rather than measure it, and the two answer different questions.

## Related

- [[tokensPerCharacter]] — the constant this character count is divided by
- [[contextMeasuredReadsEstimated]] — the recorded context figure beside this estimated one
- [[panelCountsEverySecond]] — the `+` marker, which a measured response makes rare
- [[readInOwnTable]] — why `file_reads` sits apart from `events`
- [[dataTypes]] — the columns as the authority states them
