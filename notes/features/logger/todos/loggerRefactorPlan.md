---
type: todo
description: The ordered plan for bringing `logger/` and `logger/hook/` up to the code standards — nineteen steps in four waves, what each one moves, what breaks if it goes wrong, plus the seams deliberately not taken.
feature: logger
status: open
kind: cleanup
audience: claude
---

# Logger refactor plan

Nineteen steps that bring `logger/` and `logger/hook/` up to [[codeStandards]].
Tests are out of scope — `*_test.py` files move and split with the module they
cover and nothing more.

Each step lands alone with both suites green, so each is one checklist item in
[[loggerRefactorTODO]] and one worktree. The two suites that verify every step
unless it says otherwise are the unit run from `logger/` and the real-session
run from `tests/` — [[projectOverview]] has the commands.

Waves are ordered by dependency, not by value. Do not start a wave before the
one above it.

## Wave A — mechanical, no dependencies

**1. Delete two dead functions.** `file_read.resolve_paths` matches only its own
definition repo-wide; `session_tree.agents` has one caller, `skill_names`, in
the same file — inline the loop. That function's docstring claims to be what the
click-through page lists, and it is not; `session_page` uses `flatten`. Do not
carry the claim across.

**2. `logger/log_values.py` — the stored-value vocabulary gets a home.** The
nine `UNKNOWN_*` and parent markers leave `log_store.py`, and the eight
re-exports of them leave `logger.py`. Add the membership predicate that
`session_tree._is_unplaceable` and `log_format._SHORT_NAMES` both want. The
sites run to a couple of dozen files, one of which — `hook/live_lineage_check.py`
— reaches a marker by attribute rather than by import and so is invisible to an
import grep. **The trap:** `.claude/hooks/adhd-mode-session-start.py` imports
lazily inside a function, has no test file, and swallows every exception, so a
miss there fails silently at hook-fire time. `guardrail/commit_guard_hook.py`
imports at module level and `tests/notes_integrity_guard_test.py` runs it as a
subprocess, so a miss there fails loudly. Grep for each of the nine names by
text rather than trusting the suites. Do not leave a re-export behind "for now"; that is the thing being
repaired. See [[unknownLogValues]].

**3. `logger/logs_config.py` — `LogsConfig` leaves `logger.py`.** Six of the
eleven modules importing `logger` want only `LogsConfig` and never `Logger`, and
most of those never write a row. The two environment variable names become
public — `tests/claude_runner.py` and `hook/live_lineage_check.py` re-spell the
literals today. **The trap:** `base_dir` is the module's own directory, so the
new file must stay inside `logger/` or both roots silently relocate. **Record a
judgement:** `default_log_tag` in `logs.config` must agree with
`log_levels.LogLevel.INFO` and nothing enforces it — either validate it or write
down that you chose not to. Settled: not validated —
[[defaultLogTagUnvalidated]].

**4. `logger/db_option.py` — one decision written three times.** The
`--db`/`--env` block is byte-identical in `log_tail.py`, `file_read_tail.py` and
`session_panel.py`. Take `resolve_db_path` and an `add_arguments(parser)` with
it. **Do not** invent a shared `ArgumentParser` base class — the three scripts
have nothing else in common.

**5. `logger/ansi.py` and `logger/field_display.py`; `format_time` joins
`time_utils.py`.** The palette and `paint()` to the first; `last4`, the
twenty-character name cut, the `/` pair separator, the ` | ` field separator and
the `null` filler to the second. The point is drift already present:
`session_panel_format` re-declares three of those constants with a comment
saying they belong to `log_format`, and `file_read_tail` copies two more.

**6. `logger/file_read_format.py`.** `format_entry` and the seven-field column
order, which exists today only as a tuple literal inside a join. That order is a
published CLI contract — the docstring tells readers the fifth pipe-separated
field is the file path — and nothing asserts the literal and the prose agree.
The payoff is a first test file for it.

## Wave B — the data class the rest need

**7. `SessionPoll` — name the seven-element tuple.** `poll` returns a
namedtuple instead of
a bare tuple, and `session_tree.build` takes it instead of six positionals
behind a docstring whose only job is saying which store method fills which slot.
A version check currently written as a tuple length dies with it. **The trap:**
all six of `build`'s row parameters carry types whose first field is
`agent_id`, so a transposition gives a wrong tree rather than an error, and one test passes six of seven
arguments today without anything noticing. Keep it a namedtuple — the redraw
skip compares whole polls, so tuple equality has to survive.

**8. Split `session_panel.py` into the tick and the terminal driver.** The
polling half moves to `logger/session_poll.py`; the page writer moves to
`session_page.py`. **Direction matters:** `session_panel.py` is the documented
entry point, so the driver stays and the tick moves. Doing the page-writer half
before step 7 creates an import cycle. `paint_frame` must keep assembling one
string and the caller must keep doing one write, or the pane tears —
[[panelOwnsPane]]. The Terminator layout block in the docstring is operator
documentation with no code to move with it; it is in the vault now —
[[panelInTerminator]].

## Wave C — build the net, then cut

**9. Characterization tests for three untested surfaces.**
`logger/session_page.py`, `logger/hook/file_read.py` and
`logger/sqlite_store.py` have no test file at all, and steps 10, 13, 14 and 19
all cut into them. Pin one rendered page byte-for-byte, the Bash path-and-window
extraction table, and the insert-fails-then-build-schema-then-retry path. This
step is the reason the later ones are safe; it is not optional.

**10. Split `session_page.py` three ways** — the file side, the rendered page,
and `page_anchors.py`. Build `SummaryRow` while in there: `_row` takes thirteen
parameters with no docstring, and one of them doubles as a flag. Escaping should
happen once, in the constructor. **The trap:** the summary's file count links to
a heading the reads table writes, so a link to a heading nobody wrote is the
failure mode — that is what the anchors module is for. **Do not** split the
stylesheet from the markup; they change together every time a column is added.

**11. `logger/agent_claims.py` — the claim fold leaves `session_tree.py`.** Four
functions are wrappers over one precedence rule, each with a docstring restating
it. Naming the rule once is what deletes the prose. Export one settled totals
map plus an `AgentFacts` bundle, so `build`'s six folds become one call and
`_nodes_for` stops re-passing eight parameters on every recursion. **The trap:**
`_merge` calls `_replace` naming seven fields of a type its module never
imports, and states the precedence rule a second time in prose. Make one call
the other.

**12. `logger/session_cost.py` — the costing leaves `session_tree.py`.** The
same three-branch family rule is written in four places and has **already
diverged**: the panel passes each family's unmeasured count into its figure and
the page drops it. Add one function answering the question both renderers answer
for themselves. **The trap:** it must return data, not text — the panel paints a
grey mark, the page writes a prose label, and merging those merges two renderers
that were right to be separate. The invariants live only in prose today; move
them as assertions or the copies return. Needs step 11 first. **Decide
explicitly** whether the page starts showing the unmeasured marker; either way
it is a visible change.

**13. `logger/agent_lineage.py` — and settle the NULL parent.** The two
renderers implement the same rule from [[unknownLogValues]] and **disagree**:
`log_format._depth` indents a NULL-parent agent like the main thread,
`session_tree._is_unplaceable` hangs it under the session one level in. Both
cite the note; neither owns the rule. Settle the NULL case as its own ADR rather
than as a side effect of the move — it is settled now, in
[[nullParentReadsAsUnplaced]]. Only old or hand-written rows reach the
disagreement, since the hook substitutes the main-agent marker. Adopt the new
module in `log_format` and `file_read_tail` first, `session_tree` last.

## Wave D — the hook cluster, highest silent-failure risk

**14. `logger/hook/bash_read.py` — shell syntax leaves `file_read.py`.** About
two hundred lines of tokenising and range parsing. **The entanglement:** the
current code interleaves parsing with disk resolution. The split must invert it
— the parser yields candidates in command order and offers a range lookup;
`file_read` keeps the on-disk test and picks. Done carelessly, an early
`head -5` in a pipeline starts answering for a `cat` further along. Build
`ReadWindow` while in there. Needs step 9. **Note but do not act:**
`guardrail/git_commands.py` has its own tokeniser; sharing it would change
guardrail behaviour and is a decision on its own merits.

**15. `lineage_record.py` and `lineage_fold.py`, and a question-shaped
`lineage_store`.** The pure precedence logic leaves the I/O module, *and* the
questions `agent_ids` asks by hand become `lineage_store`'s public surface —
those are not opposed. `lineage_record.py` holds the key strings so neither half
imports the other. **The trap:** `agent_ids` reads the records once and asks
several things of them; a naive split turns one file read per hook into three.
Keep the single read inside the new questions. See [[agentIds]].

**16. Split `agent_ids.py` into observing and answering.** The write half to
`agent_spawns.py`, the effort rules to `agent_effort.py`. The effort module is
not optional — that value is written by one half and read by the other, so
without its own home the split either duplicates the three-level precedence
(already written twice inside one function) or leaves the writer importing the
reader. The consumer split is already disjoint; if it stops being disjoint you
cut in the wrong place.

**17. `HookPayload` — name the dict Claude Code writes to stdin.** The field
names are re-declared as private constants in three files, `session_id` is
spelled in five modules, and the give-me-a-dict-or-an-empty-dict guard is
written twice. One accessor owns all of it including the nested shapes. **The
trap:** this is untrusted input from another process — the accessor must keep
every current fallback and never raise, or a malformed payload takes down a
hook. See [[dataTypes]].

**18. `AgentOrigin` — one record for the seven identity columns.** Three call
sites assemble this bundle today, and a fourth passes three of its columns to
`file_reads`. **Highest risk in the sequence:** one of the three,
`.claude/hooks/adhd-mode-session-start.py`, has no test file and swallows every
exception, so a mistake there is silent. It is also **not a pure move** — the
three sites disagree about the name columns, and nobody chose that: one writes the nameless
marker, one writes the raw name, one sends neither column. Unifying them means
deciding, one commit each, not as a side effect. Verify by firing the guardrail
and the session-start hook by hand and reading the rows back from the test
database. See [[sessionAgentNameColumns]].

**19. Write-side records and a declarative `TableSchema`.** The column list is
written five times along the chain from `Logger.log` to the `INSERT`, and
`append` rebuilds a bare positional tuple whose order must silently match the
placeholders. One record per table kills all of it, and `Logger.log`'s whole
body — a camelCase to snake_case rename — disappears rather than moving. Then
`_create_schema` leaves both stores and `sqlite_store` applies a declared
schema. **The second half changes behaviour rather than moving text:** it rewrites the retry path every older-database case depends
on — see [[modelEffortColumns]]. It also closes a real inversion, where the
store hands its live connection out to the caller's callback. Needs step 9.

## Seams deliberately not taken

Recorded so they are not re-proposed:

- **A repository layer** — [[storesAreRepositories]].
- **A shared tail loop** for the two tailers. Two callers of about twenty-five
  lines each, and the extracted version takes four callables. The cursor rule is
  one decision; write it in the vault once instead.
- **Splitting `session_panel_format.py`.** The geometry split only works if the
  column-order rule stays with the caller, and then it has moved lines without
  moving a decision.
- **A `types.py`** holding the shared namedtuples. None of them changes for a
  reason independent of the code that builds it, and a types module becomes the
  drawer everything gets put in.
- **A shared `sys.path` bootstrap** for the four hooks. A module cannot fix an
  import-path problem — it would have to be imported first. That is a packaging
  decision, not a seam.

Four more are deferred rather than rejected, each with a trigger: splitting the
JSONL tail out of `transcript.py` (when a second module needs it), splitting
message composition out of `claude_hook.py` (after step 17, not before), a
`read_cost.py` adapter (take it for free during step 14, do not schedule it),
and one connection per tick — that last one is a correctness question about a
docstring claim that is not quite true, not a refactor.

The `read_cost.py` adapter was offered its trigger in step 14 and declined it.
It is not free: `estimate_tokens` reaches `vault_doctor` through the `sys.path`
bootstrap `file_read` runs at import, so a module of its own either carries a
second copy of that bootstrap or works only when something else has imported
`file_read` first. That is the packaging decision this same list rejects a
shared bootstrap for, arriving by another road.

## The three bodies that stay over 15 lines

[[suggestionNotLint]] allows an over-length body whose docstring's first line
says why. Three here have earned it, and the reason should be written into them
rather than argued again:

- **`session_tree._attach`** — one placement decision with four branches over
  shared state. Split, the decision stops being readable in one place, which is
  the property that makes a delicate function safe to change.
- **`lineage_store._append`** — open, encode, cap, write, close, absorb. Its
  length is the indivisibility argument; a split invites an edit between the cap
  and the write.
- **`transcript._tail_records`** — the two halves share the byte budget and the
  memo key, so splitting in place just passes both across a new boundary.

Raised by [[loggerTODO]]. The hook-side sibling is [[splitHookScript]], which
wave D cuts into.
