---
type: guide
description: How the Python in this repo is shaped — no inline comments, a 15 code-line cap on a function body with a written escape, a 200 code-line prompt to check a file, one job per file, and no SQL outside a repository module. Read before writing or refactoring code.
audience: claude
status: active
---

# Code standards

How the Python here is shaped. [[notesStandards]] is the same thing for the
vault; this note is about the code. Both are read before writing, not after.

The five rules are suggestions to Claude rather than checks a machine runs —
[[suggestionNotLint]] says why, and what that costs.

**Code lines** below means lines that are not blank, not a comment and not part
of a docstring. Both numbers count the same way, so a file full of prose is not
a file full of code.

## 1. No inline comments

A `#` comment beside code is a signal that the function is doing too much or is
named badly. Split it or rename it. The exception is a line encoding a
non-obvious external fact — a SQLite pragma, a terminal escape — where the
comment names the thing the reader would otherwise have to look up.

## 2. Short docstrings carry what a comment would

A docstring says what a module or function owns, in a sentence or two. It does
not restate the implementation, and it does not hold operator documentation or
a recorded decision — those go in the vault, which is where a reader looks for
them. A docstring that needs the reasoning points at the ADR by path.

## 3. A function body stops at 15 code lines

Over 15 is allowed only when the docstring's **first line** says why. That makes
every exception self-declaring and greppable, and it stops the rule from forcing
worse code — a body split into `_do_the_thing_part_two` is worse than the body
it replaced.

One kind of function is exempt without a docstring line: **`argparse`
builders.** A parser definition is a declarative list, and chopping it hides
the argument list a reader opened the file to find.

## 4. A file names one job

A second job means a second file. There is no line limit, but **200 code lines**
is where Claude stops and asks whether the file still names one job.

**No split is ever justified by length alone.** `panel/panel_format.py` is the
one file here past the prompt, and the answer was to keep it: composing a row
and fitting it to the pane are both what one frame looks like, and every seam
between them would pass the same cells back and forth. A file that is large
with prose rather than code moves the prose to the vault instead.

## 5. No SQL outside a repository module

Outside the tests, `sqlite3` is imported in `panel/repository/sqlite.py` and
nowhere else, and apart from the pragmas that connection sets, SQL strings
appear in `panel/repository/event_repository.py` and
`panel/repository/file_read_repository.py` and nowhere else. Every query is
named for what it is asking, and every read hands back a named type rather than
a cursor or a row. That boundary is what the repository layer is for —
[[storesAreRepositories]] records it under the name the modules had before
`v2` renamed them.

## Applying this to what is already written

Everything under `panel/` was written under these rules from its first line, so
there is no backlog to bring up to them. [[loggerRefactorPlan]] is the plan that
did that for the `logger/` code `v2` replaced.

## Related
- [[projectOverview]] — where every code file lives, and the commands to run
  and test it
- [[architecture]] — the same discipline applied to the vault, and the feature
  the enforcement decision sits under
