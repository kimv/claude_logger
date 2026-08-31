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
import session_poll
import session_tree
import time_utils
from log_values import MAIN_AGENT_ID, UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT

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


def tree(session_id, rows, skills=(), models=(), efforts=(), names=(),
         contexts=()):
    """One tree, from the lists a poll would have carried.

    Named rather than positional because build takes one record now, and every
    list in it starts with an agent_id — two in the wrong order used to build a
    plausible tree rather than raise.
    """
    return session_tree.build(session_id, session_poll.SessionPoll(
        read_totals=rows, skills=skills, models=models, efforts=efforts,
        names=names, contexts=contexts))


def measured(agent_id, tokens, last_id=1):
    """One agent's context, as log_store.context_by_agent hands it over.

    Already one row per agent where the other three helpers hand over one per
    distinct value, because a context size is a measurement rather than a claim
    and the store has nothing to leave for the tree to settle.
    """
    return log_store.AgentContext(agent_id=agent_id, context_tokens=tokens,
                                  last_id=last_id)


def ran(agent_id, name, last_id=1):
    """One agent's model, as log_store.models_by_agent hands it over."""
    return log_store.AgentModel(agent_id=agent_id, model=name,
                                last_id=last_id)


def at(agent_id, effort, last_id=1):
    """One agent's effort, as log_store.efforts_by_agent hands it over."""
    return log_store.AgentEffort(agent_id=agent_id, effort=effort,
                                 last_id=last_id)


def called(agent_id, agent_name=None, session_name=None, last_id=1):
    """One agent's names, as log_store.names_by_agent hands them over.

    Both default to None — the row an ordinary main thread writes, which names
    the session it belongs to and nothing about itself.
    """
    return log_store.AgentName(agent_id=agent_id, agent_name=agent_name,
                               session_name=session_name, last_id=last_id)


def triggered(agent_id, name, first_id=1):
    """One skill one agent reached for, as messages_by_agent hands it over."""
    return log_store.AgentMessage(agent_id=agent_id, message=name,
                                  first_id=first_id, uses=1)


def one_agent(session_id, first_id, sonnet=100, opus=130, files=1,
              model="sonnet", effort=None):
    """A session whose main thread read, and nothing else.

    A sonnet model by default, so a test that is not about models gets a
    single unmarked token column rather than the `sonnet?` an agent that never
    said what it ran would draw. No effort by default for the same reason —
    nothing observed one, so the unit word is the model alone and a test about
    something else is not reading past a `/low` it did not ask for.
    """
    return tree(session_id, [totals(MAIN_AGENT_ID, first_id, files=files,
                                    sonnet=sonnet, opus=opus)],
                models=[ran(MAIN_AGENT_ID, model, first_id)],
                efforts=() if effort is None
                else [at(MAIN_AGENT_ID, effort, first_id)])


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


def G_an_agent_on_haiku_W_a_line_is_drawn_T_it_is_costed_as_sonnet_and_named_haiku():
    # given - token_estimate has one figure for every tokenizer that is not
    # opus's, so haiku reads the sonnet column but must not be called sonnet.
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130, model="haiku")]

    # when
    line = lines_for(trees)[0]

    # then
    assert "100 haiku" in line
    assert "sonnet" not in line
    assert "130" not in line


def G_a_model_naming_no_family_W_a_line_is_drawn_T_the_unit_is_the_column():
    # given - an id this has never seen still reads the non-opus column, and
    # that column is the only word there is to print for it.
    trees = [one_agent("aaaa1111", 1, sonnet=100, opus=130,
                       model="<synthetic>")]

    # when
    line = lines_for(trees)[0]

    # then
    assert "100 sonnet" in line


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


def G_a_named_agent_W_its_line_is_drawn_T_the_name_follows_the_id_after_a_slash():
    # given - log_format's own shape for the same pair: the `/` means the
    # thing on the right says the thing on the left again.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1), totals("bbbb3f2a", 2,
                                                    parent=MAIN_AGENT_ID)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                          ran("bbbb3f2a", "sonnet", 2)],
                  names=[called("bbbb3f2a", agent_name="Explore",
                                last_id=2)])]

    # when
    lines = lines_for(trees)

    # then
    assert lines[1].startswith("└─ 3f2a/Explore")


def G_a_named_session_W_its_line_is_drawn_T_the_name_follows_the_session_id():
    # given - the name rides on the main thread's rows, which carry no agent
    # name of their own.
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                  names=[called(MAIN_AGENT_ID,
                                session_name="logger session 3")])]

    # when
    lines = lines_for(trees)

    # then
    assert lines[0].startswith("session 1111/logger session 3")


def G_an_agent_nothing_named_W_its_line_is_drawn_T_it_carries_no_separator():
    # given - the main thread of an ordinary session has no name, and that is
    # a fact about it rather than a gap to mark.
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]

    # when
    line = lines_for(trees)[0]

    # then
    assert line.startswith("session 1111 ")
    assert "/" not in line


def G_a_name_longer_than_the_limit_W_a_line_is_drawn_T_its_front_survives():
    # given - a name is written by a person or a model, so a wide pane is no
    # reason to print all forty characters of one.
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                  names=[called(MAIN_AGENT_ID,
                                session_name="a" * 40)])]

    # when
    line = lines_for(trees)[0]

    # then - twenty characters, the ellipsis included
    assert line.startswith("session 1111/" + "a" * 19 + "…")


def G_an_agent_that_triggered_skills_W_a_frame_is_drawn_T_they_are_on_the_line_below():
    # given - two ragged things after one id is one too many, so the skills
    # take a line of their own.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1), totals("bbbb3f2a", 2,
                                                    parent=MAIN_AGENT_ID)],
                  skills=[triggered("bbbb3f2a", "todo", 2),
                          triggered("bbbb3f2a", "notes", 3)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                          ran("bbbb3f2a", "sonnet", 2)])]

    # when
    lines = lines_for(trees)

    # then - in the order the agent first reached for each, and no figures
    assert lines[1].startswith("└─ 3f2a")
    assert lines[2] == "     todo, notes"


def G_an_agent_with_siblings_below_it_W_its_skills_line_is_drawn_T_the_bars_continue():
    # given - a skills line that broke the tree it sits inside would be worse
    # than no skills line.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1),
                   totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID),
                   totals("cccc7e15", 3, parent=MAIN_AGENT_ID)],
                  skills=[triggered("bbbb3f2a", "notes", 2)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                          ran("bbbb3f2a", "sonnet", 2),
                          ran("cccc7e15", "sonnet", 3)])]

    # when
    lines = lines_for(trees)

    # then - the bar at the agent's own level carries on down to its sibling
    assert lines[1].startswith("├─ 3f2a")
    assert lines[2] == "│    notes"
    assert lines[3].startswith("└─ 7e15")


def G_an_agent_with_skills_and_children_W_the_frame_is_drawn_T_the_child_still_indents():
    # given - the children come after the skills line and are deeper, so they
    # never make their parent's level continue on their account.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1),
                   totals("bbbb3f2a", 2, parent=MAIN_AGENT_ID),
                   totals("cccc9b71", 3, parent="bbbb3f2a")],
                  skills=[triggered("bbbb3f2a", "notes", 2)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                          ran("bbbb3f2a", "sonnet", 2),
                          ran("cccc9b71", "sonnet", 3)])]

    # when
    lines = lines_for(trees)

    # then
    assert lines[1].startswith("└─ 3f2a")
    assert lines[2] == "     notes"
    assert lines[3].startswith("   └─ 9b71")


def G_a_long_skill_list_W_a_frame_is_drawn_T_it_does_not_move_the_numbers():
    # given - the numbers are what the panel is watched for, and a skills line
    # carries no figures to line up with.
    names = ["skill-{}".format(index) for index in range(12)]
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  skills=[triggered(MAIN_AGENT_ID, name, index + 1)
                          for index, name in enumerate(names)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]
    plain = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1)])]

    # when
    with_skills = lines_for(trees)
    without = lines_for(plain)

    # then - the session line is byte for byte the one it was
    assert with_skills[0] == without[0]


def G_a_skills_line_among_those_cut_W_the_frame_is_drawn_T_it_is_not_counted_as_an_agent():
    # given - the dropped count is the only number on that line.
    rows = [totals(MAIN_AGENT_ID, 1)] + [
        totals("agent{}".format(index), index + 2, parent=MAIN_AGENT_ID)
        for index in range(5)]
    trees = [tree("aaaa1111", rows,
                  skills=[triggered("agent0", "notes", 2)],
                  models=[ran(agent_id, "sonnet", 1)
                          for agent_id in [MAIN_AGENT_ID] + [
                              "agent{}".format(index) for index in range(5)]])]

    # when - room for the session line and the first agent under it
    lines = lines_for(trees, size=(110, 5))

    # then - that agent's skills line was cut with the four agents below it,
    # and is not counted as a fifth
    assert lines[-3].endswith("4 more agents")


def G_a_pane_too_narrow_for_a_name_W_the_line_is_drawn_T_the_id_survives_it():
    # given - the label column is what gives way, and an id with no name is
    # still a usable line where a name with no id is not.
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1, sonnet=1234567)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1)],
                  names=[called(MAIN_AGENT_ID,
                                session_name="logger session 3")])]

    # when
    lines = lines_for(trees, size=(40, 20))

    # then
    assert lines[0].startswith("session 1111")
    assert all(len(line) <= 40 for line in lines)


# --- The context column ----------------------------------------------------

def G_the_main_thread_was_measured_W_a_frame_is_drawn_T_the_figure_sits_after_the_tokens():
    # given
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1, files=142, sonnet=1605758)],
                  models=[ran(MAIN_AGENT_ID, "sonnet")],
                  contexts=[measured(MAIN_AGENT_ID, 383412)])]

    # when
    lines = lines_for(trees)

    # then in full, with separators, because 118k cannot be read against 120k
    assert lines[0].endswith("142 files    1,605,758 sonnet    383,412 ctx")


def G_nothing_measured_an_agent_W_a_frame_is_drawn_T_it_prints_null_and_not_a_zero():
    # given an agent Claude Code started internally, which has no transcript
    trees = [one_agent("aaaa1111", 1)]

    # when
    lines = lines_for(trees)

    # then
    assert lines[0].endswith("null ctx")


def G_an_agent_read_nothing_but_was_measured_W_a_frame_is_drawn_T_only_the_reads_are_null():
    # given a subagent seen on a Skill Triggered row and nowhere else: the two
    # absences are independent, so neither may blank the other's figure.
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  skills=[triggered("bbbb", "notes")],
                  models=[ran(MAIN_AGENT_ID, "sonnet")],
                  contexts=[measured("bbbb", 16284)])]

    # when
    lines = lines_for(trees)

    # then
    assert lines[1].endswith("null files    null sonnet?    16,284 ctx")


def G_a_context_was_measured_W_the_footer_is_drawn_T_it_carries_no_context_total():
    # given two sessions, each with a window of its own
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  models=[ran(MAIN_AGENT_ID, "sonnet")],
                  contexts=[measured(MAIN_AGENT_ID, 90000)]),
             tree("bbbb2222", [totals(MAIN_AGENT_ID, 2)],
                  models=[ran(MAIN_AGENT_ID, "sonnet")],
                  contexts=[measured(MAIN_AGENT_ID, 12000)])]

    # when
    footer = lines_for(trees)[-1]

    # then contexts do not add up, so no sum of them reaches the frame
    assert "ctx" not in footer
    assert "102,000" not in footer


def G_a_pane_too_narrow_for_three_columns_W_a_frame_is_drawn_T_the_context_goes_first():
    # given
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1, files=142,
                                      sonnet=1605758)],
                  models=[ran(MAIN_AGENT_ID, "sonnet")],
                  contexts=[measured(MAIN_AGENT_ID, 383412)])]

    # when
    lines = lines_for(trees, size=(44, 40))

    # then a dropped column is visibly gone, where a cut figure would be a
    # wrong number - and the file count is the last thing kept.
    assert "ctx" not in lines[0]
    assert lines[0].endswith("142 files")


def G_an_agent_that_logged_an_effort_W_a_frame_is_drawn_T_it_follows_the_model_after_a_slash():
    # given - the pair field_display.PAIR_SEPARATOR is for, and the one the log
    # line already prints: a model and the effort it ran at read as one field
    trees = [one_agent("aaaa1111", 1, model="claude-opus-5", effort="xhigh")]

    # when
    lines = lines_for(trees)

    # then
    assert "opus/xhigh" in lines[0]


def G_an_agent_on_a_model_that_takes_no_effort_W_a_frame_is_drawn_T_none_is_printed_as_the_answer_it_is():
    # given - NO_EFFORT is haiku observed to have no effort parameter, which is
    # worth as much on a live panel as a level is
    trees = [one_agent("aaaa1111", 1, model="claude-haiku-4-5", effort="none")]

    # when
    lines = lines_for(trees)

    # then
    assert "haiku/none" in lines[0]


def G_an_agent_nothing_observed_an_effort_for_W_a_frame_is_drawn_T_the_model_word_stands_alone():
    # given - the panel's one dropped gap: a fourth marker in the unit column
    # would spend width saying a word this frame does not need is missing
    trees = [one_agent("aaaa1111", 1, model="claude-sonnet-5")]

    # when
    lines = lines_for(trees)

    # then
    assert "sonnet" in lines[0]
    assert "/" not in lines[0].split("sonnet")[1]


def G_an_agent_carrying_the_effort_marker_W_a_frame_is_drawn_T_the_marker_is_left_off_too():
    # given - the marker is somebody should have looked and did not, which is
    # not an effort either; the page is where the two absences are told apart
    trees = [one_agent("aaaa1111", 1, model="claude-sonnet-5",
                       effort=UNKNOWN_EFFORT)]

    # when
    lines = lines_for(trees)

    # then
    assert UNKNOWN_EFFORT not in lines[0]
    assert "sonnet" in lines[0]


def G_an_agent_whose_model_was_never_recorded_but_whose_effort_was_W_a_frame_is_drawn_T_both_marks_survive():
    # given - the `?` says the word before it is the estimate column rather
    # than a model, and the effort after it is still a real observation
    trees = [tree("aaaa1111", [totals(MAIN_AGENT_ID, 1)],
                  efforts=[at(MAIN_AGENT_ID, "low")])]

    # when
    lines = lines_for(trees)

    # then
    assert "sonnet?/low" in lines[0]


def G_two_agents_at_two_efforts_W_a_frame_is_drawn_T_the_token_column_is_wide_enough_for_the_longer():
    # given - the unit words vary by line, and _widths takes the widest so a
    # frame holding both stays inside the width it was given
    trees = [one_agent("aaaa1111", 1, model="claude-opus-5", effort="xhigh"),
             one_agent("bbbb2222", 2, model="claude-haiku-4-5", effort="none")]

    # when
    lines = lines_for(trees)

    # then
    assert "opus/xhigh" in lines[0]
    assert "haiku/none" in lines[2]
    assert all(len(line) <= ROOMY[0] for line in lines)


def G_two_agents_whose_unit_words_differ_in_width_W_a_frame_is_drawn_T_the_column_after_them_still_lines_up():
    # given - the flaw the effort made visible: an unpadded unit pushed the
    # context figure right of where a shorter word left it, so a column meant
    # to be read down the frame stepped in and out on every row
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1), totals("bbbb", 2, parent=MAIN_AGENT_ID)],
                  models=[ran(MAIN_AGENT_ID, "claude-opus-5"),
                          ran("bbbb", "claude-haiku-4-5", last_id=2)],
                  efforts=[at(MAIN_AGENT_ID, "xhigh"), at("bbbb", "none", 2)],
                  contexts=[measured(MAIN_AGENT_ID, 48210),
                            measured("bbbb", 12800, last_id=2)])]

    # when
    lines = lines_for(trees)

    # then
    assert "opus/xhigh" in lines[0]
    assert "haiku/none" in lines[1]
    assert lines[0].index("ctx") == lines[1].index("ctx")


def G_a_pane_narrower_than_the_label_floor_W_a_frame_is_drawn_T_nothing_is_wider_than_asked():
    # given - by width 10 every number column has been dropped, and the label
    # floor of 12 used to win over the pane frame promised never to exceed.
    trees = [one_agent("aaaa1111", 1)]

    # then
    for width in range(0, 13):
        lines = lines_for(trees, size=(width, 40))
        assert max(len(line) for line in lines) <= width


def G_an_eighty_column_pane_W_the_footer_is_drawn_T_the_clock_is_not_what_is_cut():
    # given - the footer declines a skills field so the clock survives 80
    # columns, which a 23 character stamp spent anyway.
    trees = [one_agent("aaaa1111", 1)]

    # when
    lines = lines_for(trees, size=(80, 40))

    # then
    assert lines[-1].endswith(time_utils.format_time_short(READ_AT))


def G_an_agent_named_the_unknown_marker_W_its_line_is_drawn_T_the_marker_is_not_drawn():
    # given - agent_claims hands the marker over intact on purpose, so the
    # panel is what collapses it into the absence it renders as nothing.
    trees = [tree("aaaa1111",
                  [totals(MAIN_AGENT_ID, 1), totals("bbbb3f2a", 2,
                                                    parent=MAIN_AGENT_ID)],
                  models=[ran(MAIN_AGENT_ID, "sonnet", 1),
                          ran("bbbb3f2a", "sonnet", 2)],
                  names=[called("bbbb3f2a", agent_name=UNKNOWN_AGENT_NAME,
                                last_id=2)])]

    # when
    lines = lines_for(trees)

    # then
    assert UNKNOWN_AGENT_NAME not in "\n".join(lines)
    assert lines[1].startswith("└─ 3f2a ")
