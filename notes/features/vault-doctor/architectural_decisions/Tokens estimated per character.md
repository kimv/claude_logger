---
type: decision
description: Why the token estimate divides a note's character count by a fixed per-model factor instead of calling the count_tokens endpoint, where the sonnet 4 and opus 5.4 characters-per-token factors come from, and why opus reports the lower figure.
feature: vault-doctor
status: active
---

# Tokens estimated per character

`vault_doctor/token_estimate.py` derives a note's cost from its character count
alone — `SONNET_CHARS_PER_TOKEN` of 4 and `OPUS_CHARS_PER_TOKEN` of 5.4 — rather
than asking a model to count.

The alternative is Anthropic's `POST /v1/messages/count_tokens`, which is exact
and model-specific. It is not used here because it needs a credential and one
network round trip per note, while the question the script answers — which notes
are expensive to read — is a ranking rather than a measurement. A fixed factor
keeps the ranking and costs nothing, which is what makes it cheap enough to run
over the whole vault on a whim.

Both numbers are Kim's and sit at the top of the script, so changing either is a
one-line edit. They are characters *per token*, so the character count is
divided: a 1,000 character note reports 250 `sonn`. Four characters per token is
the usual figure for English prose.

One thing to know before reading the two figures against each other: dividing by
the larger factor makes `opus` the **lower** of the pair. Anthropic documents the
tokenizer used from Opus 4.7 onward as splitting the same text into *more*
tokens, not fewer, so the opus column is the optimistic estimate rather than the
pessimistic one. Comparing notes within a single column is unaffected.

Measuring what a session actually spends is a different question and belongs to
[[Telemetry]] — real token counts from Claude Code's own telemetry, rather than
an estimate from a file on disk.
