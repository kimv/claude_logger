---
type: index
description: Open work on the vault's own structure — classifying docs by when they should load, and shaping the notes as a checked artefact.
feature: architecture
status: active
---

# Architecture TODO

Open work on how the vault itself is structured — see [[architecture]].
Titles only, same rules as [[TODO]].

## To test
Answers live in: [[architecture]] · [[notesStandards]] · [[adrTrimReport]]

# TODO
Answers live in: [[architecture]] · [[adrTrimReport]] · [[notesStandards]]
- [ ] [spike] what's with the path features in skills? Check online docs,  and show a list of pros and cons for whether they should be added to this specific project. 
- [ ] [spike] can I reference files in the notes outside of the vault -> `../logger/log_tail.py` ?
- [ ] [bug] [[scenarioNamesTest]] says `vault.py check` greps `tests/` and `vault_doctor/` for `def <name>(` — no such code exists, so the `Test:` line convention is unenforced
- [ ] [chore] [[dataTypes]] carries a `mirrors:` block no code reads — it was the input for the drift checker that was never built
- [ ] [chore] the given-when-then is documented only in [[pythonLogger]] -> it should live somewhere else, like [[codeStandards]]
- [ ] [chore] adr cleanup everywhere
	- [ ] [feat] check [[adrTrimReport]] + create document with standards for adr to prevent adr bloating + add to [[notesStandards]]
	- [ ] [chore] delete [[skillCannotCallHidden]]
	- [ ] [chore] clean up architecture adrs
		- [ ] [chore] is [[acceptanceCriteriaFolder]] needed? Feels like it should just be a mention in [[notesStandards]]?
	- [ ] [chore] clean up logger adrs
	- [ ] [chore] clean up hook adrs
	- [ ] [chore] clean up telemetry adrs
	- [ ] [chore] clean up vault doctor adrs
	- [ ] [chore] [[notesStandards#Recorded decisions]] promotes recording historical decisions
- [ ] [spike] instructions on how to search online in notes? -> replace and remove the quality research memory 
- [ ] [chore] adrs have no color in graph
- [ ] [chore] add parameters and parameter hints to /todo and /crud-todo
- [ ] [chore] clean up [[projectOverview]] -> it's way too bloated
- [ ] [chore] clean up [[notesStandards]] -> it's way too bloated
- [ ] [bug] waaaaay too many docstrings: clean up docstrings + enforce smaller docstrings

## Code review next steps
Answers live in: [[codeReviewReport]] — the whole-codebase review, ranked, with a reproduction per finding · [[spawnClaimFixPlan]] — which of the three spawn-claim fixes to take, measured over 97 real lineage files · [[concurrentMigrationFixPlan]] — which of the three concurrent-migration fixes to take, measured against the live logs schema · [[architecture]] · [[codeStandards]]
- [ ] [chore] work through [[codeReviewReport]] — decide what to fix, what to accept, and which findings earn an item of their own; the guardrail bypasses and the two silent read failures are the ones to settle first
	- [ ] [bug] [[codeReviewReport#1. The guardrail does not guard]] — four bypasses that let a bad commit through and one refusal over good text
		- [x] [bug] [quick-win] `git_commands._tokenize` calls plain `shlex.split`, so `cd notes;git commit -m x` never yields a `git` token and the commit is allowed; `punctuation_chars=True` is already used one module over in `hook/bash_read.py:144`
		- [x] [bug] `git_commands._SEPARATORS` and the loop at line 129 are dead code, because `shlex.split` never emits `;` as a token — live as of the `punctuation_chars` fix above, which is what makes those tokens real
		- [ ] [bug] [quick-win] `attempts.record_failure` is the one function in the module with no `try`, and it raises on the refusal path, so a plain file at `guardrail/attempts` lets the commit run over a check that just failed
		- [ ] [bug] [needs-refinement] `commit_guard_hook.py:163` returns `_ALLOW` for a payload with no `session_id` before the check runs, so the vault is never inspected and no `GUARDRAIL_VIOLATION` row is written
		- [ ] [bug] [quick-win] `tools/kgit.py:49` reads a non-zero exit with nothing on either stream as a pass; `commit_guard_hook`'s `_NO_OUTPUT` is the fix
		- [ ] [bug] [quick-win] `check_notes_integrity._item_tags` scans the raw body where `links_resolve` goes through `strip_noncontent`, so a fenced example TODO item refuses every commit over text [[notesStandards]] tells you to write
		- [ ] [chore] [needs-refinement] [[guardedGitCommands]] lists three blind spots and none of the four real ones, so by [[adrTrimReport]] rule 5 it claims a mechanism the code does not have
		- [ ] [automated-test] [needs-refinement] `guardrail/` has no unit tests at all, though all four bypasses are pure functions of a string or a dict; weigh against [[e2eOverUnit]], which argues about wiring rather than these
	- [ ] [bug] [[codeReviewReport#2. Rows are written that no reader can ever see]] — writes keep succeeding while every read comes back empty
		- [x] [bug] [quick-win] `sqlite_store._uri_path` escapes `?` and `#` but never `%`, so a `%` in the database path makes every read open a file that is not there; `session_page._quote` escapes `%` first
		- [x] [bug] [[readPathMigration]] — a pre-`later` database blanks five `logs` reads and three `file_reads` reads until the first write, and the panel is blanked with the tailer rather than working beside it; migrating from the reader stays rejected, so what is left is `log_tail.follow` having no empty state and `_NOTHING_YET` naming only one of the two tables
		- [x] [bug] [[concurrentMigrationLoss]] — `_build` reads `PRAGMA table_info` and `ALTER`s with no transaction around them, so every writer but one loses its row to `duplicate column name`, in 100% of trials from two launches up; `BEGIN IMMEDIATE` and retrying the INSERT both measure at zero losses
		- [ ] [bug] [[laterFilterDropsRows]] — `table_schema.py:113` filters on `later`, a sixth hand-kept list nothing checks, so a column added to `columns` alone drops every row of any database made before it; `_build` runs `create_table` first, which is what makes the filter redundant. All three `Logger.log` call sites discard the `False`, so the drop is silent wherever it starts
	- [ ] [bug] [[codeReviewReport#3. The bash read heuristic logs writes as reads]] — `file_reads` rows and token estimates against calls that read nothing
		- [ ] [bug] [quick-win] `bash_read.is_read_like` tests every token though its comment says first word, so `rm -rf build/file`, `chmod 700 /etc/od` and `echo cat > /tmp/x` each write a `file_reads` row with a token estimate
		- [ ] [bug] [[sedInPlaceLoggedAsRead]] — the estimate is taken after the rewrite, so the row is a measurement of the write: 0 tokens for a sed that emptied the file, 4010 for one that grew it, against 7 truly in context. 30 such rows already in `app.db`, claiming 63k tokens. A predicate over the GNU flag surface scores 32 of 32
		- [ ] [bug] [[flagValueTakenAsFile]] — `arguments_after` keeps a separated flag's value and `_bash_read` stops at the first candidate on disk, so `grep -f patterns.txt src/app.py` records `patterns.txt` at 3 tokens and loses the `src/app.py` it searched at 130. `ag -f` is `--follow` and `cat -n` takes no value, so the flags are per command; that table scores 23 of 23 against 0 of 7010 recorded commands having triggered it yet
		- [ ] [bug] the count parser is wrong for `tail -n +5` (from line 5, not last 5), `head -c 100` and `head -n 0`, which both fall through to the ten-line default
	- [ ] [bug] [[codeReviewReport#4. Wrong values on a line, a page or a frame]] — a row, a page or a frame that renders something untrue
		- [x] [bug] [quick-win] `hook/skill_command.py:111` interpolates the typed name into a glob unescaped, so `/*` resolves to a skill and writes a `Skill Triggered` row; `glob.escape` closes it
		- [x] [bug] [[spawnClaimMispairing]] — `agent_spawns.py:118` pairs oldest-first, so two same-type children take each other's model and name; `:108` reads before `:119` appends, so two can take one spawn. `guess` stays False for both, and only the map heals
		- [ ] [bug] [needs-refinement] `session_panel_format.py:578` puts the name inside `identity` and returns an empty `trailing`, so a named session that does not fit loses its OSC 8 link and its colour, and it is the only route to that session's own page
		- [x] [bug] [quick-win] `session_panel_format.py:921` budgets 13 characters for a clock `time_utils.format_time` prints as 23, so at width 80 the timestamp is what `_fit` cuts
		- [x] [bug] [quick-win] `session_panel_format.py:799` floors the label column at 12 after dropping the number columns, so `frame` emits lines wider than the pane it promised never to exceed
		- [x] [bug] [quick-win] `session_page_format.py:283` returns on `node.synthetic` before testing `node.unresolved`, so the page never explains the red `?` the panel delegated to it
		- [x] [bug] [quick-win] `session_panel_format.py:618` believes `agent_claims` collapsed `UNKNOWN_AGENT_NAME` to None, where `agent_claims.py:194` says the opposite, so the panel draws the raw marker
		- [x] [bug] [quick-win] `db_option.py:20` resolves `--env test` to a path no suite under `logger/` writes, so the tailer prints nothing for ever; `db_option_test.py:31` pins the wrong path
		- [ ] [bug] `.claude/hooks/adhd-mode-session-start.py` sorts plugin versions lexicographically so `1.9.0` beats `1.10.0`, discards every ruleset when one `SKILL.md` is unreadable, and prints nothing from its bare `except Exception: pass`
		- [ ] [bug] [needs-refinement] `hook/claude_hook.py:457` cuts a long message at the store and returns `limit + 3` characters, so the tail is gone for good; `log_format.py:56` states the opposite rule as fact
		- [x] [bug] [quick-win] `log_format.py:304` treats only NULL as a missing agent id, so the empty string its own SQL filters for renders as a zero-width field with no marker and misaligns the line
		- [ ] [bug] `vault_doctor/token_estimate.py:39` keys folders and notes into one dict by stem, so a note named after a sibling folder deletes that subtree, and a directory named `*.md` crashes the walk
		- [ ] [bug] [needs-refinement] `.claude/skills/notes/vault.py:301` iterates a set so `check` orders its errors differently every run, `:407`'s `lstrip("# ")` strips a character set, and `:426` resolves TODO links with a regex `check` disagrees with
		- [x] [bug] [quick-win] `.claude/skills/notes/vault.py:91` matches `INDENT` as `^\t*` while `ITEM` accepts any whitespace, so a space-indented sub-item reads as depth 0 and the nesting rule silently never fires
	- [ ] [chore] [[codeReviewReport#5. What the vault says that the code does not]] — the code is right and the note is wrong, so the note changes
		- [x] [chore] [quick-win] [[dataTypes]] names `log_store.py` as the definer of all eight `log_values` constants, which defines none, and puts `NO_EFFORT` in `lineage_store.py` rather than `lineage_record.py`
		- [ ] [chore] [[markerBoxedToFragment]] — `log_format.py:318` and `:306` cut four markers to `rent`, `atch`, `cted` and `gent`, where `last4`'s "the tail tells two ids apart" reason does not reach a constant; `atch` is on 37.5% of the 11,268 live rows and grepping the log for `gent` is 88% noise. The answer is a fixed four-character form per marker, the way `MAIN_AGENT_ID` gets `agt0`, rather than a cut — which makes [[projectOverview]] `:50` true again
		- [x] [chore] [quick-win] [[unknownLogValues]] says a null `session_id` prints as `sion`; it prints `noSession` in full, unboxed, against a comment saying both markers are boxed
		- [x] [chore] [quick-win] [[projectOverview]] says the logger suite is 322 tests; it is 472 -> remove the number of tests from [[projectOverview]], no point keeping them there as the number changes often
		- [x] [chore] [quick-win] [[codeStandards]] gives `session_panel_format.py` as 939 lines and 275 of code; it is 993 and 284, the shape [[adrTrimReport]] rule 4 calls a future lie, in the two notes read most often
		- [ ] [bug] [needs-refinement] `logger/page_anchors.py:57` returns the anchor `main` for a heading nobody writes, in the module whose docstring says it exists to make that impossible; `session_page_test.py:104` pins the broken URL
	- [ ] [chore] [[codeReviewReport#6. Cheaper for nothing]] — work repeated per hook, per tick or per append, measured against the live database
		- [ ] [chore] [quick-win] every one of the sixteen hook commands in `.claude/settings.json` runs `git rev-parse --show-toplevel` first, 1.23 ms of shell and git per hook, for a directory `CLAUDE_PROJECT_DIR` already names
		- [ ] [chore] `hook/agent_origin.py:53` folds the lineage JSONL twice per hook call and `file_read.record` parses it a third time; `transcript.py`'s `_TAIL_MEMO` is the pattern, and `lineage_fold.SessionLineage` re-walks per question against its own "one open, one fold"
		- [ ] [chore] [needs-refinement] `hook/lineage_store.py:158` lists the lineage directory and stats every file after every append, ten times in a turn that spawns three subagents, over a two-day window
		- [ ] [chore] [needs-refinement] `session_poll.ShownSessions` never evicts, and `poll()` opens eight fresh connections per session per tick
		- [ ] [chore] `session_panel.py:242` compares the whole `polls` tuple, so one busy session rewrites every session's HTML page once a second
		- [ ] [chore] [needs-refinement] `log_store.sessions_active_since` groups the whole table every tick for `MAX(logged_at)`, and `TableSchema` takes a single `(name, column)` pair so the composite index is not expressible
	- [ ] [chore] [[codeReviewReport#7. Standards drift]] — code outside the `logger/` amnesty that breaks [[codeStandards]]
		- [ ] [chore] [needs-refinement] `.claude/skills/notes/vault.py` is 442 code lines with `cmd_check` at 89 and no docstring, `cmd_todo` at 51 and `main` at 38, none of them an argparse builder
		- [ ] [chore] `check_notes_integrity.standards` (26 lines) and `commit_guard_hook.handle` (24) are over the cap with docstring first lines that describe the job instead of stating a reason; `session_tree.py:258` shows the conforming form
		- [ ] [chore] [quick-win] `table_schema.py:78` holds SQL, so [[codeStandards]] rule 5's "`log_store.py` and `file_read_store.py` and nowhere else" is now false and it is the rule that needs the edit
		- [ ] [chore] [quick-win] `.claude/skills/notes/vault.py:165` carries a same-line `#` comment documenting an internal tuple shape, which is not the external-fact exception
	- [ ] [chore] [[codeReviewReport#8. The same rule, written more than once]] — the correct copy already exists, and the second one drifted
		- [ ] [chore] [needs-refinement] three copies of "a session id reduced to a safe filename" in `page_anchors.safe_name`, `guardrail/attempts.py:47` and `hook/lineage_store.py:57`, with two different replacement characters, all three fed by an untrusted payload
		- [ ] [chore] [needs-refinement] `check_notes_integrity.py` re-implements twelve of `vault.cmd_check`'s predicates and they have drifted, against [[checkReusesVaultPy]]'s claim that they cannot
		- [ ] [chore] [needs-refinement] `tools/kgit.py:43` and `commit_guard_hook._run_check` are the same eight lines and already differ on the timeout, though `check_notes_integrity.check(repo)` already returns the problems as a list
		- [ ] [chore] [quick-win] `file_read_store.py:189` hand-lists nine columns that must match `AgentRead` positionally, where `_SELECT_SINCE` fifty lines above derives its list from `SCHEMA.selection`
		- [ ] [chore] [quick-win] `hook/live_lineage_check.py:67` restates the `"---MAIN AGENT---"` literal one line above a line that imports its sibling marker from `log_values`
	- [x] [bug] [[codeReviewReport#9. Two tests that no longer test anything]] — a suite that passes whatever the code does
		- [x] [bug] [quick-win] `session_page_test.py:183` has every test write to one path that `create_test_db` never deletes, so the two-sessions test asserts against files an earlier run left behind and has never caught a broken page write
		- [x] [chore] [quick-win] `hook/file_read_test.py:372` uses `tempfile.mkdtemp()` with no cleanup where its neighbours use `create_test_dir`, leaving one `/tmp` directory per suite run
	- [ ] [bug] [[codeReviewReport#10. Smaller, still real]] — real, but cheap to lose an argument about
		- [ ] [bug] [quick-win] `tools/kgit.py:64` calls `git("add", ".")` with no `cwd=repo`, so run from a subdirectory it stages only that subdirectory against a docstring promising the whole working tree
		- [ ] [bug] [needs-refinement] `time_utils.py:44` writes naive local time and claims "it sorts as text", which fails across a DST fall-back and keeps a dead session on the panel
		- [ ] [bug] [needs-refinement] `sqlite_store.py:64` answers every `OperationalError` with `_build`, so a plain "database is locked" drops the row where re-running the INSERT would have landed it
		- [ ] [spike] [needs-refinement] `sqlite_store.py:99` runs `extract` inside the `except`, so a namedtuple that drifted from its SELECT reads as an empty table; `sqlite_store_test.py:212` pins it, so decide whether to keep the decision
		- [ ] [chore] [quick-win] dead parameters: `_log_violation`'s `session_id`, `_feature_shape`'s `v`, `_add_skills`'s `marks`, and `live_lineage_check.UNKNOWN_PARENT`
	- [ ] [chore] [[codeReviewReport#What this says]] — the three patterns behind most of the findings
		- [ ] [chore] [needs-refinement] the correct version of the fix is usually already in the repo one module over, so treat the reuse rule as where the bugs are rather than as tidiness
		- [ ] [chore] [needs-refinement] the hook rule that nothing may disrupt a session has been applied to code that is not a hook, so the refusal path fails open and the recovery path fails invisibly
		- [ ] [chore] [needs-refinement] apply [[adrTrimReport]] rule 5 to docstrings: `_name`, `log_format`, `attempts` and `lineage_fold` each state a fact about another module that was true when written
