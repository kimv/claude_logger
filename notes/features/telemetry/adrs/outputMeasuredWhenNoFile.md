---
type: decision
description: Why a read that named no file used to be costed from what the call printed while every other read was costed from its file, and what replaced that split.
feature: telemetry
status: dropped
---

# The output is measured when no file was

This is no longer a special case. What the call printed was measured only when
no file could be opened — a pipeline that read no file, a binary, a file past the
size guard — and everything else was measured as the file on disk.

Measuring the response turned out to be the more accurate answer for every read,
not only the ones with no file, so it became the rule and the file became the
fallback. The findings that motivated it survive in full: an empty response is a
real `0` rather than a gap, and NULL still means "not measured".

- [[measureWhatReachedContext]] — what `chars` counts now, and the open
  alternative this note recorded, which is still open
