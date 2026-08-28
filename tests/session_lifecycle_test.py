"""End to end: a real session runs, and the log tells the whole story.

The unit suites in logger/ prove the hook against payloads this project wrote
itself. This proves the wiring: that Claude Code actually fires SessionStart,
Stop and SessionEnd, that the registered hook actually runs on each, and that
the three rows name the session Claude Code says it started, tag the main
thread, arrive in order, and say what the session ran as.

It runs once per agent in agents.py, so a full run starts three real Claude Code
sessions and spends real tokens. It is in tests/ rather than beside the code so
that `cd logger && pytest` never picks it up by accident.

Which columns are asserted, and which are left alone, is not arbitrary:

    Session Start          asserted as UNKNOWN_MODEL and UNKNOWN_EFFORT. That
                           is the answer, not a gap: the payload carries
                           neither, and the transcript holds no completed turn
                           yet for either to be read off — transcript.py says
                           so in as many words.

    Main Agent Work Done   effort asserted, model not. Stop carries the effort
                           on the payload, so it is exact. The model still
                           comes from the transcript, which in a headless run
                           has not been flushed by the time the hook fires: it
                           has read UNKNOWN_MODEL in every run observed, and
                           asserting either value would be asserting a race.

    Session End            both asserted. By then the turn is on disk, so the
                           model is the resolved id and the effort is what the
                           transcript recorded.
"""

from datetime import datetime

import pytest

import agents
import claude_runner
import log_reader

import agent_ids
from claude_events import ClaudeEvent
from logger import UNKNOWN_EFFORT, UNKNOWN_MODEL

# Asks for a one word reply and no tool, so the run is as short and as cheap as
# a real session can be. What the session does is irrelevant here; that it ran
# from start to finish is the whole subject.
TRIVIAL_PROMPT = "Reply with the single word: done. Do not use any tool."

# The main thread's whole life, in the order Claude Code fires the events.
SESSION_START = ClaudeEvent.SESSION_START.value
MAIN_AGENT_WORK_DONE = ClaudeEvent.MAIN_AGENT_WORK_DONE.value
SESSION_END = ClaudeEvent.SESSION_END.value
LIFECYCLE_TITLES = (SESSION_START, MAIN_AGENT_WORK_DONE, SESSION_END)

pytestmark = pytest.mark.skipif(
    not claude_runner.claude_is_available(),
    reason="claude is not on PATH; there is no session to drive")


@pytest.mark.parametrize("agent", agents.AGENTS, ids=agents.NAMES)
def G_a_repo_with_logging_hooks_W_a_session_runs_as_an_agent_T_its_start_its_turn_and_its_end_are_logged(agent, tmp_path):
    # given
    logs_root = tmp_path / "logs"
    lineage_root = tmp_path / "lineage"
    last_id_before_run = log_reader.latest_id(logs_root)
    started_at = datetime.now()

    # when
    session_id, completed = claude_runner.run(
        TRIVIAL_PROMPT, model=agent.model, effort=agent.effort,
        logs_root=logs_root, lineage_root=lineage_root)

    # then
    assert session_id, claude_runner.failure_detail(completed)

    rows = log_reader.wait_for_titles(
        last_id_before_run, session_id, LIFECYCLE_TITLES, logs_root=logs_root)
    assert {row.title for row in rows} >= set(LIFECYCLE_TITLES), (
        "session {} logged {}, wanted {}; {}".format(
            session_id, [row.title for row in rows], list(LIFECYCLE_TITLES),
            claude_runner.failure_detail(completed)))

    start = log_reader.first_with_title(rows, SESSION_START)
    work_done = log_reader.first_with_title(rows, MAIN_AGENT_WORK_DONE)
    end = log_reader.first_with_title(rows, SESSION_END)

    # Every row belongs to this run's main thread. parent_agent_id is a genuine
    # null rather than one of log_store.UNRESOLVED_PARENT_MARKERS: nothing
    # spawned the main thread, so it has no parent to fail to resolve.
    for row in rows:
        assert row.session_id == session_id
        assert row.agent_id == agent_ids.MAIN_AGENT_ID
        assert row.parent_agent_id is None

    # A session opens once and closes once. It may finish more than one turn,
    # so the turn is counted differently from the two that bracket it.
    assert log_reader.count_with_title(rows, SESSION_START) == 1
    assert log_reader.count_with_title(rows, SESSION_END) == 1
    assert log_reader.count_with_title(rows, MAIN_AGENT_WORK_DONE) >= 1

    # Written in the order they happened, and all of it inside the run.
    assert start.id < work_done.id < end.id
    times = [datetime.fromisoformat(row.logged_at)
             for row in (start, work_done, end)]
    assert times == sorted(times)
    assert started_at <= times[0] and times[-1] <= datetime.now()

    # Nothing has observed the model or the effort this early.
    assert start.model == UNKNOWN_MODEL
    assert start.effort == UNKNOWN_EFFORT

    # The finished turn knows its effort from its own payload.
    assert work_done.effort == agent.turn_effort

    # And by the end, the transcript names the model that wrote it.
    assert agent.model_fragment in end.model
    assert end.effort == agent.end_effort
