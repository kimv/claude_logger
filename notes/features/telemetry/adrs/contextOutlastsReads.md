---
type: decision
description: Why a session panel pane too narrow for all three columns drops the `files->tokens` pair together and keeps the `ctx` column alone, rather than dropping `ctx` first, and at what width each step happens in `panel/panel_format.py`'s `_widths`.
feature: telemetry
status: active
---

# A narrow pane keeps the context and drops the reads

When the label floor and all three columns do not fit, a line shows `ctx` alone:

```
0ccf/notes                    383.4k ctx
└─ 9b71                        40.1k ctx
```

`_COLUMN_SETS` in `panel/panel_format.py` is the order tried: all three, then
`ctx` alone, then no figures. Each set is measured across the whole frame, so
every line keeps the same columns.

## Why `ctx` is the one that stays

Kim asked for it: a small pane is glanced at to see how full a session is, and
`ctx` is that figure. It is also the measured one — the files count and the
token estimate beside it are derived from reads
([[contextMeasuredReadsEstimated]]).

## Why files and tokens go together

They are one fact, *these files cost this much* ([[tokensJoinToFiles]]). A
files count without the figure the `->` hangs off says little, so the pair is
never split by the width cut.

## Related
- [[telemetry]] — the feature this belongs to
- [[tokensJoinToFiles]] — why the two dropped columns are one fact
- [[contextMeasuredReadsEstimated]] — what the `ctx` figure that stays is made of
