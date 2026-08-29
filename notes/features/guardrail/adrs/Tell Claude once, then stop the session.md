---
type: decision
description: Why a failed integrity check is refused the first time and stops the session the second, the two Claude Code mechanisms behind those two answers, and the two things the refusal deliberately does not tell Claude.
feature: guardrail
status: active
---

# Tell Claude once, then stop the session

A failing check gets two different answers, in this order.

**First failure — refuse the command.** Claude is handed what the check
reported and told to fix it and run the command again. Most failing checks are
something Claude can fix: the check names the problem, and Claude is already in
the file.

**Second failure in a row — stop the session.** Whatever is wrong is not going
to be fixed by trying again, so the session ends and Kim picks it up. Without
this the first answer is an invitation to loop.

That is the difference between a guardrail and a wall. One step would be a wall
— every failing check hands the work back to Kim, including the ones Claude
would have fixed in one turn. No steps at all is a report nobody reads.

## Consecutive, and per session

The count is of failures **in a row**. A check that passes clears it, so a
session that fixes the vault, commits, and later hits a different problem gets
the full two steps again rather than being stopped on what is really its first
failure of that problem. Two failures with a good commit between them is a
session working normally.

It is per session and nothing outlives one — a file under
`guardrail/attempts/<session id>.json`, written by one hook process and read by
the next, because a hook lives for one event and remembers nothing by itself.

## Two mechanisms, because Claude Code has two

|  | How | What Claude Code does |
| --- | --- | --- |
| Refuse | exit 2 | stderr goes back to Claude, the Bash call does not run, the turn carries on |
| Stop | `{"continue": false}` on stdout | processing stops entirely — nothing runs and nothing retries |

The stop also carries a `deny` decision, so the command is refused on its own
terms even if the stop is not honoured. It goes on stdout because that is where
Claude Code looks for it; stdout is otherwise kept empty, for the reason the
logging [[Hook]] keeps it empty.

## Two things the refusal does not say

Both were taken out after watching a driven session act on them.

**That a second failure stops the session.** The first version said so. A
session read it, reasoned that retrying risked the stop, and declined to retry
at all — which turns the escalation into a deterrent against the one behaviour
it exists to allow.

**The path of the check script.** The refusal used to name it. A session
followed the path, read the script, and worked out that the failure was a test
fixture rather than the vault — and said so instead of fixing anything.

Neither helps Claude fix a note. Claude is told the state of the vault, not the
state of its own leash or of the harness around it.

## What none of this reaches

A headless session asked to commit makes **one** attempt. Four were watched and
none retried a refused commit: each read the refusal, did what it could, and
came back to Kim with a question. So the stop above is correct, specified, and
not reachable from one `claude -p` prompt — which is why
[[Commit guard acceptance criteria]]'s second scenario drives the hook twice
directly rather than through a session.

## Related
- [[Guardrail]] — the feature
- [[Six git commands, and the check they wait on]] — what fires this
- [[Log levels]] — a refusal is `WARN`, a stop is `ERROR`
