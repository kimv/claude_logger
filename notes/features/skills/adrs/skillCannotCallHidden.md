---
type: decision
description: Why `crud-todo` ships without `disable-model-invocation` — the flag hides a skill from Claude and blocks the Skill tool call even when another skill's instructions ask for it, so a hidden skill can only be typed by Kim.
feature: skills
status: active
audience: claude
---

# A skill cannot invoke a hidden skill

`disable-model-invocation: true` in a skill's frontmatter does two things, not
one. It keeps the skill's description out of Claude's context, so Claude cannot
see that the skill exists; and it blocks the `Skill` tool call itself, whatever
prompted the attempt. Instructions in another skill's body telling Claude to
call it are still Claude calling the tool, so they are blocked the same way, and
Claude is told not to reproduce the hidden skill's steps by hand instead.

Documented at <https://code.claude.com/docs/en/skills.md> under *Control who
invokes a skill* and *Restrict Claude's skill access*, checked 2026-08-30. The
mattpocock plugin bears it out: every skill it flags — `grill-me`,
`grill-with-docs`, `implement`, `teach` and a dozen more — is missing from the
available-skills listing, while its unflagged ones are all present.

## What follows

**`crud-todo` carries no such flag.** The flag is not what makes a slash command
— every skill is `/name`-invocable regardless — so setting it would have cost
the two things that were actually wanted, the `notes` skill routing a vault
write to it and the skill firing on its own when a task edits `notes/`, and
bought nothing.

**`/grill-with-docs` has to be typed by Kim.** It is flagged, so the
complex-create path in the `crud-todo` skill stops and asks rather than invoking
it. There is no middle
setting that would allow one caller and not another.

Part of [[skills]].
