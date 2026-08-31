"""Tests for the agent ids on a log line, and the lineage behind the parent.

Naming: G_<premise>_W_<action>_T_<assert>, as in logger_test.py.

One test per scenario in the vault's "Parent agent id acceptance criteria",
driven with the payload shapes Claude Code really sends, through the same two
calls the hook makes: agent_spawns.observe() to record what an event revealed,
then agent_ids.resolve_parent_agent_id() to read it back. Records go to a real
lineage root under pytest's tmp_path.

Those two are separate modules now and are still tested together here, because
a scenario is exactly a pairing of them: what was written, and what a line
written afterwards says. Testing the writing alone would assert the contents of
a file nobody reads that way.

The last two sections cover the other thing a log line needs: the model and
effort the agent it came from was running as. For a subagent those are what the
same records answer, since no payload of its own carries them. For the main
thread there are no records — nothing spawned it — so the effort comes off its
own payload and the model off its transcript.

The suite these replace stayed green while the feature resolved nothing, so
these assert a real agent id as a parent wherever a scenario has one, and the
unknown marker only where the scenario says the answer is genuinely unknown.

Expected values are spelled out literally rather than imported from the module
under test, so that a changed constant fails a test instead of being followed.
"""

import builtins
import json

import agent_ids
import agent_spawns
import lineage_fold
import lineage_record
import lineage_store

SESSION_ID = "session-7"
MAIN_AGENT = "---MAIN AGENT---"
UNKNOWN = "UNKNOWN_PARENT_AGENT_ID"
CLAIM_NOT_FOUND = "The claim found no match"
CLAIM_CONTRADICTED = "The claim was contradicted"
GENERAL_PURPOSE = "general-purpose"
EFFORT = "xhigh"
RESOLVED_MODEL = "claude-sonnet-5"

# A model that takes no effort parameter, so that "there is none" and "nothing
# observed it" have a scenario each rather than one standing in for both.
HAIKU = "claude-haiku-4-5-20251001"

# A spawner, its child, and the others spawned alongside them.
AGENT_A = "a1111111111111111"
AGENT_B = "b2222222222222222"
AGENT_C = "c3333333333333333"
AGENT_D = "d4444444444444444"
TOOL_USE_ONE = "toolu_01aaaaaaaaaaaaaaaaaaaaaa"
TOOL_USE_TWO = "toolu_01bbbbbbbbbbbbbbbbbbbbbb"
TOOL_USE_THREE = "toolu_01cccccccccccccccccccccc"


def lineage_root(tmp_path):
    return str(tmp_path / "lineage")


def spawn_payload(tool_use_id, spawner=None, subagent_type=None, model=None,
                  effort=None, name=None):
    """PreToolUse on the Agent tool: the spawner calling for a subagent.

    effort sits beside the tool call rather than inside it, because it is the
    spawning turn's. Nothing reads it from here — it is the spawner's, not the
    child's — and one test exists to hold that.

    name is what the call chose to call the child, and this payload is the only
    place it is ever written down.
    """
    tool_input = {}
    if subagent_type is not None:
        tool_input["subagent_type"] = subagent_type
    if model is not None:
        tool_input["model"] = model
    if name is not None:
        tool_input["name"] = name
    payload = {
        "hook_event_name": "PreToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Agent",
        "tool_use_id": tool_use_id,
        "tool_input": tool_input,
    }
    if spawner is not None:
        payload["agent_id"] = spawner
    if effort is not None:
        payload["effort"] = {"level": effort}
    return payload


def tool_result_payload(tool_use_id, child_agent_id, spawner=None,
                        resolved_model=None):
    """PostToolUse on the Agent tool: the tool handing back the child's id."""
    tool_response = {"agentId": child_agent_id, "status": "completed"}
    if resolved_model is not None:
        tool_response["resolvedModel"] = resolved_model
    payload = {
        "hook_event_name": "PostToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Agent",
        "tool_use_id": tool_use_id,
        "tool_input": {},
        "tool_response": tool_response,
    }
    if spawner is not None:
        payload["agent_id"] = spawner
    return payload


def start_payload(agent_id, agent_type=GENERAL_PURPOSE):
    return {
        "hook_event_name": "SubagentStart",
        "session_id": SESSION_ID,
        "agent_id": agent_id,
        "agent_type": agent_type,
    }


def stop_payload(agent_id, agent_type=GENERAL_PURPOSE, effort=None):
    """SubagentStop: the only payload that carries the subagent's own effort."""
    payload = {
        "hook_event_name": "SubagentStop",
        "session_id": SESSION_ID,
        "agent_id": agent_id,
        "agent_type": agent_type,
    }
    if effort is not None:
        payload["effort"] = {"level": effort}
    return payload


def skill_payload(agent_id):
    return {
        "hook_event_name": "PreToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Skill",
        "tool_use_id": "toolu_01skillskillskillskill",
        "tool_input": {"command": "notes"},
        "agent_id": agent_id,
    }


def assistant_turn(model, sidechain=False, effort=None):
    """One assistant record as Claude Code writes it into a transcript."""
    record = {"type": "assistant", "isSidechain": sidechain,
              "message": {"role": "assistant", "model": model}}
    if effort is not None:
        record["effort"] = effort
    return record


def main_thread_payload(tmp_path, effort=None, turns=()):
    """A PreToolUse from the main thread, over a transcript holding turns.

    No agent_id, which is what identifies the main thread, and a real file at
    transcript_path, because that is the only place its model is written down.
    """
    transcript_path = tmp_path / "session.jsonl"
    transcript_path.write_text(
        "".join(json.dumps(turn) + "\n" for turn in turns))
    payload = {
        "hook_event_name": "PreToolUse",
        "session_id": SESSION_ID,
        "tool_name": "Skill",
        "tool_use_id": "toolu_01skillskillskillskill",
        "tool_input": {"skill": "notes"},
        "transcript_path": str(transcript_path),
    }
    if effort is not None:
        payload["effort"] = {"level": effort}
    return payload


def observe_all(payloads, root):
    for payload in payloads:
        agent_spawns.observe(payload, root)


# --- The main thread ------------------------------------------------------

def G_the_hook_fired_in_the_main_thread_W_the_agent_id_is_resolved_T_it_is_the_main_agent_label():
    # given
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    agent_id = agent_ids.resolve_agent_id(payload)

    # then
    assert agent_id == MAIN_AGENT


def G_the_hook_fired_in_a_subagent_W_the_agent_id_is_resolved_T_it_is_that_subagents_id():
    # given
    payload = start_payload(AGENT_A)

    # when
    agent_id = agent_ids.resolve_agent_id(payload)

    # then
    assert agent_id == AGENT_A


def G_the_hook_fired_in_the_main_thread_W_the_parent_is_resolved_T_there_is_none(tmp_path):
    # given
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID}

    # when
    parent = agent_ids.resolve_parent_agent_id(payload, lineage_root(tmp_path))

    # then
    assert parent is None


# --- Subagents whose spawn was observed -----------------------------------

def G_the_main_thread_spawned_it_W_a_later_line_is_written_T_the_parent_is_the_main_agent_label(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE), start_payload(AGENT_A)], root)

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_A), root)

    # then
    assert parent == MAIN_AGENT


def G_another_subagent_spawned_it_W_a_line_is_written_T_the_parent_is_that_subagents_id(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([
        spawn_payload(TOOL_USE_ONE),
        start_payload(AGENT_A),
        spawn_payload(TOOL_USE_TWO, spawner=AGENT_A),
        start_payload(AGENT_B),
    ], root)

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)

    # then
    assert parent == AGENT_A


def G_a_subagents_spawn_was_observed_W_its_own_start_is_handled_T_that_line_already_carries_the_parent(tmp_path):
    # given
    root = lineage_root(tmp_path)
    agent_spawns.observe(spawn_payload(TOOL_USE_ONE, spawner=AGENT_A), root)
    starting = start_payload(AGENT_B)

    # when
    agent_spawns.observe(starting, root)
    parent = agent_ids.resolve_parent_agent_id(starting, root)

    # then
    assert parent == AGENT_A


def G_a_subagent_resolved_a_parent_at_its_start_W_it_logs_again_later_T_every_line_carries_the_same_parent(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, spawner=AGENT_A),
                 start_payload(AGENT_B)], root)

    # when
    at_start = agent_ids.resolve_parent_agent_id(start_payload(AGENT_B), root)
    agent_spawns.observe(skill_payload(AGENT_B), root)
    at_skill = agent_ids.resolve_parent_agent_id(skill_payload(AGENT_B), root)
    agent_spawns.observe(stop_payload(AGENT_B), root)
    at_stop = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)

    # then
    assert [at_start, at_skill, at_stop] == [AGENT_A, AGENT_A, AGENT_A]


def G_the_main_thread_spawned_three_in_one_turn_W_each_logs_T_all_three_read_the_main_agent_label(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE),
                 spawn_payload(TOOL_USE_TWO),
                 spawn_payload(TOOL_USE_THREE)], root)

    # when
    observe_all([start_payload(AGENT_A), start_payload(AGENT_B),
                 start_payload(AGENT_C)], root)
    parents = [agent_ids.resolve_parent_agent_id(stop_payload(agent), root)
               for agent in (AGENT_A, AGENT_B, AGENT_C)]

    # then
    assert parents == [MAIN_AGENT, MAIN_AGENT, MAIN_AGENT]
    assert lineage_store.read(root, SESSION_ID).unclaimed_spawns(
        GENERAL_PURPOSE) == []


def G_spawns_are_in_flight_at_two_depths_W_lines_are_written_T_each_agent_gets_its_own_spawner(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([
        spawn_payload(TOOL_USE_ONE),
        spawn_payload(TOOL_USE_TWO),
        start_payload(AGENT_A),
        start_payload(AGENT_C),
        spawn_payload(TOOL_USE_THREE, spawner=AGENT_A),
        start_payload(AGENT_B),
    ], root)

    # when
    parents = [agent_ids.resolve_parent_agent_id(stop_payload(agent), root)
               for agent in (AGENT_A, AGENT_B, AGENT_C)]

    # then
    assert parents == [MAIN_AGENT, AGENT_A, MAIN_AGENT]


def G_the_spawn_named_a_subagent_type_W_a_different_type_starts_T_it_claims_nothing(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, subagent_type="Explore"),
                 start_payload(AGENT_A, agent_type=GENERAL_PURPOSE)], root)

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_A), root)

    # then
    assert parent == CLAIM_NOT_FOUND


def G_the_spawn_named_no_subagent_type_W_a_general_purpose_agent_starts_T_it_claims_that_spawn(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, spawner=AGENT_A),
                 start_payload(AGENT_B, agent_type=GENERAL_PURPOSE)], root)

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)

    # then
    assert parent == AGENT_A


# --- The tool result, which confirms or corrects a claim ------------------

def G_a_claim_named_the_wrong_spawner_W_the_tool_result_arrives_T_the_parent_is_corrected(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE), start_payload(AGENT_B)], root)
    assert agent_ids.resolve_parent_agent_id(
        stop_payload(AGENT_B), root) == MAIN_AGENT

    # when
    agent_spawns.observe(
        tool_result_payload(TOOL_USE_ONE, AGENT_B, spawner=AGENT_A), root)
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)

    # then
    assert parent == AGENT_A


def G_a_claim_took_a_spawn_that_started_another_agent_W_the_tool_result_arrives_T_the_claimant_reads_contradicted(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, spawner=AGENT_A),
                 start_payload(AGENT_B)], root)

    # when
    agent_spawns.observe(
        tool_result_payload(TOOL_USE_ONE, AGENT_C, spawner=AGENT_A), root)
    claimant = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)
    real_child = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_C), root)

    # then
    assert claimant == CLAIM_CONTRADICTED
    assert real_child == AGENT_A


def G_a_spawn_ran_in_the_background_W_its_child_starts_afterwards_T_the_confirmed_parent_stands(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([
        spawn_payload(TOOL_USE_ONE, spawner=AGENT_A),
        tool_result_payload(TOOL_USE_ONE, AGENT_B, spawner=AGENT_A),
    ], root)

    # when
    agent_spawns.observe(start_payload(AGENT_B), root)
    parent = agent_ids.resolve_parent_agent_id(start_payload(AGENT_B), root)

    # then
    assert parent == AGENT_A


def G_two_unclaimed_spawns_disagree_on_the_spawner_W_a_subagent_starts_T_the_claim_is_reported_as_a_guess(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE),
                 spawn_payload(TOOL_USE_TWO, spawner=AGENT_A)], root)

    # when
    ambiguous = agent_spawns.observe(start_payload(AGENT_D), root)
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_D), root)

    # then
    assert ambiguous is True
    assert parent == MAIN_AGENT


def G_the_only_unclaimed_spawns_agree_on_the_spawner_W_a_subagent_starts_T_the_parent_is_exact_and_no_model_or_name_is_borrowed(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, spawner=AGENT_A, model="opus",
                               name="alpha"),
                 spawn_payload(TOOL_USE_TWO, spawner=AGENT_A, model="haiku",
                               name="beta")], root)

    # when
    ambiguous = agent_spawns.observe(start_payload(AGENT_B), root)
    parent = agent_ids.resolve_parent_agent_id(start_payload(AGENT_B), root)
    details = agent_ids.resolve_details(start_payload(AGENT_B), root)

    # then
    assert ambiguous is False
    assert parent == AGENT_A
    assert (details.model, details.name) == (None, GENERAL_PURPOSE)


def G_two_spawns_of_one_type_are_in_flight_W_the_children_start_in_the_other_order_T_neither_takes_the_others_model_or_name(tmp_path):
    """The defect: nothing orders SubagentStart by the calls that caused it."""
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, model="opus", name="alpha"),
                 spawn_payload(TOOL_USE_TWO, model="haiku", name="beta")], root)

    # when
    observe_all([start_payload(AGENT_B), start_payload(AGENT_A)], root)
    details = [agent_ids.resolve_details(stop_payload(agent), root)
               for agent in (AGENT_A, AGENT_B)]

    # then
    assert [(one.model, one.name) for one in details] == [
        (None, GENERAL_PURPOSE), (None, GENERAL_PURPOSE)]


def G_two_children_took_a_spawn_each_without_pairing_W_the_tool_results_land_T_each_reads_its_own_model_and_name(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, model="opus", name="alpha"),
                 spawn_payload(TOOL_USE_TWO, model="haiku", name="beta"),
                 start_payload(AGENT_B), start_payload(AGENT_A)], root)

    # when
    observe_all([tool_result_payload(TOOL_USE_ONE, AGENT_A),
                 tool_result_payload(TOOL_USE_TWO, AGENT_B)], root)
    details = [agent_ids.resolve_details(stop_payload(agent), root)
               for agent in (AGENT_A, AGENT_B)]

    # then
    assert [(one.model, one.name) for one in details] == [
        ("opus", "alpha"), ("haiku", "beta")]


def G_two_spawns_of_one_type_went_unpaired_W_a_later_child_of_that_type_starts_T_the_pool_shrank_so_it_takes_its_own(tmp_path):
    """The pairing is given up, the accounting is not: an unshrinking pool
    would offer these same two candidates to every later child."""
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE), spawn_payload(TOOL_USE_TWO),
                 start_payload(AGENT_A), start_payload(AGENT_C),
                 spawn_payload(TOOL_USE_THREE, spawner=AGENT_A)], root)

    # when
    ambiguous = agent_spawns.observe(start_payload(AGENT_B), root)
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)

    # then
    assert ambiguous is False
    assert parent == AGENT_A


def G_a_subagent_already_stopped_W_it_is_resumed_and_logs_again_T_the_map_still_answers(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([
        spawn_payload(TOOL_USE_ONE, spawner=AGENT_A),
        start_payload(AGENT_B),
        tool_result_payload(TOOL_USE_ONE, AGENT_B, spawner=AGENT_A),
        stop_payload(AGENT_B),
    ], root)

    # when
    agent_spawns.observe(skill_payload(AGENT_B), root)
    parent = agent_ids.resolve_parent_agent_id(skill_payload(AGENT_B), root)

    # then
    assert parent == AGENT_A


# --- Subagents whose spawn was never observable ---------------------------

def G_nothing_ever_saw_an_agent_start_W_its_stop_line_is_written_T_the_parent_is_the_claim_not_found_marker(tmp_path):
    # given
    root = lineage_root(tmp_path)
    agent_spawns.observe(stop_payload(AGENT_A), root)

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_A), root)

    # then
    assert parent == CLAIM_NOT_FOUND


# --- What a subagent runs at ----------------------------------------------

def G_a_spawn_named_a_model_W_the_child_starts_T_the_model_is_known_and_the_effort_is_not(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, subagent_type=GENERAL_PURPOSE,
                               model="sonnet", effort=EFFORT),
                 start_payload(AGENT_A)], root)

    # when
    details = agent_ids.resolve_details(start_payload(AGENT_A), root)

    # then
    assert (details.model, details.effort) == ("sonnet", None)


def G_the_spawning_turn_had_an_effort_W_the_child_starts_T_the_child_does_not_borrow_it(tmp_path):
    # given a sonnet parent at xhigh spawning a haiku child, which runs at none
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, subagent_type=GENERAL_PURPOSE,
                               model="haiku", effort=EFFORT),
                 start_payload(AGENT_A)], root)

    # when
    details = agent_ids.resolve_details(start_payload(AGENT_A), root)

    # then
    assert details.effort != EFFORT
    assert details.effort is None


def G_a_subagent_has_stopped_W_its_details_are_resolved_T_its_own_effort_is_known(tmp_path):
    # given
    root = lineage_root(tmp_path)
    payloads = [spawn_payload(TOOL_USE_ONE, subagent_type=GENERAL_PURPOSE,
                              model="sonnet"),
                start_payload(AGENT_A),
                stop_payload(AGENT_A, effort=EFFORT)]
    observe_all(payloads, root)

    # when
    details = agent_ids.resolve_details(stop_payload(AGENT_A), root)

    # then
    assert (details.model, details.effort) == ("sonnet", EFFORT)


def G_a_subagents_model_takes_no_effort_W_it_stops_T_that_is_recorded_rather_than_left_unknown(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, subagent_type=GENERAL_PURPOSE,
                               model="haiku", effort=EFFORT),
                 start_payload(AGENT_A),
                 stop_payload(AGENT_A)], root)

    # when
    details = agent_ids.resolve_details(stop_payload(AGENT_A), root)

    # then
    assert (details.model, details.effort) == ("haiku", lineage_record.NO_EFFORT)


def G_the_tool_result_has_landed_W_the_details_are_resolved_T_the_model_is_the_resolved_one(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, subagent_type=GENERAL_PURPOSE,
                               model="sonnet"),
                 start_payload(AGENT_A),
                 tool_result_payload(TOOL_USE_ONE, AGENT_A,
                                     resolved_model=RESOLVED_MODEL)], root)

    # when
    details = agent_ids.resolve_details(stop_payload(AGENT_A), root)

    # then
    assert details.model == RESOLVED_MODEL


def G_the_call_named_no_model_W_the_child_starts_T_neither_field_is_known(tmp_path):
    # given
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, subagent_type=GENERAL_PURPOSE),
                 start_payload(AGENT_A)], root)

    # when
    details = agent_ids.resolve_details(start_payload(AGENT_A), root)

    # then
    assert (details.model, details.effort) == (None, None)


def G_an_agent_nothing_saw_start_W_its_details_are_resolved_T_neither_is_known(tmp_path):
    # given
    root = lineage_root(tmp_path)

    # when
    details = agent_ids.resolve_details(start_payload(AGENT_A), root)

    # then
    assert (details.model, details.effort) == (None, None)


def G_the_lineage_root_cannot_be_read_W_the_details_are_resolved_T_neither_is_known(tmp_path):
    # given
    root = tmp_path / "root-is-a-file"
    root.write_text("")

    # when
    details = agent_ids.resolve_details(start_payload(AGENT_A), str(root))

    # then
    assert (details.model, details.effort) == (None, None)


# --- What the main thread runs at -----------------------------------------

def G_the_main_thread_has_written_a_turn_W_its_details_are_resolved_T_the_model_is_off_its_transcript(tmp_path):
    # given
    payload = main_thread_payload(
        tmp_path, effort=EFFORT, turns=[assistant_turn(RESOLVED_MODEL)])

    # when
    details = agent_ids.resolve_details(payload, lineage_root(tmp_path))

    # then
    assert (details.model, details.effort) == (RESOLVED_MODEL, EFFORT)


def G_a_subagent_wrote_the_last_turn_W_the_main_threads_details_are_resolved_T_the_sidechain_is_skipped(tmp_path):
    # given a subagent on another model, whose turn lands after the parent's
    payload = main_thread_payload(
        tmp_path, effort=EFFORT,
        turns=[assistant_turn(RESOLVED_MODEL),
               assistant_turn(HAIKU, sidechain=True)])

    # when
    details = agent_ids.resolve_details(payload, lineage_root(tmp_path))

    # then
    assert details.model == RESOLVED_MODEL


def G_the_main_threads_model_takes_no_effort_W_its_details_are_resolved_T_that_is_the_answer(tmp_path):
    # given a PreToolUse, which carries an effort whenever there is one to carry
    payload = main_thread_payload(tmp_path, turns=[assistant_turn(HAIKU)])

    # when
    details = agent_ids.resolve_details(payload, lineage_root(tmp_path))

    # then
    assert details.effort == lineage_record.NO_EFFORT


def G_a_session_is_ending_W_its_details_are_resolved_T_the_last_turn_answers_both(tmp_path):
    # given a SessionEnd, which carries no effort of its own
    payload = main_thread_payload(
        tmp_path, turns=[assistant_turn(RESOLVED_MODEL, effort=EFFORT)])
    payload["hook_event_name"] = "SessionEnd"
    payload.pop("tool_name")

    # when
    details = agent_ids.resolve_details(payload, lineage_root(tmp_path))

    # then
    assert (details.model, details.effort) == (RESOLVED_MODEL, EFFORT)


def G_the_payload_and_the_last_turn_disagree_W_the_details_are_resolved_T_the_payload_wins(tmp_path):
    # given a turn written at low, and a tool call happening now at xhigh
    payload = main_thread_payload(
        tmp_path, effort=EFFORT,
        turns=[assistant_turn(RESOLVED_MODEL, effort="low")])

    # when
    details = agent_ids.resolve_details(payload, lineage_root(tmp_path))

    # then
    assert details.effort == EFFORT


def G_a_session_is_only_starting_W_its_details_are_resolved_T_neither_is_known(tmp_path):
    # given a SessionStart, which carries no effort and precedes every turn
    payload = {"hook_event_name": "SessionStart", "session_id": SESSION_ID,
               "transcript_path": str(tmp_path / "never-written.jsonl")}

    # when
    details = agent_ids.resolve_details(payload, lineage_root(tmp_path))

    # then
    assert (details.model, details.effort) == (None, None)


# --- Robustness -----------------------------------------------------------

def G_claude_codes_own_sidecar_names_a_parent_W_the_parent_is_resolved_T_it_is_never_opened(tmp_path, monkeypatch):
    # given
    subagents = tmp_path / "sess" / "subagents"
    subagents.mkdir(parents=True)
    (subagents / "agent-{}.meta.json".format(AGENT_B)).write_text(
        json.dumps({"agentType": GENERAL_PURPOSE, "parentAgentId": AGENT_A,
                    "spawnDepth": 2}))
    payload = stop_payload(AGENT_B)
    payload["transcript_path"] = str(tmp_path / "sess.jsonl")
    payload["agent_transcript_path"] = str(
        subagents / "agent-{}.jsonl".format(AGENT_B))

    opened = []
    real_open = builtins.open

    def recording_open(file, *args, **keywords):
        opened.append(str(file))
        return real_open(file, *args, **keywords)

    monkeypatch.setattr(builtins, "open", recording_open)

    # when
    parent = agent_ids.resolve_parent_agent_id(payload, lineage_root(tmp_path))

    # then
    assert parent == CLAIM_NOT_FOUND
    assert [path for path in opened if path.endswith(".meta.json")] == []


def G_the_lineage_map_is_corrupt_W_the_parent_is_resolved_T_it_is_the_claim_not_found_marker_and_nothing_raises(tmp_path):
    # given
    root = tmp_path / "lineage"
    root.mkdir()
    (root / (SESSION_ID + ".jsonl")).write_text("\x00\x00 not json\n")

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), str(root))

    # then
    assert parent == CLAIM_NOT_FOUND


def G_resolving_the_parent_raises_W_the_parent_is_resolved_T_it_is_the_unknown_marker(tmp_path, monkeypatch):
    # given a failure neither claim marker explains, unlike a merely unreadable
    # or empty map
    root = lineage_root(tmp_path)
    observe_all([spawn_payload(TOOL_USE_ONE, spawner=AGENT_A),
                 start_payload(AGENT_B)], root)

    def raises(records):
        raise RuntimeError("boom")

    monkeypatch.setattr(lineage_fold, "fold_edges", raises)

    # when
    parent = agent_ids.resolve_parent_agent_id(stop_payload(AGENT_B), root)

    # then
    assert parent == UNKNOWN


def G_the_lineage_root_cannot_be_written_W_an_event_is_observed_T_nothing_raises(tmp_path):
    # given
    root = tmp_path / "root-is-a-file"
    root.write_text("")

    # when
    ambiguous = agent_spawns.observe(spawn_payload(TOOL_USE_ONE), str(root))

    # then
    assert ambiguous is False


def G_the_payload_is_not_a_hook_payload_at_all_W_it_is_observed_T_nothing_raises(tmp_path):
    # given
    payload = {}

    # when
    ambiguous = agent_spawns.observe(payload, lineage_root(tmp_path))

    # then
    assert ambiguous is False
