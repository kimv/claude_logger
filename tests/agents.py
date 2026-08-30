"""The agents a scenario runs against, and what the log should say for each.

Kim's note calls the parameters "agents", so that is the word used here: an
agent is a model, an effort, and what a session run as it ought to leave in the
log. A scenario takes one of these and asserts against its own row of the table,
which is what turns one scenario into three without a branch inside it.

Every expected value below was observed from a real run before it was written
down, never predicted. A model that takes no effort parameter is the reason the
two effort columns differ, and the reason there are two of them:

    Main Agent Work Done   comes off Stop, which Claude Code puts an effort on
                           whenever the model has one. So an absent effort here
                           is an answer — this model takes none — and reads as
                           lineage_record.NO_EFFORT rather than as a gap.

    Session End            comes off SessionEnd, which carries no effort at any
                           time. It falls back to the transcript, where a haiku
                           turn records none either, so nothing observed it and
                           it reads UNKNOWN_EFFORT.

See agent_ids.py for why those two must not collapse into one another.

The model is matched by fragment rather than by its full id. "sonnet" is in
claude-sonnet-5 and "haiku" is in claude-haiku-4-5-20251001 today; a version
bump changes the id and should not change this table.
"""

from collections import namedtuple

import project_paths  # noqa: F401  (puts logger/ and logger/hook/ on the path)

import lineage_record
from log_values import UNKNOWN_EFFORT

# name            what pytest calls this case
# model, effort   what claude is asked to run as; effort None omits the flag
# model_fragment  what Session End's model column must contain
# turn_effort     what Main Agent Work Done's effort column must equal
# end_effort      what Session End's effort column must equal
Agent = namedtuple(
    "Agent", "name model effort model_fragment turn_effort end_effort")

AGENTS = (
    # Haiku 4.5 takes no effort parameter, so no --effort is passed and the two
    # effort columns spell that out in their own two ways.
    Agent(name="haiku", model="haiku", effort=None,
          model_fragment="haiku",
          turn_effort=lineage_record.NO_EFFORT,
          end_effort=UNKNOWN_EFFORT),
    Agent(name="sonnet-low", model="sonnet", effort="low",
          model_fragment="sonnet",
          turn_effort="low",
          end_effort="low"),
    Agent(name="sonnet-medium", model="sonnet", effort="medium",
          model_fragment="sonnet",
          turn_effort="medium",
          end_effort="medium"),
)

# What pytest labels each parameterised case with, so a failure names the agent
# rather than an index.
NAMES = [agent.name for agent in AGENTS]
