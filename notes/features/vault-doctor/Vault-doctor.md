---
type: feature
description: Planned checks that would go beyond what `vault.py check` already catches — stale notes, comments duplicating notes, files that drift off standard. Nothing is built yet.
feature: vault-doctor
status: open
---

# Vault doctor

Scripts and docs that keep the vault honest beyond what
`vault.py check` already catches. Nothing is built yet.

`check` verifies structure — frontmatter, links, filenames, feature scaffolding.
What it does not do is judge *content*: whether a note has gone stale, whether a
code comment restates a note instead of linking to it, whether a file that
nobody references is still worth keeping. Those are the checks collected here.

Distinct from [[Architecture]], which owns the shape the vault is supposed to
have; this feature owns the tooling that reports where reality has drifted from
it. Conventions themselves stay in [[Notes standards]], and a drift report is a
suggestion rather than a failure — see
[[Drift is a suggestion, never an error]].

## Open work
See [[vaultDoctorTODO]].
