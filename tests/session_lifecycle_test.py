"""End to end: a real session runs, and the log tells the whole story.

The unit suites in logger/ prove the hook against payloads this project wrote
itself. This proves the wiring: that Claude Code actually fires SessionStart,
Stop and SessionEnd, that the registered hook actually runs on each, and that
the three rows name the session Claude Code says it started, tag the main
thread, arrive in order, and say what the session ran as.

Three scenarios, all about the main thread. The first is the lifecycle above.
The second greets the session with one word and asserts that the skill it
reached for on its own was logged — nothing in that prompt names a skill, so a
`Skill Triggered` row is proof the model chose it, which is the part worth
testing. It also carries the checks on the skills the loader hook put into
context before the session was asked anything, because that hook fires on
every session and its rows are therefore already in this scenario's evidence
— see notes/features/hook/adrs/A loaded skill is logged by the loader.md.
Those two run once per agent in agents.py, so they start six real Claude Code
sessions and spend real tokens.

`Skill Triggered` is consequently the one title this file never asks for by
title alone: a session logs several, and only the message says which is which.

The third is the same skill invoked the other way, by typing `/greeting`, which
never becomes a `Skill` tool call and so needs a whole second road through the
hook — see notes/features/hook/adrs/A slash command is a skill only if one is
on disk.md. It runs against one agent rather than three: Claude Code expands
the command before the model is asked anything, so no part of what is under
test depends on which model the session runs.

This file is in tests/ rather than beside the code so that `cd logger &&
pytest` never picks it up by accident.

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

    agent_name             asserted as NULL on every row. The main thread of a
                           session not started with `--agent` has no name at
                           all, which is a fact about the session rather than
                           something that went unobserved — see
                           notes/features/logger/adrs/Session and agent names
                           as columns.md.

    session_name           asserted as UNKNOWN_SESSION_NAME on every row, and
                           that is the answer rather than a gap. Claude Code
                           writes the generated title into the transcript a
                           turn or two in, and a headless run this short has
                           always finished first. A run that ever does earn a
                           title fails here, which is the right way to find out.
"""

from datetime import datetime

import pytest

import agents
import claude_runner
import log_reader

import agent_ids
from claude_events import ClaudeEvent
from logger import UNKNOWN_EFFORT, UNKNOWN_MODEL, UNKNOWN_SESSION_NAME
from soft_check import SoftChecks

# Asks for a one word reply and no tool, so the run is as short and as cheap as
# a real session can be. What the session does is irrelevant here; that it ran
# from start to finish is the whole subject.
TRIVIAL_PROMPT = "Reply with the single word: done. Do not use any tool."

# The main thread's whole life, in the order Claude Code fires the events.
SESSION_START = ClaudeEvent.SESSION_START.value
MAIN_AGENT_WORK_DONE = ClaudeEvent.MAIN_AGENT_WORK_DONE.value
SESSION_END = ClaudeEvent.SESSION_END.value
SKILL_TRIGGERED = ClaudeEvent.SKILL_TRIGGERED.value
LIFECYCLE_TITLES = (SESSION_START, MAIN_AGENT_WORK_DONE, SESSION_END)

# A greeting and nothing else. It does not name a skill, does not say the word
# skill, and is not a slash command, so the only way this name reaches the log
# is the model reading the skill's description and choosing it. That is the
# whole point: this asserts automatic invocation, not invocation.
# See .claude/skills/greeting/SKILL.md.
GREETING_PROMPT = "hello"
GREETING_SKILL = "greeting"

# The same skill, invoked the other way: typed by name as a slash command.
# Claude Code expands it into the prompt itself and never calls the Skill tool,
# so the only thing that can log this is the UserPromptSubmit road through the
# hook — skill_command.py.
TYPED_SKILL_PROMPT = "/" + GREETING_SKILL

# The one agent this scenario runs against. Which model the session runs is not
# part of what is under test — the command is expanded before the model is
# asked anything — so it runs once, on the cheapest of them, rather than three
# times. agents.py's other columns are unused here for the same reason.
TYPED_SKILL_AGENT = agents.AGENTS[0]

# The skills .claude/settings.local.json has the loader hook put into every
# session's context, spelled as that command's arguments spell them. Nobody
# invokes these: they are in context because the settings say so, and their
# rows are the only evidence a reader has that they were — see
# notes/features/hook/adrs/A loaded skill is logged by the loader.md. Kept in
# step with that command by hand; a name dropped from it fails this scenario
# rather than passing quietly, which is the right way round.
AUTO_LOADED_SKILLS = ("i-have-adhd", "math")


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

    # Soft: a real session backs every check below, so a run that stopped at
    # the first mismatch would hide the rest behind another full session's
    # worth of tokens. Collect every failure and report them together.
    with SoftChecks() as check:
        # Every row belongs to this run's main thread. parent_agent_id is a
        # genuine null rather than one of log_store.UNRESOLVED_PARENT_MARKERS:
        # nothing spawned the main thread, so it has no parent to resolve.
        for row in rows:
            check(row.session_id == session_id,
                  "row {} session_id {!r} != {!r}".format(
                      row.id, row.session_id, session_id))
            check(row.agent_id == agent_ids.MAIN_AGENT_ID,
                  "row {} agent_id {!r} != {!r}".format(
                      row.id, row.agent_id, agent_ids.MAIN_AGENT_ID))
            check(row.parent_agent_id is None,
                  "row {} parent_agent_id {!r} is not None".format(
                      row.id, row.parent_agent_id))
            # Nameless for the same kind of reason: nothing gives the main
            # thread a name unless the session was started with --agent, so
            # this is NULL rather than a marker.
            check(row.agent_name is None,
                  "row {} agent_name {!r} is not None".format(
                      row.id, row.agent_name))
            # And the session has not earned a title in the time it took to
            # run — see the module docstring.
            check(row.session_name == UNKNOWN_SESSION_NAME,
                  "row {} session_name {!r} != {!r}".format(
                      row.id, row.session_name, UNKNOWN_SESSION_NAME))

        # A session opens once and closes once. It may finish more than one
        # turn, so the turn is counted differently from the two that bracket
        # it.
        start_count = log_reader.count_with_title(rows, SESSION_START)
        end_count = log_reader.count_with_title(rows, SESSION_END)
        work_done_count = log_reader.count_with_title(rows, MAIN_AGENT_WORK_DONE)
        check(start_count == 1,
              "{} logged {}, wanted 1".format(SESSION_START, start_count))
        check(end_count == 1,
              "{} logged {}, wanted 1".format(SESSION_END, end_count))
        check(work_done_count >= 1,
              "{} logged {}, wanted >= 1".format(
                  MAIN_AGENT_WORK_DONE, work_done_count))

        # Written in the order they happened, and all of it inside the run.
        check(start.id < work_done.id < end.id,
              "ids out of order: start={} work_done={} end={}".format(
                  start.id, work_done.id, end.id))
        times = [datetime.fromisoformat(row.logged_at)
                 for row in (start, work_done, end)]
        check(times == sorted(times),
              "timestamps out of order: {}".format(times))
        check(started_at <= times[0],
              "start logged_at {} is before the run started at {}".format(
                  times[0], started_at))
        check(times[-1] <= datetime.now(),
              "end logged_at {} is after now".format(times[-1]))

        # Nothing has observed the model or the effort this early.
        check(start.model == UNKNOWN_MODEL,
              "start.model {!r} != {!r}".format(start.model, UNKNOWN_MODEL))
        check(start.effort == UNKNOWN_EFFORT,
              "start.effort {!r} != {!r}".format(start.effort, UNKNOWN_EFFORT))

        # The finished turn knows its effort from its own payload.
        check(work_done.effort == agent.turn_effort,
              "work_done.effort {!r} != {!r}".format(
                  work_done.effort, agent.turn_effort))

        # And by the end, the transcript names the model that wrote it.
        check(agent.model_fragment in end.model,
              "end.model {!r} does not contain {!r}".format(
                  end.model, agent.model_fragment))
        check(end.effort == agent.end_effort,
              "end.effort {!r} != {!r}".format(end.effort, agent.end_effort))


@pytest.mark.parametrize("agent", agents.AGENTS, ids=agents.NAMES)
def G_a_repo_with_a_greeting_skill_W_the_main_agent_is_greeted_T_the_skill_it_chose_itself_is_logged(agent, tmp_path):
    # given
    logs_root = tmp_path / "logs"
    lineage_root = tmp_path / "lineage"
    last_id_before_run = log_reader.latest_id(logs_root)

    # when
    session_id, completed = claude_runner.run(
        GREETING_PROMPT, model=agent.model, effort=agent.effort,
        logs_root=logs_root, lineage_root=lineage_root, skills_enabled=True)

    # then
    assert session_id, claude_runner.failure_detail(completed)

    rows = log_reader.wait_for_message(
        last_id_before_run, session_id, SKILL_TRIGGERED, GREETING_SKILL,
        logs_root=logs_root)
    triggered = log_reader.first_with_message(
        rows, SKILL_TRIGGERED, GREETING_SKILL)
    assert triggered, (
        "session {} logged {}, wanted a {} row naming {!r}; {}".format(
            session_id,
            [(row.title, row.message) for row in rows], SKILL_TRIGGERED,
            GREETING_SKILL, claude_runner.failure_detail(completed)))

    # Soft: every check below is backed by the same real session, so stopping
    # at the first one would hide the rest behind another run's tokens.
    with SoftChecks() as check:
        # The row names the skill the model picked, off the Skill tool call.
        check(triggered.message == GREETING_SKILL,
              "triggered.message {!r} != {!r}".format(
                  triggered.message, GREETING_SKILL))

        # It is the main thread's own line, like the three around it.
        check(triggered.session_id == session_id,
              "triggered.session_id {!r} != {!r}".format(
                  triggered.session_id, session_id))
        check(triggered.agent_id == agent_ids.MAIN_AGENT_ID,
              "triggered.agent_id {!r} != {!r}".format(
                  triggered.agent_id, agent_ids.MAIN_AGENT_ID))
        check(triggered.parent_agent_id is None,
              "triggered.parent_agent_id {!r} is not None".format(
                  triggered.parent_agent_id))

        # PreToolUse fires inside the turn, so the skill lands after the
        # session opened and before the turn that used it was reported done.
        start = log_reader.first_with_title(rows, SESSION_START)
        work_done = log_reader.first_with_title(rows, MAIN_AGENT_WORK_DONE)
        check(start is not None and start.id < triggered.id,
              "{} did not land before the skill row".format(SESSION_START))
        check(work_done is not None and triggered.id < work_done.id,
              "skill row did not land before {}".format(MAIN_AGENT_WORK_DONE))

        # The skill loader hook's own rows, asserted from this session rather
        # than from one of its own: it fires on every session anyway, so the
        # evidence is already in these rows and a scenario of its own would
        # buy the same fact for another session's worth of tokens.
        for skill in AUTO_LOADED_SKILLS:
            loaded = log_reader.first_with_message(
                rows, SKILL_TRIGGERED, skill)
            check(loaded is not None,
                  "auto-loaded skill {!r} logged no {} row".format(
                      skill, SKILL_TRIGGERED))
            if loaded is None:
                continue

            # Written from SessionStart, so it is the main thread's own line,
            # and it precedes every skill the model went on to reach for.
            check(loaded.agent_id == agent_ids.MAIN_AGENT_ID,
                  "loaded.agent_id {!r} != {!r}".format(
                      loaded.agent_id, agent_ids.MAIN_AGENT_ID))
            check(loaded.parent_agent_id is None,
                  "loaded.parent_agent_id {!r} is not None".format(
                      loaded.parent_agent_id))
            check(loaded.id < triggered.id,
                  "auto-loaded {!r} did not land before the chosen skill "
                  "row".format(skill))

            # The subtitle is the only thing separating this row from a skill
            # somebody invoked, so it is the check that matters most here.
            check(loaded.subtitle is not None,
                  "auto-loaded {!r} carries no subtitle to tell it apart "
                  "from an invoked skill".format(skill))


def G_a_repo_with_a_greeting_skill_W_the_main_agent_types_its_slash_command_T_the_skill_it_named_is_logged(tmp_path):
    # given
    logs_root = tmp_path / "logs"
    lineage_root = tmp_path / "lineage"
    last_id_before_run = log_reader.latest_id(logs_root)

    # when
    session_id, completed = claude_runner.run(
        TYPED_SKILL_PROMPT, model=TYPED_SKILL_AGENT.model,
        effort=TYPED_SKILL_AGENT.effort,
        logs_root=logs_root, lineage_root=lineage_root, skills_enabled=True)

    # then
    assert session_id, claude_runner.failure_detail(completed)

    rows = log_reader.wait_for_message(
        last_id_before_run, session_id, SKILL_TRIGGERED, GREETING_SKILL,
        logs_root=logs_root)
    triggered = log_reader.first_with_message(
        rows, SKILL_TRIGGERED, GREETING_SKILL)
    assert triggered, (
        "session {} logged {}, wanted a {} row naming {!r}; {}".format(
            session_id,
            [(row.title, row.message) for row in rows], SKILL_TRIGGERED,
            GREETING_SKILL, claude_runner.failure_detail(completed)))

    # Soft: every check below is backed by the same real session, so stopping
    # at the first one would hide the rest behind another run's tokens.
    with SoftChecks() as check:
        # The row names the skill spelled the way it was typed, without the
        # slash — the same message the tool call road would have written.
        check(triggered.message == GREETING_SKILL,
              "triggered.message {!r} != {!r}".format(
                  triggered.message, GREETING_SKILL))

        # It is the main thread's own line: UserPromptSubmit only ever fires
        # for a prompt a person sent, which no subagent has.
        check(triggered.session_id == session_id,
              "triggered.session_id {!r} != {!r}".format(
                  triggered.session_id, session_id))
        check(triggered.agent_id == agent_ids.MAIN_AGENT_ID,
              "triggered.agent_id {!r} != {!r}".format(
                  triggered.agent_id, agent_ids.MAIN_AGENT_ID))
        check(triggered.parent_agent_id is None,
              "triggered.parent_agent_id {!r} is not None".format(
                  triggered.parent_agent_id))

        # One row, not two. The prompt road and the tool call road both end in
        # a Skill Triggered row, and a slash command that also reached the Skill
        # tool would write the skill's name twice.
        triggered_count = log_reader.count_with_title(rows, SKILL_TRIGGERED)
        check(triggered_count == 1,
              "{} logged {}, wanted 1".format(SKILL_TRIGGERED, triggered_count))

        # UserPromptSubmit fires before the turn does anything, so this row
        # lands after the session opened and before the turn was reported done.
        start = log_reader.first_with_title(rows, SESSION_START)
        work_done = log_reader.first_with_title(rows, MAIN_AGENT_WORK_DONE)
        check(start is not None and start.id < triggered.id,
              "{} did not land before the skill row".format(SESSION_START))
        check(work_done is not None and triggered.id < work_done.id,
              "skill row did not land before {}".format(MAIN_AGENT_WORK_DONE))
