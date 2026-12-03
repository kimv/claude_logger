"""Tests for panel.top_agents: which agents a tree over the cap draws."""

from panel import top_agents, tree
from panel.poll import SessionPoll as Poll
from panel.repository.event_repository import AgentModel, AgentSkill
from panel.repository.file_read_repository import AgentTotals
from panel.values import MAIN_AGENT_ID

READ_AT = "2026-08-30T14:07:03.482516+00:00"


def group(agent_id, chars, parent=MAIN_AGENT_ID, first_id=1):
    return AgentTotals(agent_id=agent_id, parent_agent_id=parent, files=1,
                       chars=chars, unmeasured=0, first_id=first_id,
                       last_read_at=READ_AT)


def ran(agent_id, model, last_id=1):
    return AgentModel(agent_id=agent_id, model=model, last_id=last_id)


def flattened(rows, models=(), skills=()):
    return tree.flatten(tree.build("s1", Poll(rows, skills, models, (), (),
                                              (), ())))


def drawn(rows, models=(), skills=()):
    """(the ids the panel draws, how many it left out) for one session."""
    kept, dropped = top_agents.drawn(flattened(rows, models, skills))
    return [node.agent_id for _, node in kept], dropped


def cheap(count, first_id=1, chars=400, prefix="a"):
    """`count` agents that cost the same, so nothing but the tree's own order
    can rank them."""
    return [group("{}{}".format(prefix, index), chars,
                  first_id=first_id + index)
            for index in range(count)]


def G_the_cap_W_read_T_the_panel_draws_five_agents():
    assert top_agents.CAP == 5


def G_fewer_agents_than_the_cap_W_drawn_T_the_rows_come_back_as_they_were():
    rows = flattened(cheap(2))
    assert top_agents.drawn(rows) == (rows, 0)


def G_exactly_the_cap_W_drawn_T_nothing_is_left_out():
    rows = flattened(cheap(top_agents.CAP))
    assert top_agents.drawn(rows) == (rows, 0)


def G_more_agents_than_the_cap_W_drawn_T_the_dearest_come_back_first():
    rows = [group("a{}".format(index), (index + 1) * 400, first_id=index + 1)
            for index in range(7)]
    assert drawn(rows) == (["a6", "a5", "a4", "a3", "a2"], 2)


def G_a_nested_tree_over_the_cap_W_drawn_T_every_row_is_drawn_at_the_session():
    rows = [group("a0", 4000, first_id=1),
            group("a1", 3600, parent="a0", first_id=2),
            group("a2", 3200, parent="a1", first_id=3)] \
        + cheap(4, first_id=4, prefix="b")
    kept, _ = top_agents.drawn(flattened(rows))
    assert [depth for depth, _ in kept] == [0] * top_agents.CAP
    assert [node.agent_id for _, node in kept][:3] == ["a0", "a1", "a2"]


def G_an_agent_that_measured_nothing_W_drawn_T_it_ranks_below_every_figure():
    rows = [group("unmeasured", None, first_id=1)] + cheap(5, first_id=2)
    ids, dropped = drawn(rows)
    assert "unmeasured" not in ids
    assert dropped == 1


def G_an_agent_seen_only_on_a_skill_row_W_drawn_T_it_ranks_below_every_figure():
    ids, dropped = drawn(cheap(5), skills=[AgentSkill(agent_id="ghost",
                                                      skill="notes")])
    assert "ghost" not in ids
    assert dropped == 1


def G_two_agents_on_one_figure_W_drawn_T_the_trees_own_order_breaks_the_tie():
    rows = cheap(2, first_id=1) + [
        group("b{}".format(index), 4000, first_id=index + 3)
        for index in range(4)]
    assert drawn(rows) == (["b0", "b1", "b2", "b3", "a0"], 1)


def G_agents_billed_in_two_families_W_drawn_T_the_printed_figure_ranks_them():
    rows = [group("sonnet", 4000, first_id=1),
            group("opus", 3000, first_id=2)] + cheap(4, first_id=3, chars=40)
    models = [ran("sonnet", "sonnet"), ran("opus", "claude-opus-5", 2)]
    ids, _ = drawn(rows, models)
    assert ids[:2] == ["opus", "sonnet"]


def G_no_cap_W_drawn_T_every_agent_comes_back_in_the_trees_own_order():
    rows = flattened(cheap(top_agents.CAP + 3))
    assert top_agents.drawn(rows, cap=None) == (rows, 0)
