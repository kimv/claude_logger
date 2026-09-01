"""What a session's reads cost per model family, and the figures a frame shows.

The two families are two sums over two disjoint sets of agents and are never
added; an agent that never said what it ran is billed as sonnet and marked;
notes/features/telemetry/adrs/costedByModelRan.md.
"""

from collections import namedtuple
from functools import reduce

from panel import claims, model_family
from panel.values import MAIN_AGENT_ID

_FAMILY_ORDER = (model_family.SONNET, model_family.OPUS, model_family.UNKNOWN)

Cost = namedtuple("Cost", "chars unmeasured")

_NOTHING = Cost(chars=None, unmeasured=0)

SessionTotals = namedtuple(
    "SessionTotals",
    "agents files unmeasured last_read_at families sonnet opus")

FamilyCost = namedtuple("FamilyCost", "family tokens unmeasured unrecorded")


def of_agent(totals, model):
    """One agent's reads on the family its model bills; None without totals.

    The figure is `of`'s family and the word is `name`'s: a haiku agent is
    billed as sonnet and printed as haiku.
    """
    family = model_family.of(model)
    if totals is None:
        return None
    unrecorded = family == model_family.UNKNOWN
    cost = FamilyCost(
        family=model_family.SONNET if unrecorded else model_family.name(model),
        tokens=model_family.tokens(totals.chars, family),
        unmeasured=totals.unmeasured, unrecorded=unrecorded)
    assert cost.family != model_family.UNKNOWN
    return cost


def of_session(totals):
    """One FamilyCost per family the session used, sonnet then opus, each
    converted once over its own chars sum; none for a frame with no agents."""
    unrecorded = model_family.UNKNOWN in totals.families
    costs = []
    if unrecorded or model_family.SONNET in totals.families:
        costs.append(_family_cost(model_family.SONNET, totals.sonnet,
                                  unrecorded))
    if model_family.OPUS in totals.families:
        costs.append(_family_cost(model_family.OPUS, totals.opus, False))
    assert sum(cost.unmeasured for cost in costs) <= totals.unmeasured
    return costs


def _family_cost(family, cost, unrecorded):
    return FamilyCost(family, model_family.tokens(cost.chars, family),
                      cost.unmeasured, unrecorded)


def of_agents(main, folded, models, agents):
    """Every agent's reads summed per family, the main thread's included;
    `agents` is the frame's count, handed in rather than counted here."""
    rows = list(folded.items()) + ([] if main is None
                                   else [(MAIN_AGENT_ID, main)])
    families = [model_family.of(models.get(agent_id)) for agent_id, _ in rows]
    shares = list(zip(families, (Cost(row.chars, row.unmeasured)
                                 for _, row in rows)))
    return SessionTotals(
        agents=agents,
        files=sum(row.files for _, row in rows),
        unmeasured=sum(row.unmeasured for _, row in rows),
        last_read_at=_latest_of(row.last_read_at for _, row in rows),
        families=_ordered_families(families),
        sonnet=_summed(share for family, share in shares
                       if family != model_family.OPUS),
        opus=_summed(share for family, share in shares
                     if family == model_family.OPUS))


def combined(every_totals):
    """Several sessions' totals as one, for a footer covering them all; the
    two family sums stay apart the whole way up."""
    every = tuple(every_totals)
    return SessionTotals(
        agents=sum(totals.agents for totals in every),
        files=sum(totals.files for totals in every),
        unmeasured=sum(totals.unmeasured for totals in every),
        last_read_at=_latest_of(totals.last_read_at for totals in every),
        families=_ordered_families([family for totals in every
                                    for family in totals.families]),
        sonnet=_summed(totals.sonnet for totals in every),
        opus=_summed(totals.opus for totals in every))


def _add(left, right):
    """Two families' shares added, each keeping its own unmeasured count."""
    return Cost(claims.add(left.chars, right.chars),
                left.unmeasured + right.unmeasured)


def _summed(costs):
    return reduce(_add, costs, _NOTHING)


def _latest_of(clocks):
    return reduce(claims.latest, clocks, None)


def _ordered_families(families):
    """The distinct families seen, in one fixed order however they arrived."""
    return tuple(family for family in _FAMILY_ORDER if family in families)
