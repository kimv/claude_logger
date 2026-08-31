---
type: todo
description: What a whole-codebase review found — the shell chains that walk straight past the commit guardrail, two paths where the store writes rows no reader can ever see, and the bash heuristic that logs a delete as a file read, each with its line and how it was reproduced.
feature: architecture
status: open
kind: bug
audience: claude
---

# What the whole-codebase review found

Every Python file outside the test suites was read by eleven independent
passes, plus a sweep for what they missed. Almost everything below was
reproduced by executing it, and the few that were not — a two-process race, a
column added in the wrong place — say so where they appear. All four unit
suites pass and `vault.py check` exits zero, so none of this is visible from a
green build, which is the point [[suggestionNotLint]] makes about standards
nobody checks, applied to behaviour nobody tested.

Ranked by what it costs when it fires. Each item names the line, then the input
that breaks it.

## 1. The guardrail does not guard

Four of these let a bad commit through and say nothing. The fifth refuses a
good one, over text the vault's own standards tell you to write.

**`guardrail/git_commands.py:95` — a shell operator with no space around it
hides the command after it.** `_tokenize` calls plain `shlex.split`, which only
splits on whitespace, so `;` glues onto the word beside it:

```
git add .;git commit -m x   ->  ['git','add','.;git','commit','-m','x']
```

`_is_git('.;git')` is False, so no `git` is ever found and the call is allowed.
Reproduced: `cd notes;git commit -m x`, `git push&`, `(git commit -m x)`,
`sh -c 'git commit -m x'` and `bash -c "git push --force"` all return `None`
from `guarded_subcommand`. The spaced forms (`&& git commit`) are caught, and
so are `env git`, `git -C .` and `git --git-dir=`, so the guard is right about
everything except the cheapest way to write the bypass.

`_SEPARATORS` at line 67 is dead code for the same reason — `shlex.split` never
emits `;` as a token, so the loop that tests for it at line 129 never fires.

**The fix already exists one module over.** `logger/hook/bash_read.py:144`
passes `punctuation_chars=True` and its docstring says exactly why — "what puts
a semicolon or a pipe in a token of its own instead of gluing it to the word
beside it". With it, `cd notes;git commit` tokenises to
`['cd','notes',';','git','commit']` and the guard sees it.

[[guardedGitCommands]] lists three blind spots — an alias, a runtime-built
command, a heredoc — and none of these. It sits in `adrs/`, so by
[[adrTrimReport]] rule 5 it is claiming a mechanism the code does not have.

**`guardrail/attempts.py:69` — `record_failure` is the one function in the
module that can raise, and it raises on the refusal path.** `failures()` and
`clear()` both catch; `record_failure` has no `try`. `os.makedirs` with
`exist_ok=True` still raises when the path exists as a *file*, and
`guardrail/attempts` is gitignored, so `touch guardrail/attempts` leaves no
trace. The exception escapes `handle()` at `commit_guard_hook.py:176`, hits the
blanket `except Exception` in `main()`, and exits `_PASS_EXIT_CODE` — **the
commit runs, over a check that just failed**. The module docstring says
"Nothing here may raise into the hook".

`logger/log_store_test.py:265` tests this exact scenario for the store — a
plain file standing where a directory has to go — and asserts it returns False
rather than raising. `guardrail/` has no unit tests at all.

**`guardrail/commit_guard_hook.py:163` — a payload with no `session_id` skips
the check entirely.** The `if session_id is None: return _ALLOW` guard sits
*above* `guarded_subcommand` and `_run_check`, so a `git commit` on a payload
missing that one field is allowed with the vault never inspected and no
`GUARDRAIL_VIOLATION` row written — the bypass leaves nothing in the log.
Verified by handing `handle()` a session-less payload with
`check_script='/nonexistent'`: it returns `_ALLOW`, so the check was never
reached. Only the failure counter needs a session id; the check does not. The
module docstring justifies failing open for an unparseable payload, a broken
import and a hung check, all of which are caught in `main()`. This is a fourth
path, and nothing says why it is there.

**`tools/kgit.py:49` — a check that fails silently reads as a pass.** On a
non-zero exit with nothing on either stream, `vault_doctor_problems` returns
`""`, `if problems:` is False, and kgit stages and commits. An OOM kill
(returncode -9) or a bare `sys.exit(1)` does it. `commit_guard_hook` covers the
same case with `_NO_OUTPUT = "The check exited {code} without saying why."`;
kgit has no equivalent, and `tools/kgit_test.py` only covers exit-0 and
non-zero-with-output.

**`vault_doctor/check_notes_integrity.py:225` — a fenced code sample refuses
every commit.** `_item_tags` scans `n.body` raw, where `links_resolve` at line
161 goes through `vault.strip_noncontent`. So a ```` ```markdown ```` block in a
TODO note showing an example item is parsed as a real item:

```
notes/features/demo/demoTODO.md: this TODO item opens with no tag:
'no tag at all'.
```

Exit 1, the Bash call is refused, and a second attempt stops the session — over
text that [[notesStandards]] itself tells you to write ("Show literal Obsidian
syntax inside code fences"). The test suite mirrors the gap:
`G_a_broken_link_sits_inside_a_code_fence` exists for the link rule and there is
no fence case for the tag rule.

## 2. Rows are written that no reader can ever see

Both of these keep writing successfully while every read comes back empty, and
neither reports anything.

**`logger/sqlite_store.py:155` — `_uri_path` never escapes `%`.** It escapes
`?` and `#` and stops. A `%` in the database path is percent-decoded by SQLite
into a different path, so `connect_for_reading` opens a file that is not there:

```
written to .../pct%20dir/app.db   exists: True
READ FAILED: OperationalError unable to open database file
sqlite_store.read -> FALLBACK
```

`read()` swallows it, so `log_tail.py`, `file_read_tail.py`, the panel and the
session page all show a permanently empty log while every hook keeps appending.
`session_page._quote` in the same repo escapes `%` **first**, which is the
correct order and the fix.

**`logger/log_store.py:159` — the schema is migrated on the write path only.**
`_SELECT_SINCE` names the five `later` columns, but nothing on the read path
ever calls `_build`. Against a database made before those columns existed,
SQLite raises `no such column`, `read()` returns the fallback, and it does so
for ever. Reproduced on a hand-built old-schema database holding one row:

```
latest_id      -> 1
read_since(0)  -> []
agents_by_session -> [AgentSeen(...)]
```

So `log_tail.py --from-start` prints nothing at all while the panel beside it
works. `logger/file_read_store.py:139` has the identical shape for `read_range`
and `estimate_of`.

**`logger/sqlite_store.py:69` — two hooks migrating the same database at the
same moment lose one of the rows.** `_build` reads `PRAGMA table_info` and runs
its `ALTER` as two separate autocommit statements — DDL opens no implicit
transaction — so A can migrate between B's read and B's write. B's
`ALTER TABLE … ADD COLUMN note` then raises `duplicate column name`, `_insert`'s
blanket `except Exception` returns False, and B's row is gone. Reproduced by
interleaving two writable connections over a pre-migration table:

```
B sees columns: {'id', 'name'}
A insert -> True
B ALTER RAISED: OperationalError duplicate column name: note
rows: [('a',)]
```

Several hooks firing at once on a fresh database is the case the retry path was
written for, and it is the case that drops the row. Re-reading `table_info`
after a failed `ALTER`, or catching that one error, would land it.

**`logger/table_schema.py:112` — a column added to `columns` but not to
`later` drops every row of every session.** Reasoned, not run — the two lists
agree today. `add_columns_missing_from` filters
on `self.later`, so the ALTER is never generated, the INSERT keeps failing on
the missing column, `_insert` returns False — and every caller of `Logger.log`
discards its return value. Two lists that must agree by hand, in the one module
whose docstring says "nothing ever states an order twice".

## 3. The bash read heuristic logs writes as reads

`logger/hook/bash_read.py` decides whether a Bash call was a read. The comment
over `READ_LIKE_COMMANDS` says the set holds "the **first word** of a command",
and `is_read_like` tests every token in the line — so a read-like word anywhere,
including a path's basename, decides. Its own standard is that "mislabelling a
write as a read would be worse than missing a read". Reproduced with
`BashRead(cmd)`:

| Command | What is logged |
| --- | --- |
| `rm -rf build/file` | a file read — `is_read_like` tests **every** token and the basename `file` is in the list |
| `chmod 700 /etc/od` | a file read, same reason (`od`) |
| `echo cat > /tmp/x` | a file read (`cat`) |
| `sed -i 's/a/b/' config.yaml` | a read of `config.yaml`, with a whole-file token estimate, for a call that rewrote it |
| `grep -f patterns.txt src/app.py` | a read of `patterns.txt` — `arguments_after` drops the flag but keeps its value, and the first candidate on disk wins |
| `tail -n +5 app.log` | `last 5 lines`, when `-n +5` means from line 5 to the end |
| `head -c 100 big.bin` | `first 10 lines`, the default, for a byte-limited read |
| `head -n 0 f` | `first 10 lines` — `line_number` drops 0, then `if count:` falls through |

The first three put a `file_reads` row and a token estimate against a call that
read nothing, which is [[telemetry]]'s numbers being wrong rather than absent.

## 4. Wrong values on a line, a page or a frame

- **`logger/hook/skill_command.py:111`** interpolates the typed name into a
  glob unescaped. Typing `/*` resolves to skill `*` and writes a
  `Skill Triggered` row — the "a `/clear` logged as `Skill Triggered` is a line
  that lies" case the module exists to prevent. `glob.escape` closes it.
- **`logger/hook/agent_spawns.py:108`** reads the lineage file, then appends —
  two `SubagentStart` processes both see the same spawn unclaimed and both
  claim it (reasoned from the code, not raced). Line 118 then matches a
  starting child to the **oldest** unclaimed
  spawn of its type, so two `Agent` calls of one type in a turn give each child
  the other's model and name, with `guess=False` because `guess` only tests the
  spawner set.
- **`logger/session_panel_format.py:578`** — a named session loses its link
  and its colour. `_session_label` puts the name *inside* `identity` and
  returns `trailing=Cell("", "")`, so when the label does not fit,
  `_fit_label`'s `if not label.trailing.plain` is true and the whole thing goes
  to `_fit`, which returns plain text. On an 80-column pane the session line
  renders `session 1234/refactor the p…` with no OSC 8 sequence and no green,
  while every agent line under it keeps both — and the session line is the only
  route to the page for the session's own row. The decision the docstring
  argues for, that the name and the id are one thing to click, is what defeats
  the two-part cut.
- **`logger/session_panel_format.py:921`** — the footer budgets for a
  13-character clock and `time_utils.format_time` returns 23:
  `'29Aug26-09:41:12:482516'`, microseconds included. With the docstring's own
  worked figures the footer is 82 characters, so at width 80 the timestamp is
  the thing `_fit` cuts — in a paragraph that declines to add a skills field
  specifically so the clock survives an 80-column pane.
- **`logger/session_panel_format.py:799`** — `_widths` floors the label column
  at 12 *after* dropping every number column, so once `_fixed_width` is 0 the
  floor wins over the pane. At widths 10 down to 0 the frame still emits
  12-column lines, and `frame`'s docstring promises "Never wider or taller than
  asked". Nothing wraps, so the tree smears.
- **`logger/session_page_format.py:283`** — `_note` returns on
  `node.synthetic` before it tests `node.unresolved`. An agent that has logged
  and not yet read, whose parent is `PARENT_CLAIM_NOT_FOUND`, is both — so the
  page says only that it has read no files, and never explains the red `?` the
  panel drew. The panel's docstring delegates that explanation to this page.
- **`logger/session_panel_format.py:618`** — `_name`'s docstring says
  "agent_claims has already turned both of the log's absences into None".
  `agent_claims.py:194` says the opposite in as many words — `UNKNOWN_AGENT_NAME`
  "stays itself, so a renderer can tell 'nothing named it' from 'something
  looked and found nothing'". The marker is truthy and 18 characters, under
  `NAME_LIMIT`, so the panel draws the raw marker where the log renders it as
  `unnamed`.
- **`logger/db_option.py:20`** — `--env test` resolves to
  `logger/test_logs/app.db`. Every suite under `logger/` names its database
  after the test, so nothing writes that file; the tailer opens a path that does
  not exist and prints nothing, silently, for ever. `db_option_test.py:31` pins
  the wrong path rather than catching it.
- **`.claude/hooks/adhd-mode-session-start.py:59`** sorts plugin version
  directories lexicographically and takes the last, so `1.9.0` beats `1.10.0`.
  Line 172 loads every skill into a list before writing anything, so one
  unreadable `SKILL.md` discards the rulesets of all the others — and the
  `__main__` handler is a bare `except Exception: pass`, so nothing is printed
  on either stream.
- **`logger/hook/claude_hook.py:457`** — `_one_line` returns
  `limit + 3` characters, and it cuts at the **store**, so the tail of a long
  Bash command is gone from the table for good. `log_format.py:56` states the
  opposite rule as fact.
- **`logger/log_format.py:304`** treats only NULL as a missing agent id, so an
  empty string — a value the module's own SQL filters for with
  `agent_id <> ''` — renders as a zero-width field with no red marker and the
  whole line misaligns.
- **`vault_doctor/token_estimate.py:39`** merges folder and note entries into
  one dict keyed by stem, so a note sharing its name with a sibling folder
  deletes that folder's whole subtree from the estimate. A directory named
  `*.md` crashes the walk outright.
- **`.claude/skills/notes/vault.py:301`** iterates a `set` of illegal
  characters, whose order is salted per process, so `check` prints its errors in
  a different order every run. `check_notes_integrity.py:182` writes the same
  expression with `sorted()` — one of the two copies got the fix.
  Line 407's `lstrip("# ")` strips a character *set*, so the heading
  `## #tag section` becomes the section name `tag section`.
  Line 426 resolves a TODO item's links with an ad-hoc regex that accepts an
  unclosed `[[` and a `^block` ref, so `todo` and `check` disagree about what a
  link is.
- **`.claude/skills/notes/vault.py:91`** — `INDENT` matches `^\t*` while `ITEM`
  accepts any leading whitespace, so a space-indented sub-item reads as depth
  0. The "nests one level deep" rule then never fires, and `todo` draws a
  three-level nest as three siblings. This vault indents with tabs throughout,
  so the rule looks enforced and is not — one note written in an editor set to
  spaces is all it takes.

## 5. What the vault says that the code does not

[[notesStandards]] makes the note authoritative, so each of these is the code
being right and a note being wrong — or two notes disagreeing.

- [[dataTypes]] names `log_store.py` as the definer of all eight `log_values`
  constants. It defines none of them. `NO_EFFORT` is attributed to
  `hook/lineage_store.py` and lives in `hook/lineage_record.py`.
- [[projectOverview]] says `The claim found no match` prints as `noMatch`.
  It prints as `atch` — `log_format.py:317` applies the short form and then
  `last4`, so the three parent markers come out `rent`, `atch` and `cted`,
  which is what `log_format_test.py:73` pins. [[unknownLogValues]] records the
  real values; `projectOverview` and `log_format`'s own docstring both record
  the intended ones. The parent markers are the only entries in `_SHORT_NAMES`
  routed through `last4`, so whether a four-character fragment
  indistinguishable from a real id tail is the wanted answer is the open
  question — `nullModel` and `unnamed` print whole.
- [[unknownLogValues]] says a null `session_id` prints as `sion`. It prints as
  `noSession` in full — `_session_id` does not box, though the comment above
  `MISSING_SESSION_ID` says both markers are boxed.
- [[projectOverview]] says the logger suite is 322 tests. It is 472. (Its
  count of twelve e2e sessions is right — the seventh scenario drives the hook
  directly and starts none.)
- [[codeStandards]] says `session_panel_format.py` is "939 lines and 275 of
  code". It is 993 and 284. Both numbers are the shape [[adrTrimReport]] rule 4
  calls a future lie, in the two notes read most often.
- **`logger/page_anchors.py:57`** returns the anchor `main` for the main
  thread, and nothing on the page ever writes `id="main"` — the main thread is
  popped out before `flatten` runs. A dead fragment, in the module whose
  docstring says "A link to a heading nobody wrote is the failure mode, and it
  is a silent one … That is what this module exists to make impossible."
  `session_page_test.py:104` pins the broken URL.

## 6. Cheaper for nothing

Measured against the live database (9,853 `logs` rows, 5,308 `file_reads`).

- **`.claude/settings.json`** — all sixteen hook commands run
  `$(git -C ... rev-parse --show-toplevel)` before python starts. 1.23 ms of
  shell and git per hook, on every Read, Grep, Glob, Bash and Agent call, to
  find a directory `CLAUDE_PROJECT_DIR` already names.
- **`logger/hook/agent_origin.py:53`** reads and folds the session's lineage
  JSONL twice per hook call, and `file_read.record` parses it a third time for
  the same row. `transcript.py` solved this with `_TAIL_MEMO`; the lineage path
  has no equivalent. `lineage_fold.SessionLineage` then re-walks its records for
  every question asked, though its docstring promises "one open, one fold".
- **`logger/hook/lineage_store.py:158`** — `_prune` lists the whole lineage
  directory and stats every file after **every** append. One turn that spawns
  three subagents runs that sweep ten times, and the retention window is two
  days.
- **`logger/session_poll.py:83`** — `ShownSessions` admits a session and never
  evicts it, and `poll()` issues eight queries (eight fresh connections) per
  session per tick, for ever.
- **`logger/session_panel.py:242`** — the page-rewrite decision compares the
  whole `polls` tuple, so one busy session rewrites the HTML page of every
  session on the frame, once a second.
- **`logger/log_store.py:316`** — `sessions_active_since` groups the whole
  table every tick to compute `MAX(logged_at)`, and the only index is on
  `session_id`. `TableSchema` takes a single `(name, column)` pair, so a
  composite index is not even expressible.

## 7. Standards drift

[[codeStandards]] exempts `logger/` and `logger/hook/` while
[[loggerRefactorPlan]] runs. Nothing outside them has that amnesty.

- `.claude/skills/notes/vault.py` — `cmd_check` is 89 code lines with no
  docstring, `cmd_todo` 51, `main` 38. None is an argparse builder. The file is
  442 code lines against the 200 at which rule 4 says to stop and ask.
- `vault_doctor/check_notes_integrity.py:169` (`standards`, 26 lines) and
  `guardrail/commit_guard_hook.py:150` (`handle`, 24 lines) are over the cap
  with docstring first lines that describe the job rather than state a reason.
  `session_tree.py:258` shows the conforming form.
- `logger/table_schema.py:78` holds `INSERT`, `CREATE TABLE` and
  `CREATE INDEX` strings. Rule 5 names `log_store.py` and `file_read_store.py`
  "and nowhere else", and `table_schema.py` was added the day after the rule was
  written — so the rule as stated is now false, and it is the rule that needs
  the edit.
- `.claude/skills/notes/vault.py:165` carries a same-line `#` comment
  documenting an internal tuple shape, which is not the external-fact exception.

## 8. The same rule, written more than once

- **Three copies of "a session id reduced to a safe filename"** —
  `page_anchors.safe_name` (replaces with `-`), `guardrail/attempts.py:47`
  (`_`), `logger/hook/lineage_store.py:57` (`_`, spelled as a literal set).
  Same character class, two replacements, all three fed by an untrusted payload.
- **`vault_doctor/check_notes_integrity.py` re-implements twelve of
  `vault.cmd_check`'s predicates.** [[checkReusesVaultPy]] says sharing the
  vocabularies means "the two cannot drift apart on what a broken link is" —
  only the vocabularies and the parser are shared, the rule bodies are not, and
  they have drifted. A valueless `type:` parses to `[]`, so line 188's
  truthiness guard short-circuits and the guardrail passes a note `check` warns
  about.
- **`tools/kgit.py:43` and `commit_guard_hook._run_check`** are the same eight
  lines, down to the stream-joining expression. They already differ on the
  timeout — the hook passes 60 seconds and kgit passes none, so a hung check
  refuses one caller and wedges the other. `check_notes_integrity.check(repo)`
  already returns the problems as a list.
- **`logger/file_read_store.py:189`** hand-lists nine columns that must match
  the `AgentRead` namedtuple positionally, where `_SELECT_SINCE` fifty lines
  above derives its list from `SCHEMA.selection` — the exact failure
  `table_schema.py` was built to delete.
- **`logger/hook/live_lineage_check.py:67`** restates `"---MAIN AGENT---"` on
  the line above one that correctly imports its sibling marker from
  `log_values`.

## 9. Two tests that no longer test anything

- **`logger/session_page_test.py:183`** — every test in the file writes its
  page to the same path (`page_path` names it from the database's *directory*
  plus the session id), and `create_test_db` deletes only the `.db`, `-wal` and
  `-shm`. So
  `G_a_frame_holding_two_sessions_W_their_pages_are_refreshed_T_each_gets_a_file_of_its_own`
  asserts `os.path.exists` against files an earlier test — and an earlier run —
  left behind. Break `render` so every `write()` returns False and the test
  still passes; delete the two stale HTML files first and it fails. The suite
  has not caught a broken page write since its first run.
- **`logger/hook/file_read_test.py:372`** — `tempfile.mkdtemp()` with no
  cleanup, where its neighbours use a `create_test_dir` that starts with
  `shutil.rmtree`. One abandoned `/tmp` directory per suite run; this machine
  is holding 61.

## 10. Smaller, still real

- **`tools/kgit.py:64`** — `git("add", ".")` takes no `cwd=repo`, though line
  57 resolves `repo` and line 47 passes it to the check. Run from `sub/`, it
  stages only `sub/`, commits `Updated [sub/sub_file.txt]` and leaves the rest
  of the working tree behind — against a docstring promising "the whole working
  tree" from "anywhere inside a git repository".
- **`logger/time_utils.py:44`** — `datetime.now().isoformat()` is naive local
  time, and the docstring says "It sorts as text". Across a DST fall-back it
  does not: an hour of rows sorts before rows written earlier, so
  `HAVING MAX(logged_at) >= ?` keeps a dead session on the panel.
- **`logger/sqlite_store.py:64`** — `_insert` answers every
  `sqlite3.OperationalError` with `_build`, DDL that needs a stronger lock than
  the INSERT that just failed. A plain "database is locked" after the five
  second busy timeout — the contention the module was written for — therefore
  drops the row, where re-running the same INSERT would have landed it.
- **`logger/sqlite_store.py:99`** — `extract` runs inside the `except`, so a
  namedtuple that no longer matches its SELECT reads as an empty table rather
  than raising. `sqlite_store_test.py:212` pins that, so it is a decision, not
  a slip; it is worth revisiting, because it makes the one drift
  `table_schema.py` exists to prevent look exactly like a database that is not
  there yet.
- Dead parameters: `_log_violation`'s `session_id`
  (`guardrail/commit_guard_hook.py:226`), `_feature_shape`'s `v`
  (`vault_doctor/check_notes_integrity.py:204`), `_add_skills`'s `marks`
  (`logger/session_panel_format.py:506`), and
  `live_lineage_check.UNKNOWN_PARENT`, referenced nowhere in the repo.

## What this says

Three patterns account for most of it.

1. **The fix is usually already in the repo, one module over.**
   `punctuation_chars=True`, `_quote`'s `%`-first escaping, `SCHEMA.selection`,
   `sorted()`, `_NO_OUTPUT`, `safe_name` — every one of these exists and is
   correct somewhere, and the broken copy is the one that was written second.
   The reuse rule is not a tidiness rule here; it is where the bugs are.

2. **Swallowing everything hides the bug that matters.** The hook rule —
   nothing may disrupt a session — is right, and it has been applied to code
   that is not a hook. A tailer that prints nothing for ever, a guardrail that
   allows a commit, a hook that loads no rulesets, and a row dropped by the
   migration retry all look identical to "nothing happened". The refusal path
   is the one that must never fail open, and it is the one with no `try`; the
   recovery path is the one whose failure must be visible, and it is behind the
   broadest `except` in the repo.

3. **A docstring stating a fact about another module goes stale silently.**
   `_name` believing `agent_claims` collapsed a marker, `log_format` claiming
   the store keeps full-length messages, `attempts` claiming nothing there can
   raise, `lineage_fold` claiming one fold — four cases where the prose was
   right when written and the code moved. [[adrTrimReport]] rule 5 is the same
   test, applied to notes; it wants applying to docstrings.

`guardrail/` has no unit tests. It is the only part of the harness that can
refuse Kim's commit and stop a session, and its whole coverage is three e2e
scenarios that spend real tokens. All four of its bypasses are pure functions
of a string or a dict — a `guarded_subcommand` table and one session-less
payload would have caught them in a second and cost nothing to run. That is
worth weighing against [[e2eOverUnit]], which argues against unit tests for the
harness on the grounds that only a real session proves the wiring; none of
these four is about wiring.

Part of [[architecture]]. Raised by [[architectureTODO]].
