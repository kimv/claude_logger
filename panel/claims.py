"""What a session's rows claim about each agent, settled to one answer each.

One precedence rule, `outranks`: a row that answered beats one that did not,
then the later row wins; which row is later is a separate question per
table. A NULL and a marker are one thing to the fold, per
notes/unknownLogValues.md.
"""

from collections import namedtuple

from panel import model_family, placement, project_name
from panel.repository.file_read_repository import AgentTotals
from panel.values import (MAIN_AGENT_ID, UNKNOWN_AGENT_NAME, UNKNOWN_EFFORT,
                          UNKNOWN_SESSION_NAME)

AgentFacts = namedtuple(
    "AgentFacts",
    "totals skills models efforts names contexts parents session_name "
    "session_project worktrees")


def settled(poll):
    """Everything one tick claims about its agents, each question answered
    once; `poll` carries the seven lists panel.poll.SessionPoll names."""
    return AgentFacts(
        totals=read_totals(poll.read_totals),
        skills=skills_by_agent(poll.skills),
        models=models_by_agent(poll.models),
        efforts=efforts_by_agent(poll.efforts),
        names=names_by_agent(poll.names),
        contexts=contexts_by_agent(poll.contexts),
        parents=parents_by_agent(poll.agents),
        session_name=session_name(poll.names),
        session_project=session_project(poll.names),
        worktrees=own_worktrees(poll.names))


def split_main_thread(totals):
    """(the main thread's own totals or None, every subagent's), found by id
    alone; notes/features/telemetry/adrs/orphanAgentPlacement.md."""
    return (totals.get(MAIN_AGENT_ID),
            {agent_id: row for agent_id, row in totals.items()
             if agent_id != MAIN_AGENT_ID})


def outranks(row, current, names_it, is_later):
    """Whether `row`'s answer replaces the one already chosen: answered beats
    silent, and `is_later` orders two rows that both did or both did not."""
    named, was_named = names_it(row), names_it(current)
    if named != was_named:
        return named
    return is_later(row, current)


def later_event_row(row, current):
    """Which of two `events` rows for one agent came second, by last_id."""
    return row.last_id > current.last_id


def later_read_group(row, current):
    """Which of two `file_reads` groups for one agent read last.

    A group with no timestamp never outranks one already chosen; equal
    timestamps fall to the higher first id.
    """
    if row.last_read_at is None:
        return False
    if current.last_read_at is None:
        return True
    if row.last_read_at != current.last_read_at:
        return row.last_read_at > current.last_read_at
    return row.first_id > current.first_id


def best_per_agent(rows, names_it, is_later=later_event_row):
    """{agent id: the one row of its that says the most}, by `outranks`."""
    chosen = {}
    for row in rows:
        current = chosen.get(row.agent_id)
        if current is None or outranks(row, current, names_it, is_later):
            chosen[row.agent_id] = row
    return chosen


def skills_by_agent(skill_rows):
    """{agent id: (skill, ...)} in first-use order; collected, never settled,
    since two skills are not two claims about one thing."""
    collected = {}
    for row in skill_rows:
        collected.setdefault(row.agent_id, []).append(row.skill)
    return {agent_id: tuple(names) for agent_id, names in collected.items()}


def models_by_agent(model_rows):
    """{agent id: the one model it ran as}."""
    return {agent_id: row.model
            for agent_id, row in best_per_agent(model_rows,
                                                names_a_model).items()}


def efforts_by_agent(effort_rows):
    """{agent id: the one effort it ran at}, kept as stored so NO_EFFORT
    stays tellable from UNKNOWN_EFFORT;
    notes/features/telemetry/adrs/effortBesideModel.md."""
    return {agent_id: row.effort
            for agent_id, row in best_per_agent(effort_rows,
                                                names_an_effort).items()}


def names_by_agent(name_rows):
    """{agent id: its name as the winning row stored it}; a NULL and
    UNKNOWN_AGENT_NAME stay apart here, unlike in `session_name`."""
    return {agent_id: row.agent_name
            for agent_id, row in best_per_agent(name_rows,
                                                names_an_agent).items()}


def parents_by_agent(agent_rows):
    """{agent id: the one parent it claimed}, the `events` half of where an
    agent hangs; `read_totals` settles the `file_reads` half the same way."""
    return {agent_id: row.parent_agent_id
            for agent_id, row in best_per_agent(agent_rows,
                                                names_a_parent).items()}


def contexts_by_agent(context_rows):
    """{agent id: its newest measured context}, a lookup rather than a fold:
    a measurement supersedes the one before, a NULL never wins, and an agent
    never measured is absent."""
    return {row.agent_id: row.context_tokens for row in context_rows
            if row.context_tokens is not None}


def session_name(name_rows):
    """The session's one name from every row its agents wrote, or None."""
    chosen = None
    for row in name_rows:
        if chosen is None or outranks(row, chosen, names_a_session,
                                      later_event_row):
            chosen = row
    return None if chosen is None else named_or_none(chosen.session_name,
                                                     UNKNOWN_SESSION_NAME)


def session_project(name_rows):
    """The `project` drawn above a session, or None: the first one any of its
    rows carries, in the worktree its main thread's newest row is in while
    that row is still in the same project;
    notes/features/telemetry/adrs/projectAboveSession.md."""
    placed = [row for row in name_rows if names_a_project(row)]
    if not placed:
        return None
    started = project_name.base(
        min(placed, key=lambda row: row.first_id).project)
    newest = projects_by_agent(placed).get(MAIN_AGENT_ID, started)
    return newest if project_name.base(newest) == started else started


def own_worktrees(name_rows):
    """{agent id: the worktree it is in} for each subagent in another one than
    the main thread, and for no other."""
    projects = projects_by_agent(name_rows)
    shared = projects.pop(MAIN_AGENT_ID, None)
    return {agent_id: project_name.worktree(project)
            for agent_id, project in projects.items()
            if project != shared and project_name.worktree(project)}


def projects_by_agent(name_rows):
    """{agent id: the `project` of its newest row carrying one}: where an agent
    is moves, unlike what it is called, so the later row is simply right."""
    return {agent_id: row.project
            for agent_id, row in best_per_agent(name_rows,
                                                names_a_project).items()
            if names_a_project(row)}


def read_totals(rows):
    """Several `file_reads` groups per agent folded to one, insertion ordered
    by first read; the repository splits by claimed parent, this merges."""
    folded = {}
    for row in rows:
        existing = folded.get(row.agent_id)
        folded[row.agent_id] = row if existing is None else _merge(existing,
                                                                  row)
    return folded


def _merge(existing, row):
    """Two of one agent's read groups as one AgentTotals: counts sum across
    them, the parent is the one `outranks` picks."""
    parent = (row if outranks(row, existing, names_a_parent, later_read_group)
              else existing).parent_agent_id
    return AgentTotals(
        agent_id=existing.agent_id,
        parent_agent_id=parent,
        files=existing.files + row.files,
        chars=add(existing.chars, row.chars),
        unmeasured=existing.unmeasured + row.unmeasured,
        first_id=min(existing.first_id, row.first_id),
        last_read_at=latest(existing.last_read_at, row.last_read_at))


def add(left, right):
    """Two sums added where None is "not measured": None plus a number is
    that number, None plus None stays None."""
    if left is None:
        return right
    if right is None:
        return left
    return left + right


def latest(left, right):
    """The later of two clocks, either of which may be None."""
    if left is None:
        return right
    if right is None:
        return left
    return max(left, right)


def names_a_parent(row):
    """Whether this row said anything about where its agent hangs."""
    return not placement.is_unplaceable(row.parent_agent_id)


def names_a_model(row):
    return model_family.of(row.model) != model_family.UNKNOWN


def names_an_effort(row):
    """NO_EFFORT counts as an answer; only the marker and a NULL do not."""
    return row.effort is not None and row.effort != UNKNOWN_EFFORT


def names_an_agent(row):
    return named_or_none(row.agent_name, UNKNOWN_AGENT_NAME) is not None


def names_a_session(row):
    return named_or_none(row.session_name, UNKNOWN_SESSION_NAME) is not None


def names_a_project(row):
    return row.project is not None


def named_or_none(name, marker):
    """The name, or None for both ways a row can carry none of one."""
    return None if name is None or name == marker else name
