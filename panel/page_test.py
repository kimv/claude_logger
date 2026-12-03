"""Tests for panel.page: every field of an agent reaches the written page.

Two fixtures, one per test — the session and its subagents — each stated as
the five facts a page must spell out. Nothing here asserts markup: the page is
read back as text with digit grouping removed, so a value is asserted by
containment and the way it was printed is free to change.

Every figure in the fixtures is deliberately distinctive, four digits or more.
A containment assertion cannot tell a file count from a length in a stylesheet
or a colour in a palette, so a two-digit count would pass against a page that
printed no count at all.
"""

from collections import namedtuple

from panel import model_family, page, tree
from panel.poll import SessionPoll as Poll
from panel.repository.compaction_repository import Compaction
from panel.repository.event_repository import (AgentContext, AgentEffort,
                                               AgentModel, AgentName)
from panel.repository.file_read_repository import (AgentTotals,
                                                   OUTPUT_ESTIMATE, Read)
from panel.values import (MAIN_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                          UNKNOWN_MODEL)

SESSION_ID = "aaaa1111-bbbb-2222-cccc-333333333333"
READ_AT = "2026-08-30T14:07:03.482516+00:00"

Agent = namedtuple("Agent",
                   "full_id name total_context files_read read_context")

SESSION = Agent(full_id=SESSION_ID, name="clickable-session",
                total_context=383412, files_read=1037, read_context=506250)

SUBAGENTS = (
    Agent(full_id="3f2a9c04-1d7e-4b55-8a61-0e2f7c4d9a10",
          name="Explore-runner", total_context=40118, files_read=1284,
          read_context=100004),
    Agent(full_id="9b71e5d3-6c48-4f92-b0aa-71c3e8d55f26",
          name="helper-agent", total_context=9884, files_read=1596,
          read_context=21876))


def totals(agent_id, parent, agent, first_id):
    """One agent's read totals: the fixture's token figure stored as the
    characters it is derived from, which no model row rescales."""
    return AgentTotals(
        agent_id=agent_id, parent_agent_id=parent, files=agent.files_read,
        chars=agent.read_context * model_family.CHARS_PER_TOKEN,
        unmeasured=0, first_id=first_id, last_read_at=READ_AT)


def named(agent_id, agent_name):
    return AgentName(agent_id=agent_id, agent_name=agent_name,
                     session_name=SESSION.name, last_id=1)


def measured(agent_id, context_tokens):
    return AgentContext(agent_id=agent_id, context_tokens=context_tokens,
                        last_id=1)


def session_tick():
    """The session fixture as one tick: the main thread's own rows, which are
    the numbers the session line carries."""
    return Poll(read_totals=[totals(MAIN_AGENT_ID, None, SESSION, 1)],
                names=[named(MAIN_AGENT_ID, None)],
                contexts=[measured(MAIN_AGENT_ID, SESSION.total_context)])


def subagent_tick():
    """The subagent fixture as one tick: the first under the main thread, the
    second under the first."""
    first, second = SUBAGENTS
    return Poll(
        read_totals=[totals(first.full_id, MAIN_AGENT_ID, first, 1),
                     totals(second.full_id, first.full_id, second, 2)],
        names=[named(agent.full_id, agent.name) for agent in SUBAGENTS],
        contexts=[measured(agent.full_id, agent.total_context)
                  for agent in SUBAGENTS])


def written(tmp_path, tick, reads=(), kept_from=None, compactions=()):
    """The page for this tick, read back without digit grouping so an
    assertion names a value rather than the way it was printed."""
    path = tmp_path / "session.html"
    page.write(str(path), tree.build(SESSION_ID, tick), reads, kept_from,
               compactions)
    return path.read_text(encoding="utf-8").replace(",", "")


def fields_of(agent):
    """The five values the page must spell out for one agent, as text."""
    return (agent.full_id, agent.name, str(agent.total_context),
            str(agent.files_read), str(agent.read_context))


def G_a_session_that_read_W_its_page_is_written_T_the_file_holds_every_field(
        tmp_path):
    text = written(tmp_path, session_tick())
    for field in fields_of(SESSION):
        assert field in text


def G_a_named_session_W_its_page_is_written_T_the_heading_is_its_id_and_name(
        tmp_path):
    text = written(tmp_path, session_tick())
    assert "{} · {}".format(SESSION_ID, SESSION.name) in text
    assert "session " + SESSION_ID not in text


def G_two_subagents_that_read_W_the_page_is_written_T_it_holds_both_agents_fields(
        tmp_path):
    text = written(tmp_path, subagent_tick())
    for agent in SUBAGENTS:
        for field in fields_of(agent):
            assert field in text


READS = (Read(agent_id=MAIN_AGENT_ID, tool_name="Read",
              file_path="notes/dataTypes.md", chars=48812,
              read_range=None, estimate_of=None, at=READ_AT),
         Read(agent_id=MAIN_AGENT_ID, tool_name="Read",
              file_path="panel/panel.py", chars=27604,
              read_range="lines 1-40", estimate_of=None, at=READ_AT),
         Read(agent_id=SUBAGENTS[0].full_id, tool_name="Bash",
              file_path=None, chars=13188, read_range=None,
              estimate_of=OUTPUT_ESTIMATE, at=READ_AT))


def sonnet_tokens(chars):
    return str(model_family.tokens(chars, model_family.SONNET))


def G_an_agent_that_read_files_W_the_page_is_written_T_each_file_is_named(
        tmp_path):
    text = written(tmp_path, session_tick(), READS)
    assert "notes/dataTypes.md" in text
    assert "panel/panel.py" in text


def G_an_agent_that_read_files_W_the_page_is_written_T_each_read_costs_its_own(
        tmp_path):
    text = written(tmp_path, session_tick(), READS)
    for read in READS[:2]:
        assert sonnet_tokens(read.chars) in text


def G_a_partial_read_W_the_page_is_written_T_the_window_is_named(tmp_path):
    text = written(tmp_path, session_tick(), READS)
    assert "lines 1-40" in text


def G_a_read_naming_no_file_W_the_page_is_written_T_the_tool_stands_in(
        tmp_path):
    text = written(tmp_path, subagent_tick(), READS)
    assert "Bash output" in text


def G_a_read_costed_from_output_W_the_page_is_written_T_the_column_says_so(
        tmp_path):
    text = written(tmp_path, subagent_tick(), READS)
    assert "output only" in text


def G_a_command_that_read_part_of_a_file_W_the_page_is_written_T_both_are_said(
        tmp_path):
    windowed = READS[2]._replace(file_path="notes/dataTypes.md",
                                 read_range="first 3 lines")
    text = written(tmp_path, subagent_tick(), (windowed,))
    assert "<td>first 3 lines \u00b7 output</td>" in text
    assert "<td>output only</td>" not in text


OPUS_MODEL = "claude-opus-5"


def opus_tick():
    """The session fixture running opus, which bills its reads on the family
    its section total is already converted through."""
    tick = session_tick()
    return tick._replace(models=[AgentModel(agent_id=MAIN_AGENT_ID,
                                            model=OPUS_MODEL, last_id=1)])


def G_an_opus_agent_that_read_W_the_page_is_written_T_the_row_is_costed_opus(
        tmp_path):
    text = written(tmp_path, opus_tick(), READS[:1])
    chars = READS[0].chars
    assert str(model_family.tokens(chars, model_family.OPUS)) in text
    assert sonnet_tokens(chars) not in text


def G_reads_of_two_agents_W_the_page_is_written_T_each_sits_in_its_own_section(
        tmp_path):
    text = written(tmp_path, subagent_tick(), READS)
    first = text.index('id="{}"'.format(page.anchor(SUBAGENTS[0].full_id)))
    second = text.index('id="{}"'.format(page.anchor(SUBAGENTS[1].full_id)))
    assert first < text.index("Bash output") < second


RANKED = (Read(agent_id=MAIN_AGENT_ID, tool_name="Read",
               file_path="notes/cheapest.md", chars=1204,
               read_range=None, estimate_of=None, at=READ_AT),
          Read(agent_id=MAIN_AGENT_ID, tool_name="Read",
               file_path="notes/dearest.md", chars=91773,
               read_range=None, estimate_of=None, at=READ_AT),
          Read(agent_id=MAIN_AGENT_ID, tool_name="Read",
               file_path="notes/unmeasured.md", chars=None,
               read_range=None, estimate_of=None, at=READ_AT))


def G_a_cheap_read_logged_first_W_the_page_is_written_T_the_dearest_is_on_top(
        tmp_path):
    text = written(tmp_path, session_tick(), RANKED[:2])
    assert text.index("notes/dearest.md") < text.index("notes/cheapest.md")


def G_a_read_nothing_measured_W_the_page_is_written_T_it_ranks_under_the_rest(
        tmp_path):
    text = written(tmp_path, session_tick(), RANKED)
    assert text.index("notes/cheapest.md") < text.index("notes/unmeasured.md")


def G_a_read_the_compaction_dropped_W_the_page_is_written_T_the_row_says_so(
        tmp_path):
    later = READS[1]._replace(at="2026-08-30T15:00:00+00:00")
    text = written(tmp_path, session_tick(), (READS[0], later),
                   kept_from="2026-08-30T14:30:00+00:00")
    assert "notes/dataTypes.md" in text
    assert "whole file · dropped" in text
    assert "lines 1-40 · dropped" not in text
    assert "last compaction threw away" in text


def G_a_session_that_never_compacted_W_the_page_is_written_T_nothing_dropped(
        tmp_path):
    text = written(tmp_path, session_tick(), READS)
    assert "· dropped" not in text
    assert "last compaction threw away" not in text


ACROSS_THE_BOUNDARY = (
    Read(agent_id=SUBAGENTS[0].full_id, tool_name="Read",
         file_path="notes/gone.md", chars=31775, read_range=None,
         estimate_of=None, at="2026-08-30T14:00:00+00:00"),
    Read(agent_id=SUBAGENTS[1].full_id, tool_name="Read",
         file_path="notes/held.md", chars=52993, read_range=None,
         estimate_of=None, at="2026-08-30T16:00:00+00:00"))


def G_one_agent_kept_every_read_W_a_compacted_page_T_only_the_other_is_warned(
        tmp_path):
    text = written(tmp_path, subagent_tick(), ACROSS_THE_BOUNDARY,
                   kept_from="2026-08-30T15:00:00+00:00")
    assert "notes/gone.md" in text and "notes/held.md" in text
    assert text.count("whole file \u00b7 dropped") == 1
    assert text.count("last compaction threw away") == 1


TWICE_COMPACTED = (
    Compaction(agent_id=MAIN_AGENT_ID, at="2026-08-30T11:02:40+00:00",
               context_before=272225, context_after=57969),
    Compaction(agent_id=MAIN_AGENT_ID, at="2026-08-30T13:48:12+00:00",
               context_before=268640, context_after=55521))


def G_the_session_compacted_twice_W_the_page_is_written_T_each_pair_in_order(
        tmp_path):
    text = written(tmp_path, session_tick(), compactions=TWICE_COMPACTED)
    figures = [text.index(str(figure)) for figure in
               (272225, 57969, 268640, 55521)]
    assert figures == sorted(figures)
    assert "count of the context it compacted" in text


def G_a_subagent_compacted_W_the_page_is_written_T_its_pair_is_in_its_section(
        tmp_path):
    kid = SUBAGENTS[1].full_id
    text = written(tmp_path, subagent_tick(), compactions=(Compaction(
        agent_id=kid, at="2026-08-30T12:00:00+00:00",
        context_before=266329, context_after=35002),))
    assert text.index(SUBAGENTS[0].full_id) < text.index(kid)
    assert text.index(kid) < text.index("266329") < text.index("35002")
    assert text.count("count of the context it compacted") == 1


def G_no_agent_compacted_W_the_page_is_written_T_no_pair_and_no_sentence(
        tmp_path):
    text = written(tmp_path, session_tick())
    assert "count of the context it compacted" not in text


def G_an_agent_that_read_nothing_W_the_page_is_written_T_it_says_so(tmp_path):
    text = written(tmp_path, session_tick())
    assert "logged no reads" in text


def G_a_session_id_that_would_traverse_W_a_path_is_asked_for_T_it_is_refused(
        tmp_path):
    inside = page.path_for(str(tmp_path), "../../etc/passwd")
    assert inside.startswith(str(tmp_path))


def G_a_page_W_it_is_rendered_T_it_reloads_by_script_and_never_by_meta_refresh():
    rendered = page.render(tree.build(SESSION_ID, Poll(())))
    assert "location.reload()" in rendered
    assert "{}000".format(page.REFRESH_SECONDS) in rendered
    assert "http-equiv" not in rendered


def G_a_page_W_it_is_written_T_no_temporary_file_is_left_beside_it(tmp_path):
    path = page.path_for(str(tmp_path), SESSION_ID)
    page.write(path, tree.build(SESSION_ID, Poll(())))
    assert [entry.name for entry in tmp_path.iterdir()] \
        == ["session-{}.html".format(SESSION_ID)]


def G_another_panels_temporary_file_W_a_page_is_written_T_it_is_left_alone(
        tmp_path):
    path = page.path_for(str(tmp_path), SESSION_ID)
    theirs = tmp_path / (path.rsplit("/", 1)[1] + ".tmp")
    theirs.write_text("half a page")
    page.write(path, tree.build(SESSION_ID, Poll(())))
    assert theirs.read_text() == "half a page"


def G_an_agent_whose_parent_was_never_resolved_W_the_page_is_written_T_model_effort_and_cause_are_spelled_out(
        tmp_path):
    first = SUBAGENTS[0]
    tick = Poll(read_totals=[totals(first.full_id, PARENT_CLAIM_NOT_FOUND,
                                    first, 1)],
                models=[AgentModel(first.full_id, UNKNOWN_MODEL, 1)],
                efforts=[AgentEffort(first.full_id, "xhigh", 1)])
    text = written(tmp_path, tick)
    assert "model <b>UNKNOWN_MODEL</b>" in text
    assert "effort <b>xhigh</b>" in text
    assert "<b>{}</b>".format(PARENT_CLAIM_NOT_FOUND) in text


def G_an_agent_hanging_where_its_rows_said_W_the_page_is_written_T_no_placement_sentence(
        tmp_path):
    assert "red <b>?</b>" not in written(tmp_path, subagent_tick())
