---
type: decision
description: Why the panel derives a read's token cost from its character count instead of calling the count_tokens endpoint, and where CHARS_PER_TOKEN of 4 and OPUS_TOKENIZER_FACTOR of 1.35 come from.
feature: telemetry
status: active
---

# Tokens estimated per character

`panel/model_family.py` derives a read's token cost from its character count
alone — `CHARS_PER_TOKEN` of 4 and `OPUS_TOKENIZER_FACTOR` of 1.35 — rather than
asking a model to count.

The alternative is Anthropic's `POST /v1/messages/count_tokens`, which is exact
and model-specific. It is not used here because it needs a credential and one
network round trip per read, while the question the panel answers — which agents
are expensive — is a ranking rather than a measurement. A fixed factor keeps the
ranking and costs nothing, which is what makes it cheap enough to redo on every
tick.

Four characters per token is the usual figure for English prose, so the `sonn`
figure is the character count divided by four: a 1,000 character read reports
250. The `opus` figure is that multiplied by 1.35, the ratio Anthropic documents
between the tokenizer Opus 4.7 and later use and the one before it — the newer
tokenizer splits the same text into more tokens, so `opus` is always the higher
of the two and the more pessimistic estimate.

Both numbers are Kim's and sit at the top of `panel/model_family.py`, so changing
either is a one-line edit. Deriving `opus` from `sonn` rather than giving it its
own divisor is what keeps the two pointing the same way when either number moves.

Which of the two an agent is billed at is [[costedByModelRan]]; what the column
beside the estimate actually measures is [[contextMeasuredReadsEstimated]].
