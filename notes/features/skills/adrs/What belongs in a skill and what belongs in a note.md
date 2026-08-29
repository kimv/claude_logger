---
type: decision
description: Why no content should move between `.claude/skills/` and the vault, and which three duplications between them are deliberate.
feature: skills
status: active
audience: claude
---

# What belongs in a skill and what belongs in a note

Settled while auditing the vault against `.claude/skills/` for the two Cleanup
items about moving content between them. The short answer is that **nothing
should move**, and the reason is worth writing down because the question
recurs every time a rule turns out to be written in two places.

## The split

A **note** states what is true about this project and why. A **skill** states
what to do, and only loads when its trigger fires. They are not two places to
put the same content; they answer different questions.

So the test is not "is this duplicated" but "would a reader with only one of
them get this wrong":

- A rule Claude must obey *before* it thinks to open a note has to be in the
  skill. The vault's own history says so: the rule about never deleting a
  tracked item sat in [[Vault guide]], a page the notes skill tells Claude not
  to read, then in a command Claude had to remember to run, and was only ever
  obeyed once something ran it without being asked. A rule aimed at Claude has
  to sit where Claude actually reads, and be enforced by something Claude does
  not have to invoke — which is what the [[Guardrail]] is for now.
- The reasoning behind that rule belongs in a note, because a skill that
  explains itself at length is a skill nobody finishes reading.
- Anything a skill restates from a note must say which note is authoritative,
  so drift is resolvable rather than a standoff.

## Duplication that is correct

Three rules appear in both places on purpose. Each is load-bearing in the skill
and explained in the vault:

| Rule | Skill | Note |
| --- | --- | --- |
| Read only what the task needs | `notes` skill | [[Notes standards]] → Reading rules |
| Run `vault.py check` after a vault edit | `notes`, `worktree` | [[Notes standards]] → Check your work |
| Move a finished item to **To test** byte-for-byte | `notes`, `worktree` | [[Notes standards]] → Writing rules |

## Duplication that had already drifted

The audit found the restatement failing exactly where it was unglossed. The
`worktree` skill's merge-back step said "never delete a TODO item or a note"
flat, while the `notes` skill had since gained an exception for the note behind
a finished bug. Two skills, opposite instructions, and neither named a note as
the authority. Fixed by pointing that step at [[Notes standards]].

That rule has since been retired along with the hooks that enforced it — see
[[Guardrail]] for what the feature does now — but the finding stands on its
own, and it is the failure mode to watch for: a skill restating a rule without
naming its source ages into a contradiction silently, because nothing checks
it.

Part of [[Skills]].
