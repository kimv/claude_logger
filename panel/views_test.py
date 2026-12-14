"""Tests for panel.views: which display a click puts in the pane, and what
the keys do while each is shown."""

import math

from panel import keys, panel_format, stats_format, tree, views
from panel.mouse import Click
from panel.poll import SessionPoll as Poll
from panel.repository.event_repository import AgentContext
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
    assert not view.press([Click(5, 3), Click(frame.targets[0].start, 2)])
    assert view.picked == SESSION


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
