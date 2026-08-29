---
type: decision
description: Why the token estimate derives a note's cost from its character count instead of calling the count_tokens endpoint, and where the 4 characters-per-token figure and the 1.35 opus tokenizer factor come from.
feature: vault-doctor
status: active
---

# Tokens estimated per character

`vault_doctor/token_estimate.py` derives a note's cost from its character count
alone — `SONNET_CHARS_PER_TOKEN` of 4 and `OPUS_TOKENIZER_FACTOR` of 1.35 —
rather than asking a model to count.

The alternative is Anthropic's `POST /v1/messages/count_tokens`, which is exact
and model-specific. It is not used here because it needs a credential and one
network round trip per note, while the question the script answers — which notes
are expensive to read — is a ranking rather than a measurement. A fixed factor
keeps the ranking and costs nothing, which is what makes it cheap enough to run
over the whole vault on a whim.

Four characters per token is the usual figure for English prose, so `sonn` is the
character count divided by four: a 1,000 character note reports 250. `opus` is
that figure multiplied by 1.35, the ratio Anthropic documents between the
tokenizer Opus 4.7 and later use and the one before it — the newer tokenizer
splits the same text into more tokens, so `opus` is always the higher of the two
and the more pessimistic estimate.

Both numbers are Kim's and sit at the top of the script, so changing either is a
one-line edit. Deriving `opus` from `sonn` rather than giving it its own
divisor is what keeps the two columns pointing the same way when either number
moves.

Measuring what a session actually spends is a different question and belongs to
[[Telemetry]] — real token counts from Claude Code's own telemetry, rather than
an estimate from a file on disk.
