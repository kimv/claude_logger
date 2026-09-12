"""The two letters and the colour the panel prints for a model family, and
the red `??` an agent that never said what it ran gets instead.

The panel has one column for the word and repeats it on every line, so the
family is carried by its colour as much as by its letters;
notes/features/telemetry/adrs/costedByModelRan.md.
"""

from panel.ansi import BLUE, ORANGE, PINK, PURPLE, RED

UNRECORDED = "??"

_WORDS = {"opus": ("Op", PURPLE),
          "sonnet": ("So", BLUE),
          "haiku": ("Ha", ORANGE),
          "fable": ("Fa", PINK)}


def of(family):
    """The word and colour for one `model_family.name` answer; the red `??`
    for UNKNOWN and for any answer with no word of its own."""
    return _WORDS.get(family, (UNRECORDED, RED))
