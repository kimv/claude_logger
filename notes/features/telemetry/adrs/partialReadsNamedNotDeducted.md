---
type: decision
description: Why a partial file read used to keep the whole file's character count while naming its window in `read_range`, and what replaced that rule.
feature: telemetry
status: dropped
---

# Partial reads are named, not deducted

This is no longer what happens. `file_reads.chars` counted the whole file
however small a window a call asked for, on the grounds that the figure was an
upper bound worth budgeting against and that scaling it by a fraction of lines
would stack a second guess on the first.

The argument against scaling was right and is kept. The conclusion was not: the
call's own response says exactly what reached the context, so the figure is
measured rather than either scaled or left loose.

- [[measureWhatReachedContext]] — what `chars` counts now, how each response
  shape is counted, and what `read_range` says once the figure is no longer a
  bound
