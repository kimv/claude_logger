"""A session's subagents grouped by the model family and the effort they ran
at: how many, how many went unmeasured, and the smallest, largest and mean
context of the rest.

No I/O and no formatting. A context nobody measured is counted and left out
of every figure, never read as a zero;
notes/features/telemetry/adrs/panelCountsEverySecond.md.
"""

from collections import namedtuple

from panel import model_family
from panel.tree import flatten
from panel.values import UNKNOWN_EFFORT

Group = namedtuple("Group",
                   "family effort count unmeasured smallest largest mean")

FAMILIES = (model_family.OPUS, model_family.SONNET, "haiku", "fable",
            model_family.UNKNOWN)
EFFORTS = ("max", "xhigh", "high", "medium", "low", "none")

_NAMED, _OTHER, _UNSAID = 0, 1, 2


def total(tree):
    """How many subagents a panel.tree.Tree holds: every node under the
    session, nested ones included and the main thread not."""
    return len(flatten(tree))


def groups(tree):
    """A Group per (family, effort) the session's subagents ran at, families
    in FAMILIES order and the highest effort first within each."""
    contexts = {}
    for _, node in flatten(tree):
        contexts.setdefault(key(node), []).append(node.context)
    return [_group(found, contexts[found])
            for found in sorted(contexts, key=_rank)]


def key(node):
    """(family word, effort) for one panel.tree.Node; an effort nobody said
    and UNKNOWN_EFFORT are the same key, None."""
    effort = node.effort
    if not effort or effort == UNKNOWN_EFFORT:
        effort = None
    return model_family.name(node.model), effort


def _group(found, contexts):
    """One key's Group; the figures are the measured contexts' alone, the
    mean rounded to a whole token, and None for all three when none is."""
    family, effort = found
    measured = [context for context in contexts if context is not None]
    unmeasured = len(contexts) - len(measured)
    if not measured:
        return Group(family, effort, len(contexts), unmeasured,
                     None, None, None)
    return Group(family, effort, len(contexts), unmeasured,
                 min(measured), max(measured),
                 round(sum(measured) / len(measured)))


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
