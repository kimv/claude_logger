---
type: acceptance
description: The numbered given-when-then scenarios for the panel's top usage row — which status line `rate_limits` windows become `usage_limits` rows, which reading of a window is drawn, what a missing or spent window prints, where the row sits and how it fits the pane, and which test in `panel/` proves each.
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

**12 — Each model's week comes from the usage endpoint**
Given an OAuth usage endpoint body whose `limits` lists a `weekly_scoped`
limit scoped to Fable, beside the session and week limits
When the body is reshaped as status line windows
Then only `seven_day_fable` comes back, with its percentage and its reset in
whole epoch seconds.
Test: `G_the_endpoint_body_W_rate_limits_T_one_seven_day_window_per_model`

**13 — The Fable slot reads what the endpoint reported**
Given the endpoint reports Fable's week at 30%
When the reshaped payload is recorded and the row drawn
Then one `seven_day_fable` row lands and the row reads `Fable 30%`.
Test: `G_a_fable_week_W_recorded_and_drawn_T_the_fable_slot_reads_it`

**14 — The endpoint is asked at most once a minute**
Given any session asked the endpoint under a minute ago, whether or not the
request succeeded
When another status line run comes due
Then the endpoint is not asked again until the minute has passed.
Test: `G_asked_under_a_minute_ago_W_payload_T_empty_and_not_asked`

**15 — Only a payload carrying limits asks the endpoint**
Given a status line payload with no `rate_limits`
When the status line command runs
Then the endpoint is not asked.
Test: `G_a_payload_without_limits_W_main_T_the_endpoint_not_asked`

**16 — No live token, no request**
Given no credentials file, or a token past its `expiresAt`
When the endpoint would be asked
Then nothing is sent.
Test: `G_no_live_token_W_body_T_none_and_nothing_sent`

**17 — The model week never turned on, no token read**
Given a live token, a status line payload carrying limits, and the model week
never turned on
When the status line command runs
Then the token is not read, nothing is sent, no stamp is written, and the
payload's own two windows still land.
Test: `G_the_model_week_never_turned_on_W_main_T_no_token_read_and_nothing_sent`

**18 — The model week turned on, the week lands**
Given the same, with the model week turned on
When the status line command runs
Then the endpoint is asked once with the token, and one `seven_day_fable` row
lands.
Test: `G_the_model_week_turned_on_W_main_T_asked_once_and_the_week_lands`

**19 — Turning the model week on changes nothing else**
Given a machine nothing was set up on
When `set_up.py --model-week on` runs
Then `options.json` is the one file written: no `settings.json`, no launcher
and no link.
Test: `G_a_new_machine_W_the_model_week_turned_on_T_on_and_nothing_else_done`
