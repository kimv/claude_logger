---
type: acceptance
description: The numbered given-when-then scenarios for cutting the panel's skills and `N files->tokens` figure at a session's last compaction — what a compacted frame shows, what the loader's re-injected skill restores, what stays uncut, how each agent's `compacted 2×` count is made, kept to its own line and fitted, which `before -> after` context pair the click-through page lists per compaction and when its `compactions` row is written, and which test in `panel/` proves each.
feature: telemetry
status: active
audience: kim
---

# Compaction acceptance criteria

The scenarios the compaction cut has to satisfy. Decision:
[[cutAtTheCompaction]]; from 17, the page's context either side of each
compaction — [[compactionsInOwnTable]]. Numbers are append-only.

## Scenarios

**1 — A session that never compacted**
Given a session with no `events` row whose `start_source` is `compact`
When the panel polls that session
Then every skill it reached for and every read it made are on the frame.
Test: `G_a_session_that_never_compacted_W_poll_T_nothing_is_cut`

**2 — The boundary is stored**
Given Claude Code fires `SessionStart` with `source` set to `compact`
When the hook writes that event's row
Then the row's `start_source` is `compact`, and a row for any other event
carries none.
Test: `G_a_session_start_W_handle_T_the_row_names_why_it_started`

**3 — The loader's rows are not boundaries**
Given the skill loader logs a skill from that same `SessionStart` payload
When its row is written
Then the row's `start_source` is NULL, so the boundary stays one row.
Test: `G_the_loader_logs_a_skill_W_log_skill_T_the_row_names_no_source`

**4 — The newest compaction wins**
Given a session that has compacted twice
When the boundary is asked for
Then it is the newer `compact` row's `at`.
Test: `G_two_compactions_W_compaction_boundary_T_the_newer_stamp`

**5 — The reads a compaction dropped come off the figure**
Given reads made before and after the boundary
When the panel polls that session
Then the `N files->tokens` figure counts only the reads made at or after it.
Test: `G_a_boundary_W_totals_by_agent_T_only_reads_at_or_after_it`

**6 — A skill re-injected after a compaction stays on the frame**
Given a skill whose only row predates the boundary, and one with a fresh row at
the boundary
When the panel polls that session
Then the first is off the frame and the second is on it.
Test: `G_a_boundary_W_skills_by_agent_T_only_those_named_at_or_after_it`

**7 — One tick, both cuts**
Given a compacted session with skills and reads on both sides of the boundary
When one tick polls it
Then the skills and the read totals are cut and the individual reads are not.
Test: `G_a_compacted_session_W_poll_T_frame_cut_at_the_boundary_reads_whole`

**8 — The page says what was dropped**
Given a compacted session whose page is written
When a read predating the boundary is listed
Then its row is marked `· dropped` under a sentence saying the summary above
does not count it.
Test: `G_a_read_the_compaction_dropped_W_the_page_is_written_T_the_row_says_so`

**9 — An uncompacted page marks nothing**
Given a session that never compacted
When its page is written
Then no row is marked dropped and the sentence is absent.
Test: `G_a_session_that_never_compacted_W_the_page_is_written_T_nothing_dropped`

**10 — The tree keeps every agent**
Given an agent whose last row predates the boundary
When the panel polls that session
Then that agent is still drawn, with its skills and read figures cut.

**11 — Only a section holding a dropped read is warned about one**
Given a compacted session and an agent whose every read postdates the boundary
When its section of the page is written
Then no row of that section is marked `· dropped` and the sentence explaining
the marker is absent from it, though a sibling section that did lose a read
still carries both.
Test: `G_one_agent_kept_every_read_W_a_compacted_page_T_only_the_other_is_warned`

**12 — Only a compaction is counted**
Given a session whose rows name `startup`, `clear` and `compact` twice, beside
a skill row the loader wrote at a compaction
When its compactions are counted
Then the count is 2.
Test: `G_compactions_among_other_rows_W_compactions_by_agent_T_only_they_count`

**13 — The session line says how many times**
Given a session that has compacted twice
When its line is drawn
Then a grey `compacted 2×` follows the session's name.
Test: `G_a_session_that_compacted_twice_W_its_line_is_drawn_T_the_count_follows_the_name`

**14 — A session that never compacted prints no count**
Given a session with no `compact` row
When its line is drawn
Then no count is on it.
Test: `G_a_session_that_never_compacted_W_its_line_is_drawn_T_no_count_is_printed`

**15 — The name gives way to the count**
Given a compacted session whose name and count do not both fit the pane
When its line is drawn
Then the name is cut and the count is printed whole.
Test: `G_a_compacted_session_whose_name_does_not_fit_W_the_line_is_drawn_T_the_name_is_cut_and_the_count_kept`

**16 — A count with no room beside the id is dropped whole**
Given a pane too narrow for the session id and the count together
When the compacted session's line is drawn
Then no part of the count is on it.
Test: `G_a_compacted_session_with_no_room_for_the_count_W_the_line_is_drawn_T_it_is_dropped_whole`

**17 — Claude Code's count before the arrow, the first call's prompt after it**
Given a main transcript whose `compact_boundary` record names `preTokens`
And a main-thread call after that boundary
When its compactions are read off the tail
Then the figure before the arrow is `preTokens` and the one after it is that
call's prompt.
Test: `G_a_boundary_then_calls_W_resolve_compactions_T_its_count_and_the_first_call`

**18 — No row until a call follows**
Given a boundary no call has followed yet
When the compactions are read off the tail
Then that boundary is not among them.
Test: `G_a_boundary_no_call_has_followed_W_resolve_compactions_T_none_yet`

**19 — A subagent's call is not the main thread's first**
Given a sidechain call is the first after a main-thread boundary
When the main thread's compactions are read
Then the figure after the arrow is the first main-thread call's.
Test: `G_a_sidechain_turn_first_after_the_boundary_W_resolve_compactions_T_the_main_call_answers`

**20 — Compacted again before any call**
Given two boundaries with no call between them
When the compactions are read off the tail
Then only the second is among them.
Test: `G_two_boundaries_with_no_call_between_W_resolve_compactions_T_only_the_second`

**21 — One row however many hooks see it**
Given a compaction whose row is already written
When a later event offers the same boundary
Then no second row lands.
Test: `G_the_same_compaction_seen_by_a_later_hook_W_record_T_nothing_more_lands`

**22 — A subagent's compaction is filed under it**
Given a subagent whose own transcript shows a compaction
When one of that subagent's events is handled
Then the row names the subagent, read off the subagent's transcript.
Test: `G_a_subagents_event_W_record_T_its_own_transcript_answers_under_its_id`

**23 — The page lists each pair, oldest first**
Given a session that compacted twice
When its page is written
Then the main thread's section carries both `before -> after` pairs in the
order they happened, followed by a sentence saying what each figure measures.
Test: `G_the_session_compacted_twice_W_the_page_is_written_T_each_pair_in_order`

**24 — A subagent's pair sits in its own section**
Given a subagent that compacted
When the page is written
Then its pair is in that subagent's section and not the main thread's.
Test: `G_a_subagent_compacted_W_the_page_is_written_T_its_pair_is_in_its_section`

**25 — No compaction, no line**
Given no agent of the session compacted
When its page is written
Then no pair and no sentence are on it.
Test: `G_no_agent_compacted_W_the_page_is_written_T_no_pair_and_no_sentence`

**26 — A database from before the table**
Given a database with no `compactions` table
When the panel polls a session
Then the tick carries no compactions and nothing raises.
Test: `G_a_database_from_before_the_table_W_poll_T_no_compactions_and_no_error`

**27 — A boundary the shared tail has lost is still found**
Given a boundary followed by more than 256 KiB of re-attached files and calls
When the compactions are read
Then that boundary is among them, with both its figures.
Test: `G_a_boundary_further_back_than_the_tail_W_resolve_compactions_T_still_found`

**28 — Naming the boundary is not being one**
Given a call whose input names `compact_boundary`, and no boundary
When the compactions are read
Then there are none.
Test: `G_a_call_quoting_the_boundary_subtype_W_resolve_compactions_T_not_a_boundary`

**29 — A subagent's line says how many times**
Given a subagent that has compacted twice
When its line is drawn
Then a grey `compacted 2×` follows its name, and the session line prints none.
Test: `G_a_subagent_that_compacted_twice_W_its_line_is_drawn_T_the_count_follows_its_name`

**30 — A subagent that never compacted prints no count**
Given a subagent with no `compact` row of its own
When its line is drawn
Then no count is on it.
Test: `G_a_subagent_that_never_compacted_W_its_line_is_drawn_T_no_count_is_printed`

**31 — A subagent's name gives way to its count**
Given a compacted subagent whose name and count do not both fit the pane
When its line is drawn
Then the name is cut and the count is printed whole.
Test: `G_a_compacted_subagent_whose_name_does_not_fit_W_the_line_is_drawn_T_the_name_is_cut_and_the_count_kept`

**32 — A subagent's count with no room beside its id is dropped whole**
Given a pane too narrow for the subagent's id and its count together
When its line is drawn
Then no part of the count is on it.
Test: `G_a_compacted_subagent_with_no_room_for_the_count_W_the_line_is_drawn_T_it_is_dropped_whole`

**33 — Each agent counts its own**
Given `compact` rows filed under two agents of one session
When its compactions are counted
Then each agent gets a count of its own rows alone.
Test: `G_two_agents_compacted_W_compactions_by_agent_T_each_counts_its_own`

**34 — A subagent's compaction is not the session's**
Given a session whose only `compact` rows are a subagent's
When its tree is built
Then the session line counts none and the subagent's node carries the count.
Test: `G_only_a_subagent_compacted_W_build_T_the_session_counts_none_of_it`
