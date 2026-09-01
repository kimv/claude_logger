---
type: decision
description: Why LogsConfig does not check that default_log_tag in logs.config is one of log_levels.LogLevel's four values, and what a tag outside the scale does instead.
feature: logger
status: active
audience: claude
---

# default_log_tag is not validated

`logs.config` sets `default_log_tag = INFO`, and `LogsConfig` reads it as a
string with no check that it names one of [[logLevels]]' four values. Nothing
enforces the agreement. That is deliberate.

## Why not validate

**An unrecognised tag already has a defined meaning.** `log_levels.at_least`
returns True for any tag it cannot rank, on the stated ground that the log has
held free-form tags since before the scale existed and hiding a row because its
tag is unrecognised would lose it silently. A `default_log_tag` off the scale is
that same case arriving through the config file rather than through a caller, so
it degrades the way every other unranked tag does: stored as written, printed as
written, never filtered away. Refusing it would make the config stricter than
the column it fills.

**Raising here takes down a session.** `LogsConfig()` is constructed inside both
hooks that log — `logger/hook/claude_hook.py` and
`.claude/hooks/adhd-mode-session-start.py`. Both swallow every exception, so a
config typo would arrive as silence rather than as a message. A hook may not
disrupt a
session over a value the rest of the system handles gracefully, which is the
same rule behind the `except Exception` in `resolve_parent_agent_id` —
[[unknownLogValues]].

## What this costs

A typo in `logs.config` is found by reading a log line, not by an error. Every
row written under it carries the typo, `--level` stops filtering them, and
nothing says so. Accepted for the same reason the code standards are read rather
than linted — [[suggestionNotLint]]: the mechanical version of the rule is the
wrong rule.

Settled during step 3 of [[loggerRefactorPlan]], which moved `LogsConfig` out of
`logger.py` into `logger/logs_config.py`.
