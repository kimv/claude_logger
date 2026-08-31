---
name: todo
description: Work one or more open TODO items from a feature's TODO file in their own git worktree, implementing, spiking or planning them, then hand the branch back unmerged. Use when Kim runs /todo <feature> <item(s)>, asks to pick up a backlog item, or names open work for a feature such as hook, logger, testing or guardrail.
---

# todo

`/todo <feature> <todo item(s)>`. Kim invokes this; nothing here fires on its own.
First argument is a feature slug under `notes/features/`, or `root` for
`notes/TODO.md`; the rest is a phrase matching item(s) in that feature's TODO file.

Five phases, in order. **Phase 1 reads nothing about the work** — no `notes/`, no
`vault.py`, no grep, no source file; only what the worktree cannot be created
without, which is the `worktree` skill's own text and the git checks its Start runs.
The name that worktree needs comes out of Kim's words alone. The ordering is
Kim's rule, not an accident — `notes/features/skills/adrs/worktreeBeforeLookup.md`.

## 1. Enter, before any read

1. **Already in a worktree?** `git rev-parse --show-toplevel` — a path under
   `.claude/worktrees/` means yes. First, because `EnterWorktree` refuses to create
   one from inside a worktree, and so does every
   `git -C /home/kim/dev/claude_harness ...` in step 4, refused before it runs.
   - Same piece of work → stay. Read
     `git config branch.$(git branch --show-current).parentBranch` for `$PARENT`;
     empty means Start never ran here, so ask Kim which branch this merges into and
     write it back under that key — never assume `master`, per the `worktree`
     skill's parent-branch rule. Say so in one line, go to phase 2.
   - Anything else → stop. Name the worktree, its branch and its parent, and ask
     whether to run the item here or finish that work first. Never `ExitWorktree`
     out — that is Kim's work in progress.

2. **Slug, from the argument text only.** Lowercase; drop a leading `spike:`, any
   `[tag]`, filler (`the a an of to for in and up is can i get when`) and any word
   repeating the feature slug or its stem; keep the feature slug plus the two or
   three words carrying the item's meaning — not necessarily the first ones.
   Non-alphanumerics become hyphens.

   | Kim typed | `name` |
   | --- | --- |
   | `/todo hook Split up the hook script` | `hook-split-script` |
   | `/todo logger Log permission denied` | `logger-permission-denied` |
   | `/todo telemetry Spike: can I get context size when a turn is finished` | `telemetry-context-size` |
   | `/todo first item in logger Session logger` | `logger-session` |
   | `/todo all the items in # the session panel` | `session-panel` |

   **The feature slug is not always the first word.** Kim can write the item
   around it — `first item in logger Session logger` names the feature in the
   middle. Whichever word the phrasing marks as the feature is the feature; the
   rest is item text, a position (`first item`, `the last one`) and a section
   name included, and neither of those survives into the slug. Do not
   `ls notes/features/` to settle it — that is the read this ordering exists to
   stop, and phase 2 catches a wrong guess anyway.

   **A `#` marks a section, and a section is not a feature.** `# the session
   panel` names a heading inside some TODO file, and the feature owning that
   file can be absent from the invocation entirely — `session-panel`
   turns out to be `logger`'s `# Session panel`. So do not
   force a feature out of the words: when nothing marks one, build the slug
   from the section words alone and let phase 2 find the file. Kim's wording of
   a section is approximate — it is a handle, not a quotation — so match on its
   content words, not on the whole string.

3. **Too vague to name → ask, and create nothing.** Bare `/todo`, a feature and
   nothing else (`/todo logger`), or fewer than two content words surviving
   (`/todo hook fix`). Asking is not reading, so it is free here; never run
   `vault.py` to work out what Kim meant, which is the read this ordering exists to
   stop. One exception — Kim asks to see the options: print
   `vault.py todo --feature <slug> --open` from the main checkout, create nothing,
   wait for the pick; that read is Kim's, not yours. Anything leaving two content
   words standing gets a worktree immediately, never a "is this slug ok?" question.

4. **Load the `worktree` skill** — `Skill` tool, `skill: worktree` — and run its
   Start steps 1 to 5 with `name` = the slug; its step 6 is phases 2 to 5 here. It
   owns the parent-branch rule and the `WRONG BASE` fix this remoteless repo needs.
   Two things to settle on the way:
   - **Name taken?** `git worktree list` and `git branch --list 'worktree-<name>'`.
     This skill removes no worktree and Finish keeps every branch, so a hit is almost
     always this item's own earlier, unfinished run: re-enter it (`EnterWorktree`
     with `path: .claude/worktrees/<name>`) and go straight to phase 2, or take
     `<name>-2` if it is different work. Never remove one.
   - **Start step 2's dirty-checkout question, narrowed before you ask it.**
     Untracked (`??`) only — a worktree is built from a commit, so those files could
     not follow the branch anyway: name them in one line and carry on, no question.
     Except an untracked path under `notes/features/<feature>/` (`<feature>` is Kim's
     first argument, not the worktree name), which **is** the work you were sent to
     do and will not be in the worktree: stop and ask. Tracked modifications: print
     them and ask, per Start step 2. Never stash.

## 2. Locate the item

1. **Load the `notes` skill** — `Skill` tool, `skill: notes`. Always, even when the
   item looks like pure code; every vault read and write below happens under it. Not
   before now: in phase 1 it invites a `vault.py map` before the worktree exists.

2. **Query this worktree's own copy**, so the `notes/` you match is the one this
   branch edits — gotcha 2 for `$WT`:

   ```bash
   WT=$(git rev-parse --show-toplevel)
   ls "$WT/notes/features/"                                              # the real slugs
   python3 "$WT/.claude/skills/notes/vault.py" todo --feature <slug> --open
   ```

   | Matches Kim's phrase | Do |
   | --- | --- |
   | Kim named a line (`<feature>TODO.md:<n>`) | take it as given, step 3 — an item too terse to quote has no other handle |
   | Kim named a section (`# note names update`) | find the file first, below, then step 3 with every item under that heading |
   | exactly 1 | pin it down, step 3 |
   | 2 or more | print them and ask which. Never take the first |
   | 0, items printed | re-run without `--open`, then `vault.py find "<phrase>"`. Still nothing → ask, offering the closest two |
   | `0 item(s)` | wrong slug, or the feature has nothing open — the `ls` above is the only thing that tells them apart. Ask |

   **Kim named a section and no feature.** `--feature` needs a slug you do not
   have, so read the headings across every TODO file instead and match on the
   section's content words — Kim's wording is approximate, so `# the session
   panel` is what finds `# Session panel`:

   ```bash
   grep -rn '^#' "$WT/notes/features/"*/*TODO.md "$WT/notes/TODO.md" | grep -i '<word>'
   ```

   One hit is the feature and the file, and the invocation is **every open item
   under that heading** — phase 4's one-worktree-one-commit rule already covers
   a section's worth of items. Two or more hits, or none: print what you found
   and ask, exactly as the table's own rows say.

3. **Pin the item to `<file>:<line>`** and quote the real line back to Kim before working:

   ```bash
   grep -n '^- \[' "$WT/notes/features/<slug>/<slugCamelCased>TODO.md"   # root → notes/TODO.md
   ```

   `vault.py todo` renders a wikilink as `-> <path>`, so **its output is not the
   file's text** — phase 5 moves this grep line, not the printed one. Item text is
   not unique across TODO files and one item is an empty `- [ ] [feat]`, so the line
   number is the only stable handle.

4. **Never invent an item.** Several are a single word and one has no text at all.
   If what you matched does not say what to do, ask rather than filling it in.

5. **Wrong feature after all** — say so and ask Kim before undoing anything.
   `ExitWorktree` is a no-op on a worktree this session did not create and refuses
   while anything is uncommitted; whether the branch goes is Kim's call.

## 3. Pick the mode

**Open the note the item links to first** — a TODO line is a title, and the signal is
usually in the note whose path `vault.py todo` printed after `->`; no `->` means the
line is all there is. First row matching the item and that note wins; a mode Kim
named in the invocation beats the table. Say which row decided it, in one line.

| Signal | Mode | Deliverable |
| --- | --- | --- |
| Tagged `[manual-test]`, `[automated-test]` or `[manual-and-automated-test]` — implemented already, awaiting confirmation | **verify** | run it, report pass or fail. No re-implementation; a pass ticks the line in place (`- [x]`, wording and tag untouched), a fail leaves it open |
| Opens `spike:`/`Spike:`, or asks whether something is possible | **spike** | a note under `notes/features/<feature>/todos/`, `type: todo` — what you tried, what the answer is, what it cost. Throwaway code stays on the branch and stays unwired |
| Asks to decide, standardise, research or "come up with a plan" — or nobody can name the first file to edit, because the answer is a choice | **plan** | an ADR under `adrs/` once it is settled, `todos/` while it is still Kim's call, given-when-then under `acceptanceCriteria/` when the answer is behaviour. No production code |
| Anything else — you can name the files to change | **implement** | the change, its tests, and the item moved to `## To test` in phase 5 |

**`verify` keys on the tag, never on the section heading.** A `[feat]` item filed
under `## To test` is misfiled, and verifying it would confirm work nobody built —
`notes/features/skills/adrs/worktreeBeforeLookup.md`.

- **The section is not a signal, the tag is.** A `[feat]`/`[bug]`/`[chore]` item
  sitting in a `## To test` section is misfiled, not done — `architectureTODO.md`
  has three. Say so in the hand-off and read on down the table.
- An item can name two modes in order (`spike: … Then come up with a plan.`). Do
  both, in that order, in this one worktree.
- Cannot tell within a few seconds → **plan**. Cheapest deliverable to throw away,
  and Kim flips it to implement in one reply.

## 4. Work

1. **Several items in one invocation → one worktree, one branch, one commit.** The
   invocation is the piece of work Kim named and the branch is already that unit —
   `notes/features/skills/adrs/oneWorktreeOneCommit.md`. Items that do not belong
   in one commit are two invocations: do the first, name the rest, say each needs its
   own `/todo`.
2. **Read the branch the item points at.** The `answers in:` line beside the section
   often names notes outside the feature you are in. Reading rules are
   `notes/notesManagement/notesStandards.md` → Reading rules.
3. **Every vault write goes through the `notes` skill's "Write a note — 3 steps".** A
   new note gets its glossed link in the feature entry note in the same change, or
   nothing reaches it — `notesStandards.md` → Every note is linked from somewhere,
   and → Writing rules for the gloss.
4. **Tests**, per `notes/projectOverview.md` → Test it. Subshells, so the cwd does
   not follow you into phase 5:

   ```bash
   (cd "$WT/logger"       && python3 -m pytest)   # 219 tests, seconds
   (cd "$WT/vault_doctor" && python3 -m pytest)
   ```

   **Not `tests/` here** — twelve real Claude sessions at real token cost, two of
   which check out a branch and commit for real, so it needs a worktree released the
   moment the run ends (`notes/features/testing/adrs/testsInReleasedWorktree.md`)
   and phase 5 leaves this one standing. Say in the hand-off that it went unrun.

## 5. Hand off

1. **implement — move the line**, byte-for-byte, out of whatever section it sits in
   (`## Features`, `## Bugs`, `## Cleanup`, `## TODO now`) into `## To test` in the
   same file. **A nested item is the exception: it is ticked where it stands.**
   An item indented under another `- [ ]` line — everything under
   `[[codeReviewReport]]` in `architectureTODO.md` — stays at its own indent, in
   its own place, and the only edit is `- [ ]` to `- [x]`. Wording and tag are
   untouched, so a finished `[bug]` stays `[bug]`. Its parent line is what says
   which finding it belongs to and where the reproduction is written down;
   lifting it out flattens it to depth 0, strands it from that parent, and
   leaves the parent reading as unstarted while several of its children are
   done. Everything from here to the end of this step is about a top-level item. The one edit allowed is the tag: `[feat]`/`[bug]`/`[chore]` becomes
   `[manual-test]`, `[automated-test]` or `[manual-and-automated-test]` by how it
   will be verified. If the file has no `## To test`, create it above the section
   the item came from, with an `Answers live in:` line under the heading. Some
   files carry two top-level `#` sections, and then the `## To test` under the
   first is the file's only one: an item from the second section still moves
   there — a second heading of that name would make `todo --section "to test"`
   match two — and its routing goes on that existing `Answers live in:` line.
   From `## Bugs` with a `todos/` note
   documenting that bug, that note goes in the same change — never an
   `acceptanceCriteria/` note, whose regression scenario outlives the bug.
   `notes/notesManagement/notesStandards.md` → Writing rules, → Every TODO item is
   tagged, → Scenarios.

   **A source section the move empties goes with it.** Taking every item out of
   a section leaves a heading standing over nothing, which
   `todo` still prints as a section. Delete the heading and its
   `Answers live in:` line, carrying any link on that line that is still worth
   keeping onto the `## To test` line first. A section that keeps even one item
   stays exactly as it was.
2. **spike and plan — the item stays open and its wording is untouched.** The new
   note's glossed link goes on that section's `Answers live in:` line, the line that
   is free to change — `notesStandards.md` → A TODO section says where its answers
   live, and the `worktree` skill's Finish step 8. **verify** — the checkbox, nothing else.
3. **Commit.** Run `check` *before* you reach for git, not after the refusal:

   ```bash
   python3 "$WT/.claude/skills/notes/vault.py" check
   ```

   The commit waits on `vault_doctor/check_notes_integrity.py` and a second refusal
   in a row stops the session — `notes/features/guardrail/guardrail.md`. The three
   ways this skill trips it are a new note under `todos/` or `adrs/` with no
   frontmatter, a wikilink to something you renamed or deleted, and a TODO item whose
   tag is not on the list — `notesStandards.md` → Check your work. Commit as often
   as suits, imperative subject; Finish squashes the branch anyway.
   `git status --short` must end empty.

   **`vault.py check` passing does not mean the commit will be allowed.** The
   guardrail hook resolves the project through `CLAUDE_PROJECT_DIR`, so it runs
   the integrity check over the **main checkout's** `notes/`, while `vault.py`
   above lints this worktree's. A stray file in Kim's main checkout — a 0-byte
   note, a name that collides with a real one — refuses every worktree's commit
   and says nothing about your work. So run the guardrail's own check too, from
   the worktree, before the first commit:

   ```bash
   python3 "$WT/vault_doctor/check_notes_integrity.py"     # this tree
   python3 /home/kim/dev/claude_harness/vault_doctor/check_notes_integrity.py
   ```

   A failure naming a path this worktree does not have is the main checkout's.
   **Do not fix it silently and do not retry the commit** — the retry is the
   second refusal that stops the session. Name the file, say it is not yours,
   and ask Kim before removing anything from their live editing surface.
4. **Stop there.** Do not rebase, do not merge, do not `ExitWorktree`, do not touch
   the parent branch. Finish is Kim-invoked, in the `worktree` skill —
   `notes/features/skills/adrs/worktreeBeforeLookup.md`.
5. **Report, next action first, five lines**: how it lands (the `worktree` skill's
   Finish, into `$PARENT`), worktree path and branch, the mode per item and why, the
   deliverable paths and where each item now sits, what is left for Kim — `tests/`
   unrun included.

## Gotchas

1. **A feature's TODO file is `<slug>TODO.md`** — the folder is already camelCase,
   so `agentIds` → `agentIdsTODO.md`, `hook` → `hookTODO.md`. `root` is
   `notes/TODO.md` and has no feature folder: a spike or plan note for a root item
   goes under the feature that owns the answer, which its section's
   `Answers live in:` line names. Ask Kim if none does.
2. **Absolute paths, quoted** — vault filenames hold spaces, bash cwd persists
   between calls, and `vault.py` resolves the vault from its own location, so the
   main checkout's copy would lint the wrong tree. `$WT` above is this worktree's
   root, printed by Start step 5; shell variables do **not** survive between Bash
   calls, so substitute the real path or re-derive `$WT` in the same command.
3. **`.claude/worktrees/` accumulates** — this skill adds one per invocation and
   removes none. If `git worktree list` has grown, say so once in the hand-off;
   pruning is Kim's.

## Keep this skill honest

If a step here was ambiguous, wrong, or silent on what actually happened — a slug you
had to guess at, an item phrase that matched nothing, a mode the table does not cover
— propose a fix to this file in the same reply. Say what was unclear and what you changed.
