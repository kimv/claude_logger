"""Where an agent sits, read off its two id columns and nothing else.

A NULL parent reads as unplaced, exactly as a marker does, per
notes/features/agentIds/adrs/nullParentReadsAsUnplaced.md; only agent_id
says whether a row is the main thread's.
"""

from panel.values import MAIN_AGENT_ID, is_unresolved_parent


def is_main_thread(agent_id):
    """Whether this row is the main thread's, by its id and by nothing else."""
    return agent_id == MAIN_AGENT_ID


def is_unplaceable(parent_agent_id):
    """Whether this parent value names no agent: a marker, or a NULL.

    Either way the reader places the agent under the session and says the
    placement was guessed at.
    """
    return parent_agent_id is None or is_unresolved_parent(parent_agent_id)
