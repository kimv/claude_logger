"""End to end: a real session starts, and the log says so.

The unit suites in logger/ prove the hook against payloads this project wrote
itself. This proves the wiring: that Claude Code actually fires SessionStart,
that the registered hook actually runs, and that the row it writes names the
session Claude Code says it started, tags the main thread, and carries a time.

Running this starts a real Claude Code session and spends real tokens. It is in
tests/ rather than beside the code so that `cd logger && pytest` never picks it
up by accident.

Model and effort are not asserted yet. A SessionStart payload carries neither,
so both are read off the transcript and may legitimately land as UNKNOWN_MODEL
or UNKNOWN_EFFORT — see logger/hook/agent_ids.py. Asserting on them is what the
parameterised iteration in notes/features/testing/Testing.md is for.
"""

from datetime import datetime

import pytest

import claude_runner
import log_reader

import agent_ids
from claude_events import ClaudeEvent

# Asks for a one word reply and no tool, so the run is as short and as cheap as
# a real session can be. What the session does is irrelevant here; that it
# started is the whole subject.
TRIVIAL_PROMPT = "Reply with the single word: done. Do not use any tool."

pytestmark = pytest.mark.skipif(
    not claude_runner.claude_is_available(),
    reason="claude is not on PATH; there is no session to drive")


def G_a_repo_with_logging_hooks_W_a_session_is_started_T_the_row_names_the_session_the_main_agent_and_a_time():
    # given
    model = "sonnet"
    effort = "low"
    last_id_before_run = log_reader.latest_id()
    started_at = datetime.now()

    # when
    session_id, completed = claude_runner.run(
        TRIVIAL_PROMPT, model=model, effort=effort)

    # then
    assert session_id, claude_runner.failure_detail(completed)

    row = log_reader.wait_for_title(
        last_id_before_run, session_id, ClaudeEvent.SESSION_START.value)
    assert row is not None, "no {} row for session {}; {}".format(
        ClaudeEvent.SESSION_START.value, session_id,
        claude_runner.failure_detail(completed))

    assert row.session_id == session_id
    assert row.agent_id == agent_ids.MAIN_AGENT_ID
    # A genuine root, not one of log_store.UNRESOLVED_PARENT_MARKERS: nothing
    # spawned the main thread, so its parent is a NULL rather than a marker.
    assert row.parent_agent_id is None
    assert started_at <= datetime.fromisoformat(row.logged_at) <= datetime.now()
