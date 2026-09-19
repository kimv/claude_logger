---
type: acceptance
description: The numbered given-when-then scenarios for cutting the panel's skills and `N files->tokens` figure at a session's last compaction — what a compacted frame shows, what the loader's re-injected skill restores, what stays uncut, how the session line's `compacted 2×` count is made and fitted, and which test in `panel/` proves each.
feature: telemetry
status: active
audience: kim
---

# Compaction acceptance criteria

The scenarios the compaction cut has to satisfy. Decision:
[[cutAtTheCompaction]]. Numbers are append-only.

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
Test: `G_compactions_among_other_rows_W_compaction_count_T_only_they_count`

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
