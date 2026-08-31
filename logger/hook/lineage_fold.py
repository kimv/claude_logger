"""Which of an agent's lineage records wins, and what the survivors say.

The precedence is the whole of it, and none of it touches a disk. A later edge
beats an earlier one, and an edge from a tool result beats a claim whatever the
order, because a tool result is the Agent tool naming its own child rather than
a match made on agent type. A claim the tool results contradict — it took a
spawn that turned out to belong to another agent — is dropped rather than kept,
so that agent reads as unresolved instead of wrongly parented.

SessionLineage is what a caller actually holds. It is built from one read of
one session's file and answers every question the hook asks of it, which is the
point: the questions used to be spelled out at each call site in agent_ids, and
each spelling that reached for the file again cost another open of it. A hook
fires on every tool call, so a question per read is not a cost this can carry.

Nothing here raises. A lineage file is written by concurrent processes, and a
fold that cannot be made answers emptily rather than costing the hook that
asked.
"""

import lineage_record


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

        A claim that gave up its pairing took a spawn that could have belonged
        to any child of its type, so what it leaves behind is not identified
        either. Forced again once the tool results replace those claims, which
        is the same turn.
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
    """The records collapsed to {agent id: parent}, where None is the main thread."""
    try:
        return {agent_id: edge.parent
                for agent_id, edge in _fold(records).items()}
    except Exception:
        return {}


def fold_details(records):
    """The records collapsed to {agent id: Details}.

    The model comes from the spawn that started the agent, preferring what the
    Agent tool resolved over what the call asked for. The resolved one is a
    full model id and is present even when the call named no model, but it only
    arrives with the tool result, which for an ordinary spawn lands after the
    child has already started.

    The effort comes from the agent's own detail record and from nowhere else,
    so it is absent until something the agent itself triggered has been seen.
    An agent with a detail but no edge still appears here: its effort is known
    even though its spawn was not.

    The name comes from the spawn alone. Nothing corrects it later the way a
    tool result corrects the model, because the `Agent` tool hands back the
    child's id and type and never the name the call chose for it.

    An edge that is not paired names a spawn it accounted for rather than the
    one that started the agent, so neither is read off it. Its parent still
    stands: that is what the edge is exact about.

    Any field is None when nothing observed it, and is left that way rather
    than guessed at.
    """
    try:
        spawn_of = {spawn.tool_use_id: spawn for spawn in spawns(records)}
        efforts = _fold_efforts(records)
        details = {}
        for agent_id, edge in _fold(records).items():
            spawn = spawn_of.get(edge.tool_use_id) if edge.paired else None
            details[agent_id] = lineage_record.Details(
                model=edge.model or (spawn.model if spawn else None),
                effort=efforts.get(agent_id),
                name=spawn.name if spawn else None)
        for agent_id, effort in efforts.items():
            if agent_id not in details:
                details[agent_id] = lineage_record.Details(
                    model=None, effort=effort, name=None)
        return details
    except Exception:
        return {}


def contradicted_agents(records):
    """Agent ids whose SubagentStart claim a later tool result gave to someone else.

    Distinct from an agent with no claim at all: this one happened and is
    provably wrong, rather than there being nothing to fold in the first place.
    A caller that only needs the surviving parents wants fold_edges; this is
    for one that also wants to say why a dropped claim is missing.
    """
    try:
        claims, _, owner_of_spawn = _fold_parts(records)
        return {agent_id for agent_id, edge in claims.items()
                if owner_of_spawn.get(edge.tool_use_id, agent_id) != agent_id}
    except Exception:
        return set()


def _fold_efforts(records):
    """{agent id: effort} over the detail records, the last one written winning."""
    efforts = {}
    for record in records:
        detail = lineage_record.as_detail(record)
        if detail is not None:
            efforts[detail.agent_id] = detail.effort
    return efforts


def _fold_parts(records):
    """One walk over the edge records: the claims, the confirmed edges, and
    which agent a tool result gave each spawn to.

    Shared by _fold and contradicted_agents so the two can never disagree about
    which claim a tool result proved wrong.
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
    """The edge records collapsed to {agent id: Edge}, tool results winning.

    The one walk behind both fold_edges and fold_details, so the two can never
    disagree about which edge an agent ended up with.
    """
    claims, confirmed, owner_of_spawn = _fold_parts(records)
    folded = {}
    for agent_id, edge in claims.items():
        if owner_of_spawn.get(edge.tool_use_id, agent_id) == agent_id:
            folded[agent_id] = edge
    folded.update(confirmed)
    return folded
