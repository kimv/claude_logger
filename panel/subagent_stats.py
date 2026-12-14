"""A session's subagents grouped by the model family and the effort they ran
at: how many, how many went unmeasured, how many compacted, the five figures
of a box plot for the rest, smallest, lower quartile, median, upper quartile
and largest, and the group's share of the characters the session's reads
handed back.

No I/O and no formatting. A context nobody measured is counted and left out
of every figure, and a read nobody measured is left out of every share,
neither read as a zero;
notes/features/telemetry/adrs/panelCountsEverySecond.md. Shares per
notes/features/telemetry/adrs/contextClickOpensStats.md.
"""

from collections import namedtuple
from fractions import Fraction

from panel import model_family
from panel.tree import flatten
from panel.values import UNKNOWN_EFFORT

Group = namedtuple("Group", "family effort count unmeasured compacted "
                   "smallest lower_quartile median upper_quartile largest "
                   "read_share", defaults=(None,))

FAMILIES = (model_family.OPUS, model_family.SONNET, "haiku", "fable",
            model_family.UNKNOWN)
EFFORTS = ("max", "xhigh", "high", "medium", "low", "none")
QUARTERS = (0, 0.25, 0.5, 0.75, 1)

_NAMED, _OTHER, _UNSAID = 0, 1, 2

_ReadChars = namedtuple("_ReadChars", "by_agent total")


def total(tree):
    """How many subagents a panel.tree.Tree holds: every node under the
    session, nested ones included and the main thread not."""
    return len(flatten(tree))


def groups(tree, reads=()):
    """A Group per (family, effort) the session's subagents ran at, families
    in FAMILIES order and the highest effort first within each; `reads` are
    every read the session made, each file_read_repository.Read counted in
    its own agent's group alone and the main thread's in no group."""
    nodes = {}
    for _, node in flatten(tree):
        nodes.setdefault(key(node), []).append(node)
    read_chars = _read_chars(reads)
    return [_group(found, nodes[found], read_chars)
            for found in sorted(nodes, key=_rank)]


def figures(group):
    """A Group's five figures, smallest to largest."""
    return (group.smallest, group.lower_quartile, group.median,
            group.upper_quartile, group.largest)


def key(node):
    """(family word, effort) for one panel.tree.Node; an effort nobody said
    and UNKNOWN_EFFORT are the same key, None."""
    effort = node.effort
    if not effort or effort == UNKNOWN_EFFORT:
        effort = None
    return model_family.name(node.model), effort


def group_key(group):
    """The key a Group was gathered under."""
    return group.family, group.effort


def members(tree, found):
    """The subagents of one key, nested ones included, the largest context
    first and every unmeasured one after the measured, ties in drawing
    order; none for a key no subagent ran under."""
    return sorted((node for _, node in flatten(tree) if key(node) == found),
                  key=_largest_first)


def _largest_first(node):
    return node.context is None, -(node.context or 0)


def _group(found, nodes, read_chars):
    """One key's Group; the figures are the measured contexts' alone, and a
    subagent counts as compacted once however many times it compacted."""
    family, effort = found
    measured = sorted(node.context for node in nodes
                      if node.context is not None)
    compacted = sum(1 for node in nodes if node.compactions)
    return Group(family, effort, len(nodes), len(nodes) - len(measured),
                 compacted, *_five_numbers(measured),
                 _read_share(nodes, read_chars))


def _read_chars(reads):
    """Each read's characters filed under the agent that read, and every
    measured character summed across them all, the main thread's included;
    characters add across model families where token estimates never do."""
    by_agent = {}
    for read in reads:
        by_agent.setdefault(read.agent_id, []).append(read.chars)
    total = sum(read.chars for read in reads if read.chars is not None)
    return _ReadChars(by_agent, total)


def _read_share(nodes, read_chars):
    """The measured characters these subagents' own reads handed back over
    the session's, as an exact Fraction; None where no share can be taken,
    since the session measured nothing or every read they made went
    unmeasured, and an unmeasured read is never a zero."""
    chars = [one for node in nodes
             for one in read_chars.by_agent.get(node.agent_id, ())]
    measured = [one for one in chars if one is not None]
    if not read_chars.total or (chars and not measured):
        return None
    return Fraction(sum(measured), read_chars.total)


def _five_numbers(ordered):
    """Each of QUARTERS of the way through sorted contexts, rounded to a
    whole token; five Nones when there are none."""
    if not ordered:
        return (None,) * len(QUARTERS)
    return tuple(round(_quantile(ordered, fraction)) for fraction in QUARTERS)


def _quantile(ordered, fraction):
    """The value `fraction` of the way through sorted values, read on the
    straight line between the two it falls between, as statistics.quantiles
    does with method="inclusive"."""
    position = fraction * (len(ordered) - 1)
    below = int(position)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (ordered[above] - ordered[below]) \
        * (position - below)


def _rank(found):
    """Where a key sorts: by family, then by effort."""
    family, effort = found
    return _family_rank(family), _effort_rank(effort)


def _family_rank(family):
    """FAMILIES order, a family it does not list after every one it does."""
    return FAMILIES.index(family) if family in FAMILIES else len(FAMILIES)


def _effort_rank(effort):
    """EFFORTS order, any other effort after them alphabetically, and no
    effort at all last."""
    if effort is None:
        return _UNSAID, ""
    if effort in EFFORTS:
        return _NAMED, EFFORTS.index(effort)
    return _OTHER, effort
