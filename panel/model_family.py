"""Which figure family a model id selects, the family word the id carries,
and chars to tokens per family.

`of` and `name` are two questions and conflating them was wrong three times;
notes/features/telemetry/adrs/costedByModelRan.md.
"""

from panel.values import UNKNOWN_MODEL

SONNET = "sonnet"
OPUS = "opus"
UNKNOWN = "unknown"

CHARS_PER_TOKEN = 4
OPUS_TOKENIZER_FACTOR = 1.35

_OPUS = "opus"
_NAMES = (OPUS, SONNET, "haiku", "fable")


def of(model):
    """SONNET, OPUS or UNKNOWN for one value of the `model` column;
    everything that is not opus reads the sonnet figure."""
    if not model or model == UNKNOWN_MODEL:
        return UNKNOWN
    return OPUS if _OPUS in model.lower() else SONNET


def name(model):
    """The family word the id itself carries, or UNKNOWN; an id naming no
    known word falls back to its figure family."""
    family = of(model)
    if family == UNKNOWN:
        return UNKNOWN
    lowered = model.lower()
    return next((word for word in _NAMES if word in lowered), family)


def tokens(chars, family):
    """The estimate `family` reads off a chars measurement; None stays None.

    UNKNOWN reads the sonnet figure, the measurement before opus's constant.
    """
    if chars is None:
        return None
    sonnet = chars / CHARS_PER_TOKEN
    if family == OPUS:
        return round(sonnet * OPUS_TOKENIZER_FACTOR)
    return round(sonnet)
