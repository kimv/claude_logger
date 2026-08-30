"""What a session's reads cost, and which figures a renderer has to show.

`file_reads` carries two estimates per read — one for opus's tokenizer and one
for every other — and only one of them is any given agent's bill, because an
agent runs one model. Which one is model_family.py's answer. What that answer
means for a *sum*, and for what goes on a frame, is here.

**The three-branch rule, once.** Every renderer of these numbers needs the same
three-way answer: this family's figure, whether some of the reads behind it went
unmeasured, and whether the family itself is a fallback because an agent never
said what it ran. That rule was written out in four places — the panel's line,
the panel's footer, the page's row and the page's total — and two of the four
had already drifted apart: the footer passed each family's own unmeasured count
into its figure and the page's total dropped it. `of_agent` and `of_session`
answer it once.

**They answer with data, never with text.** The panel paints a grey word and a
red `?` because it has one line and no room for a sentence; the page writes
`sonnet (model unrecorded)` because it has room and a reader who is not watching
it change. Those are two renderings of one fact, and merging them would merge
two renderers that were right to be separate. So a FamilyCost carries the
`unrecorded` flag rather than the mark, and the count rather than the `+`.

**The two families are two sums over two disjoint sets of agents.** Never two
ways of costing one set of reads. They do not add up to anything, and a caller
that adds them has put back exactly the double count the split exists to
remove. The invariants that follow from that used to live only in prose; they
are assertions now, at the two places a caller could break one.

**An agent that never said what it ran is in the sonnet sum.** That figure is
what the estimate measured, before opus's constant, so it is a measurement
rather than a guess dressed as one — and model_family.UNKNOWN goes into
`families` so a renderer can mark it. UNKNOWN is never itself a family to
print: it qualifies the sonnet figure rather than adding a third.
"""

from collections import namedtuple

import agent_claims
import model_family
from log_values import MAIN_AGENT_ID

# The order a frame's families are reported in, so a footer's figures keep
# their places from one poll to the next. Sonnet first because it is the figure
# the estimate measures and opus is that times a constant, and UNKNOWN last
# because it qualifies the sonnet sum rather than adding a third.
_FAMILY_ORDER = (model_family.SONNET, model_family.OPUS, model_family.UNKNOWN)

# One family's share of a session: what its agents' reads came to, and how many
# of those reads carried no estimate. The two travel together because the second
# is what says whether the first is the whole cost or a floor, and a count taken
# over the other family's reads would answer that wrongly.
#
# `tokens` is None when nothing on this side was measured at all — the same None
# AgentTotals uses, and never a zero.
Cost = namedtuple("Cost", "tokens unmeasured")

# A family nothing has been added to yet: nothing measured, nothing missing.
# The identity _add folds from, so a family with no agents on it reads as the
# same `null` an agent whose every read was unmeasured does — the footer leaves
# it out entirely, on `families`, rather than printing that null.
_NOTHING = Cost(tokens=None, unmeasured=0)

# What a session's totals add up to, for the footer line. Kept apart from
# AgentTotals because it is a different thing: `agents` counts agents, and no
# single agent has one.
#
# `sonnet` and `opus` are Costs over two disjoint sets of agents, not two ways
# of costing the same reads: the first covers the agents that ran a
# sonnet-family model, the second the ones that ran opus. They do not add up to
# anything and are not meant to.
#
# `unmeasured` is the session's own count, across both, and is what a reader
# asking "how much of this session was measured" wants; each Cost carries its
# own for the figure beside it.
#
# `families` is which sides the frame actually has, as a tuple in a fixed order,
# and is what lets the footer of a session that ran one model print one figure.
# model_family.UNKNOWN appears in it when some agent never said what it ran:
# those agents are in the sonnet Cost, and the flag is what lets the footer say
# so rather than presenting the total as certain.
SessionTotals = namedtuple(
    "SessionTotals",
    "agents files unmeasured last_read_at families sonnet opus")

# One figure a renderer has to print, and everything it needs to decide how.
# `family` is the word beside the number and is never UNKNOWN — that is a
# qualifier on the sonnet figure, which `unrecorded` carries. It answers a
# different question at the two ends: from `of_agent` it is the model that one
# agent ran, from `of_session` it is the column a sum was taken over. A sum has
# no model to name, and an agent should not be labelled with a column it shares
# with two other families. `unmeasured` is
# how many of the reads behind `tokens` had no estimate, which the panel turns
# into a `+` and the page says in a sentence; neither is this module's to write.
FamilyCost = namedtuple("FamilyCost", "family tokens unmeasured unrecorded")


def of_agent(totals, model):
    """What one agent's reads cost, on the side its own model is billed on.

    None when the agent has no totals at all — synthesised, or seen only in
    `logs` — which is a different fact from an agent whose reads were all
    unmeasured, and the caller tells them apart by which it got.

    The column and the word are asked for separately. `of` picks the estimate,
    because that is the one the agent's model is billed on; `name` is what goes
    beside it, because a haiku agent billed on the sonnet column had been
    printing `sonnet`.
    """
    family = model_family.of(model)
    if totals is None:
        return None
    unrecorded = family == model_family.UNKNOWN
    cost = FamilyCost(
        family=model_family.SONNET if unrecorded else model_family.name(model),
        tokens=model_family.tokens(totals, family),
        unmeasured=totals.unmeasured, unrecorded=unrecorded)
    assert cost.family != model_family.UNKNOWN
    return cost


def of_session(totals):
    """One figure per family the session used, in a fixed order.

    A session whose agents all ran one family carries one figure, which is the
    whole point: the same reads are never costed twice. A mixed one carries
    both, and they are two sums over two disjoint sets of agents rather than one
    set of reads counted two ways.

    Nothing at all when there are no agents. A frame with no sessions on it has
    no families, and its count of agents and files says everything a
    `null sonnet` would have.
    """
    unrecorded = model_family.UNKNOWN in totals.families
    costs = []
    if unrecorded or model_family.SONNET in totals.families:
        costs.append(FamilyCost(model_family.SONNET, totals.sonnet.tokens,
                                totals.sonnet.unmeasured, unrecorded))
    if model_family.OPUS in totals.families:
        costs.append(FamilyCost(model_family.OPUS, totals.opus.tokens,
                                totals.opus.unmeasured, False))
    assert sum(cost.unmeasured for cost in costs) <= totals.unmeasured
    return costs


def of_agents(main, folded, models, agents):
    """Over fifteen lines: one pass that has to fold six figures at once.

    Every agent's reads summed, the main thread's included — the number beside
    the tree rather than on the session line, since the session line carries the
    main thread's own reads and a reader who sees 142 there while the session
    read 194 needs both visible at once. The six accumulators share the loop and
    the family decision that drives them; split, the family would have to be
    computed twice or passed across a boundary.

    Each agent contributes the one estimate its own model reads, so a session of
    one model has one sum and the other stays None. Summing both columns over
    every agent — which is what this did before there was a model to ask — costs
    the same reads twice over and gives a total no session ever paid.

    `agents` is handed in rather than counted from `folded`, because the count on
    the footer answers a different question from the sums beside it: how many
    agents are on the frame, not how many of them read anything.
    """
    rows = list(folded.items()) + ([] if main is None
                                   else [(MAIN_AGENT_ID, main)])
    sonnet = opus = _NOTHING
    files = unmeasured = 0
    last_read_at = None
    families = []
    for agent_id, row in rows:
        family = model_family.of(models.get(agent_id))
        families.append(family)
        files += row.files
        unmeasured += row.unmeasured
        if family == model_family.OPUS:
            opus = _add(opus, Cost(row.opus_tokens, row.unmeasured))
        else:
            sonnet = _add(sonnet, Cost(row.sonnet_tokens, row.unmeasured))
        last_read_at = agent_claims.latest(last_read_at, row.last_read_at)
    return SessionTotals(agents=agents, files=files, unmeasured=unmeasured,
                         last_read_at=last_read_at,
                         families=_ordered_families(families),
                         sonnet=sonnet, opus=opus)


def combined(every_totals):
    """Over fifteen lines: the same six accumulators, one level up.

    Several sessions' totals folded into one, for a footer covering them all.
    It has to obey the same two rules the fold above does — agent_claims.add,
    where a None means "not measured" rather than "measured as nothing" and
    never swallows the measured half, and agent_claims.latest for the clock,
    which is the most recent read anywhere on the frame. A second copy of those
    rules in the formatter is how the two come to disagree.

    `agents` sums each session's own count. Two sessions never share an agent —
    an agent id belongs to the session that spawned it — so the sum is a count
    of distinct agents rather than an overestimate.

    The two token sums stay apart the whole way up. Each session already split
    its agents by family, and adding a sonnet sum to an opus one would put back
    exactly the double count the split exists to remove; `families` is the
    union, so a frame is mixed as soon as any one session on it is.
    """
    agents = files = unmeasured = 0
    sonnet = opus = _NOTHING
    last_read_at = None
    families = []
    for totals in every_totals:
        agents += totals.agents
        files += totals.files
        unmeasured += totals.unmeasured
        sonnet = _add(sonnet, totals.sonnet)
        opus = _add(opus, totals.opus)
        last_read_at = agent_claims.latest(last_read_at, totals.last_read_at)
        families.extend(totals.families)
    return SessionTotals(agents=agents, files=files, unmeasured=unmeasured,
                         last_read_at=last_read_at,
                         families=_ordered_families(families),
                         sonnet=sonnet, opus=opus)


def _add(left, right):
    """Two families' shares added, each keeping its own unmeasured count.

    The count is what makes a figure read as a floor rather than the whole cost,
    so it has to be the count of the reads that figure is over. Adding the
    session's whole count to one family would put a `+` on a total nothing was
    missing from.
    """
    return Cost(agent_claims.add(left.tokens, right.tokens),
                left.unmeasured + right.unmeasured)


def _ordered_families(families):
    """The distinct families seen, in one fixed order however they arrived.

    A tuple in a declared order rather than the order the agents happened to
    fold in: the footer reads off this, and a footer whose two figures swapped
    places between polls would be unreadable for exactly the reason the number
    columns are measured across the whole frame.
    """
    return tuple(family for family in _FAMILY_ORDER if family in families)
