"""Every anchor on the session page, named in one place.

The page's two tables are joined by anchors and by nothing else. A file count
in the summary table is a link down to the block of reads it counted, so the
name the count links to and the name the heading is written under have to be
the same string — and they were built by two functions in two halves of one
long file, from the same agent id, by the same rule written twice.

A link to a heading nobody wrote is the failure mode, and it is a silent one:
the anchor is valid HTML, the page renders, the click does nothing and nothing
raises. That is what this module exists to make impossible. Both halves ask
here, so there is one rule rather than two that agree today.

The URL side asks too. `session_page.url` turns an agent id into the fragment
of a `file://` link, which has to be the id the row on the other end carries;
the panel builds those links a second before the page is written and neither
one gets to have its own idea of the name.

The main thread and the session get fixed words rather than reduced ids.
MAIN_AGENT_ID is spaces and dashes at both ends, which `safe_name` would
flatten into something no more readable than a word, and the session's row has
no agent id to reduce in the first place.
"""

import re

from log_values import MAIN_AGENT_ID

# What survives in a filename or an HTML anchor. Everything else becomes a
# dash: this is a name, not an encoding, and it never has to be reversed.
_UNSAFE = re.compile(r"[^A-Za-z0-9._-]")
_REPLACEMENT = "-"

SESSION = "session"
MAIN = "main"

# The anchor the reads table as a whole carries, and the one each agent's block
# inside it does. The summary table's file counts link to these, which is what
# turns a count into the list it counted.
READS = "reads"
_AGENT_READS = "reads-{}"


def safe_name(value):
    """A value reduced to what is safe in a filename and in an anchor."""
    return _UNSAFE.sub(_REPLACEMENT, value)


def of_agent(agent_id):
    """The anchor of an agent's row in the summary table.

    None is the session's own row rather than a missing agent: the session line
    is the one row on that table with no agent id behind it.
    """
    if agent_id is None:
        return SESSION
    if agent_id == MAIN_AGENT_ID:
        return MAIN
    return safe_name(agent_id)


def reads_of_agent(agent_id):
    """The anchor of one agent's block of reads, under the reads table."""
    return _AGENT_READS.format(of_agent(agent_id))
