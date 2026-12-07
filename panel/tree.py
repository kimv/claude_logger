"""One session's per-agent rows, arranged as the tree of agents the panel draws.

The root is the session and its numbers are the main thread's own: every
agent descends from the main thread, so two lines would be one node twice.
Placement rules per notes/features/telemetry/adrs/orphanAgentPlacement.md;
the two tables meet here on agent_id per
notes/features/telemetry/adrs/foldInPython.md. No I/O and no formatting.
"""

import math
from collections import namedtuple

from panel import claims, cost, model_family, placement
from panel.values import MAIN_AGENT_ID, UNKNOWN_AGENT_NAME

_UNORDERED = math.inf

Node = namedtuple("Node", "agent_id totals children unresolved synthetic "
                          "skills model effort name context claimed_parent "
                          "worktree compactions")

Tree = namedtuple("Tree",
                  "session_id main children totals main_skills main_model "
                  "main_effort session_name main_context compactions "
                  "project")

_Placed = namedtuple("_Placed",
                     "folded children unresolved facts parents compacted")


def build(session_id, poll):
    """One session's tick as a Tree; `poll` carries the seven lists
    panel.poll.SessionPoll names, settled first by panel.claims, and each
    agent's compaction count, the main thread's on the Tree and every
    subagent's on its own Node."""
    facts = claims.settled(poll)
    compacted = _compactions_by_agent(poll.compactions)
    main, folded = claims.split_main_thread(facts.totals)
    children = _attach(folded, facts, compacted)
    return Tree(session_id=session_id, main=main, children=children,
                totals=cost.of_agents(main, folded, facts.models,
                                      _agents_drawn(children, main,
                                                    facts.parents)),
                main_skills=facts.skills.get(MAIN_AGENT_ID, ()),
                main_model=facts.models.get(MAIN_AGENT_ID),
                main_effort=facts.efforts.get(MAIN_AGENT_ID),
                session_name=facts.session_name,
                main_context=facts.contexts.get(MAIN_AGENT_ID),
                compactions=compacted.get(MAIN_AGENT_ID, 0),
                project=facts.session_project)


def flatten(tree):
    """The tree as [(depth, Node)] in drawing order; depth 0 is a direct
    child of the session, whose own line is not a Node."""
    lines = []
    for node in tree.children:
        _walk(node, 0, lines)
    return lines


def _compactions_by_agent(rows):
    """{agent id: how many times it compacted}, off the poll's counted rows;
    notes/features/telemetry/adrs/cutAtTheCompaction.md."""
    return {row.agent_id: row.count for row in rows}


def _attach(folded, facts, compacted):
    """Every subagent hung under its parent; the session's own children back.

    Placement is one pass over the merged claims, `children` seeded from all
    of them first so a parent met after its child is never rooted twice.
    """
    parent_of = _claimed_parents(folded, facts)
    children = {agent_id: [] for agent_id in parent_of}
    roots, unresolved = [], set()
    for agent_id, claimed in parent_of.items():
        parent_id, guessed = _place(agent_id, claimed, parent_of)
        if guessed:
            unresolved.add(agent_id)
        if parent_id is None:
            roots.append(agent_id)
        else:
            _ensure(children, parent_id, roots)
            children[parent_id].append(agent_id)
    _ensure_skill_only(children, facts.skills, roots)
    return _nodes_for(roots, _Placed(folded, children, unresolved, facts,
                                     parent_of, compacted))


def _claimed_parents(folded, facts):
    """{agent id: the parent it claimed}, reads first and `events` for the
    rest, so adding the second source can add an agent but never move one;
    insertion order is the tiebreak _order cannot make. An agent `events`
    says nothing about is left out."""
    parent_of = {agent_id: row.parent_agent_id
                 for agent_id, row in folded.items()}
    for agent_id, parent_agent_id in facts.parents.items():
        if (agent_id != MAIN_AGENT_ID and agent_id not in parent_of
                and not _says_nothing(agent_id, facts)):
            parent_of[agent_id] = parent_agent_id
    return parent_of


def _says_nothing(agent_id, facts):
    """Whether every column of an agent known from `events` alone is a gap:
    no parent, name, model, context or skill. That is the one typeless stop
    Claude Code fires for each agent it runs for its own purposes, and a line
    of nothing but `null` and `?` for each would bury the agents that ran;
    notes/features/telemetry/adrs/orphanAgentPlacement.md."""
    return (placement.is_unplaceable(facts.parents.get(agent_id))
            and claims.named_or_none(facts.names.get(agent_id),
                                     UNKNOWN_AGENT_NAME) is None
            and model_family.of(facts.models.get(agent_id))
            == model_family.UNKNOWN
            and agent_id not in facts.contexts
            and agent_id not in facts.skills)


def _place(agent_id, claimed, parent_of):
    """(the agent this one hangs under or None for the session, whether the
    placement was guessed): the four cases in
    notes/features/telemetry/adrs/orphanAgentPlacement.md."""
    if placement.is_unplaceable(claimed):
        return None, True
    if claimed == MAIN_AGENT_ID:
        return None, False
    if _reaches_session(agent_id, parent_of):
        return claimed, False
    return None, True


def _reaches_session(agent_id, parent_of):
    """Whether following this agent's parents ends at the session.

    A visited set rather than a depth limit, walked over both sources'
    claims; a parent nothing knows about ends the walk too, since it is
    synthesised directly under the session.
    """
    seen = {agent_id}
    current = parent_of[agent_id]
    while True:
        if placement.is_unplaceable(current) or current == MAIN_AGENT_ID:
            return True
        if current in seen:
            return False
        if current not in parent_of:
            return True
        seen.add(current)
        current = parent_of[current]


def _ensure(children, agent_id, roots):
    """Room under the session for an agent nothing claimed a parent for."""
    if agent_id not in children:
        children[agent_id] = []
        roots.append(agent_id)


def _ensure_skill_only(children, skills, roots):
    """Every agent seen on a skill row alone gets a session-level node; the
    main thread's skills go on the session line, which is not a node."""
    for agent_id in skills:
        if agent_id != MAIN_AGENT_ID:
            _ensure(children, agent_id, roots)


def _nodes_for(agent_ids, placed):
    """Ids to Nodes, oldest branch first at every level."""
    return [_node_for(agent_id, placed)
            for agent_id in _ordered(agent_ids, placed.folded,
                                     placed.children)]


def _node_for(agent_id, placed):
    facts = placed.facts
    return Node(
        agent_id=agent_id,
        totals=placed.folded.get(agent_id),
        children=_nodes_for(placed.children[agent_id], placed),
        unresolved=agent_id in placed.unresolved,
        synthetic=agent_id not in placed.folded,
        skills=facts.skills.get(agent_id, ()),
        model=facts.models.get(agent_id),
        effort=facts.efforts.get(agent_id),
        name=facts.names.get(agent_id),
        context=facts.contexts.get(agent_id),
        claimed_parent=placed.parents.get(agent_id),
        worktree=facts.worktrees.get(agent_id),
        compactions=placed.compacted.get(agent_id, 0))


def _ordered(agent_ids, folded, children):
    """Siblings, oldest branch first; a stable sort keeps insertion order
    between branches _order cannot separate."""
    return sorted(agent_ids,
                  key=lambda agent_id: _order(agent_id, folded, children))


def _order(agent_id, folded, children):
    """The id of the first read anywhere in this agent's branch; a branch
    with no reads sorts last, since an `events` id says nothing about where
    it falls among `file_reads` ids."""
    row = folded.get(agent_id)
    ids = [] if row is None else [row.first_id]
    ids.extend(_order(child, folded, children)
               for child in children.get(agent_id, ()))
    return min(ids) if ids else _UNORDERED


def _walk(node, depth, lines):
    lines.append((depth, node))
    for child in node.children:
        _walk(child, depth + 1, lines)


def _agents_drawn(children, main, logged):
    """How many agents the frame puts a line on: lines, not readers, and the
    session line counts whenever the main thread read or merely logged."""
    counted = _count_nodes(children)
    if main is not None or MAIN_AGENT_ID in logged:
        counted += 1
    return counted


def _count_nodes(nodes):
    return sum(1 + _count_nodes(node.children) for node in nodes)
