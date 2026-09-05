"""Which of one session's agents the frame draws when the tree holds more.

A tree over the cap is drawn as its dearest agents alone, flat under the
session line and most expensive first, with the rest left to a count;
notes/features/telemetry/adrs/dearestAgentsWhenOverCap.md.
"""

from panel import cost

CAP = 5

_MEASURED, _UNMEASURED = 0, 1


def drawn(flattened):
    """(the [(depth, Node)] rows a tree draws, how many agents it left out):
    panel.tree.flatten's own order while it fits, the dearest flat when not."""
    if len(flattened) <= CAP:
        return flattened, 0
    dearest = sorted(flattened, key=_by_figure)[:CAP]
    return [(0, node) for _, node in dearest], len(flattened) - CAP


def _by_figure(row):
    """A row's rank: the token figure its line prints, largest first, an agent
    with no figure last and the tree's own order breaking every tie."""
    _, node = row
    figure = cost.of_agent(node.totals, node.model)
    if figure is None or figure.tokens is None:
        return (_UNMEASURED, 0)
    return (_MEASURED, -figure.tokens)
