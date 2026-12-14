# claude-panel

A live terminal panel for Claude Code. It draws every running session as a
tree of its agents: who spawned whom, how full each agent's context is, and
what its file reads cost in tokens.

```
session 23% ↻Sun 14:00 · week 41% ↻Thu 09:00 · Fable null
claude_harness/panel-search
0ccf/notes compacted 2×          3 files->2.0M Op/xhi        383.4k ctx
  notes
├─ 3f2a/Explore compacted 1×     1 files->400.0k Ha/non       40.1k ctx
│    ⌂ agent-ae817c5c6029dba2d
│  └─ 9b71/helper                1 files->87.5k So/low          9.9k ctx
└─ c04d ?/runner                 2 files->30.0k ??/hig           null ctx
     todo, notes

4 agents · 7 files · 517.5k+ So · 2.0M Op · 01Sep26-10:49
```

Everything it records stays on your machine, and the panel sends nothing
itself. Once a minute it has Claude Code ask for [the model
week](#the-model-week).

## Install

You need macOS or Linux, `python3` 3.9 or later on the `PATH`, and a Claude
Code that has the `/plugin` command. It is not tested on Windows.

In a Claude Code session:

```
/plugin marketplace add kimv/claude_logger
/plugin install claude-panel@claude-panel
/claude-panel:setup
```

If the install ends with `Run /reload-plugins to activate`, run that before
the third command.

Then, in a second terminal:

```
claude-panel
```

The panel draws every session that wrote something in the last minute, so
send a message in a session and its tree appears. `Ctrl+C` stops the panel.

### What the setup changes

`/claude-panel:setup` does the two things a plugin cannot do for itself, and
reports each:

- It registers a status line command in `~/.claude/settings.json`, which
  feeds the panel's top row. What the file held is copied to
  `~/.claude-panel/backups/` first.
- If you already have a status line, it asks before touching it. `keep` goes
  on showing yours, `skip` leaves your settings alone and the top row empty.
- It links `claude-panel` in `~/.local/bin` when that directory is on your
  `PATH`. Otherwise start the panel with `python3 ~/.claude-panel/panel.py`.

## Use

```
claude-panel                          every session of the last minute
claude-panel <session id>             one session
claude-panel --search                 pick one off a list, all its agents drawn
claude-panel --window 5 --interval 2  minutes back, seconds between polls
claude-panel --hyperlink never        no links and no pages written
```

| On the panel | Means |
| --- | --- |
| `claude_harness/panel-search` | the project the session started in, and the git worktree it is in now |
| `⌂ agent-ae81…` | the agent above is in a worktree of its own |
| `3 files->2.0M Op/xhi` | 3 files read, about 2.0M tokens, run on Opus at effort `xhigh` |
| `383.4k ctx` | how full that agent's context is, as Claude Code measured it |
| a red `?` after an id | the agent's parent could not be worked out |
| `null` | nothing measured it. Never shown as a zero |
| `517.5k+` | at least this much: some reads could not be measured |

A session with more than five agents shows the five that cost the most.
`--search` lists the last 20 sessions, each with its context, compactions and
number of subagents. `Enter` lists older ones, and the one you pick is drawn
with every agent. If the pane is too short for them, scroll with the arrow
keys, PgUp, PgDn, Home and End, or the mouse wheel. The footer stays at the
bottom.

Click a session's `ctx` figure and the pane shows that session's subagents
instead, counted by model and effort, with the context of each group drawn
as a box plot: whiskers out to the smallest and largest, the box from the
lower to the upper quartile, and the median marked inside it. Click a
group's row to list its subagents, largest context first, each id linked to
its page; the list scrolls like the panel, and `← back to the stats` on its
first line returns. Click `← back to the panel` on the first line to return.
While the panel runs, hold Shift to select text with the mouse.

Every id is a link. Cmd+click it, or Ctrl+click in some terminals, and a
local page opens that lists every file that agent read and what each cost.

## What is stored and what is sent

**Stored**, in `~/.claude-panel/`:

| What | Where |
| --- | --- |
| Session ids and agent ids, which agent spawned which, and when | `db/`, `lineage/` |
| Session names: the title Claude Code gave the session, which can summarise what you asked | `db/` |
| Agent names and agent types, the model and effort each ran at | `db/`, `lineage/` |
| The short task description Claude gave each subagent it started, which can summarise what you asked | `db/`, `lineage/` |
| The names of the skills used | `db/` |
| The name of the directory each event ran in, and of the worktree when it is one under `.claude/worktrees/` | `db/` |
| The path of every file read through Read, Grep, Glob or a shell command such as `cat`, with how many characters came back and which lines | `db/` |
| Context sizes and compaction counts, as numbers | `db/` |
| Your subscription's usage percentages and reset times | `db/` |
| A page per session that lists the above, written while the panel draws it | `db/session-<id>.html` |
| Copies of your `settings.json` from before the setup changed it, and the status line you had. Both can hold keys, and only your account can read them | `backups/`, `previous_status_line.json` |

**Never stored**: your prompts, Claude's answers, the contents of any file,
the shell commands that ran, or what a tool printed.

The panel makes that folder, and each folder in it, with mode `700`: only
your account can open it. A folder that was already there keeps the
permissions it had. To close one that other accounts can open:

```
chmod 700 ~/.claude-panel
```

**Read but not stored**: to get the figures above, the hooks are handed each
event by Claude Code, read the end of the session's transcript, and count the
characters of a file when a call returned nothing to count.

**Sent**: nothing by the panel. Once a minute it has Claude Code ask
Anthropic for [the model week](#the-model-week).

Rows are never deleted. To start over, stop the panel and delete
`~/.claude-panel/db/`.

## The model week

The top row's third slot, `Fable`, is how much of the week's limit for that
model is used. Claude Code does not hand that figure to a status line, so the
panel asks Claude Code for it, the way the `/usage` screen does:

- at most once a minute, after a status line update, it starts
  `claude -p --safe-mode` with no prompt and sends it the `get_usage` request
  that `/usage` sends
- Claude Code asks Anthropic, at `https://api.anthropic.com/api/oauth/usage`,
  with its own login. It answers from a copy under a minute old without
  asking again
- no prompt is sent, so no model is called

The same answer carries the session and the week. The panel stores them
beside the status line's figures, so a limit reset by hand shows within a
minute rather than at its next reset.

The panel never opens Claude Code's credentials file and sends nothing
itself. `--safe-mode` keeps the panel's own hooks out of that run, and it
leaves no transcript.

Neither the request nor the endpoint is documented, so either can change or
stop answering. The slot then shows `null`, as it does without a
subscription or without `claude` on the `PATH`, and `session` and `week` show
the status line's figures alone.

On macOS Claude Code reads its login from the Keychain itself, so the slot
should fill there too. That has not been tried.

## Update

```
/plugin marketplace update claude-panel
```

Then run `/plugin`, open the **Installed** tab, choose `claude-panel` and
**Update now**. From a terminal, `claude plugin update
claude-panel@claude-panel` does the same. After that:

1. Run `/reload-plugins` in every session that was already running.
2. Restart the panel.

An update that changes what is stored starts a database of its own, such as
`db/panel-v4.db`, and leaves the earlier one as it was. A yellow line on the
panel then says which of the two steps is still missing. The earlier file
can be deleted once no session writes to it.

## Uninstall

```
/claude-panel:setup remove
/plugin uninstall claude-panel@claude-panel
/plugin marketplace remove claude-panel
```

Run them in that order: the first needs the plugin. It puts your status line
back as it was and removes the `claude-panel` link. Your data stays until
you delete it:

```
rm -r ~/.claude-panel
```

## Work on it

The code is plain Python with no dependencies, in `panel/`. Tests sit next to
the code they cover:

```
python3 -m pytest panel -q
```

A checkout that has a `panel/db` directory keeps its data there instead of
in `~/.claude-panel/`, and is started with `python3 panel/panel.py`.

The project is driven by the notes in `notes/`, which hold the docs, the
decisions and the todo lists. Start with the
[project overview](notes/projectOverview.md) and the
[vault guide](notes/notesManagement/vaultGuide.md). In Claude Code:

- [/notes](.claude/skills/notes/SKILL.md) reads the notes
- [/todo](.claude/skills/todo/SKILL.md) works on a todo item
- [/orchestrator](.claude/skills/orchestrator/SKILL.md) works on several at
  once, one agent each
- [/crud-todo](.claude/skills/crud-todo/SKILL.md) changes the todo items
- [/worktree](.claude/skills/worktree/SKILL.md) checks the notes when a
  branch is merged back

## Licence

[MIT](LICENSE)
