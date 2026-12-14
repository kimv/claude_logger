"""Tests for panel.panel_format: what one frame of the panel looks like.

No database; trees come from panel.tree.build over the lists a poll carries,
and every width decision is asserted on plain text.
"""

import re

from panel import ansi, clock, panel_format, tree
from panel.poll import SessionPoll as Poll
from panel.repository.event_repository import (AgentCompactions,
                                               AgentContext, AgentEffort,
                                               AgentModel, AgentName,
                                               AgentSeen, AgentSkill)
from panel.repository.file_read_repository import AgentTotals
from panel.values import (MAIN_AGENT_ID, UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT,
                          UNKNOWN_PARENT_AGENT_ID)

READ_AT = "2026-08-30T14:07:03.482516+00:00"
ROOMY = (110, 40)
ESCAPE = re.compile("\033\\[[0-9;]*m")


def totals(agent_id, first_id, files=1, chars=400, parent=None, unmeasured=0):
    return AgentTotals(agent_id=agent_id, parent_agent_id=parent, files=files,
                       chars=chars, unmeasured=unmeasured, first_id=first_id,
                       last_read_at=READ_AT)


def built(session_id, rows, skills=(), models=(), efforts=(), names=(),
          contexts=(), agents=(), compactions=0, compacted_agents=None):
    """A Tree off the lists a poll carries; `compactions` is the main
    thread's count and `compacted_agents` maps a subagent to its own."""
    counted = dict(compacted_agents or {}, **{MAIN_AGENT_ID: compactions})
    return tree.build(session_id, Poll(
        rows, skills, models, efforts, names, contexts, agents,
        compactions=tuple(AgentCompactions(agent_id, count)
                          for agent_id, count in counted.items())))


def measured(agent_id, tokens, last_id=1):
    return AgentContext(agent_id=agent_id, context_tokens=tokens,
                        last_id=last_id)


def ran(agent_id, name, last_id=1):
    return AgentModel(agent_id=agent_id, model=name, last_id=last_id)


def at(agent_id, effort, last_id=1):
    return AgentEffort(agent_id=agent_id, effort=effort, last_id=last_id)


def called(agent_id, agent_name=None, session_name=None, last_id=1,
           project=None):
    return AgentName(agent_id=agent_id, agent_name=agent_name,
                     session_name=session_name, last_id=last_id,
                     project=project, first_id=last_id)


def triggered(agent_id, name):
    return AgentSkill(agent_id=agent_id, skill=name)


def one_agent(session_id, first_id, chars=400, files=1, model="sonnet",
              effort=None):
    """A session whose main thread read and nothing else: a sonnet model so
    the unit is unmarked, no effort so the unit is the model word alone."""
    return built(session_id, [totals(MAIN_AGENT_ID, first_id, files=files,
                                     chars=chars)],
                 models=[ran(MAIN_AGENT_ID, model, first_id)],
                 efforts=() if effort is None
                 else [at(MAIN_AGENT_ID, effort, first_id)])


def three_agents_with_skills(names=()):
    """The main thread and two children, the first of which reached for a
    skill: the shape every connector and skills-line test needs."""
    return built("aaaa1111",
                 [totals(MAIN_AGENT_ID, 1),
                  totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID),
                  totals("cccc7e15", 3, parent=MAIN_AGENT_ID)],
                 skills=[triggered("bbbb3f2a", "notes")],
                 models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                         ran("bbbb3f2a", "sonnet", 2),
                         ran("cccc7e15", "sonnet", 3)],
                 names=names)


def in_worktrees(session="harness/panel-search", agent="harness/agent-ae817c",
                 skills=()):
    """A session in one place whose first child, itself a parent, is in
    another: what the project line and the worktree line are drawn from."""
    return built("aaaa1111",
                 [totals(MAIN_AGENT_ID, 1),
                  totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID),
                  totals("cccc9b71", 3, parent="bbbb3f2a"),
                  totals("dddd7e15", 4, parent=MAIN_AGENT_ID)],
                 skills=skills,
                 names=[called(MAIN_AGENT_ID, project=session),
                        called("bbbb3f2a", "Explore", last_id=2,
                               project=agent)])


def over_the_cap(session_id="aaaa1111", count=8, first_id=1, skills=(),
                 names=()):
    """A session whose main thread spawned `count` children, each dearer than
    the one before, so the cheapest are the ones the panel leaves out."""
    kids = ["kid{}".format(index) for index in range(count)]
    return built(session_id,
                 [totals(MAIN_AGENT_ID, first_id)]
                 + [totals(agent_id, first_id + index + 1,
                           chars=400 * (index + 1), parent=MAIN_AGENT_ID)
                    for index, agent_id in enumerate(kids)],
                 skills=skills,
                 models=[ran(agent_id, "sonnet")
                         for agent_id in [MAIN_AGENT_ID] + kids],
                 names=names)


def every_decoration():
    """One session using every mark a frame can paint: `+`, red `?`, two
    families, an effort, both names, a project, a worktree, a skills line, a
    measured context and a compaction count on the session and a subagent."""
    return built("aaaa1111",
                 [totals(MAIN_AGENT_ID, 1, unmeasured=1),
                  totals("bbbb3f2a", 2, parent=UNKNOWN_PARENT_AGENT_ID),
                  totals("cccc9b71", 3, parent="bbbb3f2a")],
                 skills=[triggered("bbbb3f2a", "notes")],
                 models=[ran(MAIN_AGENT_ID, "claude-opus-5", 1),
                         ran("cccc9b71", "haiku", 3)],
                 efforts=[at(MAIN_AGENT_ID, "xhigh")],
                 names=[called(MAIN_AGENT_ID, session_name="v2 panel",
                               project="harness/panel-search"),
                        called("bbbb3f2a", agent_name="Explore", last_id=2,
                               project="harness/agent-ae817c")],
                 contexts=[measured(MAIN_AGENT_ID, 48210)],
                 compactions=1, compacted_agents={"bbbb3f2a": 1})


def lines_for(trees, size=ROOMY, decorated=False, unicode_safe=True):
    return panel_format.frames(trees, size[0], size[1],
                               unicode_safe=unicode_safe,
                               decorated=decorated)


def stripped(lines):
    return [ESCAPE.sub("", line) for line in lines]


def G_two_sessions_W_a_frame_is_drawn_T_a_blank_line_sits_between_them_and_not_after():
    trees = [one_agent("aaaa1111", 1), one_agent("bbbb2222", 2)]
    lines = lines_for(trees)
    assert lines[0].startswith("1111")
    assert lines[1] == ""
    assert lines[2].startswith("2222")
    assert lines[3] == ""
    assert lines[4].startswith("2 sessions")
    assert len(lines) == 5


def G_one_session_W_a_frame_is_drawn_T_it_holds_no_separator_at_all():
    lines = lines_for([one_agent("aaaa1111", 1)])
    assert lines[0].startswith("1111")
    assert lines[1] == ""
    assert lines[2].startswith("1 agent · ")
    assert len(lines) == 3


def G_one_session_reads_far_more_than_another_W_a_frame_is_drawn_T_both_use_the_widest_column():
    trees = [one_agent("aaaa1111", 1, chars=20),
             one_agent("bbbb2222", 2, chars=4938268)]
    lines = lines_for(trees)
    assert lines[0].index("files") == lines[2].index("files")
    assert lines[0].index("ctx") == lines[2].index("ctx")


def G_a_wide_figure_on_a_child_row_W_a_multi_session_frame_is_drawn_T_every_agent_row_shares_its_width():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1, chars=20),
                    totals("kid", 2, chars=4938268, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "sonnet"), ran("kid", "sonnet")]),
             one_agent("bbbb2222", 3, chars=20)]
    lines = lines_for(trees)
    assert "1.2M So" in lines[1]
    assert lines[0].index("->") == lines[1].index("->") \
        == lines[3].index("->")
    assert lines[0].index("ctx") == lines[1].index("ctx") \
        == lines[3].index("ctx")


def G_two_sessions_W_a_frame_is_drawn_T_the_footer_leads_with_the_session_count():
    trees = [one_agent("aaaa1111", 1), one_agent("bbbb2222", 2)]
    assert lines_for(trees)[-1].startswith("2 sessions · 2 agents · ")


def G_one_session_W_a_frame_is_drawn_T_the_footer_carries_no_session_count():
    assert "session" not in lines_for([one_agent("aaaa1111", 1)])[-1]


def G_three_sessions_W_a_frame_is_drawn_T_the_footer_sums_every_one_of_them():
    trees = [one_agent("aaaa1111", 1, chars=400, files=2),
             one_agent("bbbb2222", 2, chars=800, files=3),
             one_agent("cccc3333", 3, chars=1200, files=4)]
    footer = lines_for(trees)[-1]
    assert "3 sessions · 3 agents · 9 files · 600 So" in footer
    assert "Op" not in footer


def G_one_session_measured_and_one_not_W_a_frame_is_drawn_T_the_footer_says_at_least():
    trees = [one_agent("aaaa1111", 1, chars=400),
             built("bbbb2222", [totals(MAIN_AGENT_ID, 2, chars=None,
                                       unmeasured=1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 2)])]
    assert "100+ So" in lines_for(trees)[-1]


def G_an_agent_that_never_said_what_it_ran_W_the_footer_is_drawn_T_the_family_is_marked_there_too():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)])]
    assert "1 files · 100 ?? · " in lines_for(trees)[-1]


def G_more_sessions_than_the_pane_is_tall_W_a_frame_is_drawn_T_the_blank_lines_are_not_counted_as_agents():
    trees = [one_agent("aaaa{}".format(index), index) for index in range(6)]
    lines = lines_for(trees, size=(110, 5))
    assert sum(1 for line in lines if line.startswith("aaa")) == 1
    assert lines[-3].endswith("5 more agents")
    assert lines[-4].startswith("aaa0")
    assert len(lines) <= 5


def G_exactly_one_agent_cut_W_a_frame_is_drawn_T_the_count_is_singular():
    trees = [one_agent("aaaa1111", 1), one_agent("bbbb2222", 2)]
    lines = lines_for(trees, size=(110, 4))
    assert lines == [lines[0], "… 1 more agent", "", lines[-1]]
    assert lines[0].startswith("1111")


def G_a_pane_with_no_room_above_the_footer_W_a_frame_is_drawn_T_the_footer_alone_or_nothing():
    trees = [one_agent("aaaa1111", 1)]
    assert lines_for(trees, size=(110, 2)) == [lines_for(trees)[-1]]
    assert lines_for(trees, size=(110, 1)) == [lines_for(trees)[-1]]
    assert lines_for(trees, size=(110, 0)) == []


def G_more_agents_than_the_panel_draws_W_a_frame_is_drawn_T_the_dearest_five():
    lines = lines_for([over_the_cap()])
    assert [line.split()[1] for line in lines[1:6]] \
        == ["kid7", "kid6", "kid5", "kid4", "kid3"]
    assert [line.split()[0] for line in lines[1:6]] == ["\u251c\u2500"] * 4 + ["\u2514\u2500"]
    assert lines[6] == "\u2026 3 more agents"


def G_one_agent_over_the_cap_W_a_frame_is_drawn_T_the_count_is_singular():
    assert lines_for([over_the_cap(count=6)])[6] == "\u2026 1 more agent"


def G_a_skills_line_on_an_agent_left_out_W_a_frame_is_drawn_T_neither_is_drawn():
    lines = lines_for([over_the_cap(skills=[triggered("kid0", "notes")])])
    assert "notes" not in "\n".join(lines)
    assert lines[6] == "\u2026 3 more agents"


def G_two_sessions_over_the_cap_W_a_frame_is_drawn_T_each_carries_its_own_count():
    lines = lines_for([over_the_cap(),
                       over_the_cap("bbbb2222", count=7, first_id=20)])
    assert lines[6] == "\u2026 3 more agents"
    assert lines[7] == ""
    assert lines[14] == "\u2026 2 more agents"


def G_a_tree_over_the_cap_in_a_short_pane_W_a_frame_is_drawn_T_one_count_covers_both():
    lines = lines_for([over_the_cap()], size=(110, 6))
    assert lines[-3] == "\u2026 6 more agents"
    assert len(lines) == 6


def G_a_pane_narrower_than_the_count_W_a_frame_is_drawn_T_both_counts_are_cut_to_it():
    capped = lines_for([over_the_cap()], size=(10, 40))
    cut = lines_for([over_the_cap()], size=(10, 6))
    assert capped[6] == "… 3 more …"
    assert cut[-3] == "… 6 more …"
    assert all(len(line) <= 10 for line in capped + cut)


def G_a_tree_over_the_cap_W_the_footer_is_drawn_T_it_still_counts_every_agent():
    assert lines_for([over_the_cap()])[-1].startswith("9 agents \u00b7 ")


def G_a_tree_cut_where_box_drawing_cannot_encode_W_a_frame_is_drawn_T_ascii_marks():
    assert lines_for([over_the_cap()], unicode_safe=False)[6] \
        == "... 3 more agents"


def G_no_cap_W_a_frame_is_drawn_T_every_agent_has_a_line_and_nothing_is_counted():
    lines = panel_format.frames([over_the_cap()], *ROOMY, decorated=False,
                                cap=None)
    assert [line.split()[1].split("/")[0] for line in lines[1:9]] \
        == ["kid{}".format(index) for index in range(8)]
    assert "more agent" not in "\n".join(lines)


def G_no_cap_in_a_short_pane_W_a_frame_is_drawn_T_the_pane_still_cuts_and_counts():
    lines = panel_format.frames([over_the_cap()], 110, 6, decorated=False,
                                cap=None)
    assert lines[-3] == "\u2026 6 more agents"
    assert len(lines) == 6


def G_no_sessions_at_all_W_a_frame_is_drawn_T_it_is_a_footer_and_nothing_raises():
    lines = lines_for([])
    assert lines[-1].startswith("0 sessions · 0 agents · 0 files")
    assert lines == ["", lines[-1]]


def G_a_narrow_pane_and_two_sessions_W_a_frame_is_drawn_T_no_line_is_wider_than_the_pane():
    trees = [one_agent("aaaa1111", 1, chars=4938268),
             one_agent("bbbb2222", 2, chars=395060)]
    assert all(len(line) <= 40 for line in lines_for(trees, size=(40, 20)))


def G_an_agent_on_opus_W_its_line_is_drawn_T_only_the_opus_estimate_is_on_it():
    line = lines_for([one_agent("aaaa1111", 1, model="opus")])[0]
    assert "135 Op" in line
    assert "100" not in line
    assert "So" not in line


def G_a_full_model_id_rather_than_an_alias_W_a_line_is_drawn_T_it_reads_the_same_column():
    line = lines_for([one_agent("aaaa1111", 1, model="claude-opus-5")])[0]
    assert "135 Op" in line


def G_an_agent_on_haiku_W_a_line_is_drawn_T_it_is_costed_as_sonnet_and_named_haiku():
    line = lines_for([one_agent("aaaa1111", 1, model="haiku")])[0]
    assert "100 Ha" in line
    assert "So" not in line
    assert "135" not in line


def G_a_model_naming_no_family_W_a_line_is_drawn_T_the_unit_is_the_column():
    line = lines_for([one_agent("aaaa1111", 1, model="<synthetic>")])[0]
    assert "100 So" in line
    assert "?" not in line


def G_an_agent_that_never_said_what_it_ran_W_a_line_is_drawn_T_the_unit_is_marked():
    line = lines_for([built("aaaa1111", [totals(MAIN_AGENT_ID, 1)])])[0]
    assert "100 ?? " in line
    assert "135" not in line


def G_an_agent_that_never_said_what_it_ran_W_a_painted_line_is_drawn_T_two_red_question_marks():
    line = lines_for([built("aaaa1111", [totals(MAIN_AGENT_ID, 1)])],
                     decorated=True)[0]
    assert ansi.paint("??", ansi.RED) in line


def G_a_session_of_two_models_W_a_frame_is_drawn_T_each_line_names_its_own():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1, chars=400),
                    totals("child", 2, chars=800, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "claude-opus-5", 1),
                           ran("child", "sonnet", 2)])]
    lines = lines_for(trees)
    assert "135 Op" in lines[0]
    assert "200 So" in lines[1]


def G_a_session_of_two_models_W_a_frame_is_drawn_T_the_footer_carries_one_sum_each():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1, chars=400),
                    totals("child", 2, chars=800, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "opus", 1),
                           ran("child", "sonnet", 2)])]
    footer = lines_for(trees)[-1]
    assert "200 So" in footer
    assert "135 Op" in footer


def G_one_family_has_an_unmeasured_read_W_the_footer_is_drawn_T_only_that_figure_says_at_least():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1, chars=400),
                    totals("child", 2, chars=800, unmeasured=1,
                           parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "opus", 1),
                           ran("child", "sonnet", 2)])]
    footer = lines_for(trees)[-1]
    assert "200+ So" in footer
    assert "135 Op" in footer


def G_a_frame_of_two_families_W_it_is_drawn_T_the_figures_still_line_up():
    trees = [one_agent("aaaa1111", 1, model="sonnet"),
             one_agent("bbbb2222", 2, model="opus")]
    lines = lines_for(trees)
    assert lines[0].index("So") == lines[2].index("Op")


def G_an_agent_that_read_nothing_W_its_line_is_drawn_T_both_figures_are_null():
    trees = [built("aaaa1111", [totals("child", 1, parent="ghost")],
                   models=[ran("ghost", "opus", 1)])]
    line = lines_for(trees)[1]
    assert "null files" in line
    assert "null Op" in line
    assert line.endswith("null ctx")


def G_a_null_figure_W_a_painted_line_is_drawn_T_it_is_grey():
    line = lines_for([one_agent("aaaa1111", 1)], decorated=True)[0]
    assert line.endswith(ansi.paint("null", ansi.GRAY) + " "
                         + ansi.paint("ctx", ansi.GRAY))


def G_a_read_nobody_measured_W_a_line_is_drawn_T_a_plus_follows_the_figure():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1, files=3,
                                       unmeasured=1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet")])]
    assert "3 files->100+ So" in lines_for(trees)[0]
    assert ("100" + ansi.paint("+", ansi.GRAY)
            in lines_for(trees, decorated=True)[0])


def G_a_named_agent_W_its_line_is_drawn_T_the_name_follows_the_id_after_a_slash():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                           ran("bbbb3f2a", "sonnet", 2)],
                   names=[called("bbbb3f2a", agent_name="Explore",
                                 last_id=2)])]
    assert lines_for(trees)[1].startswith("└─ 3f2a/Explore")


def G_a_named_session_W_its_line_is_drawn_T_the_name_follows_the_session_id():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID,
                                 session_name="logger session 3")])]
    assert lines_for(trees)[0].startswith("1111/logger session 3")


def G_an_agent_nothing_named_W_its_line_is_drawn_T_it_carries_no_separator():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]
    line = lines_for(trees)[0]
    assert line.startswith("1111 ")
    assert "/" not in line


def G_a_name_longer_than_the_limit_W_a_line_is_drawn_T_its_front_survives():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID, session_name="a" * 40)])]
    assert lines_for(trees)[0].startswith(
        "1111/" + "a" * (panel_format.NAME_LIMIT - 1) + "…")


def G_an_unresolved_agent_W_its_line_is_drawn_T_a_red_mark_follows_the_id_before_the_name():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb3f2a", 2, parent=UNKNOWN_PARENT_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                           ran("bbbb3f2a", "sonnet", 2)],
                   names=[called("bbbb3f2a", agent_name="Explore",
                                 last_id=2)])]
    assert lines_for(trees)[1].startswith("└─ 3f2a ?/Explore")
    painted = lines_for(trees, decorated=True)[1]
    assert ansi.paint("3f2a", ansi.DARK_GREEN) + ansi.paint(" ?", ansi.RED) \
        in painted


def G_an_agent_that_triggered_skills_W_a_frame_is_drawn_T_they_are_on_the_line_below():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID)],
                   skills=[triggered("bbbb3f2a", "todo"),
                           triggered("bbbb3f2a", "notes")],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                           ran("bbbb3f2a", "sonnet", 2)])]
    lines = lines_for(trees)
    assert lines[1].startswith("└─ 3f2a")
    assert lines[2] == "     todo, notes"


def G_an_agent_that_triggered_skills_W_a_painted_frame_is_drawn_T_the_line_is_yellow():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   skills=[triggered(MAIN_AGENT_ID, "notes")],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]
    assert lines_for(trees, decorated=True)[1] \
        == ansi.paint("  ", ansi.DARK_BROWN) + ansi.paint("notes", ansi.YELLOW)


def G_an_agent_with_siblings_below_it_W_its_skills_line_is_drawn_T_the_bars_continue():
    lines = lines_for([three_agents_with_skills()])
    assert lines[1].startswith("├─ 3f2a")
    assert lines[2] == "│    notes"
    assert lines[3].startswith("└─ 7e15")


def G_an_agent_with_skills_and_children_W_the_frame_is_drawn_T_the_child_still_indents():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID),
                    totals("cccc9b71", 3, parent="bbbb3f2a")],
                   skills=[triggered("bbbb3f2a", "notes")],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                           ran("bbbb3f2a", "sonnet", 2),
                           ran("cccc9b71", "sonnet", 3)])]
    lines = lines_for(trees)
    assert lines[1].startswith("└─ 3f2a")
    assert lines[2] == "     notes"
    assert lines[3].startswith("   └─ 9b71")


def G_a_long_skill_list_W_a_frame_is_drawn_T_it_does_not_move_the_numbers():
    names = ["skill-{}".format(index) for index in range(12)]
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   skills=[triggered(MAIN_AGENT_ID, name) for name in names],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]
    plain = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]
    assert lines_for(trees)[0] == lines_for(plain)[0]


def G_a_skills_line_among_those_cut_W_the_frame_is_drawn_T_it_is_not_counted_as_an_agent():
    ids = ["agent{}".format(index) for index in range(5)]
    rows = [totals(MAIN_AGENT_ID, 1)] + [
        totals(agent_id, index + 2, parent=MAIN_AGENT_ID)
        for index, agent_id in enumerate(ids)]
    trees = [built("aaaa1111", rows,
                   skills=[triggered("agent0", "notes")],
                   models=[ran(agent_id, "sonnet", 1)
                           for agent_id in [MAIN_AGENT_ID] + ids])]
    lines = lines_for(trees, size=(110, 5))
    assert lines[-3].endswith("4 more agents")


def G_a_pane_too_narrow_for_a_name_W_the_line_is_drawn_T_the_id_survives_it():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1, chars=4938268)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID,
                                 session_name="logger session 3")])]
    lines = lines_for(trees, size=(40, 20))
    assert lines[0].startswith("1111")
    assert all(len(line) <= 40 for line in lines)


def G_a_named_session_that_does_not_fit_W_the_line_is_drawn_T_the_name_is_cut_and_the_id_keeps_its_colour():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID,
                                 session_name="logger session 3")])]
    plain = lines_for(trees, size=(31, 20))[0]
    painted = lines_for(trees, size=(31, 20), decorated=True)[0]
    assert plain.startswith("1111/logger sessio…")
    assert painted.startswith(ansi.paint("1111", ansi.GREEN)
                              + ansi.paint("/logger sessio…", ansi.GREEN))


def G_a_named_session_with_no_room_for_a_name_W_the_line_is_drawn_T_the_bare_id_stands():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID,
                                 session_name="logger session 3")])]
    painted = lines_for(trees, size=(8, 20), decorated=True)[0]
    assert painted == ansi.paint("1111", ansi.GREEN)


def G_an_identity_that_does_not_fit_W_the_line_is_drawn_T_the_cut_drops_its_decoration():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                           ran("bbbb3f2a", "sonnet", 2)])]
    assert lines_for(trees, size=(6, 20), decorated=True)[1] == "└─ 3f…"
    assert lines_for(trees, size=(3, 20), decorated=True)[0] == "11…"


def compacted(session_name=None, count=2):
    """A session whose main thread read once, named or not, that has
    compacted `count` times."""
    return built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                 models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                 names=[called(MAIN_AGENT_ID, session_name=session_name)],
                 compactions=count)


def G_a_session_that_compacted_twice_W_its_line_is_drawn_T_the_count_follows_the_name():
    plain = lines_for([compacted("notes")])[0]
    painted = lines_for([compacted("notes")], decorated=True)[0]
    assert plain.startswith("1111/notes compacted 2× ")
    assert " " + ansi.paint("compacted", ansi.GRAY) + " 2× " in painted


def G_a_session_that_never_compacted_W_its_line_is_drawn_T_no_count_is_printed():
    assert "compacted" not in lines_for([compacted("notes", count=0)])[0]


def G_a_compacted_session_whose_name_does_not_fit_W_the_line_is_drawn_T_the_name_is_cut_and_the_count_kept():
    lines = lines_for([compacted("logger session 3")], size=(42, 20))
    assert lines[0].startswith("1111/logger sess… compacted 2× ")
    assert all(len(line) <= 42 for line in lines)


def G_a_compacted_session_with_no_room_for_the_count_W_the_line_is_drawn_T_it_is_dropped_whole():
    line = lines_for([compacted("logger session 3")], size=(28, 20))[0]
    assert line.startswith("1111/logger ses… ")
    assert "compact" not in line


def G_a_compacted_session_where_box_drawing_cannot_encode_W_its_line_is_drawn_T_an_x_counts_it():
    line = lines_for([compacted()], unicode_safe=False)[0]
    assert line.startswith("1111 compacted 2x ")


def compacted_subagent(name="Explore", count=2):
    """A session whose first child compacted `count` times and whose second
    never did, both named."""
    return built("aaaa1111",
                 [totals(MAIN_AGENT_ID, 1),
                  totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID),
                  totals("cccc7e15", 3, parent=MAIN_AGENT_ID)],
                 models=[ran(agent_id, "sonnet")
                         for agent_id in (MAIN_AGENT_ID, "bbbb3f2a",
                                          "cccc7e15")],
                 names=[called("bbbb3f2a", name, last_id=2),
                        called("cccc7e15", "runner", last_id=3)],
                 compacted_agents={"bbbb3f2a": count})


def G_a_subagent_that_compacted_twice_W_its_line_is_drawn_T_the_count_follows_its_name():
    plain = lines_for([compacted_subagent()])
    painted = lines_for([compacted_subagent()], decorated=True)
    assert plain[1].startswith("├─ 3f2a/Explore compacted 2× ")
    assert " " + ansi.paint("compacted", ansi.GRAY) + " 2× " in painted[1]
    assert "compacted" not in plain[0]


def G_a_subagent_that_never_compacted_W_its_line_is_drawn_T_no_count_is_printed():
    assert "compacted" not in lines_for([compacted_subagent()])[2]


def G_a_compacted_subagent_whose_name_does_not_fit_W_the_line_is_drawn_T_the_name_is_cut_and_the_count_kept():
    lines = lines_for([compacted_subagent("logger session 3")], size=(60, 20))
    assert lines[1].startswith("├─ 3f2a/logger … compacted 2× ")
    assert all(len(line) <= 60 for line in lines)


def G_a_compacted_subagent_with_no_room_for_the_count_W_the_line_is_drawn_T_it_is_dropped_whole():
    line = lines_for([compacted_subagent("logger session 3")],
                     size=(50, 20))[1]
    assert line.startswith("├─ 3f2a/logger ses… ")
    assert "compact" not in line


def G_the_main_thread_was_measured_W_a_frame_is_drawn_T_the_figure_sits_after_the_tokens():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1, files=142, chars=6423032)],
                   models=[ran(MAIN_AGENT_ID, "sonnet")],
                   contexts=[measured(MAIN_AGENT_ID, 383412)])]
    assert lines_for(trees)[0].endswith(
        "142 files->1.6M So    383.4k ctx")


def G_nothing_measured_an_agent_W_a_frame_is_drawn_T_it_prints_null_and_not_a_zero():
    assert lines_for([one_agent("aaaa1111", 1)])[0].endswith("null ctx")


def G_an_agent_read_nothing_but_was_measured_W_a_frame_is_drawn_T_only_the_reads_are_null():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   skills=[triggered("bbbb", "notes")],
                   models=[ran(MAIN_AGENT_ID, "sonnet")],
                   contexts=[measured("bbbb", 16284)])]
    lines = lines_for(trees)
    assert lines[1].endswith("null files->null ??    16.3k ctx")


def G_a_context_was_measured_W_the_footer_is_drawn_T_it_carries_no_context_total():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet")],
                   contexts=[measured(MAIN_AGENT_ID, 90000)]),
             built("bbbb2222", [totals(MAIN_AGENT_ID, 2)],
                   models=[ran(MAIN_AGENT_ID, "sonnet")],
                   contexts=[measured(MAIN_AGENT_ID, 12000)])]
    footer = lines_for(trees)[-1]
    assert "ctx" not in footer
    assert "102,000" not in footer


def G_a_pane_too_narrow_for_three_columns_W_a_frame_is_drawn_T_only_the_context_stays():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1, files=142,
                                       chars=6423032)],
                   models=[ran(MAIN_AGENT_ID, "sonnet")],
                   contexts=[measured(MAIN_AGENT_ID, 383412)])]
    assert lines_for(trees, size=(48, 40))[0].endswith(
        "142 files->1.6M So    383.4k ctx")
    context_only = lines_for(trees, size=(47, 40))[0]
    assert "files" not in context_only
    assert "So" not in context_only
    assert context_only.endswith("1111" + " " * 33 + "383.4k ctx")
    assert lines_for(trees, size=(25, 40))[0] == "1111"


def G_an_agent_that_logged_an_effort_W_a_frame_is_drawn_T_it_follows_the_model_after_a_slash():
    trees = [one_agent("aaaa1111", 1, model="claude-opus-5", effort="xhigh")]
    assert "Op/xhi" in lines_for(trees)[0]
    assert (ansi.paint("Op", ansi.PURPLE) + ansi.paint("/xhi", ansi.GRAY)
            in lines_for(trees, decorated=True)[0])


def G_an_agent_on_a_model_that_takes_no_effort_W_a_frame_is_drawn_T_none_is_printed_as_the_answer_it_is():
    trees = [one_agent("aaaa1111", 1, model="claude-haiku-4-5", effort="none")]
    assert "Ha/non" in lines_for(trees)[0]


def G_an_agent_nothing_observed_an_effort_for_W_a_frame_is_drawn_T_the_model_word_stands_alone():
    line = lines_for([one_agent("aaaa1111", 1, model="claude-sonnet-5")])[0]
    assert "So" in line
    assert "/" not in line.split("So")[1]


def G_an_agent_carrying_the_effort_marker_W_a_frame_is_drawn_T_the_marker_is_left_off_too():
    trees = [one_agent("aaaa1111", 1, model="claude-sonnet-5",
                       effort=UNKNOWN_EFFORT)]
    line = lines_for(trees)[0]
    assert UNKNOWN_EFFORT not in line
    assert "So" in line
    assert "/" not in line


def G_an_agent_whose_model_was_never_recorded_but_whose_effort_was_W_a_frame_is_drawn_T_both_marks_survive():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   efforts=[at(MAIN_AGENT_ID, "low")])]
    assert "??/low" in lines_for(trees)[0]


def G_two_agents_at_two_efforts_W_a_frame_is_drawn_T_the_token_column_is_wide_enough_for_the_longer():
    trees = [one_agent("aaaa1111", 1, model="claude-opus-5", effort="xhigh"),
             one_agent("bbbb2222", 2, model="claude-haiku-4-5", effort="none")]
    lines = lines_for(trees)
    assert "Op/xhi" in lines[0]
    assert "Ha/non" in lines[2]
    assert all(len(line) <= ROOMY[0] for line in lines)


def G_two_agents_whose_unit_words_differ_in_width_W_a_frame_is_drawn_T_the_column_after_them_still_lines_up():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb", 2, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "claude-opus-5"),
                           ran("bbbb", "claude-haiku-4-5", last_id=2)],
                   efforts=[at(MAIN_AGENT_ID, "xhigh"), at("bbbb", "none", 2)],
                   contexts=[measured(MAIN_AGENT_ID, 48210),
                             measured("bbbb", 12800, last_id=2)])]
    lines = lines_for(trees)
    assert "Op/xhi" in lines[0]
    assert "Ha/non" in lines[1]
    assert lines[0].index("ctx") == lines[1].index("ctx")


def G_a_pane_narrower_than_the_label_floor_W_a_frame_is_drawn_T_nothing_is_wider_than_asked():
    trees = [one_agent("aaaa1111", 1)]
    for width in range(0, 13):
        lines = lines_for(trees, size=(width, 40))
        assert max(len(line) for line in lines) <= width


def G_a_label_that_fits_the_floor_W_the_pane_has_room_for_no_columns_T_the_floor_holds():
    trees = [one_agent("aaaa1111", 1)]
    assert lines_for(trees, size=(24, 40))[0] == "1111" + " " * 12 + "null ctx"
    assert lines_for(trees, size=(23, 40))[0] == "1111"


def G_an_eighty_column_pane_W_the_footer_is_drawn_T_the_clock_is_not_what_is_cut():
    lines = lines_for([one_agent("aaaa1111", 1)], size=(80, 40))
    assert lines[-1].endswith(clock.footer_clock(READ_AT))


def G_two_sessions_read_at_different_times_W_the_footer_is_drawn_T_the_clock_is_the_latest():
    later = "2026-08-30T15:00:00+00:00"
    trees = [one_agent("aaaa1111", 1),
             built("bbbb2222", [totals(MAIN_AGENT_ID, 2)._replace(
                 last_read_at=later)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 2)])]
    assert lines_for(trees)[-1].endswith(clock.footer_clock(later))


def G_a_footer_W_it_is_painted_T_the_whole_line_is_grey():
    line = lines_for([one_agent("aaaa1111", 1)], decorated=True)[-1]
    plain = lines_for([one_agent("aaaa1111", 1)])[-1]
    assert line == ansi.paint(plain, ansi.GRAY)


def G_an_agent_named_the_unknown_marker_W_its_line_is_drawn_T_the_marker_is_not_drawn():
    trees = [built("aaaa1111",
                   [totals(MAIN_AGENT_ID, 1),
                    totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                           ran("bbbb3f2a", "sonnet", 2)],
                   names=[called("bbbb3f2a", agent_name=UNKNOWN_AGENT_NAME,
                                 last_id=2)])]
    lines = lines_for(trees)
    assert UNKNOWN_AGENT_NAME not in "\n".join(lines)
    assert lines[1].startswith("└─ 3f2a ")


def G_a_name_of_thirty_characters_W_a_line_is_drawn_T_it_stands_whole():
    name = "b" * 30
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID, session_name=name)])]
    assert lines_for(trees)[0].startswith("1111/" + name + " ")


def G_a_subagent_described_past_thirty_characters_W_a_line_is_drawn_T_cut_at_thirty():
    trees = [three_agents_with_skills(
                 names=[called("cccc7e15", agent_name="c" * 40, last_id=3)])]
    line = next(line for line in lines_for(trees) if "7e15/" in line)
    assert "7e15/" + "c" * 29 + "… " in line


def G_a_stdout_that_cannot_encode_box_drawing_W_a_frame_is_drawn_T_ascii_marks_stand_in():
    trees = [three_agents_with_skills(
                 names=[called("cccc7e15", agent_name="a" * 40, last_id=3)]),
             one_agent("dddd4444", 4)]
    lines = lines_for(trees, size=(110, 7), unicode_safe=False)
    assert lines[1].startswith("+- 3f2a")
    assert lines[2] == "|    notes"
    assert lines[3].startswith(
        "\\- 7e15/" + "a" * (panel_format.NAME_LIMIT - 3) + "...")
    assert lines[4] == "... 1 more agent"
    assert " | " in lines[-1]
    assert "·" not in "\n".join(lines)


def G_a_plain_frame_W_compared_with_the_painted_one_T_only_the_escapes_differ():
    trees = [every_decoration(), one_agent("dddd4444", 4)]
    plain = lines_for(trees, size=(60, 6))
    painted = lines_for(trees, size=(60, 6), decorated=True)
    assert not any("\033" in line for line in plain)
    assert any("\033" in line for line in painted)
    assert stripped(painted) == plain


def G_a_cell_W_number_is_asked_T_the_three_shapes_a_figure_takes():
    assert panel_format.number(None, 0, ansi.PLAIN) == ("null", "null")
    assert panel_format.number(0, 0, ansi.PLAIN) == ("0", "0")
    assert panel_format.number(1234, 2, ansi.PLAIN) == ("1.2k+", "1.2k+")
    assert panel_format.number(1234, 2) == (
        "1.2k+", "1.2k" + ansi.paint("+", ansi.GRAY))


def G_an_id_W_last4_is_asked_T_its_tail():
    assert panel_format.last4("abcd1234") == "1234"
    assert panel_format.last4("ab") == "ab"


def G_an_agent_known_only_from_events_W_a_frame_is_drawn_T_it_draws_null_null_under_its_parent():
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet")],
                   agents=[AgentSeen("kid", MAIN_AGENT_ID, 1)])]
    lines = lines_for(trees)
    assert lines[1].startswith("└─ kid ")
    assert lines[1].endswith("null files->null ??    null ctx")
    assert lines[-1].startswith("2 agents · 1 files")


def linked_lines(pages, decorated=True):
    """One session's frame with its ids pointing into `pages`."""
    return panel_format.frames([one_agent("aaaa1111", 1)], ROOMY[0], ROOMY[1],
                               decorated=decorated, pages=pages)


def G_no_pages_W_a_frame_is_drawn_T_no_id_carries_a_link():
    assert "\033]8;" not in "".join(linked_lines(None))


def G_a_page_for_the_session_W_a_frame_is_drawn_T_the_session_id_links_to_it():
    line = linked_lines({"aaaa1111": "/tmp/session-aaaa1111.html"})[0]
    assert "\033]8;id=aaaa1111;file:///tmp/session-aaaa1111.html#main" in line


_MAIN_LINK = "\033]8;id=aaaa1111;file:///tmp/session-aaaa1111.html#main\033\\"
_CLOSE_LINK = "\033]8;;\033\\"


def named_linked_line(width):
    """A named session's line, its id and name pointing into its page."""
    trees = [built("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                   models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                   names=[called(MAIN_AGENT_ID,
                                 session_name="logger session 3")])]
    return panel_format.frames(
        trees, width, ROOMY[1], decorated=True,
        pages={"aaaa1111": "/tmp/session-aaaa1111.html"})[0]


def G_a_named_session_with_a_page_W_its_line_is_drawn_T_the_name_links_there_too():
    line = named_linked_line(ROOMY[0])
    assert (_MAIN_LINK + ansi.paint("1111", ansi.GREEN) + _CLOSE_LINK
            + _MAIN_LINK + ansi.paint("/", ansi.DARK_BROWN)
            + ansi.paint("logger session 3", ansi.GREEN) + _CLOSE_LINK
            in line)


def G_a_named_session_with_a_page_W_its_name_is_cut_T_the_cut_name_still_links():
    line = named_linked_line(31)
    assert (_MAIN_LINK + ansi.paint("/logger sessio…", ansi.GREEN)
            + _CLOSE_LINK in line)


def G_a_linked_id_W_the_line_is_drawn_T_the_link_is_closed_before_the_numbers():
    line = linked_lines({"aaaa1111": "/tmp/session-aaaa1111.html"})[0]
    assert line.index("\033]8;;") < line.index("files")


def G_a_page_for_one_session_W_two_are_drawn_T_only_that_one_links():
    trees = [one_agent("aaaa1111", 1), one_agent("bbbb2222", 2)]
    lines = panel_format.frames(trees, ROOMY[0], ROOMY[1], decorated=True,
                                pages={"aaaa1111": "/tmp/a.html"})
    assert "\033]8;" in lines[0]
    assert "\033]8;" not in lines[1]


def unlinked(lines):
    """The lines with their OSC 8 sequences taken out, which `stripped` does
    not touch: it is the colour stripper and a link is not a colour."""
    return [re.sub("\033\\]8;[^\033]*\033\\\\", "", line) for line in lines]


def G_a_linked_frame_W_its_plain_text_is_read_T_the_widths_are_unchanged():
    pages = {"aaaa1111": "/tmp/session-aaaa1111.html"}
    assert (stripped(unlinked(linked_lines(pages)))
            == stripped(linked_lines(None)))


def G_a_session_in_a_worktree_W_a_frame_is_drawn_T_the_project_line_sits_above_its_tree():
    lines = lines_for([in_worktrees()])
    assert lines[0] == "harness/panel-search"
    assert lines[1].startswith("1111")


def G_a_session_outside_a_worktree_W_a_frame_is_drawn_T_the_project_alone():
    assert lines_for([in_worktrees(session="harness")])[0] == "harness"


def G_a_session_no_row_placed_W_a_frame_is_drawn_T_the_session_line_comes_first():
    lines = lines_for([in_worktrees(session=None, agent=None)])
    assert lines[0].startswith("1111")


def G_two_sessions_with_projects_W_a_frame_is_drawn_T_each_heads_its_own_tree():
    trees = [built(session_id, [totals(MAIN_AGENT_ID, 1)],
                   names=[called(MAIN_AGENT_ID, project=project)])
             for session_id, project in (("aaaa1111", "harness"),
                                         ("bbbb2222", "trading"))]
    lines = lines_for(trees)
    assert [lines[0], lines[2], lines[3]] == ["harness", "", "trading"]
    assert lines[4].startswith("2222")


def G_a_project_longer_than_any_label_W_a_frame_is_drawn_T_it_is_whole_and_moves_no_column():
    long_one = "harness/project-name-above-sessions-and-then-some"
    lines = lines_for([in_worktrees(session=long_one)], size=(60, 40))
    assert lines[0] == long_one
    assert lines[1:] == lines_for([in_worktrees()], size=(60, 40))[1:]


def G_a_pane_narrower_than_the_project_W_a_frame_is_drawn_T_it_is_cut_with_an_ellipsis():
    tree_drawn = in_worktrees()
    assert lines_for([tree_drawn], size=(14, 40))[0] == "harness/panel\u2026"
    painted = lines_for([tree_drawn], size=(14, 40), decorated=True)[0]
    assert painted == ansi.paint("harness/panel\u2026", ansi.CYAN)


def G_a_project_line_W_a_frame_is_painted_T_cyan_apart_from_the_green_session():
    lines = lines_for([in_worktrees()], decorated=True)
    assert lines[0] == ansi.paint("harness/panel-search", ansi.CYAN)
    assert lines[1].startswith(ansi.paint("1111", ansi.GREEN))


def G_an_agent_in_its_own_worktree_W_a_frame_is_drawn_T_a_line_under_it_inside_the_guides():
    lines = lines_for([in_worktrees(
        skills=[triggered("bbbb3f2a", "notes")])])
    assert lines[2].startswith("├─ 3f2a/Explore")
    assert lines[3] == "│    \u2302 agent-ae817c"
    assert lines[4] == "│    notes"
    assert lines[5].startswith("│  └─ 9b71")
    assert lines[6].startswith("└─ 7e15")


def G_an_agent_in_the_sessions_worktree_W_a_frame_is_drawn_T_no_line_of_its_own():
    lines = lines_for([in_worktrees(agent="harness/panel-search")])
    assert not [line for line in lines if "\u2302" in line]


def G_a_worktree_longer_than_a_name_may_be_W_a_frame_is_drawn_T_it_is_not_cut_to_that():
    name = "telemetry-worktree-name-and-more"
    assert len(name) > panel_format.NAME_LIMIT
    lines = lines_for([in_worktrees(agent="harness/" + name)])
    assert lines[3] == "│    \u2302 " + name


def G_an_agents_worktree_W_a_frame_is_painted_T_the_line_is_grey_after_its_guides():
    line = lines_for([in_worktrees()], decorated=True)[3]
    assert line == (ansi.paint("│    ", ansi.DARK_BROWN)
                    + ansi.paint("\u2302 agent-ae817c", ansi.GRAY))


def G_a_worktree_where_box_drawing_cannot_encode_W_a_frame_is_drawn_T_an_ascii_mark():
    lines = lines_for([in_worktrees()], unicode_safe=False)
    assert lines[3] == "|    ^ agent-ae817c"


def G_project_and_worktree_lines_W_a_frame_is_drawn_T_no_pane_has_a_wider_one():
    trees = [in_worktrees(), every_decoration()]
    for width in range(1, 60):
        for line in stripped(lines_for(trees, size=(width, 40),
                                       decorated=True)):
            assert len(line) <= width


def G_a_pane_cut_below_a_project_line_W_a_frame_is_drawn_T_no_project_heads_nothing():
    trees = [in_worktrees(), in_worktrees(session="trading")]
    lines = lines_for(trees, size=(110, 11))
    assert "trading" not in lines
    assert lines[-3] == "\u2026 4 more agents"


def G_more_agents_than_the_cap_W_one_is_in_its_own_worktree_T_its_line_is_still_under_it():
    crowded = over_the_cap(names=[
        called(MAIN_AGENT_ID, project="harness"),
        called("kid7", last_id=2, project="harness/agent-7")])
    lines = lines_for([crowded])
    assert lines[2].startswith("├─ kid7")
    assert lines[3] == "│    \u2302 agent-7"


def laid_out(trees, size=ROOMY):
    return panel_format.laid_out(trees, size[0], size[1], decorated=False)


def G_a_session_line_W_laid_out_T_one_target_on_its_ctx_figure_and_unit():
    frame = laid_out([every_decoration()])
    [target] = frame.targets
    line = frame.lines[target.line]
    assert line.startswith("1111")
    assert line[target.start:target.end].strip() == "48.2k ctx"
    assert line[target.end:] == ""
    assert target.session_id == "aaaa1111"


def G_two_sessions_W_laid_out_T_a_target_each_on_its_own_session_line():
    frame = laid_out([three_agents_with_skills(), one_agent("bbbb2222", 9)])
    assert [(frame.lines[target.line][:4], target.session_id)
            for target in frame.targets] == [("1111", "aaaa1111"),
                                             ("2222", "bbbb2222")]
    assert all(frame.lines[target.line][target.start:target.end].strip()
               == "null ctx" for target in frame.targets)


def G_a_pane_too_narrow_for_ctx_W_laid_out_T_no_target():
    frame = laid_out([every_decoration()], (14, 40))
    assert "ctx" not in "".join(frame.lines)
    assert frame.targets == []


def G_a_session_line_cut_off_the_foot_W_laid_out_T_no_target_for_it():
    frame = laid_out([over_the_cap("aaaa1111"), one_agent("bbbb2222", 99)],
                     (110, 10))
    assert [target.session_id for target in frame.targets] == ["aaaa1111"]
    assert frame.lines == lines_for(
        [over_the_cap("aaaa1111"), one_agent("bbbb2222", 99)], (110, 10))


def G_pages_W_laid_out_T_the_frame_carries_the_pages_its_ids_link_into():
    pages = {"aaaa1111": "/tmp/session-aaaa1111.html"}
    frame = panel_format.laid_out([one_agent("aaaa1111", 1)], *ROOMY,
                                  pages=pages)
    assert frame.pages == pages
    assert laid_out([one_agent("aaaa1111", 1)]).pages is None
