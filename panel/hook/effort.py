"""What effort an agent ran at, and which of the things that could say wins.

Its own module because both halves of the lineage handle it: spawns.py writes
it when a subagent stops, identity.py reads it back. Precedence is the payload,
then the record, then this event's silence — which on an effort-bearing event
is itself the answer, NO_EFFORT, never to be collapsed into None's "nothing has
said yet". Which events bear one per notes/unknownLogValues.md.
"""

from panel.hook import lineage_record

_EFFORT_BEARING_EVENTS = ("PreToolUse", "PostToolUse", "Stop", "SubagentStop")


def settled(event, recorded):
    """The effort the firing agent ran at, or None when nothing has said.

    `recorded` is what was observed of this agent before now — the lineage
    map for a subagent, the transcript for the main thread.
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
