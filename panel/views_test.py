"""Tests for panel.views: which display a click puts in the pane, and what
the keys do while each is shown."""

import math

import re

from panel import (group_list_format, keys, panel_format, stats_format, tree,
                   views)
from panel.mouse import Click
from panel.poll import SessionPoll as Poll
from panel.repository.event_repository import (AgentContext, AgentEffort,
                                               AgentModel)
from panel.repository.file_read_repository import AgentTotals, Read
from panel.values import MAIN_AGENT_ID

SESSION = "aaaa1111"
OTHER = "bbbb2222"
SIZE = (110, 40)


def totals(agent_id, first_id, parent=None):
    return AgentTotals(agent_id=agent_id, parent_agent_id=parent, files=1,
                       chars=400, unmeasured=0, first_id=first_id,
                       last_read_at="2026-08-30T14:07:03.482516+00:00")


def polled(count=3, first_id=1):
    """A poll of a main thread and `count` subagents, each measured."""
    kids = ["kid{}".format(index) for index in range(count)]
    return Poll([totals(MAIN_AGENT_ID, first_id)]
                + [totals(kid, first_id + index + 1, MAIN_AGENT_ID)
                   for index, kid in enumerate(kids)],
                (), (), (), (),
                [AgentContext(kid, 1000 * (index + 1), 1)
                 for index, kid in enumerate(kids)], ())


def shown(polls, size=SIZE, whole=False):
    """A Views showing the frame of `polls` in a pane of `size`, and that
    frame: cut to the pane, or with `whole` drawn whole to scroll in it."""
    frame = panel_format.laid_out(
        [tree.build(session_id, poll) for session_id, poll in polls],
        size[0], math.inf if whole else size[1], decorated=False,
        cap=None if whole else 5)
    view = views.Views(decorated=False)
    view.show(frame, polls, size)
    return view, frame


def on(target):
    return Click(target.start, target.line)


def stats_of(session_id, poll, size=SIZE):
    return stats_format.lines(tree.build(session_id, poll), *size,
                              decorated=False, reads=poll.reads)


def read(agent_id, chars, at):
    return Read(agent_id=agent_id, tool_name="Read", file_path="/a.py",
                chars=chars, read_range=None, estimate_of=None, at=at)


def G_the_session_ctx_clicked_W_press_T_its_stats_in_the_pane():
    polls = [(SESSION, polled())]
    view, frame = shown(polls)
    assert view.press([on(frame.targets[0])])
    assert view.lines() == stats_of(SESSION, polls[0][1])


def G_the_last_cell_of_the_ctx_unit_clicked_W_press_T_its_stats():
    view, frame = shown([(SESSION, polled())])
    target = frame.targets[0]
    assert view.press([Click(target.end - 1, target.line)])
    assert view.picked == SESSION


def G_a_cell_beside_the_ctx_figure_W_press_T_the_frame_stays():
    view, frame = shown([(SESSION, polled())])
    target = frame.targets[0]
    assert not view.press([Click(target.end, target.line),
                           Click(target.start - 1, target.line),
                           Click(target.start, target.line + 1)])
    assert view.lines() == frame.lines


def G_two_sessions_W_the_second_ctx_clicked_T_the_second_sessions_stats():
    polls = [(SESSION, polled(2)), (OTHER, polled(4, 50))]
    view, frame = shown(polls)
    assert view.press([on(frame.targets[1])])
    assert view.lines() == stats_of(OTHER, polls[1][1])


def G_the_stats_shown_W_the_back_line_clicked_T_the_frame_again():
    view, frame = shown([(SESSION, polled())])
    view.press([on(frame.targets[0])])
    assert view.press([Click(5, stats_format.BACK_ROW)])
    assert view.lines() == frame.lines


def G_the_stats_shown_W_any_other_row_clicked_T_the_stats_stay():
    view, frame = shown([(SESSION, polled())])
    view.press([on(frame.targets[0])])
    stats = view.lines()
    assert stats[4].split()[0] == "0" and stats[5].startswith("??")
    assert not view.press([Click(5, 3), Click(frame.targets[0].start, 2),
                           Click(0, 1), Click(0, 4), Click(20, 4),
                           Click(len(stats[5]), 5), Click(0, 6)])
    assert view.picked == SESSION and view.group is None
    assert view.lines() == stats


def G_the_stats_shown_W_a_new_tick_T_the_stats_drawn_from_it():
    view, frame = shown([(SESSION, polled())])
    view.press([on(frame.targets[0])])
    grown = [(SESSION, polled(5))]
    assert view.show(frame, grown, SIZE) == stats_of(SESSION, grown[0][1])


def G_the_picked_session_no_longer_polled_W_a_new_tick_T_the_frame():
    view, frame = shown([(SESSION, polled())])
    view.press([on(frame.targets[0])])
    other = shown([(OTHER, polled())])[1]
    assert view.show(other, [(OTHER, polled())], SIZE) == other.lines
    assert view.picked is None


def G_the_stats_shown_W_a_scroll_key_T_nothing_moves():
    view, frame = shown([(SESSION, polled(8))], (110, 6), whole=True)
    view.press([on(frame.targets[0])])
    assert not view.press([keys.DOWN, keys.END])
    view.press([Click(0, stats_format.BACK_ROW)])
    assert view.lines()[0] == frame.lines[0]


def G_a_scrolled_frame_W_a_click_T_the_line_on_that_row_is_the_one_hit():
    view, frame = shown([(SESSION, polled(8))], (110, 6), whole=True)
    target = frame.targets[0]
    view.press([keys.DOWN])
    assert not view.press([on(target)])
    view.press([keys.UP])
    assert view.press([on(target)])


def G_a_compacted_session_W_its_stats_shown_T_shares_over_every_read_the_poll_carries_uncut():
    before, cut, after = ("2026-12-14T09:00:00.000000+00:00",
                          "2026-12-14T10:00:00.000000+00:00",
                          "2026-12-14T11:00:00.000000+00:00")
    poll = polled()._replace(
        kept_from=cut,
        reads=[read(MAIN_AGENT_ID, 100, before), read("kid0", 300, before),
               read("kid1", 600, after)])
    view, frame = shown([(SESSION, poll)])
    view.press([on(frame.targets[0])])
    lines = view.lines()
    assert lines == stats_of(SESSION, poll)
    assert lines[4].split()[-1] == "read"
    assert lines[5].split()[-1] == "90%"


PAGE = "/tmp/session-aaaa1111.html"
LINK = re.compile("\033\\]8;id=[^;]*;[^\033]*\033\\\\")
OPUS_MAX = ("opus", "max")


def two_groups(opus=3, other=2, first_id=1):
    """A poll of `opus` subagents at opus max, the larger context the later,
    and `other` that never said what they ran, after them."""
    poll = polled(opus + other, first_id)
    ran = ["kid{}".format(index) for index in range(opus)]
    return poll._replace(
        models=[AgentModel(kid, "claude-opus-5", 1) for kid in ran],
        efforts=[AgentEffort(kid, "max", 1) for kid in ran])


def stats_frame(session_id, poll, size=SIZE, decorated=False):
    return stats_format.laid_out(tree.build(session_id, poll), *size,
                                 decorated=decorated, reads=poll.reads)


def listed_of(session_id, poll, key, size=SIZE, page_path=None):
    return group_list_format.lines(tree.build(session_id, poll), key,
                                   size[0], decorated=False,
                                   page_path=page_path)


def in_the_list(poll, size=SIZE, row=0):
    """A Views on SESSION's frame with its stats opened, then the list of
    the group on stats row `row`, and the stats laid out."""
    view, frame = shown([(SESSION, poll)], size, whole=True)
    view.press([on(frame.targets[0])])
    stats = stats_frame(SESSION, poll, size)
    assert view.press([on(stats.targets[row])])
    return view, frame, stats


def G_the_stats_shown_W_a_group_row_clicked_T_its_subagents_listed():
    poll = two_groups()
    view, _, stats = in_the_list(poll)
    assert view.group == OPUS_MAX == stats.targets[0].key
    lines = view.lines()
    assert lines == listed_of(SESSION, poll, OPUS_MAX)
    assert lines[0] == group_list_format.BACK_LINE
    assert [line[:4] for line in lines[4:]] == ["kid2", "kid1", "kid0"]


def G_the_stats_shown_W_the_second_group_row_clicked_T_the_second_groups_list():
    poll = two_groups()
    view, _, stats = in_the_list(poll, row=1)
    assert view.lines() == listed_of(SESSION, poll, stats.targets[1].key)
    assert view.lines()[2].startswith("??  2 subagents")


def G_a_group_row_W_its_first_and_last_cell_clicked_T_listed_and_one_past_its_end_not():
    poll = two_groups()
    view, frame = shown([(SESSION, poll)])
    view.press([on(frame.targets[0])])
    [target, _] = stats_frame(SESSION, poll).targets
    assert not view.press([Click(target.end, target.line)])
    assert view.press([Click(target.end - 1, target.line)])
    view.press([Click(0, group_list_format.BACK_ROW)])
    assert view.press([Click(target.start, target.line)])


def G_the_list_shown_W_its_back_line_clicked_T_the_stats_then_the_panel():
    poll = two_groups()
    view, frame, _ = in_the_list(poll)
    assert view.press([Click(3, group_list_format.BACK_ROW)])
    assert view.lines() == stats_of(SESSION, poll)
    assert view.press([Click(3, stats_format.BACK_ROW)])
    assert view.lines() == frame.lines


def G_the_list_shown_W_any_other_line_clicked_T_the_list_stays():
    poll = two_groups()
    view, _, _ = in_the_list(poll)
    lines = view.lines()
    assert not view.press([Click(column, row)
                           for row in range(1, len(lines) + 2)
                           for column in (0, 2, 5, 40)])
    assert view.group == OPUS_MAX and view.lines() == lines


def G_a_list_taller_than_the_pane_W_scroll_keys_T_it_scrolls_with_the_back_line_kept_on_top():
    poll = two_groups(12, 1)
    view, _, _ = in_the_list(poll, (110, 8))
    whole = listed_of(SESSION, poll, OPUS_MAX, (110, 8))
    assert view.lines() == whole[:7] + ["↓ 9 lines"]
    assert view.press([keys.DOWN, keys.DOWN])
    assert view.lines() == whole[:1] + whole[3:9] + ["↑ 2 lines · ↓ 7 lines"]
    assert view.press([keys.END])
    assert view.lines() == whole[:1] + whole[-6:] + ["↑ 9 lines"]
    assert view.press([keys.PAGE_UP])
    assert view.lines()[1:7] == whole[4:10]
    assert view.press([keys.HOME])
    assert view.lines() == whole[:7] + ["↓ 9 lines"]


def G_a_scrolled_list_W_its_back_line_clicked_T_the_stats():
    poll = two_groups(12, 1)
    view, _, _ = in_the_list(poll, (110, 8))
    view.press([keys.END])
    assert not view.press([Click(0, 1), Click(0, 7)])
    assert view.press([Click(0, group_list_format.BACK_ROW)])
    assert view.lines() == stats_of(SESSION, poll, (110, 8))


def G_the_list_reopened_W_a_group_row_clicked_again_T_from_its_top():
    poll = two_groups(12, 1)
    view, _, stats = in_the_list(poll, (110, 8))
    view.press([keys.END, Click(0, group_list_format.BACK_ROW),
                on(stats.targets[0])])
    assert view.lines()[1] == listed_of(SESSION, poll, OPUS_MAX)[1]


def G_the_list_shown_W_a_new_tick_T_the_list_drawn_from_it():
    view, frame, _ = in_the_list(two_groups())
    grown = two_groups(5, 2, 1)
    assert view.show(frame, [(SESSION, grown)], SIZE) == listed_of(
        SESSION, grown, OPUS_MAX)


def G_the_listed_group_gone_from_a_new_tick_W_shown_T_the_stats():
    view, frame, _ = in_the_list(two_groups())
    gone = polled(4)
    assert view.show(frame, [(SESSION, gone)], SIZE) == stats_of(SESSION,
                                                                 gone)
    assert view.group is None and view.picked == SESSION


def G_the_listed_session_no_longer_polled_W_a_new_tick_T_the_frame():
    view, _, _ = in_the_list(two_groups())
    other = shown([(OTHER, polled())])[1]
    assert view.show(other, [(OTHER, polled())], SIZE) == other.lines
    assert view.picked is None and view.group is None


def G_a_frame_with_pages_W_a_group_listed_T_each_id_links_as_the_frames_own_id_does():
    poll = two_groups()
    polls = [(SESSION, poll)]
    frame = panel_format.laid_out([tree.build(SESSION, poll)], *SIZE,
                                  pages={SESSION: PAGE}, cap=None)
    view = views.Views()
    view.show(frame, polls, SIZE)
    view.press([on(frame.targets[0])])
    view.press([on(stats_frame(SESSION, poll, decorated=True).targets[0])])
    listed = [LINK.findall(line) for line in view.lines()[4:]]
    drawn = {link for line in frame.lines for link in LINK.findall(line)}
    assert [len(links) for links in listed] == [1, 1, 1]
    assert all(links[0] in drawn for links in listed)
    assert all(PAGE + "#kid" in links[0] for links in listed)


def G_a_frame_without_pages_W_a_group_listed_T_no_id_links():
    poll = two_groups()
    view, _, _ = in_the_list(poll)
    assert not any("\033]8" in line for line in view.lines())


def fitted_back(width):
    """The list's back line as a pane `width` wide draws it."""
    back = group_list_format.BACK_LINE
    return panel_format.fit(panel_format.Cell(back, back), width,
                            panel_format.Marks(True)).plain


def G_any_pane_W_a_group_listed_and_scrolled_T_never_wider_or_taller_than_it():
    poll = two_groups(12, 1)
    view, _, _ = in_the_list(poll)
    for width in (0, 1, 2, 5, 12, 19, 20, 30, 50, 110):
        for height in (0, 1, 2, 3, 4, 6, 10, 30):
            frame = shown([(SESSION, poll)], (width, height), whole=True)[1]
            for pressed in ([], [keys.DOWN], [keys.END], [keys.PAGE_UP]):
                view.press(pressed)
                lines = view.show(frame, [(SESSION, poll)], (width, height))
                assert view.group == OPUS_MAX
                assert len(lines) <= height
                assert all(len(line) <= width for line in lines)
                assert lines[:1] == [fitted_back(width)][:height]
