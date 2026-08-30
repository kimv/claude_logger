"""The values a log column holds for a fact nothing observed.

The stored vocabulary: the markers, the tuple of them that means an unresolved
parent, and the id the main thread writes. They belong together and to neither
of the modules that used to hold them — log_store.py writes them into `logs`,
file_read_store.py writes three of them into `file_reads`, the hooks decide
which one a row gets, and log_format.py and session_page.py render them. A
module of stored spellings is what all of those can share without importing a
table.

The rule behind every name here: a field nothing observed is named, never
blanked and never guessed. A blank reads as a value and a guess is
indistinguishable from a fact, so the gap is written down as itself. NULL means
something else and stays available for it — the caller said nothing at all.

Every reason each marker can appear is catalogued in
notes/unknownLogValues.md, which is the authority; the names
themselves are listed in notes/dataTypes.md. Adding a marker
means editing both.
"""

# parent_agent_id gets one of three, depending on why the lineage map has no
# edge for the agent, rather than one marker standing in for every cause:
# PARENT_CLAIM_NOT_FOUND when SubagentStart had nothing unclaimed to match
# itself to, PARENT_CLAIM_CONTRADICTED when it did claim a spawn but a later
# tool result proved the claim wrong, and UNKNOWN_PARENT_AGENT_ID as the
# fallback for a genuinely unexpected failure while resolving either.
UNKNOWN_PARENT_AGENT_ID = "UNKNOWN_PARENT_AGENT_ID"
PARENT_CLAIM_NOT_FOUND = "The claim found no match"
PARENT_CLAIM_CONTRADICTED = "The claim was contradicted"

UNKNOWN_MODEL = "UNKNOWN_MODEL"
UNKNOWN_EFFORT = "UNKNOWN_EFFORT"

# A session is nameless until Claude Code has generated a title for it, which
# is what UNKNOWN_SESSION_NAME stands for; UNKNOWN_AGENT_NAME is for a subagent
# whose payload named neither a given name nor even an agent type, which should
# not happen and is written down rather than blanked when it does. There is no
# marker for the main thread of an ordinary session, which is genuinely
# nameless the way a root agent genuinely has no parent.
UNKNOWN_SESSION_NAME = "UNKNOWN_SESSION_NAME"
UNKNOWN_AGENT_NAME = "UNKNOWN_AGENT_NAME"

# Every value parent_agent_id can hold when the lineage map could not name a
# parent, as opposed to NULL for a genuine root. Callers ask
# is_unresolved_parent rather than testing membership by hand.
UNRESOLVED_PARENT_MARKERS = (UNKNOWN_PARENT_AGENT_ID, PARENT_CLAIM_NOT_FOUND,
                             PARENT_CLAIM_CONTRADICTED)

# What agent_id holds for the main thread, and what parent_agent_id holds for a
# subagent the main thread spawned directly. A stored value like the markers
# above rather than something the hook that resolves it owns. Three dashes each
# side, so the main thread is unmistakable in the agent id column next to the
# hex ids of the subagents under it.
MAIN_AGENT_ID = "---MAIN AGENT---"


def is_unresolved_parent(parent_agent_id):
    """Whether this parent value is a marker rather than an agent's id.

    The question log_format asks to paint the value red and session_tree asks
    to hang the agent under the session, each of which wrote the membership
    test out by hand. False for NULL, which is a genuine root rather than a
    parent that could not be worked out.
    """
    return parent_agent_id in UNRESOLVED_PARENT_MARKERS
