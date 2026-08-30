"""Where an agent sits, read off its two id columns and nothing else.

Every row in both tables carries `agent_id` and `parent_agent_id`, and every
renderer of those rows has to answer the same question from them: is this the
main thread, a subagent it spawned, or something deeper? The log indents by the
answer, the read tailer filters by it, and the panel's tree hangs an agent by
it. Three readers, one question — and until this module they each wrote the
test out by hand and two of them disagreed.

**The disagreement was the NULL parent.** `log_format` read a NULL as depth
zero and drew such a row flush left, like the main thread; `session_tree` read
it as an agent whose lineage is unknown and hung it under the session, one
level in, with a red `?`. The same row, from the same session, drawn two ways
depending on which window you were looking at. The rule that settles it is
notes/features/agentIds/adrs/nullParentReadsAsUnplaced.md, and it is the tree's:
a NULL parent says nothing about lineage, exactly as a marker does, and only
`agent_id` says whether a row is the main thread's.

**The main thread is found by its id and by nothing else.** Never by also
requiring a NULL parent — every row written before `file_reads` had that column
holds NULL in it, so the extra condition would fail on precisely the old data it
appears to guard. See notes/features/agentIds/adrs/markingMainAgent.md.

**Depth stops at a grandchild.** A row never needs to see its neighbours to know
how deep it is, which is what lets a tailer indent a line the moment it arrives:
the main thread is the root, an agent whose parent is the main thread or is
unnamed is a child, and anything naming a real agent is at least a grandchild.
Deeper than that is drawn at the grandchild's indent rather than counted, since
counting would need the whole table.
"""

from log_values import MAIN_AGENT_ID, is_unresolved_parent

# How far in a row is drawn. Not a count of ancestors past two — see the module
# docstring for why a third level would need the whole table rather than one
# row.
ROOT = 0
CHILD = 1
GRANDCHILD = 2


def is_main_thread(agent_id):
    """Whether this row is the main thread's, by its id and by nothing else."""
    return agent_id == MAIN_AGENT_ID


def is_unplaceable(parent_agent_id):
    """Whether this parent value names no agent: a marker, or a NULL.

    The two are different facts about why nothing is known — somebody looked
    and failed, and nobody ever spoke — and they are catalogued apart in
    notes/unknownLogValues.md. They are one answer to this question, because
    what a reader does with either is the same: place the agent under the
    session rather than under a parent, and say the placement was guessed at.
    """
    return parent_agent_id is None or is_unresolved_parent(parent_agent_id)


def depth_of(agent_id, parent_agent_id):
    """How far in to draw this row: ROOT, CHILD or GRANDCHILD.

    Both columns, not just the parent. A NULL parent means one thing on the
    main thread's own row — it genuinely has none — and something else on any
    other row, where it is a row written before the column existed and says
    nothing at all. Reading the parent alone cannot tell those apart, which is
    what the two renderers used to get different answers to.

    An unnamed parent counts as a child rather than a grandchild: per
    notes/unknownLogValues.md its most common cause by far is a subagent Claude
    Code started internally, which never emitted a spawn any hook could see —
    the expected, permanent case for an ordinary child, not a sign of extra
    depth.
    """
    if is_main_thread(agent_id):
        return ROOT
    if parent_agent_id == MAIN_AGENT_ID or is_unplaceable(parent_agent_id):
        return CHILD
    return GRANDCHILD
