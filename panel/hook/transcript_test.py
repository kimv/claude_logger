"""Tests for panel.hook.transcript: tail memo, sidechain inversion, subagent
layouts, context summing, naming precedence, compaction boundaries, garbage
tolerance."""

import json
import os

from panel.hook import transcript


def _write(path, records):
    path.write_text("".join(json.dumps(r) + "\n" for r in records))


def _append(path, records):
    with open(path, "a") as tail:
        tail.write("".join(json.dumps(r) + "\n" for r in records))


def _assistant(model, usage=None, sidechain=False, effort=None):
    message = {"role": "assistant", "model": model}
    if usage is not None:
        message["usage"] = usage
    record = {"type": "assistant", "isSidechain": sidechain,
              "message": message}
    if effort is not None:
        record["effort"] = effort
    return record


def _usage(inp, creation, read):
    return {"input_tokens": inp, "cache_creation_input_tokens": creation,
            "cache_read_input_tokens": read}


def G_grown_file_W_resolve_again_T_fresh_tail_read(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m-old")])
    assert transcript.resolve(str(path)).model == "m-old"
    _append(path, [_assistant("m-new")])
    assert transcript.resolve(str(path)).model == "m-new"


def G_same_size_rewrite_W_resolve_again_T_memoised_tail_answers(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m-one")])
    assert transcript.resolve(str(path)).model == "m-one"
    _write(path, [_assistant("m-two")])
    assert transcript.resolve(str(path)).model == "m-one"


def G_sidechain_newest_turn_W_resolve_T_main_thread_model(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m-main", effort="high"),
                  _assistant("m-sub", sidechain=True)])
    assert transcript.resolve(str(path)) == transcript.Turn(model="m-main",
                                                            effort="high")


def G_only_sidechain_turns_in_session_file_W_resolve_context_T_none(tmp_path):
    path = tmp_path / "sess.jsonl"
    _write(path, [_assistant("m-sub", usage=_usage(5, 5, 5), sidechain=True)])
    assert transcript.resolve_context(str(path)) is None


def G_sidechain_only_subagent_file_W_resolve_subagent_context_T_summed(tmp_path):
    session = tmp_path / "sess.jsonl"
    _write(session, [])
    subagents = tmp_path / "sess" / "subagents"
    subagents.mkdir(parents=True)
    _write(subagents / "agent-a1.jsonl",
           [_assistant("m-sub", usage=_usage(2, 3, 5), sidechain=True)])
    assert transcript.resolve_subagent_context(str(session), "a1") == 10


def G_agent_tool_layout_W_subagent_transcript_path_T_direct_file(tmp_path):
    session = tmp_path / "sess.jsonl"
    direct = tmp_path / "sess" / "subagents" / "agent-a1.jsonl"
    direct.parent.mkdir(parents=True)
    _write(direct, [])
    assert transcript.subagent_transcript_path(str(session),
                                               "a1") == str(direct)


def G_workflow_layout_W_subagent_transcript_path_T_run_file_found(tmp_path):
    session = tmp_path / "sess.jsonl"
    run = tmp_path / "sess" / "subagents" / "workflows" / "run-1"
    run.mkdir(parents=True)
    _write(run / "agent-a2.jsonl", [])
    assert transcript.subagent_transcript_path(
        str(session), "a2") == str(run / "agent-a2.jsonl")


def G_two_workflow_runs_W_subagent_transcript_path_T_newest_wins(tmp_path):
    session = tmp_path / "sess.jsonl"
    workflows = tmp_path / "sess" / "subagents" / "workflows"
    old = workflows / "run-old" / "agent-a3.jsonl"
    new = workflows / "run-new" / "agent-a3.jsonl"
    for path in (old, new):
        path.parent.mkdir(parents=True)
        _write(path, [])
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    assert transcript.subagent_transcript_path(str(session),
                                               "a3") == str(new)


def G_no_subagent_file_W_resolve_subagent_context_T_none(tmp_path):
    session = tmp_path / "sess.jsonl"
    _write(session, [_assistant("m", usage=_usage(1, 1, 1))])
    assert transcript.resolve_subagent_context(str(session), "ghost") is None


def G_usage_missing_fields_W_resolve_context_T_present_fields_summed(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m", usage={"cache_read_input_tokens": 100})])
    assert transcript.resolve_context(str(path)) == 100


def G_usage_with_output_tokens_W_resolve_context_T_output_excluded(tmp_path):
    path = tmp_path / "t.jsonl"
    usage = _usage(1, 2, 3)
    usage["output_tokens"] = 1000
    _write(path, [_assistant("m", usage=usage)])
    assert transcript.resolve_context(str(path)) == 6


def G_usage_naming_no_input_fields_W_resolve_context_T_older_record_answers(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m", usage=_usage(2, 3, 5)),
                  _assistant("m", usage={"output_tokens": 50})])
    assert transcript.resolve_context(str(path)) == 10


def G_custom_and_ai_titles_W_resolve_names_T_custom_wins(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [{"type": "custom-title", "customTitle": "picked"},
                  {"type": "ai-title", "aiTitle": "generated"}])
    assert transcript.resolve_names(str(path)).session == "picked"


def G_ai_title_only_W_resolve_names_T_generated_answers(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [{"type": "ai-title", "aiTitle": "first"},
                  {"type": "ai-title", "aiTitle": "latest"}])
    assert transcript.resolve_names(str(path)).session == "latest"


def G_agent_name_record_W_resolve_names_T_agent_named(tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [{"type": "agent-name", "agentName": "runner"}])
    assert transcript.resolve_names(str(path)) == transcript.Names(
        session=None, agent="runner")


def G_malformed_lines_between_records_W_resolve_T_good_record_read(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_text('{"broken\n[1, 2]\n'
                    + json.dumps(_assistant("m-good")) + "\n")
    assert transcript.resolve(str(path)).model == "m-good"


def G_binary_garbage_file_W_every_reader_T_none(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_bytes(b"\x00\xff\xfe not json\n{{{\n")
    assert transcript.resolve(str(path)) == transcript.Turn(None, None)
    assert transcript.resolve_names(str(path)) == transcript.Names(None, None)
    assert transcript.resolve_context(str(path)) is None
    assert transcript.resolve_subagent_context(str(path), "a1") is None
    assert transcript.resolve_compactions(str(path)) == ()
    assert transcript.resolve_subagent_compactions(str(path), "a1") == ()


def G_no_path_W_every_reader_T_none():
    assert transcript.resolve(None) == transcript.Turn(None, None)
    assert transcript.resolve_names("") == transcript.Names(None, None)
    assert transcript.resolve_context(None) is None
    assert transcript.resolve_subagent_context(None, None) is None
    assert transcript.resolve_compactions(None) == ()
    assert transcript.resolve_subagent_compactions(None, None) == ()
    assert transcript.subagent_transcript_path(None, "a") is None
    assert transcript.subagent_transcript_path("/x.jsonl", None) is None


def G_file_longer_than_tail_W_resolve_T_partial_first_line_survives(tmp_path):
    path = tmp_path / "t.jsonl"
    filler = [{"type": "filler", "pad": "x" * 1000} for _ in range(300)]
    _write(path, filler + [_assistant("m-tail")])
    assert path.stat().st_size > 262144
    assert transcript.resolve(str(path)).model == "m-tail"


def G_one_record_longer_than_the_tail_W_every_reader_T_the_turn_before_it_answers(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m-before", _usage(1, 2, 3)),
                  {"type": "user", "pad": "x" * 300000},
                  {"type": "ai-title", "aiTitle": "named"}])
    assert transcript.resolve(str(path)).model == "m-before"
    assert transcript.resolve_context(str(path)) == 6


def G_a_long_transcript_with_no_turn_W_resolve_T_none_and_the_read_is_capped(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m-too-far-back")]
           + [{"type": "filler", "pad": "x" * 100000} for _ in range(90)])
    assert path.stat().st_size > 8 * 1024 * 1024
    assert transcript.resolve(str(path)).model is None


def G_a_synthetic_notice_after_a_turn_W_every_reader_T_the_real_turn_answers(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("claude-opus-5", _usage(100, 200, 300)),
                  _assistant("<synthetic>", _usage(0, 0, 0))])
    assert transcript.resolve(str(path)).model == "claude-opus-5"
    assert transcript.resolve_context(str(path)) == 600


def G_a_record_holding_a_raw_line_separator_W_resolve_T_it_is_read_whole(
        tmp_path):
    path = tmp_path / "t.jsonl"
    newest = _assistant("m-newest")
    newest["note"] = "one\u2028two\u0085three"
    path.write_text(json.dumps(_assistant("m-older")) + "\n"
                    + json.dumps(newest, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    assert transcript.resolve(str(path)).model == "m-newest"


def G_a_subagents_own_transcript_W_resolve_subagent_T_its_sidechain_turn_answers(
        tmp_path):
    session = tmp_path / "s.jsonl"
    _write(session, [_assistant("m-main")])
    own = tmp_path / "s" / "subagents" / "agent-kid.jsonl"
    own.parent.mkdir(parents=True)
    _write(own, [_assistant("m-kid", sidechain=True, effort="low")])
    turn = transcript.resolve_subagent(str(session), "kid")
    assert (turn.model, turn.effort) == ("m-kid", "low")
    assert transcript.resolve_subagent(str(session), "nobody").model is None


_BOUNDARY_AT = "2026-09-18T12:26:05.392Z"


def _boundary(uuid, pre_tokens=None, sidechain=False):
    record = {"type": "system", "subtype": "compact_boundary", "uuid": uuid,
              "timestamp": _BOUNDARY_AT, "isSidechain": sidechain}
    if pre_tokens is not None:
        record["compactMetadata"] = {"trigger": "auto",
                                     "preTokens": pre_tokens,
                                     "postTokens": 18030}
    return record


def _summary(sidechain=False):
    return {"type": "user", "isCompactSummary": True,
            "isSidechain": sidechain,
            "message": {"role": "user", "content": "continued from before"}}


def _attachment(size):
    return {"type": "attachment",
            "attachment": {"type": "file", "content": "x" * size}}


def G_a_boundary_further_back_than_the_tail_W_resolve_compactions_T_still_found(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_boundary("u1", pre_tokens=272225), _summary(),
                  _attachment(300000),
                  _assistant("m", _usage(3, 12000, 45966)),
                  _attachment(300000),
                  _assistant("m", _usage(4, 3000, 58000))])
    assert transcript.resolve_compactions(str(path)) == (
        transcript.Boundary("u1", _BOUNDARY_AT, 272225, 57969),)


def G_a_call_quoting_the_boundary_subtype_W_resolve_compactions_T_not_a_boundary(
        tmp_path):
    path = tmp_path / "t.jsonl"
    quoting = _assistant("m", _usage(1, 1, 1))
    quoting["message"]["content"] = [{"type": "tool_use", "name": "Grep",
                                      "input": {"pattern": "compact_boundary"}}]
    _write(path, [quoting, _assistant("m", _usage(3, 12000, 45966))])
    assert transcript.resolve_compactions(str(path)) == ()


def G_a_boundary_then_calls_W_resolve_compactions_T_its_count_and_the_first_call(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m", _usage(3, 900, 261927)),
                  _boundary("u1", pre_tokens=272225), _summary(),
                  _assistant("m", _usage(3, 12000, 45966)),
                  _assistant("m", _usage(4, 3000, 58000))])
    assert transcript.resolve_compactions(str(path)) == (
        transcript.Boundary("u1", _BOUNDARY_AT, 272225, 57969),)


def G_a_boundary_no_call_has_followed_W_resolve_compactions_T_none_yet(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_assistant("m", _usage(3, 900, 261927)),
                  _boundary("u1", pre_tokens=272225), _summary()])
    assert transcript.resolve_compactions(str(path)) == ()


def G_a_sidechain_turn_first_after_the_boundary_W_resolve_compactions_T_the_main_call_answers(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_boundary("u1", pre_tokens=272225), _summary(),
                  _assistant("m-sub", _usage(1, 1, 1), sidechain=True),
                  _assistant("m", _usage(3, 12000, 45966))])
    assert transcript.resolve_compactions(str(path))[0].context_after == 57969


def G_a_sidechain_boundary_in_the_session_file_W_resolve_compactions_T_skipped(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_boundary("u-sub", pre_tokens=266329, sidechain=True),
                  _assistant("m", _usage(3, 12000, 45966))])
    assert transcript.resolve_compactions(str(path)) == ()


def G_two_boundaries_with_no_call_between_W_resolve_compactions_T_only_the_second(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_boundary("u1", pre_tokens=272225), _summary(),
                  _boundary("u2", pre_tokens=41000), _summary(),
                  _assistant("m", _usage(3, 12000, 20000))])
    assert [found.uuid for found in
            transcript.resolve_compactions(str(path))] == ["u2"]


def G_a_boundary_naming_no_count_W_resolve_compactions_T_its_count_is_none(
        tmp_path):
    path = tmp_path / "t.jsonl"
    _write(path, [_boundary("u1"), _assistant("m", _usage(3, 12000, 45966))])
    assert transcript.resolve_compactions(str(path)) == (
        transcript.Boundary("u1", _BOUNDARY_AT, None, 57969),)


def G_a_subagents_own_transcript_W_resolve_subagent_compactions_T_its_boundary_answers(
        tmp_path):
    session = tmp_path / "s.jsonl"
    _write(session, [_assistant("m-main", _usage(1, 2, 3))])
    own = tmp_path / "s" / "subagents" / "agent-kid.jsonl"
    own.parent.mkdir(parents=True)
    _write(own, [_boundary("u-kid", pre_tokens=266329, sidechain=True),
                 _summary(sidechain=True),
                 _assistant("m-kid", _usage(2, 5000, 30000), sidechain=True)])
    assert transcript.resolve_subagent_compactions(str(session), "kid") == (
        transcript.Boundary("u-kid", _BOUNDARY_AT, 266329, 35002),)
    assert transcript.resolve_compactions(str(session)) == ()
