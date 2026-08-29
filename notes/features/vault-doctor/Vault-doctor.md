---
type: feature
description: Checks that go beyond what `vault.py check` already catches — the built `token_estimate.py` read-cost report, plus planned checks for stale notes, comments duplicating notes, and files that drift off standard.
feature: vault-doctor
status: open
---

# Vault doctor

Scripts and docs that keep the vault honest beyond what
`vault.py check` already catches. One tool is built — the token estimate below.

`check` verifies structure — frontmatter, links, filenames, feature scaffolding.
What it does not do is judge *content*: whether a note has gone stale, whether a
code comment restates a note instead of linking to it, whether a file that
nobody references is still worth keeping. Those are the checks collected here.

Distinct from [[Architecture]], which owns the shape the vault is supposed to
have; this feature owns the tooling that reports where reality has drifted from
it. Conventions themselves stay in [[Notes standards]], and a drift report is a
suggestion rather than a failure — see
[[Drift is a suggestion, never an error]].

## Token estimate

`vault_doctor/token_estimate.py` reports what every note costs to read, as JSON
shaped like `notes/` itself — folders nest, and each note becomes a `sonn`/`opus`
pair derived from its character count. Keys are the names on disk with `.md`
dropped, so a figure points straight at a file.

```bash
python3 vault_doctor/token_estimate.py          # the vault
python3 vault_doctor/token_estimate.py <dir>    # any other folder of notes
```

```json
{
    "features": {
        "agent-ids": {
            "ideas": {
                "Session id vs agent id": {"sonn": 309, "opus": 417}
            },
            "Agent-ids": {"sonn": 476, "opus": 642}
        }
    },
    "Unknown log values": {"sonn": 3130, "opus": 4225}
}
```

Where the two factors come from, and why `opus` is always the higher figure of
the pair, is [[Tokens estimated per character]] — the output ranks which notes
are expensive to read, it does not measure them.

## Open work
See [[vaultDoctorTODO]].
