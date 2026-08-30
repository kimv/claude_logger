"""End to end: a subagent spawns a subagent, and the log keeps the chain straight.

The lifecycle scenarios in session_lifecycle_test.py drive a session that
spawns nothing, so every row they read belongs to the main thread and every
parent they assert is a null. This file is the other half: one real session in
which the main thread spawns `A`, `A` spawns `B`, and the log has to say so —
`B`'s lines naming `A`, `A`'s naming the main thread, and the main thread's
naming nobody.

Depth 2 is the point. A child of the main thread only proves that a parent can
be resolved at all; a **grandchild** proves the lineage map answers with a real
agent id rather than with the one label it could have hard coded. That is
scenario 3 of [[Parent agent id acceptance criteria]] — "another subagent
spawned it, at any depth" — and, because every row of an agent is checked
rather than only its first, scenario 5 alongside it.

No payload names a parent, so none of this is Claude Code telling the truth
about itself: `SubagentStart` carries the child's own id and nothing more, and
the parent comes from edges this project records off the `Agent` tool's
PreToolUse and PostToolUse. See agent_ids.py. A unit suite proves that resolver
against payloads this project wrote; only a driven session proves that a
subagent's own `Agent` call fires PreToolUse the same way the main thread's
does, which is the single assumption depth 2 rests on.

`logger/hook/live_lineage_check.py` drives the same shape as its D2 case, by
hand and across models, and reports rather than asserts. This file is the
automated one: it runs under pytest, against the repo's own settings, and fails
the suite. The prompt wording is deliberately duplicated rather than imported —
that script is a driver, not a library, and a test that needs to tune its own
prompt should not have to change a manual tool to do it.

**A spawning session reports the main thread's turn done more than once**, and
that was found here rather than predicted. The first run against sonnet logged
`Main Agent Work Done` in fourth place, between the child's `Subagent Start`
and the child's own spawn — while the chain was still being built and before
the grandchild existed at all — and then again at the end of the run. So
neither the count nor the first of them says anything about whether the session
finished: this file waits on `Session End`, and asserts ordering against the
last turn rather than the first. The lifecycle scenarios already allowed more
than one, but nothing there had ever seen a second.

What is asserted and what is left alone:

    parent            asserted on every row of both subagents. This is the
                      subject: one parent per agent, and the grandchild's is
                      the child's agent id.

    model             asserted by fragment. A subagent's model comes from the
                      spawn record — what the `Agent` call asked for — until
                      the tool result lands with the id Claude Code resolved,
                      and for a synchronous spawn that is after the child has
                      already stopped. So both spellings are in play on one
                      run and only the fragment is stable.

    effort            not asserted. A subagent's effort is known only from its
                      own SubagentStop, and nothing here asks it to run at one.
                      What a spawned agent reports is its own question — see
                      testingTODO's open item on children agents' main fields.

    agent_name        asserted as the agent type on every subagent row, and as
                      NULL on the main thread's. The type is the fallback a
                      subagent takes when its `Agent` call gave it no name,
                      and a headless session has no `name` parameter to give
                      — so this is the only branch a driven run can reach.
                      The other is in [[What the e2e suite cannot reach]].
"""

import pytest

import agents
import claude_runner
import log_reader

import agent_ids
from claude_events import ClaudeEvent
from soft_check import SoftChecks

SUBAGENT_SPAWNED = ClaudeEvent.SUBAGENT_SPAWNED.value
SUBAGENT_START = ClaudeEvent.SUBAGENT_START.value
SUBAGENT_WORK_DONE = ClaudeEvent.SUBAGENT_WORK_DONE.value
MAIN_AGENT_WORK_DONE = ClaudeEvent.MAIN_AGENT_WORK_DONE.value
SESSION_END = ClaudeEvent.SESSION_END.value

MAIN_AGENT = agent_ids.MAIN_AGENT_ID

# The agent type both spawns in this chain ask for, and so the name both
# subagents end up logged under — spawn_instruction below names it in the
# prompt, and agent_ids falls back to it when a spawn gave no name.
SPAWNED_AGENT_TYPE = agent_ids.DEFAULT_AGENT_TYPE

# Three turns run one after another here — the main thread's, the child's, and
# the grandchild's — where a lifecycle scenario waits on one. The default in
# claude_runner would be measuring the wrong thing.
NESTED_RUN_TIMEOUT_SECONDS = 600

# Two subagents, two spawns and a main thread turn, all after the run returned.
# Longer than the default because there are more short lived hook processes
# still finishing their writes, and they are not ordered among themselves.
ROWS_TIMEOUT_SECONDS = 20

# The chain this session is asked to build: the main thread spawns one agent,
# whose entire job is to spawn one more.
CHAIN_DEPTH = 2


def spawn_instruction(model, prompt):
    """One `Agent` call, spelled out so even a weaker driving model makes it.

    A prompt that merely describes wanting a subagent gets a model that
    reasons about whether one is warranted. Naming the tool, the agent type
    and the exact inner prompt takes that judgement away, which is what makes
    the spawn something a test may rely on rather than hope for. A run that
    spawned nothing is a failure of this wording, not of the lineage.
    """
    return ("Call the Agent tool exactly once, with subagent_type "
            "'{}', model '{}', and this prompt: \"{}\". "
            "Do not use any other tool.".format(
                SPAWNED_AGENT_TYPE, model, prompt))


def nested_spawn_prompt(model):
    """main -> A -> B, as one prompt handed to the main thread.

    The inner instruction's double quotes become single ones so that it can sit
    inside the outer one's without ending it early.
    """
    inner = spawn_instruction(model, "Reply with the single word: ok.")
    return spawn_instruction(model, inner.replace('"', "'"))


def parents_by_agent(rows):
    """{agent id: every parent it was logged with}.

    A set rather than one value on purpose: an agent whose parent is resolved
    at SubagentStart and unresolved by SubagentStop would read as one entry
    with two members, which is the failure scenario 5 is about and is
    invisible if only the first row is looked at.
    """
    parents = {}
    for row in rows:
        parents.setdefault(row.agent_id, set()).add(row.parent_agent_id)
    return parents


def started_subagents(rows):
    """The subagents this session was seen to start, in the order they started.

    Read off Subagent Start rather than off every row that carries an agent id.
    Claude Code runs internal agents of its own that no registerable hook sees
    spawn; those surface as a lone Subagent Work Done with an unresolved
    parent, which is the honest outcome for them and is not this session's
    chain.
    """
    return log_reader.agents_with_title(rows, SUBAGENT_START)


def chain_is_logged(rows):
    """Whether the whole shape has landed: both subagents ran, session closed.

    Session End rather than the main thread's turn, even though the turn is
    what the chain hangs off. A spawning session reports its turn done more
    than once and the first of those lands mid-chain — see the module
    docstring — so counting them says nothing about whether the run finished.
    Session End is the one row nothing else can follow.
    """
    return (len(started_subagents(rows)) >= CHAIN_DEPTH
            and log_reader.count_with_title(rows, SUBAGENT_WORK_DONE) >= CHAIN_DEPTH
            and log_reader.count_with_title(rows, SESSION_END) >= 1)


def described(rows):
    """The rows as (id, title, agent, parent), for a failure message to carry.

    The id is in there because half of what can go wrong here is an ordering
    question, and "which row came first" is unanswerable from titles alone.
    """
    return [(row.id, row.title, row.agent_id, row.parent_agent_id)
            for row in rows]


@pytest.mark.parametrize("agent", agents.AGENTS, ids=agents.NAMES)
def G_a_subagent_spawned_another_W_a_line_is_written_T_the_parent_is_the_spawner(agent, tmp_path):
    # given
    logs_root = tmp_path / "logs"
    lineage_root = tmp_path / "lineage"
    last_id_before_run = log_reader.latest_id(logs_root)

    # when
    session_id, completed = claude_runner.run(
        nested_spawn_prompt(agent.model), model=agent.model, effort=agent.effort,
        logs_root=logs_root, lineage_root=lineage_root,
        timeout=NESTED_RUN_TIMEOUT_SECONDS)

    # then
    assert session_id, claude_runner.failure_detail(completed)

    rows = log_reader.wait_for(last_id_before_run, session_id, chain_is_logged,
                               logs_root=logs_root,
                               timeout=ROWS_TIMEOUT_SECONDS)

    # Hard, not soft: without two subagents there is no chain, and every check
    # below is about the chain. A run that spawned nothing failed at the prompt
    # rather than at the lineage, so the message says what did land.
    started = started_subagents(rows)
    assert len(started) == CHAIN_DEPTH, (
        "session {} started {} subagent(s), wanted a chain of {}; logged {}; "
        "{}".format(session_id, len(started), CHAIN_DEPTH, described(rows),
                    claude_runner.failure_detail(completed)))

    parents = parents_by_agent(rows)
    children_of_main = [started_agent for started_agent in started
                        if parents[started_agent] == {MAIN_AGENT}]
    assert len(children_of_main) == 1, (
        "wanted exactly one subagent naming {} as its parent, got {}; logged "
        "{}".format(MAIN_AGENT, children_of_main, described(rows)))

    child = children_of_main[0]
    grandchild = next(started_agent for started_agent in started
                      if started_agent != child)

    # Soft: one real session, three real turns, backs every check below, so a
    # run that stopped at the first mismatch would hide the rest behind another
    # session's worth of tokens.
    with SoftChecks() as check:
        # The subject. The grandchild names the agent between it and the main
        # thread — a real agent id, never the main thread's label and never one
        # of the markers a gap reads as.
        check(parents[grandchild] == {child},
              "grandchild {} was logged with parent(s) {}, wanted {{{!r}}}"
              .format(grandchild, sorted(map(str, parents[grandchild])), child))

        # Scenario 5, at depth 2: an agent's parent is decided once and every
        # later line repeats it, rather than resolving again per event.
        for started_agent in started:
            check(len(parents[started_agent]) == 1,
                  "subagent {} was logged with {} different parents: {}".format(
                      started_agent, len(parents[started_agent]),
                      sorted(map(str, parents[started_agent]))))

        # The main thread is still a root. Its parent is a genuine null, not
        # one of log_store.UNRESOLVED_PARENT_MARKERS: nothing spawned it, so
        # there is nothing to resolve.
        check(parents.get(MAIN_AGENT) == {None},
              "main thread was logged with parent(s) {}, wanted {{None}}".format(
                  sorted(map(str, parents.get(MAIN_AGENT, set())))))

        # Both spawns were logged from inside the agent that made the call, so
        # the second one comes from the child rather than from the main thread.
        # That is what a nested spawn looks like from the spawner's side.
        spawners = log_reader.agents_with_title(rows, SUBAGENT_SPAWNED)
        check(spawners == [MAIN_AGENT, child],
              "{} was logged by {}, wanted {}".format(
                  SUBAGENT_SPAWNED, spawners, [MAIN_AGENT, child]))

        # Both subagents ran to completion, and each still names its own
        # parent on the way out — the end of a life, not just its start.
        for started_agent, parent in ((child, MAIN_AGENT), (grandchild, child)):
            done = [row for row
                    in log_reader.rows_for_agent(rows, started_agent)
                    if row.title == SUBAGENT_WORK_DONE]
            check(len(done) == 1,
                  "subagent {} logged {} {} row(s), wanted 1".format(
                      started_agent, len(done), SUBAGENT_WORK_DONE))
            for row in done:
                check(row.parent_agent_id == parent,
                      "row {} ({}) parent {!r} != {!r}".format(
                          row.id, SUBAGENT_WORK_DONE, row.parent_agent_id,
                          parent))

        # Every row of this run says what its own agent runs as, subagents
        # included. Matched by fragment: see the module docstring.
        for started_agent in started:
            for row in log_reader.rows_for_agent(rows, started_agent):
                check(row.model and agent.model_fragment in row.model,
                      "row {} ({}) model {!r} does not contain {!r}".format(
                          row.id, row.title, row.model, agent.model_fragment))

        # And says what it is called. Neither spawn named its child — a
        # headless session has no `name` parameter to name one with — so both
        # are known by the agent type the call asked for.
        for started_agent in started:
            for row in log_reader.rows_for_agent(rows, started_agent):
                check(row.agent_name == SPAWNED_AGENT_TYPE,
                      "row {} ({}) agent_name {!r} != {!r}".format(
                          row.id, row.title, row.agent_name,
                          SPAWNED_AGENT_TYPE))

        # The main thread stays nameless, one row deeper than the lifecycle
        # scenario proves it: a session that spawns still gives itself no name.
        for row in log_reader.rows_for_agent(rows, MAIN_AGENT):
            check(row.agent_name is None,
                  "row {} ({}) agent_name {!r} is not None".format(
                      row.id, row.title, row.agent_name))

        # All of it is one run's evidence, and it happened in the order the
        # chain forced: the child had to start before it could spawn, and the
        # main thread's turn could not finish until both had returned. Only
        # gaps a whole turn wide are asserted — the hook processes writing
        # these rows are not ordered among themselves.
        for row in rows:
            check(row.session_id == session_id,
                  "row {} session_id {!r} != {!r}".format(
                      row.id, row.session_id, session_id))

        child_started = log_reader.first_with_title(
            log_reader.rows_for_agent(rows, child), SUBAGENT_START)
        grandchild_started = log_reader.first_with_title(
            log_reader.rows_for_agent(rows, grandchild), SUBAGENT_START)
        check(child_started.id < grandchild_started.id,
              "{} started at row {}, before its spawner {} at row {}".format(
                  grandchild, grandchild_started.id, child, child_started.id))

        # The last turn, not the first: the earlier ones are reported while
        # the chain is still being built. See the module docstring.
        turn_done = log_reader.last_with_title(rows, MAIN_AGENT_WORK_DONE)
        check(turn_done is not None
              and grandchild_started.id < turn_done.id,
              "the last {} did not land after the whole chain had started; "
              "logged {}".format(MAIN_AGENT_WORK_DONE, described(rows)))
