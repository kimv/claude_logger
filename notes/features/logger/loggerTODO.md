---
type: index
description: Open work on the logger — permission logging, session panel breakdowns, and the nineteen-step architecture refactor that brings `logger/` up to the code standards.
feature: logger
status: active
---

# Logger TODO

Titles only, each tagged `[bug]` `[feat]` `[chore]` `[spike]` `[manual-test]`
`[automated-test]` or `[manual-and-automated-test]`. Detail lives in the linked
note. See [[TODO]] for vault-wide and cross-feature items.

## Bugs
Answers live in: [[hook]] · [[skills]] · [[eventMessageContents]] · [[dataTypes]] · [[sessionPicksOwnSkill]] — none of it is in [[logger]]
- [ ] [bug] name sometimes doesn't appear in session logger
	- [ ] [feat] If session has no name yet use the prompt that was given to it as a placeholder. Trim the tail
- [ ] [feat] refine the output when clicking session details -> prototype with me
- [ ] [spike] how does the initial context cache work when starting a session? am I being inefficient by loading skills via the hook instead of CLAUDE.md? Does adding stuff to CLAUDE.md automatically get added to the cache?
- [ ] [chore] rename vault to brain :)

## To test
Answers live in: [[codeStandards]] · [[suggestionNotLint]] · [[storesAreRepositories]] · [[loggerRefactorPlan]] — every wave step in detail · [[nullParentReadsAsUnplaced]] — the one decision wave C had to make · [[sessionAgentNameColumns]] — the rule wave D found three copies of · [[costedByModelRan]] — why a panel line names the model it ran and the footer names the estimate column
- [x] [manual-and-automated-test] haiku model shows up as sonnet
- [ ] [manual-test] the 15 code-line cap is written down — confirm Claude honours it in new code, and that an over-length body arrives with its docstring reason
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

## Features
Answers live in: [[eventMessageContents]] · [[e2eBlindSpots]] for why a driven session never sees a permission prompt · [[dataTypes]] · [[logLevels]]
- [ ] [feat] Log permission used (even if not requested, ex: when already approved)
- [ ] [feat] Log permission denied

# Session panel
- [ ] [feat] breakdown of which files were read by each agent?
- [ ] [feat] breakdown of stats
- [ ] [feat] max subagents displayed -> scale back to fit window better; subagents with biggest context are shown first; always show number of subagents, total file reads for subagents, and total token usage by subagents for each session
- [ ] [feat] token cost breakdown per feature ->agentIds, architecture, guardrail, etc
- [ ] [feat] token cost breakdown per note type -> todos, main note, ...
- [ ] [bug] each subagents should display its own total context -> right now the context is always null
- [ ] [bug] the session page reports a lot of unmeasured reads — [[unmeasuredReadsArePipes]]: 99.8% of them are Bash pipelines that read no file, so the row should not exist and the wording asserts a failure that did not happen
- [ ] [feat] display effort in session logger
- [ ] [bug] all subagents show up as sonnet? double check
- [ ] [bug] if session is compacted the panel still shows old data

# Cleanup
