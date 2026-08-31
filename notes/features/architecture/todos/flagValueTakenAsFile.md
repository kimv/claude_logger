---
type: todo
description: Why `arguments_after` in bash_read.py offers the value of a separated value-taking flag as a filename, how `grep -f patterns.txt src/app.py` records the pattern file at 3 tokens in place of the 130-token file it searched and loses that file entirely, why `ag -f` and `cat -n` rule out one global flag set, and a per-command flag table scored 23 of 23 with no regression across 3041 recorded reads.
feature: architecture
status: open
kind: bug
audience: claude
---

# A flag's value is taken as a file

Refines the fourth item under [[codeReviewReport#3. The bash read heuristic logs writes as reads]], which reasoned it from the source. It has been run against the real `bash_read` and `file_read` modules, against GNU grep 3.11, GNU sed 4.9, mawk 1.3.4 and util-linux hexdump, and against the live `logger/logs_output/app.db`.

The finding holds, and it is worse in one direction and better in another. Worse: the pattern file is not an *extra* row beside the real read, it is the *only* row, because `file_read._bash_read` takes the first candidate that is on disk and stops — so the file the command actually searched is never recorded at all. Better: nothing in `app.db` is wrong because of this yet. In 7010 recorded Bash commands the flag was never used.

## The wrong file wins and the right one is lost

`arguments_after` drops any token starting with `-` and keeps everything else, so a flag's separated value survives as a candidate filename. `_bash_read` then walks the candidates in command order and stops at the first that is a readable file — which is the flag's value, because it comes first.

Run through `file_read.resolve_read` against real files:

| Command | Row says | Should say | Printed |
| --- | --- | --- | --- |
| `grep -f patterns.txt src/app.py` | `patterns.txt`, 3 tokens, matching lines only | `src/app.py`, 130 tokens, matching lines only | 111 chars |
| `awk -f script.awk data.txt` | `script.awk`, 3 tokens, whole file | `data.txt`, 60 tokens, whole file | 80 chars |
| `sed -f script.sed data.txt` | `script.sed`, 4 tokens, whole file | `data.txt`, 60 tokens, whole file | 240 chars |

The estimate is 43× low on the first row, and `estimate_of` stays NULL throughout — so by [[outputMeasuredWhenNoFile]] every one of these reads back as a file that was really measured, rather than as a fallback. The window is wrong too, in the direction that hides the error: `matching lines only` is a plausible phrase for `patterns.txt`, which grep in fact reads whole.

## Only the separated form

The glued long form is already right, because the whole token starts with a dash:

```
grep --file=patterns.txt src/app.py   ->  src/app.py, 130 tokens   correct
grep --file patterns.txt src/app.py   ->  patterns.txt, 3 tokens   wrong
grep -f patterns.txt src/app.py       ->  patterns.txt, 3 tokens   wrong
```

So the fix is only ever about a value in a token of its own.

## One global flag set cannot work

Two facts from the tools themselves rule out a single set of value-taking flags shared by every command.

**`-f` is not a file everywhere.** It takes a path on grep, rg, sed, awk, `file` and hexdump; on ag it is `--[no]follow`, a boolean. ag's file-valued flag is `-p, --path-to-ignore`.

**`-n` takes a value on some of these words and not others.** It is a count for head and tail, and a bare switch for cat (number lines), grep (line numbers) and sed (quiet). Of the 3041 recorded reads that could be replayed, 464 had the correct filename sitting immediately after a flag, 349 of them after `-n` — `cat -n <file>`, `grep -n <pattern> <file>`, `sed -n '1,50p' <file>`. A rule that skipped the token after any `-n` would lose every one of those reads.

The flags whose separated value is a path, per command, from each tool's own documentation:

| Command | Path-valued flags |
| --- | --- |
| `grep`, `egrep`, `fgrep` | `-f`, `--file`, `--exclude-from` |
| `rg` | `-f`, `--file`, `--ignore-file` |
| `ag` | `-p`, `--path-to-ignore` |
| `sed`, `awk` | `-f`, `--file` |
| `file` | `-f`, `--files-from`, `-m`, `--magic-file` |
| `hexdump` | `-f`, `--format-file` |

`cat`, `head`, `tail`, `od`, `xxd`, `wc`, `strings`, `less` and `more` have none — `wc --files0-from=F` exists but only in the glued form, which already works.

## A per-command table, scored

Skip a flag's value when the flag is path-valued for that command, and when it is count-valued for that command *and* the value is digits. The digit test is what makes ag's optional-argument counts (`-A [LINES]`) safe to list.

| Corpus | Now | Patched |
| --- | --- | --- |
| 23 commands run against real files | 12 correct | **23 correct** |
| 3041 recorded reads replayed from `app.db` | — | **0 regressions** |

The 3041 are every `File Read` log row carrying a Bash command that joins to a `file_reads` row; the test is whether the recorded path is still offered as a candidate. None was dropped. In 75 of them a spurious numeric candidate went away — the `10` in `grep -n "def hsplit" -A 10 …`, the `200` in `head -c 200 …`.

## Nothing is wrong in the database yet

| Measure | Count |
| --- | --- |
| Bash commands in `logs` | 7010 |
| using a path-valued flag, separated | **0** |
| using a path-valued flag, glued | 0 |
| Bash `file_reads` rows whose path is all digits | 0 (of 648 distinct paths) |

This is the difference between this item and [[sedInPlaceLoggedAsRead]], which already has 30 wrong rows claiming 63k tokens. This one is a latent defect: real, reachable by an ordinary command, and so far never triggered. Fix it for the same reason the parser is cautious everywhere else — a wrong row here is silent, and [[telemetry]] has no way to notice one.

## What it does not cover

A bare pattern is still offered as a filename: `grep config src/app.py` yields `config` first, and a directory or file of that name in the working directory would win. No such row exists in `app.db` — of 648 distinct Bash paths, none is an extensionless bare name — and it is a separate question from this item, which is only about a flag's value.
