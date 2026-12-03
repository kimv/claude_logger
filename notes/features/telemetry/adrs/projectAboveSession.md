---
type: decision
description: Where the panel's cyan `<project>` or `<project>/<worktree>` line above each session comes from — the `events.project` column the hook fills off the payload's `cwd` as a string operation — how the panel folds it, the first project seen and the main thread's newest worktree, why subagent rows are left out of that, when a subagent gets a grey `⌂ <worktree>` line of its own, and what a subagent's `cwd` was measured to hold.
feature: telemetry
status: active
---

# The project is drawn above each session

The panel stacks one tree per session ([[oneTreePerSession]]) and every session
on the machine writes the one database ([[hooksAreUserWide]]), so a frame spans
projects. A line above each tree says which one that session runs in, and a
grey line under a subagent names the worktree it has to itself:

```text
claude_harness/panel-search
session 0ccf/notes               3 files->2.0M Op/xhi   383.4k ctx
├─ 3f2a/Explore                  1 files->400.0k Ha/non  40.1k ctx
└─ c04d/builder                  2 files->30.0k So/hig   12.0k ctx
     ⌂ agent-ae817c5c6029dba2d
```

## The form is the directory's name, then the worktree's

`claude_harness` for an ordinary session, `claude_harness/panel-search` for one
inside `.claude/worktrees/`. `panel/project_name.py` splits the path on
`/.claude/worktrees/` and starts no process: a `git` call would slow the hook
down on every event. A worktree made anywhere else carries no marker, so it
reads as an ordinary project. A worktree inside another is named by the inner
one.

## It is stored, not derived

The hook writes the `project` column ([[dataTypes]]) and the panel reads it.
Nothing else in the database can say it: 23 of 39 sessions measured carried no
absolute path anywhere, and many of the paths there are point outside the
project. Globbing `~/.claude/projects/` is ruled out because the panel reads the
database and nothing else, and those folder names lose every `_`.

A payload with no `cwd` stores NULL, which the fold passes over, and a session
no row placed has no line at all.

## The project is the first one seen, the worktree the newest

A `cwd` follows Claude: it becomes the worktree's root on entering one and moves
again on a `cd`. `panel/claims.py` therefore settles the two halves apart:

- **The project** is the first any row of the session carries, so a session that
  `cd`s away keeps the one it started in. A session name is settled the other
  way ([[foldInPython]]), because a name is corrected and a project is not.
- **The worktree** is the one the main thread's newest row is in, so it appears
  on entering a worktree and goes on leaving it.
- **A newest row in another project adds no worktree.** The line would otherwise
  pair this project with a worktree of that one.
- **Subagent rows do not move the worktree**, so a subagent in one does not
  rename its session.

## The line is the whole width of the frame

It is cut to the pane and to nothing narrower. A name trailing the session label
would be cut at `NAME_LIMIT`, 20 characters. Where a pane is too short for the
session under it, the line goes too.

## It is cyan, a colour no other line wears

In the session's green, a project read as one more session line, and a
`<project>/<worktree>` was easy to take for a session's `<id>/<name>`. Cyan, 14
in `panel/ansi.py`, is the theme's bright cyan, so it follows the theme the way
the session's green and the red `??` do.

## A subagent's own worktree

Drawn directly under that agent, inside the tree's guides and above its skills,
when its newest worktree is not where the main thread now is. It is a line of
its own for the same reason as above. An agent outside any worktree gets none,
and an agent that shared the session's worktree gets one once the session has
left it. `⌂` is one cell wide, and `^` stands in where it cannot be encoded.

**A subagent's `cwd` is its own worktree only when it was spawned with
`isolation: "worktree"`.** Checked on Claude Code 2.1.334 on 2026-12-02:

- A headless session in a throwaway repo spawned one such agent, with every hook
  payload captured. `SubagentStart`, its `PreToolUse` and `PostToolUse` and
  `SubagentStop` all carried `<repo>/.claude/worktrees/agent-<id>` as `cwd`,
  while the main thread's, before and after, carried `<repo>`.
- None of the 135 subagent transcripts on this machine was such an agent. Each
  one carries a single `cwd`, the one its session was in when it started.
- A subagent told to work in a worktree by path stays in its session's `cwd`,
  since a `cd` does not outlast the call it is in, so it gets no line.

## Related
- [[projectLineCriteria]] — the numbered scenarios, and the test in `panel/` proving each
- [[versionInFileName]] — why the column took the schema to version 3 and `panel-v3.db`

Part of [[telemetry]].
