---
type: acceptance
description: The numbered given-when-then scenarios for clicking a session line's `ctx` figure — which cells open the subagent stats and which do not, how `← back to the panel` returns, what the view counts, groups and draws as a box plot, how its header labels the scale at 0, the midpoint and the maximum, where a grey tick marks 200k and 1M on each bar and how the header labels them, and which five figures it prints (one measured context once, under `med`), each group's share of the characters every read of the session handed back under a `read` column and what it prints at its edges, how a row ends with a grey count of its subagents that compacted, how a click on a group's row lists its subagents largest context first with each id linked to its page, how that list goes back to the stats and scrolls under its back line, what a narrow, short or empty view shows, how the mouse report is turned on and off and which presses it ignores — and which test in `panel/` proves each.
feature: telemetry
status: active
audience: kim
---

# Context stats acceptance criteria

The scenarios a click on a session's context has to satisfy. Decision:
[[contextClickOpensStats]]. Numbers are append-only.

## Scenarios

**1 — The session's context clicked**
Given the panel drawn in a terminal
When the `ctx` figure on a session's own line is clicked
Then the pane shows that session's subagent stats.
Test: `G_the_session_ctx_clicked_W_press_T_its_stats_in_the_pane`

**2 — Then back**
Given the stats view showing
When its first line, `← back to the panel`, is clicked
Then the pane shows the panel again, as it was.
Test: `G_the_stats_shown_W_the_back_line_clicked_T_the_frame_again`

**3 — Both, through a real terminal**
Given the panel running with its keyboard on a pseudo-terminal
When the session's `ctx` is clicked, then the back line
Then the stats are painted, then the panel again.
Test: `G_the_session_ctx_clicked_then_the_back_line_W_run_T_the_stats_then_the_panel_again`

**4 — A click beside the figure**
Given the panel drawn
When a cell left or right of the `ctx` column, or on the line under it, is clicked
Then the panel stays.
Test: `G_a_cell_beside_the_ctx_figure_W_press_T_the_frame_stays`

**5 — A click elsewhere in the stats**
Given the stats view showing
When any line but the first and the group rows is clicked, or a row past its end
Then the stats stay.
Test: `G_the_stats_shown_W_any_other_row_clicked_T_the_stats_stay`

**6 — Two sessions on the panel**
Given two sessions drawn
When the second session's `ctx` is clicked
Then the stats are the second session's.
Test: `G_two_sessions_W_the_second_ctx_clicked_T_the_second_sessions_stats`

**7 — The target is the figure and its unit**
Given a session line with a measured context
When the frame is laid out
Then its one target spans the `ctx` figure and unit, at the end of the line.
Test: `G_a_session_line_W_laid_out_T_one_target_on_its_ctx_figure_and_unit`

**8 — No column, no target**
Given a pane too narrow to print the `ctx` column
When the frame is laid out
Then it has no target.
Test: `G_a_pane_too_narrow_for_ctx_W_laid_out_T_no_target`

**9 — A session line the pane cut**
Given a pane too short for the second session's line
When the frame is laid out
Then only the first session has a target.
Test: `G_a_session_line_cut_off_the_foot_W_laid_out_T_no_target_for_it`

**10 — A scrolled `--search` frame**
Given a searched session scrolled down a line
When a screen row is clicked
Then the frame line shown on that row is the one hit.
Test: `G_a_scrolled_frame_W_a_click_T_the_line_on_that_row_is_the_one_hit`

**11 — The count and the groups**
Given subagents nested at several levels
When the stats are counted
Then every subagent counts and the main thread does not.
Test: `G_nested_subagents_W_counted_T_every_level_counts_and_the_main_thread_does_not`

**12 — Group order**
Given subagents of several families and efforts
When they are grouped
Then the families are ordered Opus, Sonnet, Haiku, Fable, unknown, with the highest effort first within each.
Test: `G_families_and_efforts_mixed_W_grouped_T_family_orders_before_effort`

**13 — No effort said**
Given one subagent with no effort and one with `UNKNOWN_EFFORT`
When they are grouped
Then they share one group.
Test: `G_an_unknown_effort_marker_and_no_effort_W_grouped_T_they_share_one_group`

**14 — An unmeasured context**
Given a group with one subagent whose context was never measured
When it is grouped
Then that subagent counts, and is left out of all five figures.
Test: `G_an_unmeasured_subagent_W_grouped_T_it_is_counted_but_left_out_of_every_figure`

**15 — Nothing measured in a group**
Given a group none of whose contexts were measured
When the view is drawn
Then grey `null` fills its bar and it prints no figures.
Test: `G_a_group_with_nothing_measured_W_the_view_is_drawn_T_grey_null_fills_the_bar_and_no_figures`

**16 — One scale for every row**
Given two groups of different ranges
When the view is drawn
Then each box plot covers its own cells of one bar scaled to the largest context.
Test: `G_two_groups_on_one_scale_W_the_view_is_drawn_T_each_box_plot_spans_its_own_cells_of_the_shared_bar`

**17 — A group of one**
Given a group holding one subagent
When its box plot is drawn
Then it is the median mark alone, and grouping makes all five of its figures that context, which its row prints once (38).
Test: `G_a_single_subagent_W_its_box_plot_is_drawn_T_only_the_median_mark`, `G_one_measured_context_W_grouped_T_all_five_figures_are_that_context`

**18 — No subagents**
Given a session that spawned none
When the view is drawn
Then a grey `no subagents` follows the session line.
Test: `G_no_subagents_W_the_view_is_drawn_T_a_grey_no_subagents_line_follows_the_session_line`

**19 — The pane's size**
Given any width and height
When the view is drawn
Then it is never wider or taller than the pane, and line 0 is the back line.
Test: `G_a_sweep_of_sizes_W_the_view_is_drawn_T_never_wider_or_taller_than_the_pane`, `G_any_size_W_the_view_is_drawn_T_line_zero_is_the_back_line`

**20 — A narrow pane**
Given a pane too narrow for the figures and the bar
When the view is drawn
Then the figures drop before the bar does.
Test: `G_a_narrow_pane_W_the_view_is_drawn_T_the_figures_drop_before_the_bar`

**21 — The stats follow the session**
Given the stats view showing
When a new tick polls more subagents
Then the view is drawn from the new tick.
Test: `G_the_stats_shown_W_a_new_tick_T_the_stats_drawn_from_it`

**22 — The session gone**
Given the stats view showing
When a tick no longer holds that session
Then the pane shows the panel.
Test: `G_the_picked_session_no_longer_polled_W_a_new_tick_T_the_frame`

**23 — Scroll keys in the stats**
Given the stats view showing over a `--search` frame
When a scroll key is pressed
Then nothing moves.
Test: `G_the_stats_shown_W_a_scroll_key_T_nothing_moves`

**24 — Ctrl+click is the terminal's**
Given a press reported with the Ctrl bit set
When it is parsed
Then it yields nothing, so an id's link opens and the panel does not switch.
Test: `G_a_ctrl_click_on_a_link_W_parse_T_nothing`

**25 — A release**
Given a button release reported
When it is parsed
Then it yields nothing.
Test: `G_a_button_released_W_parse_T_nothing`

**26 — The wheel**
Given the mouse report on
When the wheel turns a notch up or down
Then it reads as `↑` or `↓`.
Test: `G_a_wheel_notch_with_reporting_on_W_parse_T_the_arrow_it_scrolls`

**27 — Reporting on and off**
Given the panel run with a keyboard
When it takes the pane and gives it back
Then the report is turned on after the alternate screen is entered and off before it is left, once each.
Test: `G_a_run_with_a_keyboard_W_run_T_clicks_reported_inside_the_pane_and_off_before_it_is_given_back`

**28 — No keyboard, no reporting**
Given the panel run with no keyboard
When it runs
Then it never asks for the mouse report.
Test: `G_a_run_with_no_keyboard_W_run_T_no_click_reported`

**29 — Which runs read the keyboard**
Given a run with or without `--search`
When the keyboard is chosen
Then it is stdin for a search, and for any other run only when stdin is the terminal the frames are painted on.
Test: `G_a_run_W_keyboard_T_stdin_for_a_search_or_the_terminal_painted_on`

**30 — A stdin that is not the pane's**
Given stdin closed, a pipe, or a terminal other than the one painted on
When the panel asks whether it can read clicks there
Then it cannot, so the panel runs as before, without clicks.
Test: `G_stdin_closed_a_pipe_or_another_terminal_W_painted_on_T_false`

**31 — A panel started in the background**
Given stdin the terminal painted on, but this process not in its foreground
When the panel asks whether it can read clicks there
Then it cannot, so taking the terminal never stops the job.
Test: `G_the_terminal_painted_on_W_painted_on_T_true_in_the_foreground_alone`

**32 — Reports left unread at the end**
Given a mouse report the terminal sent just before reporting was turned off
When the panel gives the keyboard back
Then the report is thrown away, so the shell never prints it.
Test: `G_reports_still_unread_W_unechoed_ends_T_thrown_away_not_left_for_the_shell`

**33 — A terminal without mode 1006**
Given a report in the older `ESC [ M` format, three raw bytes after it
When it is parsed
Then it yields nothing, and none of its bytes reads as a key.
Test: `G_a_report_in_the_format_before_sgr_W_parse_T_nothing_and_no_key_from_its_bytes`

**34 — The five figures**
Given a group's measured contexts
When they are grouped
Then the figures are the smallest, the lower quartile, the median, the upper quartile and the largest, the quartiles as `statistics.quantiles` reads them with `method="inclusive"`, each rounded to a whole token.
Test: `G_any_measured_contexts_W_grouped_T_quartiles_are_the_inclusive_method`, `G_four_measured_contexts_W_grouped_T_figures_read_between_them_and_rounded_to_whole_tokens`

**35 — The box plot's parts**
Given a group whose quartiles fall inside its range
When its box plot is drawn
Then whiskers run out to the smallest and the largest, the box spans the quartiles, and the median is marked in the box.
Test: `G_scale_max_100_over_a_20_cell_bar_W_a_group_spans_50_to_100_T_its_box_plot_starts_mid_bar`

**36 — A quartile on an extreme**
Given a quartile falling in the same cell as the smallest or the largest
When the box plot is drawn
Then the box covers that whisker's end.
Test: `G_a_quartile_in_the_cell_of_an_extreme_W_its_box_plot_is_drawn_T_the_box_covers_that_whisker_end`

**37 — The figure columns**
Given a pane roomy enough for the figures
When the view is drawn
Then `min`, `q1`, `med`, `q3` and `max` head five columns, each figure right-aligned under its head.
Test: `G_a_measured_group_W_its_row_is_drawn_T_its_five_figures_line_up_under_their_heads`

**38 — One measured context prints once**
Given a group with one measured context, a lone subagent or one beside unmeasured ones
When its row is drawn in a pane with room for the figures, the narrowest such pane included
Then that context prints once, right-aligned under `med`, the `min`, `q1`, `q3` and `max` cells blank, and its `N null` and every other row keep their columns.
Test: `G_a_group_of_one_measured_context_W_its_row_is_drawn_T_the_figure_once_under_med_the_other_four_blank`, `G_one_measured_context_beside_unmeasured_ones_W_its_row_is_drawn_T_the_figure_once_and_the_rest_in_their_columns`, `G_the_narrowest_pane_with_figures_W_a_group_of_one_is_drawn_T_once_under_med_and_dropped_a_cell_narrower`

**39 — The scale labelled at its midpoint**
Given a scale no context window falls inside (54), and a bar wide enough to leave a blank between half the scale and each end label
When the view is drawn, in Unicode or ASCII, painted or not
Then the header reads grey `0`, half the scale rounded to a whole token, and the maximum, the half centred over the cell a context of that size is drawn in; a bar too narrow for those blanks, or a scale of 0, reads `0` and the maximum alone, as before.
Test: `G_a_bar_with_room_for_the_midpoint_W_the_view_is_drawn_T_half_the_scale_centred_over_a_context_of_half`, `G_the_midpoint_labelled_W_the_header_is_painted_T_all_three_labels_grey`, `G_the_narrowest_bar_with_a_midpoint_W_a_cell_narrower_T_the_header_as_before`, `G_a_sweep_of_widths_W_the_header_is_drawn_T_the_midpoint_a_blank_clear_of_both_ends_or_absent`, `G_a_scale_of_zero_W_the_header_is_drawn_T_zero_at_both_ends_and_no_midpoint`

**40 — Compacted subagents counted**
Given a group whose subagents compacted once, twice, three times and never, one of them nested, in a session whose main thread compacted too
When they are grouped
Then the group's compacted count is how many of its subagents compacted at least once, not how many compactions there were, and the main thread's own never counts.
Test: `G_subagents_compacted_once_twice_and_never_W_grouped_T_each_that_compacted_counts_once_and_the_main_thread_not`

**41 — The row ends with the count**
Given a group holding compacted subagents
When its row is drawn in a pane with room for the figures, painted or not
Then it ends with grey `N compacted` counting them, after its `N null` where it has one.
Test: `G_a_group_with_compacted_subagents_W_its_row_is_drawn_T_it_ends_with_a_grey_count_of_them_after_its_nulls`

**42 — None compacted**
Given a group none of whose subagents compacted
When its row is drawn
Then nothing follows its figures and its `N null`.
Test: `G_no_subagent_in_a_group_compacted_W_its_row_is_drawn_T_nothing_after_its_figures_and_nulls`

**43 — One column for the count**
Given compacted groups, some with an `N null` of differing widths and one without any
When the view is drawn
Then every `N compacted` starts in the same column, past the widest `N null`.
Test: `G_compacted_groups_with_and_without_nulls_W_the_view_is_drawn_T_every_count_starts_in_one_column`

**44 — A narrow pane drops the count**
Given a pane a cell too narrow for the figures, the nulls and the compacted count
When compacted groups are drawn
Then `N compacted` drops with the figures and the nulls while the bar stays, and the pane a cell wider holds all of them.
Test: `G_a_pane_too_narrow_for_the_figures_W_compacted_groups_are_drawn_T_the_count_drops_with_them`

**45 — Each group's share of the reads**
Given subagents of three families, one nested two deep, and a main thread that read too
When they are grouped with the session's reads
Then each group's share is its own subagents' characters over every agent's, the main thread's included, a nested subagent's reads counted once in its own group, and the shares and the main thread's add up to the whole.
Test: `G_nested_subagents_and_a_main_thread_that_read_W_grouped_T_each_subagents_reads_count_once_in_its_own_group`

**46 — Characters, not tokens**
Given an opus group and a sonnet group whose reads handed back as many characters
When they are grouped
Then their shares are equal, though their token estimates are not.
Test: `G_opus_and_sonnet_groups_that_read_alike_W_grouped_T_equal_shares_in_characters_not_tokens`

**47 — The read column**
Given a pane with room for the figures and a session whose reads were measured
When the view is drawn, painted or not
Then a grey `read` heads a column after `max`, each group's share a plain whole percent right-aligned under it, and its `N null` and its `N compacted` follow, each in a column of its own.
Test: `G_reads_measured_W_the_view_is_drawn_T_read_heads_a_column_after_max_each_share_right_aligned_under_it`, `G_a_read_column_W_the_view_is_drawn_T_the_nulls_and_compacted_counts_follow_in_their_own_columns`, `G_a_read_column_W_painted_T_its_head_and_null_grey_and_each_share_plain`

**48 — A share at its edges**
Given shares under half a percent, within half a percent of the whole, exactly the whole and exactly nothing
When the view is drawn
Then they print `<1%`, `>99%`, `100%` and `0%`, and any other share its nearest whole percent.
Test: `G_shares_at_the_edges_W_the_view_is_drawn_T_lt_1_gt_99_0_and_100_say_which`

**49 — A group that read nothing**
Given a group whose subagents made no read, and one whose reads were measured at nothing
When they are grouped
Then each has a share of exactly 0.
Test: `G_a_group_that_read_nothing_W_grouped_T_a_share_of_exactly_zero`

**50 — Unmeasured reads**
Given a group whose every read went unmeasured, and groups with only some of their reads unmeasured
When they are grouped and drawn
Then the first has no share and prints grey `null`, never `0%`, and the rest a share of the measured characters alone.
Test: `G_a_group_whose_every_read_went_unmeasured_W_grouped_T_no_share_never_zero`, `G_some_reads_unmeasured_W_grouped_T_shares_of_the_measured_characters_alone`, `G_a_read_column_W_painted_T_its_head_and_null_grey_and_each_share_plain`

**51 — No measured characters**
Given a session whose reads handed back no measured character, every one unmeasured or measured at nothing
When the view is drawn
Then no group has a share and there is no `read` column, the view as it is drawn without reads.
Test: `G_a_session_with_no_measured_characters_W_grouped_T_no_group_has_a_share`, `G_a_session_with_no_measured_characters_W_the_view_is_drawn_T_no_read_column`

**52 — A narrow pane drops the share**
Given a pane a cell too narrow for the figures, the share and the counts
When the view is drawn
Then the share drops with the figures and the counts while the bar stays, and the pane that holds them all is wider by the head `read` and its gutter.
Test: `G_a_pane_too_narrow_for_the_figures_W_shares_are_drawn_T_the_read_column_drops_with_them`

**53 — Every read, uncut by a compaction**
Given a session that compacted after some of its agents read
When its stats show
Then the shares are taken over every read the poll carries, the ones the compaction dropped included.
Test: `G_a_compacted_session_W_its_stats_shown_T_shares_over_every_read_the_poll_carries_uncut`

**54 — The 200k window ticked on every bar**
Given a session whose largest subagent context is over 200k, one group's box plot ending before the cell a 200k context is drawn in, one spanning it, one starting after it and one measured not at all
When the view is drawn at any width that keeps the bar, in Unicode or ASCII, painted or not
Then the first and third bars show a grey `┊`, `:` in ASCII, in that cell and nowhere else, the second keeps its box plot's mark there, the grey `null` has no tick, and the box plots keep their family's colour.
Test: `G_a_largest_context_over_200k_W_the_view_is_drawn_T_every_bar_ticks_200k_where_its_box_plot_leaves_it_blank`, `G_a_largest_context_over_200k_W_the_view_is_painted_T_each_tick_grey`, `G_a_scale_over_200k_W_bars_are_drawn_T_a_tick_in_the_200k_cell_wherever_the_box_plot_leaves_it_blank`, `G_a_tick_W_painted_T_grey_beside_the_box_plot_in_the_familys_colour`, `G_nothing_measured_W_a_bar_is_drawn_past_a_window_T_grey_null_and_no_tick`

**55 — The header labels the window**
Given a scale over 200k
When the view is drawn at every width that keeps the bar
Then wherever a blank can stand between it and the labels beside it, the header reads grey `200.0k` centred over the tick, beside `0`, the midpoint and the maximum, and a narrower bar goes without it.
Test: `G_the_200k_tick_W_the_header_is_drawn_T_200k_centred_over_it_or_absent`, `G_a_window_inside_the_scale_W_labelled_T_its_figure_centred_over_its_tick`

**56 — Every context under 200k**
Given every subagent context under 200k, the largest just under it included
When the view is drawn at any width, in Unicode or ASCII
Then no bar has a tick and the header has no window label.
Test: `G_every_context_under_200k_W_the_view_is_drawn_T_no_tick_and_no_window_label`, `G_a_scale_under_200k_W_a_bar_is_drawn_T_the_box_plot_alone`

**57 — Past 1M**
Given a session whose largest subagent context is over 1M, its groups ending before 200k, falling between the two windows, starting after 1M and spanning both
When the view is drawn at any width that keeps the bar, in Unicode or ASCII
Then each of the first three bars ticks both windows' cells, the spanning one neither, and a bar wide enough labels `200.0k` and `1.0M`, each centred over its tick.
Test: `G_a_largest_context_over_1m_W_the_view_is_drawn_T_both_windows_ticked_where_blank_and_labelled`, `G_a_scale_over_1m_W_a_bar_is_drawn_T_ticks_at_200k_and_1m`

**58 — A window's label wins over the midpoint**
Given a bar where a window's label and the midpoint's would stand with no blank between them
When the header is drawn
Then the window's label is placed and the midpoint's drops.
Test: `G_a_window_label_and_the_midpoint_colliding_W_labelled_T_the_window_wins`

**59 — A window on the bar's last cell**
Given a largest subagent context of exactly 200k
When the view is drawn
Then every bar ending short of it ticks the bar's last cell, the bar that reaches it ends in its own whisker there, and the header holds `200.0k` once, as the maximum, with no room for the window's own label.
Test: `G_a_largest_context_of_exactly_200k_W_the_view_is_drawn_T_a_tick_on_the_last_cell_and_no_label_of_its_own`, `G_a_window_on_the_last_cell_W_a_bar_is_drawn_T_the_tick_still_draws_and_its_label_goes_without`

**60 — Ticks stay inside the pane**
Given sessions past one window and past both
When the view is drawn at every width and height, in Unicode or ASCII, painted or not
Then no line is wider or taller than the pane, the ASCII set draws nothing past ASCII, and the uncoloured draw has no escape.
Test: `G_a_sweep_of_sizes_W_the_view_is_drawn_T_never_wider_or_taller_than_the_pane`, `G_the_ascii_set_W_the_view_is_drawn_T_no_character_past_ascii`, `G_undecorated_W_the_view_is_drawn_T_no_escape_at_all`

**61 — A group's row clicked**
Given the stats view showing
When any cell of a group's row, from its label to its last drawn cell, is clicked
Then the pane lists that group's subagents.
Test: `G_the_stats_shown_W_a_group_row_clicked_T_its_subagents_listed`, `G_the_stats_shown_W_the_second_group_row_clicked_T_the_second_groups_list`, `G_a_group_row_W_its_first_and_last_cell_clicked_T_listed_and_one_past_its_end_not`

**62 — The rows are the targets**
Given the stats view laid out
When its targets are read
Then each group row has one, spanning it from its label to its end and naming its group, and the back, session, count, blank and header lines have none.
Test: `G_every_kind_of_group_W_laid_out_T_one_target_per_row_from_its_label_to_its_end`, `G_every_kind_of_group_W_laid_out_T_each_target_names_its_rows_group`, `G_the_back_session_count_blank_and_header_lines_W_laid_out_T_no_target_on_them`, `G_no_subagents_W_laid_out_T_no_target`

**63 — A row the pane cut**
Given a pane too short for some group rows, or any width and height
When the view is laid out
Then only the rows left on it have targets, each as wide as the row drawn.
Test: `G_a_short_pane_W_laid_out_T_no_target_for_a_row_it_cut`, `G_a_sweep_of_sizes_W_laid_out_T_every_target_spans_a_drawn_row_and_no_more`

**64 — The list's lines**
Given a group's subagents listed
When the list is drawn
Then line 0 is `← back to the stats`, then the session line as the stats view draws it, the group's label as its row writes it with `N subagents, largest context first`, a blank, and a line per subagent.
Test: `G_a_group_W_listed_T_the_back_line_session_line_heading_and_a_blank_over_its_subagents`, `G_the_session_line_and_the_label_W_listed_T_as_the_stats_view_draws_them`, `G_one_subagent_W_listed_T_the_heading_says_subagent`, `G_a_key_no_subagent_ran_under_W_listed_T_the_heading_counts_none_and_no_line_follows`

**65 — Largest context first**
Given a group with nested subagents and unmeasured ones
When it is listed
Then its subagents run from the largest context down, nested ones included and ties in drawing order, and the unmeasured come last with grey `null`.
Test: `G_a_group_nested_and_unmeasured_in_places_W_members_T_largest_context_first_unmeasured_last`, `G_a_group_W_listed_T_largest_context_first_nested_included_unmeasured_last_in_grey_null`, `G_a_key_no_subagent_ran_under_W_members_T_none`, `G_every_group_W_its_members_T_as_many_as_it_counts_under_its_own_key`

**66 — A subagent's line**
Given subagents named, never named and compacted
When they are listed
Then each id and name is drawn as the frame draws a subagent's, a compacted one's grey `compacted N×` follows its name as the frame writes it, and each context and grey `ctx` is right-aligned in one column.
Test: `G_names_W_listed_T_the_id_and_name_as_the_frame_draws_a_subagents`, `G_a_compacted_subagent_W_listed_T_grey_compacted_n_times_after_its_name_as_the_frame_writes_it`, `G_a_group_W_listed_T_each_context_and_its_unit_right_aligned_in_one_column`

**67 — Each id links to its page**
Given a frame whose ids link into the session's page
When a group is listed
Then each id, and the id alone, is an OSC 8 link to its own section of that page, the link the frame's own id carries, and with no page no id links.
Test: `G_a_page_W_listed_T_each_id_links_to_its_own_section_of_it_by_its_full_id`, `G_a_page_W_listed_T_only_the_id_is_linked_and_the_link_closed_after_it`, `G_no_page_W_listed_T_no_id_carries_a_link`, `G_a_frame_with_pages_W_a_group_listed_T_each_id_links_as_the_frames_own_id_does`, `G_a_frame_without_pages_W_a_group_listed_T_no_id_links`, `G_pages_W_laid_out_T_the_frame_carries_the_pages_its_ids_link_into`, `G_a_page_dir_W_drawn_T_the_frame_carries_the_page_each_session_links_into`

**68 — Back to the stats, then the panel**
Given a group's list showing
When its first line is clicked, then the stats' first line
Then the pane shows the stats, then the panel.
Test: `G_the_list_shown_W_its_back_line_clicked_T_the_stats_then_the_panel`

**69 — A click elsewhere in the list**
Given a group's list showing
When any line but the first is clicked
Then the list stays.
Test: `G_the_list_shown_W_any_other_line_clicked_T_the_list_stays`

**70 — The list scrolls**
Given a group's list taller than the pane
When `↓`, `PgUp`, `End` and `Home` are pressed
Then it scrolls as a `--search` frame does, the back line kept at the top and the grey count of lines out of sight on the bottom line, a click on the back line still goes back, and the list opened again starts at its top.
Test: `G_a_list_taller_than_the_pane_W_scroll_keys_T_it_scrolls_with_the_back_line_kept_on_top`, `G_a_scrolled_list_W_its_back_line_clicked_T_the_stats`, `G_the_list_reopened_W_a_group_row_clicked_again_T_from_its_top`, `G_a_heading_and_no_footer_W_taller_than_the_pane_T_the_heading_over_the_window_and_the_count_last`, `G_a_heading_W_scrolled_T_it_stays_on_top_and_every_line_is_reachable`, `G_a_heading_W_scrolled_to_the_end_T_counted_above_alone`, `G_a_heading_and_no_footer_that_fit_W_lines_T_drawn_as_they_are`, `G_a_heading_W_line_at_T_its_own_row_then_the_window_and_none_for_the_count`, `G_a_heading_in_a_pane_too_short_for_the_window_W_lines_T_the_heading_alone`

**71 — All of it, through a real terminal**
Given the panel running with its keyboard on a pseudo-terminal and its pages written
When a session's `ctx` is clicked, then a group's row, the list is scrolled by an arrow, a wheel notch and `End`, and the back line is clicked twice, with clicks on other lines on the way
Then the stats are painted, then the list under its back line at every scroll with each id linked to its page, then the stats, then the panel.
Test: `G_a_group_row_clicked_scrolled_and_backed_out_of_W_run_T_its_linked_list_under_its_back_line_then_the_stats_then_the_panel`

**72 — The list follows the session**
Given a group's list showing
When a new tick polls more subagents
Then the list is drawn from the new tick.
Test: `G_the_list_shown_W_a_new_tick_T_the_list_drawn_from_it`

**73 — The group gone**
Given a group's list showing
When a tick's session holds no subagent of that group
Then the pane shows the stats.
Test: `G_the_listed_group_gone_from_a_new_tick_W_shown_T_the_stats`

**74 — The session gone from the list**
Given a group's list showing
When a tick no longer holds that session
Then the pane shows the panel.
Test: `G_the_listed_session_no_longer_polled_W_a_new_tick_T_the_frame`

**75 — The list inside the pane**
Given any width and height, in Unicode or ASCII, painted or not
When a group's list is drawn and scrolled
Then no line is wider or taller than the pane and line 0 is the back line; a narrow pane cuts each name before the context column goes, and drops the column only when it would leave less than an id beside it; the ASCII set draws nothing past ASCII and the uncoloured draw has no escape.
Test: `G_any_pane_W_a_group_listed_and_scrolled_T_never_wider_or_taller_than_it`, `G_a_sweep_of_widths_W_listed_T_never_wider_than_the_pane`, `G_a_narrow_pane_W_listed_T_the_name_cut_before_the_context_column_goes`, `G_a_pane_too_narrow_for_an_id_beside_the_column_W_listed_T_the_label_alone_cut_to_it`, `G_the_ascii_set_W_listed_T_no_character_past_ascii`, `G_undecorated_W_listed_T_no_escape_at_all`
