---
type: decision
description: Why the logger gets no repository layer over `log_store.py` and `file_read_store.py` — the boundary those modules draw is the one a layer would have added, and what building it anyway would have cost.
feature: logger
status: active
audience: claude
---

# The stores are the repository layer

A repository layer over the two tables was asked for and not built. The
boundary it would have drawn is already there, written down as [[codeStandards]]
rule 5, and the code is left alone.

## What a layer would have added, and why none of it lands

**A second backend.** There is no buyer. The database is a file beside the code,
read by tailers and a panel in the same repo.

**Injectable fakes.** These would *delete* coverage rather than add it. The
behaviour worth testing in [[tableNotLogFile]]'s storage is the part a fake
cannot have: the WAL race between a hook writing and a tailer reading, the
insert-fails-then-build-schema retry, and the ALTER that brings an older
`app.db` up to a column added later — see [[modelEffortColumns]]. Tests that ran
against a fake would pass while the real path broke.

**A `db_path` bound at construction.** Wrong shape for this program. Most writes
come from one-shot hook processes that resolve the path, write one row and exit.

Against that, the cost is around sixteen forwarding methods, every call site,
and the store test suites rewritten against the new surface.

## What replaced it

Nothing in the code. The invariant became a rule in [[codeStandards]], and the
`separation of concerns` work it was raised alongside became
[[loggerRefactorPlan]].

Part of [[logger]].
