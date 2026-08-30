"""Which of the two token estimates a model's name selects.

vault_doctor/token_estimate.py measures every file twice — `sonn` from its
character count and `opus` from that times a constant — and both figures go
into `file_reads`, one column each. That is two ways of costing one read, not
two costs: an agent runs one model, so only one of the two columns is that
agent's bill. This decides which.

The model comes out of the `logs` table's `model` column and is whatever the
harness said it was: an alias an Agent call named (`haiku`, `opus`), the full
id the tool resolved (`claude-opus-5`), the `UNKNOWN_MODEL` marker, or NULL on
a row written before the column existed. A substring test over the lowercased
name covers the first two, and is loose on purpose — a model id this has never
seen is still classified by the family word inside it, which is the part every
generation of them has kept.

Everything that is not opus is SONNET, and that is a statement about the
estimate rather than about the model. `token_estimate` has one figure for
every tokenizer that is not opus's, so haiku, sonnet and fable all read the
same column, and naming that column SONNET says where the number came from.

Which is why `of` is not the word a renderer prints. A column named after one
of the models sharing it reads, on a haiku agent's line, as a claim about
which model that agent ran — and it was wrong three times out of four. `name`
answers that second question separately: the family word carried in the id
itself, so the figure says which column measured it and the word beside it
says whose bill it is.

UNKNOWN is the third answer and it is not a family. It means the row never
said, so neither figure can be claimed as the right one. Callers show the
SONNET figure and mark it rather than picking silently — it is the estimate
before opus's constant is applied, so it is the measurement rather than a
guess dressed as one. The three way distinction it belongs to — a value, a
marker, a NULL — is catalogued in notes/unknownLogValues.md.
"""

from log_values import UNKNOWN_MODEL

# The two estimates, named by the family that reads each. These strings are
# also the unit word the panel prints after the figure: one name for the
# column, the family and the word on the line, so the three cannot drift.
SONNET = "sonnet"
OPUS = "opus"

# Not a family — "the row never said which". Kept as its own answer rather
# than folded into SONNET so a caller can mark the figure it falls back to.
UNKNOWN = "unknown"

# What makes a name opus's. Matched inside the name rather than against a list
# of ids, so `opus`, `claude-opus-5` and whatever the next one is called all
# land in the same family without this file being edited again.
_OPUS = "opus"

# The family words an id can carry, for `name` alone — never for `of`, which
# has two answers because there are two columns. Matched inside the id for the
# same reason _OPUS is: a generation this has never seen still carries the
# word. A model naming none of them is not an error, and falls back to its
# column.
_NAMES = (OPUS, SONNET, "haiku", "fable")


def of(model):
    """SONNET, OPUS or UNKNOWN for one value of the `model` column."""
    if not model or model == UNKNOWN_MODEL:
        return UNKNOWN
    return OPUS if _OPUS in model.lower() else SONNET


def name(model):
    """The one word for the model an agent ran, or UNKNOWN.

    Not `of`. That answers which of the two columns the figure came from, and
    every non-opus model shares one, so a haiku agent's line printed `sonnet`
    and read as a model it never ran. A model whose id carries no family word
    this knows falls back to its column, which is the most that can honestly
    be said about it.
    """
    family = of(model)
    if family == UNKNOWN:
        return UNKNOWN
    lowered = model.lower()
    return next((word for word in _NAMES if word in lowered), family)


def tokens(totals, family):
    """The one estimate `family` reads off an agent's totals, or None.

    None both for an agent with no totals at all — synthesised, it read
    nothing — and for one whose reads were all unmeasured. The two are
    different facts and the caller tells them apart by whether `totals` is
    None; this is only asked which column to look in.

    UNKNOWN reads the sonnet column, for the reason in the module docstring:
    it is the figure the estimate actually measured.
    """
    if totals is None:
        return None
    return totals.opus_tokens if family == OPUS else totals.sonnet_tokens
