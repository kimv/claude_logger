"""A session's subagents grouped by the model family and the effort they ran
at: how many, how many went unmeasured, how many compacted, and the five
figures of a box plot for the rest, smallest, lower quartile, median, upper
quartile and largest.

No I/O and no formatting. A context nobody measured is counted and left out
of every figure, never read as a zero;
notes/features/telemetry/adrs/panelCountsEverySecond.md.
"""

from collections import namedtuple

from panel import model_family
from panel.tree import flatten
from panel.values import UNKNOWN_EFFORT

Group = namedtuple("Group", "family effort count unmeasured compacted "
                   "smallest lower_quartile median upper_quartile largest")

FAMILIES = (model_family.OPUS, model_family.SONNET, "haiku", "fable",
            model_family.UNKNOWN)
EFFORTS = ("max", "xhigh", "high", "medium", "low", "none")
QUARTERS = (0, 0.25, 0.5, 0.75, 1)

_NAMED, _OTHER, _UNSAID = 0, 1, 2


def total(tree):
    """How many subagents a panel.tree.Tree holds: every node under the
    session, nested ones included and the main thread not."""
    return len(flatten(tree))


def groups(tree):
    """A Group per (family, effort) the session's subagents ran at, families
    in FAMILIES order and the highest effort first within each."""
    nodes = {}
    for _, node in flatten(tree):
        nodes.setdefault(key(node), []).append(node)
    return [_group(found, nodes[found]) for found in sorted(nodes, key=_rank)]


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


def _group(found, nodes):
    """One key's Group; the figures are the measured contexts' alone, and a
    subagent counts as compacted once however many times it compacted."""
    family, effort = found
    measured = sorted(node.context for node in nodes
                      if node.context is not None)
    compacted = sum(1 for node in nodes if node.compactions)
    return Group(family, effort, len(nodes), len(nodes) - len(measured),
                 compacted, *_five_numbers(measured))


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
