"""Tests for session_panel_format: what one frame of the panel looks like.

Naming: G_<premise>_W_<action>_T_<assert>.

No database here. The formatter takes trees and returns lines, so every test
builds its trees with session_tree.build and asserts on text — undecorated,
because colour and hyperlinks are wrapped around the same characters and every
width decision here is made on the plain ones anyway.

These cover the rules a frame holding more than one session has to obey. A
frame holding exactly one is the ordinary case and is asserted against as well,
because the whole point of the stacking is that it left that frame alone.
"""

import file_read_store
import log_store
import session_panel_format
import session_tree
from log_store import MAIN_AGENT_ID

READ_AT = "2026-08-30T14:07:03.482516"

# Wide and tall enough that nothing is cut, except where a test is about the
# cutting.
ROOMY = (110, 40)


def totals(agent_id, first_id, files=1, sonnet=100, opus=130, parent=None,
           unmeasured=0):
    return file_read_store.AgentTotals(
        agent_id=agent_id, parent_agent_id=parent, files=files,
        sonnet_tokens=sonnet, opus_tokens=opus, unmeasured=unmeasured,
        first_id=first_id, last_read_at=READ_AT)


def tree(session_id, rows, skills=(), models=()):
    return session_tree.build(session_id, rows, skills, models)


def ran(agent_id, name, last_id=1):
    """One agent's model, as log_store.models_by_agent hands it over."""
    return log_store.AgentModel(agent_id=agent_id, model=name,
                                last_id=last_id)


def one_agent(session_id, first_id, sonnet=100, opus=130, files=1,
              model="sonnet"):
    """A session whose main thread read, and nothing else.

    A sonnet model by default, so a test that is not about models gets a
    single unmarked token column rather than the `sonnet?` an agent that never
    said what it ran would draw.
    """
    return tree(session_id, [totals(MAIN_AGENT_ID, first_id, files=files,
                                    sonnet=sonnet, opus=opus)],
                models=[ran(MAIN_AGENT_ID, model, first_id)])


def lines_for(trees, size=ROOMY):
    return session_panel_format.frames(
        [(one, None) for one in trees], size[0], size[1], decorated=False)


def G_two_sessions_W_a_frame_is_drawn_T_a_blank_line_sits_between_them_and_not_after():
    # given
    trees = [one_agent("aaaa1111", 1), one_agent("bbbb2222", 2)]

    # when
    lines = lines_for(trees)

    # then - one blank between the two trees, then the blank the footer always
    # sits behind. Nothing trails the last session's own rows.
    assert lines[0].startswith("session 1111")
    assert lines[1] == ""
    assert lines[2].startswith("session 2222")
    assert lines[3] == ""
    assert lines[4].startswith("2 sessions")
    assert len(lines) == 5


def G_one_session_W_a_frame_is_drawn_T_it_holds_no_separator_at_all():
    # given
    trees = [one_agent("aaaa1111", 1)]

    # when
    lines = lines_for(trees)

    # then
    assert lines[0].startswith("session 1111")
    assert lines[1] == ""
    assert lines[2].startswith("1 agent · ")
    assert len(lines) == 3


def G_one_session_W_frame_and_frames_are_both_asked_T_they_draw_the_same_thing():
    # given - frame() is the single-session entry point and must stay byte for
    # byte what it was, which it is because it goes through frames().
    only = one_agent("aaaa1111", 1)

    # when
    by_frame = session_panel_format.frame(only, ROOMY[0], ROOMY[1],
                                          decorated=False)
    by_frames = session_panel_format.frames([(only, None)], ROOMY[0],
                                            ROOMY[1], decorated=False)

    # then
    assert by_frame == by_frames


def G_one_session_reads_far_more_than_another_W_a_frame_is_drawn_T_both_use_the_widest_column():
    # given - a column that changed width halfway down the frame is not a
    # column, and two figures that cannot be compared by eye are worth less
    # than the few characters the widest one costs.
    trees = [one_agent("aaaa1111", 1, sonnet=5, opus=6),
             one_agent("bbbb2222", 2, sonnet=1234567, opus=1600000)]

    # when
    lines = lines_for(trees)

    # then
    assert lines[0].index("files") == lines[2].index("files")
    assert lines[0].index("sonnet") == lines[2].index("sonnet")


def G_two_sessions_W_a_frame_is_drawn_T_the_footer_leads_with_the_session_count():
    # given
    trees = [one_agent("aaaa1111", 1), one_agent("bbbb2222", 2)]

    # when
    footer = lines_for(trees)[-1]

    # then
    assert footer.startswith("2 sessions · 2 agents · ")


def G_one_session_W_a_frame_is_drawn_T_the_footer_carries_no_session_count():
    # given - the ordinary panel has to fit 80 columns, and the count is what
    # a frame holding several sessions pays for.
    trees = [one_agent("aaaa1111", 1)]

    # when
    footer = lines_for(trees)[-1]

    # then
    assert "session" not in footer


def G_three_sessions_W_a_frame_is_drawn_T_the_footer_sums_every_one_of_them():
    # given
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130, files=2),
             one_agent("bbbb2222", 2, sonnet=200, opus=260, files=3),
             one_agent("cccc3333", 3, sonnet=300, opus=390, files=4)]

    # when
    footer = lines_for(trees)[-1]

    # then - one figure, because all three sessions ran the one model. The
    # opus estimate of the same reads is a number nobody paid.
    assert "3 sessions · 3 agents · 9 files · 600 sonnet" in footer
    assert "opus" not in footer


def G_one_session_measured_and_one_not_W_a_frame_is_drawn_T_the_footer_says_at_least():
    # given - a NULL estimate is never summed as a zero, and the frame has to
    # say the total is a floor rather than the whole cost.
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130),
             tree("bbbb2222", [totals(MAIN_AGENT_ID, 2, sonnet=None,
                                      opus=None, unmeasured=1)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 2)])]

    # when
    footer = lines_for(trees)[-1]

    # then
    assert "100+ sonnet" in footer


def G_more_sessions_than_the_pane_is_tall_W_a_frame_is_drawn_T_the_blank_lines_are_not_counted_as_agents():
    # given - the dropped count is the only number on that line, and a frame
    # calling a gap an agent would be wrong about it.
    trees = [one_agent("aaaa{}".format(index), index) for index in range(6)]

    # when
    lines = lines_for(trees, size=(110, 5))

    # then - one session fits, five did not, and the count says five rather
    # than counting the blank lines that separated them
    drawn = sum(1 for line in lines if line.startswith("session "))
    assert drawn == 1
    assert lines[-3].endswith("5 more agents")
    assert lines[-4].startswith("session ")
    assert len(lines) <= 5


def G_no_sessions_at_all_W_a_frame_is_drawn_T_it_is_a_footer_and_nothing_raises():
    # given - the caller decides whether an empty frame is worth drawing, but
    # asking for one must not be an error.
    # when
    lines = lines_for([])

    # then
    assert lines[-1].startswith("0 sessions · 0 agents · 0 files")


def G_a_narrow_pane_and_two_sessions_W_a_frame_is_drawn_T_no_line_is_wider_than_the_pane():
    # given
    trees = [one_agent("aaaa1111", 1, sonnet=1234567, opus=1600000),
             one_agent("bbbb2222", 2, sonnet=98765, opus=128000)]

    # when
    lines = lines_for(trees, size=(40, 20))

    # then
    assert all(len(line) <= 40 for line in lines)


def G_an_agent_on_opus_W_its_line_is_drawn_T_only_the_opus_estimate_is_on_it():
    # given - the reads are the same reads either way, so costing them under
    # both models puts a number on the line that no agent ever paid.
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130, model="opus")]

    # when
    line = lines_for(trees)[0]

    # then
    assert "130 opus" in line
    assert "100" not in line
    assert "sonnet" not in line


def G_a_full_model_id_rather_than_an_alias_W_a_line_is_drawn_T_it_reads_the_same_column():
    # given - the `model` column holds whatever the harness said, which is an
    # alias from an Agent call and a full id from what the tool resolved.
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130,
                       model="claude-opus-5")]

    # when
    line = lines_for(trees)[0]

    # then
    assert "130 opus" in line


def G_a_model_outside_both_families_W_a_line_is_drawn_T_it_is_costed_as_sonnet():
    # given - token_estimate has one figure for every tokenizer that is not
    # opus's, so haiku reads the column named after where the number came from.
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130, model="haiku")]

    # when
    line = lines_for(trees)[0]

    # then
    assert "100 sonnet" in line
    assert "130" not in line


def G_an_agent_that_never_said_what_it_ran_W_a_line_is_drawn_T_the_unit_is_marked():
    # given - neither figure can be claimed as the right one, so the panel
    # shows the one the estimate measured and says the family is a fallback.
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1, sonnet=100,
                                      opus=130)])]

    # when
    line = lines_for(trees)[0]

    # then
    assert "100 sonnet?" in line
    assert "130" not in line


def G_a_session_of_two_models_W_a_frame_is_drawn_T_each_line_names_its_own():
    # given - one main thread on opus with a sonnet subagent under it, which
    # is the ordinary shape of this repo's own sessions.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1, sonnet=100, opus=130),
                   totals("child", 2, sonnet=200, opus=260,
                          parent=MAIN_AGENT_ID)],
                  models=[ran(MAIN_AGENT_ID, "claude-opus-5", 1),
                          ran("child", "sonnet", 2)])]

    # when
    lines = lines_for(trees)

    # then
    assert "130 opus" in lines[0]
    assert "200 sonnet" in lines[1]


def G_a_session_of_two_models_W_a_frame_is_drawn_T_the_footer_carries_one_sum_each():
    # given - two sums over two disjoint sets of agents, which is not the same
    # as one set of reads counted two ways and does not add up to anything.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1, sonnet=100, opus=130),
                   totals("child", 2, sonnet=200, opus=260,
                          parent=MAIN_AGENT_ID)],
                  models=[ran(MAIN_AGENT_ID, "opus", 1),
                          ran("child", "sonnet", 2)])]

    # when
    footer = lines_for(trees)[-1]

    # then
    assert "200 sonnet" in footer
    assert "130 opus" in footer


def G_one_family_has_an_unmeasured_read_W_the_footer_is_drawn_T_only_that_figure_says_at_least():
    # given - a read nobody measured on the sonnet side says nothing about
    # whether the opus total is whole.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1, sonnet=100, opus=130),
                   totals("child", 2, sonnet=200, opus=260, unmeasured=1,
                          parent=MAIN_AGENT_ID)],
                  models=[ran(MAIN_AGENT_ID, "opus", 1),
                          ran("child", "sonnet", 2)])]

    # when
    footer = lines_for(trees)[-1]

    # then
    assert "200+ sonnet" in footer
    assert "130 opus" in footer


def G_a_frame_of_two_families_W_it_is_drawn_T_the_figures_still_line_up():
    # given - the unit word differs per line now, and a column measured on the
    # narrower of the two would push the wider line past the pane.
    trees = [one_agent("aaaa1111", 1, model="sonnet"),
             one_agent("bbbb2222", 2, model="opus")]

    # when
    lines = lines_for(trees)

    # then - the figures are padded to one width; only the units differ
    assert lines[0].index("sonnet") == lines[2].index("opus")


def G_an_agent_that_read_nothing_W_its_line_is_drawn_T_both_figures_are_null():
    # given - a synthesised agent has no totals at all, which is not the same
    # as totals that came to zero.
    trees = [tree("aaaa1111",
                  [totals("child", 1, parent="ghost")],
                  models=[ran("ghost", "opus", 1)])]

    # when
    line = lines_for(trees)[1]

    # then - the model is still known, so the unit is not marked
    assert "null files" in line
    assert "null opus" in line
