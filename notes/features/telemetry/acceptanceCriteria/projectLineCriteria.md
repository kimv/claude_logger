---
type: acceptance
description: The numbered given-when-then scenarios for the `<project>` or `<project>/<worktree>` line above each session on the panel and the grey `⌂ <worktree>` line under a subagent — the worktree form, a session that enters and leaves a worktree or `cd`s away, a payload with no `cwd`, what a subagent's rows do and do not change, how both lines fit a narrow or short pane, and which test in `panel/` proves each.
feature: telemetry
status: active
audience: kim
---

# Project line acceptance criteria

The scenarios the project line and the worktree line have to satisfy. Decision:
[[projectAboveSession]]. Numbers are append-only.

## Scenarios

**1 — The worktree form**
Given a hook payload whose `cwd` is inside `.claude/worktrees/<name>`
When the hook writes that event's row
Then its `project` is `<project>/<name>`, however deep inside the `cwd` is, and
outside a worktree it is `<project>` alone.
Test: `G_payloads_from_a_project_its_worktree_and_nowhere_W_handle_T_each_row_says_where`

**2 — A row whose `cwd` is missing**
Given a payload with no `cwd`, or one that is not a path
When the hook writes that event's row
Then the row lands with `project` NULL, and the hook exits 0 and prints nothing.
Test: `G_a_cwd_that_is_no_path_W_script_run_T_the_row_lands_and_the_exit_is_zero`

**3 — A missing `cwd` unsays nothing**
Given a session already placed
When its newest row carries no `project`
Then the line stays as it was.
Test: `G_later_row_with_no_cwd_W_session_project_T_the_last_one_seen_stands`

**4 — A session nothing placed**
Given a session none of whose rows carries a `project`
When a frame is drawn
Then its tree starts with the session line.
Test: `G_a_session_no_row_placed_W_a_frame_is_drawn_T_the_session_line_comes_first`

**5 — Naming the project starts no process**
Given a payload with a `cwd`
When the hook handles it
Then the row names the project and no process was started.
Test: `G_a_project_to_name_W_handle_T_no_process_is_started`

**6 — A session enters a worktree**
Given a session that started in `harness`
When its main thread's newest row is in the worktree `search`
Then the line reads `harness/search`.
Test: `G_session_that_entered_a_worktree_W_session_project_T_the_worktree_follows_the_newest`

**7 — And leaves it**
Given that session
When its newest row is back in `harness`
Then the line reads `harness`.
Test: `G_session_that_left_its_worktree_W_session_project_T_the_project_alone_again`

**8 — A session `cd`s away**
Given a session that started in `harness`
When its newest row is in `trading`
Then the line still reads `harness`.
Test: `G_session_that_moved_to_another_project_W_session_project_T_the_one_it_started_in`

**9 — Into another project's worktree**
Given a session that started in `harness`
When its newest row is in `trading/spike`
Then the line reads `harness`, never `harness/spike`.
Test: `G_session_in_another_projects_worktree_W_session_project_T_never_paired_with_its_own`

**10 — A subagent does not rename its session**
Given a session in `harness` and a subagent in `harness/agent-1`
When the subagent's row is the newest of the session
Then the line reads `harness`.
Test: `G_subagent_in_a_worktree_of_its_own_W_session_project_T_its_session_is_not_renamed`

**11 — The line heads its own tree**
Given two sessions in two projects
When a frame is drawn
Then each project line sits directly above its own session line.
Test: `G_two_sessions_with_projects_W_a_frame_is_drawn_T_each_heads_its_own_tree`

**12 — A long name moves no column**
Given a project line longer than the label column
When a frame is drawn in a pane as wide as the line
Then the line is whole and every other line is as it was.
Test: `G_a_project_longer_than_any_label_W_a_frame_is_drawn_T_it_is_whole_and_moves_no_column`

**13 — A narrow pane**
Given a pane narrower than the project line
When a frame is drawn
Then the line is cut to the pane with an ellipsis and keeps its colour.
Test: `G_a_pane_narrower_than_the_project_W_a_frame_is_drawn_T_it_is_cut_with_an_ellipsis`

**14 — A short pane**
Given a pane whose last row would be a project line
When the frame is cut to its height
Then that line goes with the session it names.
Test: `G_a_pane_cut_below_a_project_line_W_a_frame_is_drawn_T_no_project_heads_nothing`

**15 — A subagent isolated in a worktree**
Given a `SubagentStart` whose `cwd` is `repo/.claude/worktrees/agent-ae81`
When the hook writes that event's row
Then the subagent's `project` is `repo/agent-ae81`.
Test: `G_a_subagent_isolated_in_a_worktree_W_handle_T_its_row_names_that_worktree`

**16 — Its line sits under it, inside the guides**
Given a subagent in a worktree its session is not in, with a skill and a child
When a frame is drawn
Then `⌂ <worktree>` is the line under it, before its skills and its child.
Test: `G_an_agent_in_its_own_worktree_W_a_frame_is_drawn_T_a_line_under_it_inside_the_guides`

**17 — An agent in its session's worktree has no line**
Given subagents in the session's worktree, outside any, and in one of their own
When their worktrees are settled
Then only the last is named.
Test: `G_subagents_in_and_out_of_the_sessions_worktree_W_own_worktrees_T_only_the_differing_one`

**18 — The session leaves the worktree they shared**
Given a subagent in its session's worktree
When the session leaves that worktree
Then the subagent's line names it.
Test: `G_subagent_whose_session_left_the_worktree_W_own_worktrees_T_it_is_named_from_then_on`

**19 — The name limit does not apply**
Given a subagent's worktree longer than `NAME_LIMIT`
When a frame is drawn in a pane wide enough
Then the worktree is whole.
Test: `G_a_worktree_longer_than_a_name_may_be_W_a_frame_is_drawn_T_it_is_not_cut_to_that`

**20 — A stream that cannot encode `⌂`**
Given a stdout that cannot encode the frame's marks
When a frame is drawn
Then `^` stands in for `⌂`.
Test: `G_a_worktree_where_box_drawing_cannot_encode_W_a_frame_is_drawn_T_an_ascii_mark`

**21 — The line has a colour of its own**
Given a session with a project
When a frame is drawn for a screen
Then the project line is cyan and the session line under it stays green.
Test: `G_a_project_line_W_a_frame_is_painted_T_cyan_apart_from_the_green_session`
