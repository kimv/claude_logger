---
type: decision
description: Why a skill Kim types as a slash command is logged from UserPromptSubmit rather than from the Skill tool, and why a slash command counts as a skill only when a SKILL.md for it is found on disk.
feature: hook
status: active
---

# A slash command is a skill only if one is on disk

A skill Claude Code runs reaches the log by two roads, and this note is about
the second. The model choosing a skill calls the `Skill` tool, which
`PreToolUse` sees. Kim typing `/greeting` produces no tool call at all: Claude Code expands the command
and hands the body straight to the model, so nothing the [[Hook]] was registered
for ever mentioned it, and the skill went unlogged.

The one event that does mention it is `UserPromptSubmit`, whose payload carries
`prompt` exactly as it was typed. So that event is now registered too, and
`logger/hook/skill_command.py` decides what a prompt means.

## Only a SKILL.md makes it a skill

`UserPromptSubmit` fires for every prompt, and a prompt opening with a slash is
as likely to be `/clear`, `/context` or `/model` as it is to be a skill. The
payload says nothing about which, and the built-in commands are neither listed
on disk nor stable between versions.

So the name is looked up, and a slash command counts as a skill only when a
`SKILL.md` for it is found in one of the three places Claude Code loads skills
from: the session's own `.claude/skills/`, the personal `~/.claude/skills/`, and
the plugin cache under `~/.claude/plugins/cache/`.

That is deliberately narrow, for the same reason `file_read.is_read_like_bash`
is — see [[What each event's message carries]]. A skill this misses is one line
absent from a log; a `/clear` logged as `Skill Triggered` is a line that lies.

**What it misses:** the skills built into the `claude` binary — `/code-review`,
`/loop`, `/design` and the rest. They ship inside a single compiled executable
and leave nothing on disk to find, so nothing distinguishes them from a
built-in command like `/context`. They are logged normally when the model
reaches for one through the `Skill` tool; only typing them goes unlogged.

## The project directory comes off the payload

The skills searched are the ones the session could actually invoke, so the
project root is read from the payload's `cwd` rather than from the hook script's
own location. A session running in a worktree has its own `.claude/skills/`, and
`CLAUDE_PROJECT_DIR` would name the checkout the hook was configured from —
which is the same confusion behind
[[Hook commands resolve the repo root themselves]].

## The name is logged as it was typed

`/i-have-adhd:i-have-adhd` logs `i-have-adhd:i-have-adhd`, the same rule the
tool call road follows in [[What each event's message carries]]. Only the lookup
takes the part after the last colon, because that is the directory the
`SKILL.md` sits in.

`UNKNOWN_SKILL_NAME` cannot appear on this road: a prompt that named no skill
never became a `Skill Triggered` line in the first place. It stays what
[[Unknown log values]] says it is — a `Skill` tool call carrying no `skill`
parameter.

## A third road, outside Claude Code

A skill this repo's own `SessionStart` hook loads goes through neither of
these, and is logged by that hook rather than by `claude_hook.py` at all —
[[A loaded skill is logged by the loader]].
