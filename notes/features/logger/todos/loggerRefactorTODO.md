---
type: todo
description: The wave-by-wave checklist for the logger refactor's nineteen steps, moved out of [[loggerTODO]] so that file stays to one collapsed line; step-by-step detail lives in [[loggerRefactorPlan]].
feature: logger
status: open
kind: cleanup
audience: claude
---

# Logger refactor todo

Checklist for [[loggerRefactorPlan]]'s nineteen steps, moved out of
[[loggerTODO]] to keep that file to one line for the whole refactor. Waves are
ordered by dependency, not value — do not start a wave before the one above it.

- [ ] [manual-and-automated-test] Wave A — mechanical, no dependencies
	- [ ] [automated-test] 1 delete `file_read.resolve_paths` and `session_tree.agents`
	- [ ] [manual-and-automated-test] 2 `log_values.py` — the stored-value vocabulary leaves `log_store.py` and `logger.py`
	- [ ] [automated-test] 3 `logs_config.py` — `LogsConfig` leaves `logger.py`
	- [ ] [manual-and-automated-test] 4 `db_option.py` — the `--db`/`--env` block, written three times today
	- [ ] [manual-and-automated-test] 5 `ansi.py` and `field_display.py`; `format_time` joins `time_utils.py`
	- [ ] [automated-test] 6 `file_read_format.py` — and the first test for the seven-column contract
- [ ] [manual-and-automated-test] Wave B — the data class the rest need
	- [ ] [automated-test] 7 `SessionPoll` names the seven-element tuple
	- [ ] [manual-and-automated-test] 8 split `session_panel.py` into the tick and the terminal driver
- [ ] [manual-and-automated-test] Wave C — build the net, then cut
	- [ ] [automated-test] 9 characterization tests for `session_page.py`, `hook/file_read.py`, `sqlite_store.py`
	- [ ] [manual-and-automated-test] 10 split `session_page.py` into file, render and anchors; build `SummaryRow`
	- [ ] [manual-and-automated-test] 11 `agent_claims.py` — the claim fold leaves `session_tree.py`
	- [ ] [manual-and-automated-test] 12 `session_cost.py` — the costing leaves `session_tree.py`, four copies become one
	- [ ] [manual-and-automated-test] 13 `agent_lineage.py` — and settle the NULL parent the two renderers disagree on
- [ ] [manual-and-automated-test] Wave D — the hook cluster, highest silent-failure risk
	- [ ] [manual-and-automated-test] 14 `hook/bash_read.py` — shell syntax leaves `file_read.py`
	- [ ] [manual-and-automated-test] 15 `lineage_record.py` and `lineage_fold.py`; `lineage_store` becomes question-shaped
	- [ ] [manual-and-automated-test] 16 split `agent_ids.py` into observing, answering and effort
	- [ ] [manual-and-automated-test] 17 `HookPayload` names the dict Claude Code writes to stdin
	- [ ] [manual-and-automated-test] 18 `AgentOrigin` — one record for the seven identity columns
	- [ ] [manual-and-automated-test] 19 write-side records and a declarative `TableSchema`
