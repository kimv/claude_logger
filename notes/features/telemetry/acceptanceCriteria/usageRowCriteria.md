---
type: acceptance
description: The numbered given-when-then scenarios for the panel's top usage row — which status line `rate_limits` windows and `/usage` body windows become `usage_limits` rows, which reading of a window is drawn and where the newest ask cuts it, what a missing or spent window prints, where the row sits and how it fits the pane, and which test in `panel/` proves each.
feature: telemetry
status: active
audience: kim
---

# Usage row acceptance criteria

The scenarios the usage row has to satisfy. Decision:
[[usageFromStatusLine]]. Numbers are append-only.

## Scenarios

**1 — Every window the status line names is stored**
Given a status line payload whose `rate_limits` names `five_hour` and
`seven_day`
When the status line command runs
Then one `usage_limits` row lands per window, and nothing is printed.
Test: `G_a_payload_on_stdin_W_the_script_runs_T_rows_land_and_nothing_printed`

**2 — A payload without limits writes nothing**
Given a payload with no `rate_limits` object — an API key, or no response yet
When the status line command reads it
Then no row is written.
Test: `G_no_rate_limits_object_W_entries_T_none`

**3 — A malformed window costs only itself**
Given a window missing its percentage or its reset, or carrying either as
something other than a finite number
When the status line command reads the payload
Then that window is skipped and the others are stored.
Test: `G_a_window_missing_a_figure_W_entries_T_only_that_window_skipped`

**4 — The highest figure under one reset wins**
Given two sessions reporting one window under the same reset with different
figures
When the live readings are read back
Then the higher figure is the one kept.
Test: `G_sessions_report_one_window_differently_W_live_readings_T_the_highest`

**5 — The later reset wins**
Given one window reported under two resets that are both still ahead
When the row is drawn
Then the later reset and its figure are the ones shown.
Test: `G_one_window_under_two_resets_W_line_T_the_later_reset_wins`

**6 — A spent window prints `null`**
Given a reading whose reset is at or before now
When the panel polls
Then the reading is left out, so its slot prints `null` and never `0%`.
Test: `G_a_live_and_a_spent_reading_W_usage_readings_T_only_the_live_one`

**7 — Each slot reads its figure and its local reset**
Given readings for all three windows
When the row is drawn in UTC
Then it reads `session 23% ↻Sun 14:00 · week 41% ↻Thu 07:00 · Fable 13% ↻Thu 07:00`.
Test: `G_all_three_windows_W_line_T_each_figure_and_reset_in_slot_order`

**8 — The row sits on top of the frame**
Given usage readings and a pane of a given height
When a frame is drawn
Then the usage row is its first line and the rest is the frame one line
shorter.
Test: `G_usage_readings_W_render_T_the_usage_row_over_a_frame_one_line_shorter`

**9 — The row stays when no session is active**
Given no session active in the window
When a frame is drawn
Then the usage row sits above the two idle lines.
Test: `G_nothing_active_W_render_with_usage_T_the_usage_row_over_the_idle_lines`

**10 — A change in the readings alone repaints**
Given ticks whose sessions and pane size do not change
When only the usage readings move
Then the frame is repainted once for the move.
Test: `G_only_the_usage_readings_move_W_follow_ticks_T_one_repaint_for_the_move`

**11 — A narrow pane cuts the row**
Given a pane narrower than the row
When the row is drawn
Then it is cut to the pane's width with an ellipsis and carries no escape.
Test: `G_a_narrow_pane_W_line_T_cut_to_its_width_with_an_ellipsis`

**12 — Each model's week comes from the `/usage` body**
Dropped 29 Nov 2026: the body's session and week come back too; 28 replaces it.

**13 — The Fable slot reads what Claude Code reported**
Dropped 29 Nov 2026 with 12; 29 replaces it.

**14 — Claude Code is asked at most once a minute**
Given any session claimed the ask under a minute ago, whether or not the ask
succeeded
When another status line run comes due
Then no ask starts until the minute has passed.
Test: `G_claimed_under_a_minute_ago_W_claim_T_refused_until_the_minute_is_up`

**15 — Only a payload carrying limits starts an ask**
Given a status line payload with no `rate_limits`
When the status line command runs
Then no ask starts and the minute is not claimed.
Test: `G_a_payload_without_limits_W_main_T_not_asked_and_not_claimed`

**16 — No live token, no request**
Dropped 27 Nov 2026: the panel reads no token — [[fableWeekFromGetUsage]].

**17 — The model week never turned on, no token read**
Dropped 27 Nov 2026 with the opt-in — [[modelWeekOptIn]].

**18 — The model week turned on, the week lands**
Dropped 27 Nov 2026 with the opt-in; 20 replaces it.

**19 — Turning the model week on changes nothing else**
Dropped 27 Nov 2026 with the opt-in. `--model-week` is refused with exit 2.
Test: `G_the_model_week_flag_that_was_dropped_W_main_T_refused_unrun`

**20 — The status line does not wait for the ask**
Given a status line payload carrying limits and a Claude Code that takes 1.5 s
to answer
When the status line command runs
Then it exits 0 before the answer with nothing printed, and one
`seven_day_fable` row lands after it.
Test: `G_a_claude_that_answers_W_the_script_runs_T_it_ends_first_and_the_week_lands`

**21 — The ask is headless, in safe mode, with no prompt**
Given a Claude Code to ask
When the week is asked for
Then it runs with `-p --safe-mode --no-session-persistence` and its stdin is
the one `get_usage` request line with `skip_behaviors`.
Test: `G_a_claude_W_body_T_run_headless_in_safe_mode_with_one_request_line`

**22 — No Claude Code to ask, the payload's windows still land**
Given no `claude` at `CLAUDE_CODE_EXECPATH` or on the `PATH`
When the status line command runs
Then it prints nothing, the minute is claimed, and the payload's own two
windows land.
Test: `G_no_claude_W_the_script_runs_T_the_rows_land_and_nothing_printed`

**23 — An ask that outlives its timeout writes nothing**
Given a Claude Code slower than the ask's timeout
When the week is asked for
Then the process is killed and nothing comes back.
Test: `G_a_claude_slower_than_the_timeout_W_body_T_none`

**24 — The panel sends nothing itself**
Given every module of the package that is not a test
When their imports and strings are read
Then none imports anything that reaches the network and none names
`.credentials.json`.
Test: `G_the_package_W_searched_T_no_module_can_reach_the_network`

**25 — A model's week reads its newest figure**
Given Fable's week stored at 100% and afterwards at 58% under one reset
When the row is drawn
Then the Fable slot reads 58%.
Test: `G_fable_at_100_then_58_under_one_reset_W_line_T_the_fable_slot_reads_58`

**26 — A stray reset does not outlast a newer reading**
Given Fable's week stored at 30% under a reset one second later than that of
a 58% reading stored after it
When the row is drawn
Then the Fable slot reads 58%.
Test: `G_a_stray_reset_a_second_later_stored_first_W_line_T_the_newer_one_wins`

**27 — A model's reset is stored to the minute**
Given `/usage` bodies whose Fable week resets at `21:59:59.9`, `22:00:00.7`
and `22:00:01.7`
When each is reshaped as status line windows
Then all three carry the reset `22:00:00`.
Test: `G_a_reset_a_second_either_side_of_the_hour_W_rate_limits_T_the_minute`

**28 — The body's session, week and model weeks come back**
Given a `/usage` body carrying `five_hour`, `seven_day` and a `weekly_scoped`
limit scoped to Fable
When the body is reshaped as status line windows
Then `five_hour`, `seven_day` and `seven_day_fable` come back, each with its
percentage and its reset in epoch seconds rounded to the minute.
Test: `G_the_usage_body_W_rate_limits_T_its_session_week_and_each_models_week`

**29 — Every slot reads what Claude Code reported**
Given Claude Code reports the session at 4%, the week at 16% and Fable's week
at 30%
When the reshaped payload is recorded as asked and the row drawn
Then three rows land and the row reads `session 4%`, `week 16%` and
`Fable 30%`.
Test: `G_a_body_W_recorded_asked_and_drawn_T_every_slot_reads_it`

**30 — A week reset by hand shows at the next ask**
Given the week stored at 55% by a status line, then asked at 38% under the
same reset
When the row is drawn
Then the week slot reads 38%.
Test: `G_a_week_reset_by_hand_then_asked_W_line_T_the_week_slot_reads_the_ask`

**31 — A lower figure after the ask is a stale session**
Given the week asked at 38%, then a status line reading of 30% under the same
reset
When the row is drawn
Then the week slot reads 38%.
Test: `G_a_stale_session_after_the_ask_W_line_T_the_week_slot_keeps_the_ask`

**32 — A higher figure after the ask is use since**
Given a window asked at 38%, then status line readings of 37% and 39% under
the same reset
When the live readings are read back
Then 39% is the one kept.
Test: `G_status_line_figures_after_the_ask_W_live_readings_T_the_highest_since`

**33 — With nothing asked, the highest still wins**
Given status line readings of the week at 41% and then 30% under one reset,
and no ask
When the row is drawn
Then the week slot reads 41%.
Test: `G_nothing_asked_W_line_T_the_week_slot_reads_the_highest`

**34 — The ask stores its windows as asked**
Given the week stored at 55% by a status line, and a Claude Code answering a
body with the week at 38%
When the child asks
Then the live readings hold the week at 38%.
Test: `G_a_status_line_week_then_an_ask_W_ask_T_the_week_reads_the_ask`
