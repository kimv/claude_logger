"""Which of an agent's lineage records wins, and what the survivors say.

Precedence per notes/features/agentIds/adrs/parentLineage.md; what each Details
field reads from per notes/features/hook/adrs/modelEffortFromSpawn.md. Nothing
here raises: a fold that cannot be made answers emptily.
"""

from panel.hook import lineage_record


class SessionLineage:
    """What one session's records say, folded once and asked several things."""

    def __init__(self, records):
        """The records as written, and the edges that survived folding."""
        self.records = records
        self.edges = fold_edges(records)

    def knows(self, agent_id):
        """Whether an edge for this agent survived.

        Ask this before `parent_of`: an agent nothing knows answers None there
        too, and the two Nones mean opposite things.
        """
        return agent_id in self.edges

    def parent_of(self, agent_id):
        """The agent that spawned this one, or None for the main thread."""
        return self.edges.get(agent_id)

    def contradicted(self, agent_id):
        """Whether this agent's claim is one a later tool result disproved."""
        return agent_id in contradicted_agents(self.records)

    def details_of(self, agent_id):
        """The model, effort and name observed of this agent."""
        return fold_details(self.records).get(
            agent_id, lineage_record.NOTHING_KNOWN)

    def unclaimed_spawns(self, agent_type):
        """The spawns of this type no edge accounts for yet, oldest first."""
        claimed = claimed_tool_use_ids(self.records)
        return [spawn for spawn in spawns(self.records)
                if spawn.tool_use_id not in claimed
                and spawn.agent_type == agent_type]

    def pairing_is_forced(self, agent_type):
        """Whether one candidate left is a match rather than a remainder.

        Per notes/features/agentIds/adrs/parentLineage.md.
        """
        return agent_type not in unpaired_spawn_types(self.records)


def spawns(records):
    """The spawn records, oldest first."""
    found = []
    for record in records:
        spawn = lineage_record.as_spawn(record)
        if spawn is not None:
            found.append(spawn)
    return found


def unpaired_spawn_types(records):
    """The agent types some standing claim took a spawn of without pairing.

    Read off the folded edges rather than the raw records, so a claim a tool
    result has already replaced stops holding its type suspect.
    """
    type_of = {spawn.tool_use_id: spawn.agent_type for spawn in spawns(records)}
    return {type_of.get(edge.tool_use_id) for edge in _fold(records).values()
            if not edge.paired and edge.tool_use_id}


def claimed_tool_use_ids(records):
    """The spawns some edge already accounts for, so no two agents claim one."""
    claimed = set()
    for record in records:
        edge = lineage_record.as_edge(record)
        if edge is not None and edge.tool_use_id:
            claimed.add(edge.tool_use_id)
    return claimed


def fold_edges(records):
    """The records collapsed to {agent id: parent}; a None parent is the main thread."""
    try:
        return {agent_id: edge.parent
                for agent_id, edge in _fold(records).items()}
    except Exception:
        return {}


def fold_details(records):
    """The records collapsed to {agent id: Details}.

    Field sources, and why an unpaired edge reads neither model nor name:
    notes/features/hook/adrs/modelEffortFromSpawn.md.
    """
    try:
        spawn_of = {spawn.tool_use_id: spawn for spawn in spawns(records)}
        efforts = _fold_efforts(records)
        details = {agent_id: _edge_details(edge, spawn_of, efforts, agent_id)
                   for agent_id, edge in _fold(records).items()}
        for agent_id, effort in efforts.items():
            details.setdefault(agent_id, lineage_record.Details(
                model=None, effort=effort, name=None))
        return details
    except Exception:
        return {}


def contradicted_agents(records):
    """Agent ids whose claim a later tool result gave to someone else.

    Distinct from an agent with no claim at all: this one is provably wrong
    rather than unheard of.
    """
    try:
        claims, _, owner_of_spawn = _fold_parts(records)
        return {agent_id for agent_id, edge in claims.items()
                if owner_of_spawn.get(edge.tool_use_id, agent_id) != agent_id}
    except Exception:
        return set()


def _edge_details(edge, spawn_of, efforts, agent_id):
    """One agent's Details off its winning edge and, when paired, its spawn."""
    spawn = spawn_of.get(edge.tool_use_id) if edge.paired else None
    return lineage_record.Details(
        model=edge.model or (spawn.model if spawn else None),
        effort=efforts.get(agent_id),
        name=spawn.name if spawn else None)


def _fold_efforts(records):
    """{agent id: effort} over the detail records, the last one written winning."""
    efforts = {}
    for record in records:
        detail = lineage_record.as_detail(record)
        if detail is not None:
            efforts[detail.agent_id] = detail.effort
    return efforts


def _fold_parts(records):
    """One walk over the edge records: claims, confirmed edges, spawn owners.

    Shared by _fold and contradicted_agents so the two can never disagree
    about which claim a tool result proved wrong.
    """
    claims = {}
    confirmed = {}
    owner_of_spawn = {}
    for record in records:
        edge = lineage_record.as_edge(record)
        if edge is None:
            continue
        if edge.source == lineage_record.SOURCE_TOOL_RESULT:
            confirmed[edge.agent_id] = edge
            if edge.tool_use_id:
                owner_of_spawn[edge.tool_use_id] = edge.agent_id
        else:
            claims[edge.agent_id] = edge
    return claims, confirmed, owner_of_spawn


def _fold(records):
    """The edge records collapsed to {agent id: Edge}, tool results winning."""
    claims, confirmed, owner_of_spawn = _fold_parts(records)
    folded = {}
    for agent_id, edge in claims.items():
        if owner_of_spawn.get(edge.tool_use_id, agent_id) == agent_id:
            folded[agent_id] = edge
    folded.update(confirmed)
    return folded
