---
type: acceptance
description: The numbered given-when-then scenarios for `claude-panel --search` — which sessions are listed and in what order, what a row says of each and in which colours, what each answer to the question does, what a searched session's frame holds in a tall pane, a short one and a pipe, what each scroll key does to a frame taller than the pane, how the terminal is given back, and when the search is refused — and which test in `panel/` proves each.
feature: telemetry
status: active
audience: kim
---

# Session search acceptance criteria

The scenarios `claude-panel --search` has to satisfy. Decision:
[[searchPicksSession]]. Numbers are append-only.

## Scenarios

**1 — A session that went quiet days ago**
Given sessions that last logged an hour, a week and a month ago
When the sessions to pick from are asked for
Then all three are listed, newest first.
Test: `G_sessions_quiet_for_days_W_newest_T_listed_newest_first`

**2 — A session in both tables**
Given a session whose newest row is a read and another whose newest row is an event
When the sessions to pick from are asked for
Then each is listed once, at its newest row of either table.
Test: `G_a_session_in_both_tables_W_newest_T_once_at_its_newest_row`

**3 — What a row says**
Given a session Claude Code named and one it never did
When the list is printed
Then each row has a number, when it last logged and the last four of its id,
and the first has its name after the id
And each ends with its context, its compactions and its subagents, lined up.
Test: `G_a_named_and_an_unnamed_session_W_lines_T_number_clock_label_and_figures`

**4 — A session is picked**
Given a quiet session of eight subagents, and a terminal to ask on
When its number is typed
Then it is drawn alone, with a line for each of the eight.
Test: `G_a_session_searched_for_in_a_terminal_W_the_script_runs_T_it_is_drawn_whole`

**5 — The default keeps its cap**
Given that same session
When it is drawn without `--search`
Then five of its subagents have a line.
Test: `G_more_agents_than_the_cap_W_follow_T_the_default_caps_and_no_cap_draws_all`

**6 — More agents than the pane is tall**
Given a searched session with more agents than the pane has lines
When `End` is pressed, then the panel is stopped with `Ctrl+C`
Then the live frame showed its first lines over a count of the lines below
And after `End`, its last agent over a count of the lines above
And the footer was the last line of both, with no agent counted as cut
And the frame printed on the way out holds every one.
Test: `G_every_agent_asked_for_in_a_short_pane_W_end_is_pressed_T_scrolled_to_the_last_and_none_cut`

**7 — The frames go down a pipe**
Given a searched session and a stdout that is not a terminal
When a frame is written
Then it holds every agent, whatever height the terminal is.
Test: `G_every_agent_asked_for_in_a_pipe_W_follow_T_no_height_cuts_the_frame`

**8 — An answer that is not on the list**
Given the list is on the screen
And there is no older session to list
When a number off it, a word, an empty line or bytes that are no text are typed
Then the panel says what it takes and asks again.
Test: `G_an_answer_not_on_the_list_W_pick_T_asked_again`

**9 — The person leaves**
Given the question is on the screen
When `Ctrl+C` or `Ctrl+D` is pressed
Then nothing is drawn and no traceback is printed.
Test: `G_the_person_leaves_W_pick_T_none_and_the_line_is_ended`

**10 — Nobody to ask**
Given a stdin that is a pipe, a file or closed
When the panel is started with `--search`
Then one line on stderr says why and the status is 1.
Test: `G_stdin_is_not_a_terminal_W_the_script_searches_T_it_says_so_and_stops`

**11 — Nothing to pick from**
Given a database that is missing or holds no session
When the panel is started with `--search`
Then one line names that database, the status is 1 and no file is made.
Test: `G_nothing_recorded_W_pick_T_exits_naming_the_database`

**12 — A session named beside the search**
Given a session id on the command line
When `--search` is given with it
Then the parser refuses the two together.
Test: `G_a_session_named_beside_search_W_parse_arguments_T_refused`

**13 — More sessions than one page**
Given 21 recorded sessions, so one more than a page
When an empty line is typed under the first 20
Then the oldest is listed as number 21
And 21, refused until then, picks it.
Test: `G_more_sessions_than_a_page_W_an_empty_line_T_the_older_ones_are_listed`

**14 — Where a row's figures come from**
Given a session that compacted twice, was measured again after, and has a
subagent that spawned another
When the sessions to pick from are asked for
Then it has its main thread's newest context, 2 compactions and 2 subagents.
Test: `G_a_session_with_subagents_W_newest_T_its_context_compactions_and_count`

**15 — An agent the tree does not draw**
Given a session whose only other agent is a stop that names nothing
When the sessions to pick from are asked for
Then it has 0 subagents.
Test: `G_a_stop_that_names_nothing_W_newest_T_not_counted_as_a_subagent`

**16 — The list in a narrow pane**
Given a pane too narrow for every figure
When the list is printed
Then the subagents go first, then the compactions, then the context
And no row is wider than the pane.
Test: `G_a_narrowing_pane_W_lines_T_figures_go_from_the_right`

**17 — Colours on a screen alone**
Given a stderr that is a terminal and one that is not
When the list is printed
Then only the terminal's holds colour escapes.
Test: `G_a_screen_or_a_file_W_pick_T_the_list_is_painted_on_the_screen_alone`

**18 — A key moves the window**
Given a searched session's frame taller than the pane
When `↓` is pressed
Then the window moves down a line
And the grey line over the footer counts the lines above it and below it.
Test: `G_down_pressed_W_lines_T_one_further_and_counted_both_ways`

**19 — Never past either end**
Given the window at the first lines or the last
When `↑`, `↓`, `PgUp`, `PgDn`, `Home` or `End` would move it further
Then it stops at that end.
Test: `G_keys_pressed_W_lines_T_never_past_either_end`

**20 — A frame that fits**
Given a searched session whose frame fits the pane
When it is drawn and a key is pressed
Then it is drawn as it is, with no count, and the key moves nothing.
Test: `G_a_frame_that_fits_W_show_T_drawn_as_it_is`

**21 — The terminal is given back**
Given the panel reading keys with echo off
When it ends, by `Ctrl+C` or by an error
Then the terminal's mode is as it was found.
Test: `G_the_block_raises_W_unechoed_T_the_terminal_is_still_put_back`

**22 — The default panel does not scroll**
Given a session drawn without `--search`, in a pane shorter than its tree
When it is drawn
Then the pane cuts it, with a count of the agents it cut.
Test: `G_a_short_pane_and_no_keyboard_W_run_T_the_pane_cuts_and_counts_the_rest`
