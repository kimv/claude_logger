---
type: todo
description: What a `sed -i` writes into `logs` and `file_reads`, how far the whole-file token estimate sits from what the call put in the context, how many such rows the live database already holds, the GNU and BSD in-place flag surface measured against real sed, and a predicate scored 32 of 32 against it.
feature: architecture
status: open
kind: bug
---

# Sed in place logged as read

Refines the third item under [[codeReviewReport#2. The bash read heuristic logs writes as reads]], which reasoned it from the source. It has been run against the real `bash_read` and `file_read` modules, against GNU sed 4.9, and against the live `logger/logs_output/app.db`. The finding holds and understates it: the estimate is taken from the file **after** the call rewrote it, so the number is not merely the wrong kind of number, it is a measurement of the write.

## Two rows, both wrong, run

`sed -i 's/alpha/beta/' config.yaml` against a 40-line file, through `file_read.resolve_read` and `file_read.measure`:

```
tokens     : ['sed', '-i', 's/alpha/beta/', 'config.yaml']
read-like  : True                       -> claude_hook writes a `File Read` logs row
file_path  : config.yaml
read_range : NULL (whole file)
sonnet/opus: 50 / 68  estimate_of: None -> a file estimate, not an output one
bytes      : 240 -> 200
```

Two rows, not one. `claude_hook._resolve_read_event` sees a read-like word and writes the `logs` row whose event is the literal `File Read`; `claude_hook:538` then calls `file_read.record`, which writes the `file_reads` row above. Both say a whole file was read.

`window` returns None because `_SED_RANGE` only matches a `1,50p` print script, so the row claims the *whole* file rather than a window — the widest claim available.

## The estimate measures the write

`file_read` runs from `PostToolUse`, so `estimate_tokens` opens the file the call has already replaced. Same 40-line original each time, sonnet estimates:

| Command | Before | Row says | Actually in context |
| --- | --- | --- | --- |
| `sed -i 's/alpha/beta/'` | 60 | 50 | 7 |
| `sed -i '/alpha/d'` | 60 | **0** | 7 |
| `sed -i 's/^/x/;p'` | 60 | 140 | 7 |
| `sed -i 's/alpha/<400 chars>/'` | 60 | **4010** | 7 |
| `sed -n '1,5p'` (a real read) | 60 | 60 | 16 |

The last column is `estimate_output` over the call's own `tool_response`, which is what a `sed -i` actually costs: it prints nothing, so the 7 is the empty response's envelope. The row can therefore be an order of magnitude high, or zero for a call that emptied the file — and zero is the worse one, because [[outputMeasuredWhenNoFile]] taught readers that a real zero means "measured as nothing".

## In the live database

`app.db` holds 6167 `file_reads` rows, 5700 of them Bash. Matching `logs` messages against an in-place sed and joining to the `file_reads` row written by the same hook invocation, within 200ms on the same session and agent:

```
in-place sed log lines                               : 35
joined to a file_reads row                           : 32
   the row said whole file                           : 30
   the row named a range (a real read elsewhere on the line) : 2
sonnet tokens attributed to a call that read nothing : 63093
```

63k against a Bash total of 11.0M is 0.6%, so this is not what makes [[telemetry]]'s totals wrong. What it costs is the direction: the largest single row in that set is 10889 tokens for `logger/session_panel_format.py`, and the call it belongs to edited that file.

## The flag surface, measured

GNU sed 4.9 documents `-i[SUFFIX], --in-place[=SUFFIX]`, and the suffix being optional and glued on is what makes this harder than testing for `-i`. Run against real sed, one flag at a time, checking whether the file changed:

| Rewrites the file | Does not |
| --- | --- |
| `-i` `-i.bak` `-i*.orig` | `-n` `-E` `-r` `-s` `-z` `-u` |
| `-in` `-ie` (suffix `n`, suffix `e`) | `-ei` `-li` `-fi` (the `i` is `-e`/`-l`/`-f`'s argument) |
| `-ni` `-ri` `-si` `-zi` (bundled) | `--posix` `--separate` `--silent` `--sandbox` `--debug` |
| `--in-place` `--in-place=.bk` | `--` (end of options) |
| `--i` `--in-p` (GNU abbreviates long options) | |

The rule the table encodes: in a short bundle, scan left to right and stop at the first of `e`, `f`, `i`, `l`, since each takes the rest of the bundle as its argument. It is in-place only when that stopping letter is `i`. `-ni` empties the file, because `-n` suppresses the output that `-i` then writes.

**BSD is a different shape and is not covered by the above.** `man 1 sed` on FreeBSD gives `[-i extension]` with the extension mandatory and separate, so macOS spells this `sed -i '' 's/a/b/' file`. GNU rejects that form outright — it reads `''` as the script — but the row is written either way, and on a BSD box `sed -i bak 's/a/b/' f` would offer `bak` as a filename candidate. Whether to cover it is a decision, not an oversight: this box runs GNU only, so the BSD half cannot be tested here.

**`awk` has the same hole and it is not reproducible here.** gawk's `inplace` extension emulates `sed -i` as `gawk -i inplace`, and `awk` is in `READ_LIKE_COMMANDS`. This box ships mawk 1.3.4, which rejects `-i inplace`, so nothing about the awk case was measured. It is named so it is not mistaken for covered.

## A predicate, scored

```python
_TAKES_ARGUMENT = "efl"
_END_OF_OPTIONS = "--"

def _is_in_place(token):
    """Whether one token is sed's in-place flag, bundled or long."""
    if token.startswith("--"):
        return "--in-place".startswith(token.split("=")[0])
    if not token.startswith("-"):
        return False
    for letter in token[1:]:
        if letter == "i":
            return True
        if letter in _TAKES_ARGUMENT:
            return False
    return False
```

Applied to `own_tokens(index)` — the flags already belong to the right word, which is why the split [[codeReviewReport]] calls a strength pays here — and scanning with `itertools.takewhile(lambda t: t != _END_OF_OPTIONS, span)`, it agrees with real sed on **32 of 32** flags in the table above.

Two corrections it needed, both found by running it rather than reading it:

- **Bare `--` must stop the scan, not be skipped.** `"--in-place".startswith("--")` is True, so `--` alone reads as in-place. Skipping it is not enough either: after `--`, `sed -- -i 's/a/b/' f` treats `-i` as the script and does not rewrite.
- **`--i` and `--in-p` are real.** GNU accepts any unambiguous abbreviation, and `in-place` is the only long option starting with `i`, so a test for the literal `--in-place` misses both. `startswith` on the prefix covers them.

## Options

The two knobs are separate and should agree, or the `logs` row and the `file_reads` row will say different things about the same call.

1. **Disqualify the word, both knobs.** An in-place `sed` is not a read-like word, so `is_read_like` goes False for it and `candidates()` yields nothing from it. No `File Read` row, no `file_reads` row. This is what `bash_read.py`'s own docstring already legislates for — "mislabelling a write as a read would be worse than missing a read this cannot see" — and the docstring is the argument for it.
2. **Disqualify it in `_bash_read` only.** `file_path` goes NULL, and the existing [[outputMeasuredWhenNoFile]] fallback costs the row off the empty response: 7 tokens, `estimate_of` = output. Smaller change, reuses machinery, and the number becomes true — but the `logs` row still narrates a `File Read` that was a write, which is the half a person reads.
3. **Keep both rows and name the rewrite in `read_range`.** Rejected as written: that column holds the window a call asked for, and [[partialReadsNamedNotDeducted]] is the decision that it names rather than deducts. A direction is not a window, and putting one there costs the column its meaning.

**Option 1 is not expressible until the sibling quick-win lands.** `is_read_like` is `any(...)` over every token in the line, so it has no word to disqualify — it answers for the whole command at once. Disqualification has to be per-word, because `sed -i x f && cat g` must still log the `cat`. Fixing the sibling item so the question is asked of one word at a time is what makes option 1 writable; option 2 needs none of that, since `candidates()` is already per-word.
