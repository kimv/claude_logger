"""What effort an agent ran at, and which of the things that could say wins.

Effort has its own module because it is the one value the two halves of the
lineage both handle: agent_spawns writes it down when a subagent stops, and
agent_ids reads it back when a line is written. Left in either half, the other
would import it — or, as it was, the precedence would be spelled out twice
inside one function and have to keep agreeing with itself.

Three things can say what an agent ran at, and they are asked in this order:

    the payload   the effort spelled out on the event that just fired. It is
                  the firing agent's own and it is about the turn happening
                  now, so nothing beats it.
    the record    what was observed earlier — the lineage map for a subagent,
                  the last completed turn for the main thread, which is what
                  answers a session that is ending.
    the silence   an event that carries an effort whenever there is one, and
                  carries none. That is an answer, and the weakest of the
                  three: this agent's model takes no effort parameter.

The effort on a payload always belongs to the agent the hook fired inside, and
never to any other agent that payload mentions: a `sonnet` parent at `xhigh`
spawning a `haiku` child would log `xhigh` for a child running at no effort at
all, because Haiku takes no effort parameter. So a spawner's effort is read as
the spawner's own and never as its child's. `Subagent Start` therefore says
nothing has observed the child yet, and `Subagent Work Done` says what the
agent actually ran at.

The silence and the absence must not collapse into one another. NO_EFFORT is
"observed, and this model has none"; None is "nothing has said yet". One is a
fact about the model and the other a gap in what was seen, and a reader of the
table has to be able to tell them apart.
"""

import lineage_record

# The events Claude Code puts an effort on, whenever the agent's model takes an
# effort parameter at all. That makes an absent effort on one of these an
# answer — this model has none — where on any other event it is only silence.
# The session lifecycle events are the other kind: SessionStart, SessionEnd and
# SubagentStart never carry one, whatever the model.
#
# PermissionRequest belongs to the first kind. Claude Code's own hook input
# schema says the effort field is "present for hooks that fire within a
# tool-use context (PreToolUse, PostToolUse, Stop, SubagentStop, etc.) on a
# model that supports the effort parameter", and a permission request is a
# tool-use context: it is a question about a specific pending tool call.
_EFFORT_BEARING_EVENTS = ("PreToolUse", "PostToolUse", "PermissionRequest",
                          "Stop", "SubagentStop")


def settled(event, recorded):
    """The effort the firing agent ran at, or None when nothing has said.

    `recorded` is what was observed of this agent before now — out of the
    lineage map for a subagent, out of the transcript for the main thread.
    """
    return event.effort_level or recorded or observed(event)


def observed(event):
    """What this event says the agent it fired in is running at, or None.

    None means nothing was said, which is every event outside a tool use
    context. On an event that does carry one, an absent effort is itself the
    answer and reads as NO_EFFORT.
    """
    if event.effort_level:
        return event.effort_level
    if event.event_name in _EFFORT_BEARING_EVENTS:
        return lineage_record.NO_EFFORT
    return None
