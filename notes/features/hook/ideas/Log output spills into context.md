---
type: idea
description: Why the logger stopped printing every line it writes — a hook's stdout is fed straight back into Claude's context.
kind: bug
feature: hook
status: done
---

# Log output spills into context

Log lines entered Claude's context. `Logger.log` printed every line as well as
writing it, and Claude Code feeds a hook's stdout back into the model, so the
banner and message landed in the session at every start, ANSI codes included.
They read as plain text rather than as a JSON hook response, because the first
non-whitespace character was `-` rather than `{`.

Fixed. `Logger` takes `echo`, still true by default so a caller run by hand
keeps its output; `claude_hook.py` passes `echo=False` and the line goes to the
file alone. The failure line in `main()` still prints — a hook that broke is
worth the tokens it costs to say so.

Guarded by two tests in `claude_hook_test.py`, one of them running the script
the way Claude Code does, as a subprocess fed JSON on stdin, since that is the
only place the empty-stdout guarantee actually holds. See [[Hook]].
