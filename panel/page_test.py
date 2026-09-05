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
from panel.repository.event_repository import AgentContext, AgentName
from panel.repository.file_read_repository import AgentTotals
from panel.values import MAIN_AGENT_ID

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


def written(tmp_path, tick):
    """The page for this tick, read back without digit grouping so an
    assertion names a value rather than the way it was printed."""
    path = tmp_path / "session.html"
    page.write(str(path), tree.build(SESSION_ID, tick))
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


def G_two_subagents_that_read_W_the_page_is_written_T_it_holds_both_agents_fields(
        tmp_path):
    text = written(tmp_path, subagent_tick())
    for agent in SUBAGENTS:
        for field in fields_of(agent):
            assert field in text
