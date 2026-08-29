---
type: feature
description: Checks that go beyond what `vault.py check` already catches — the four `check_notes_integrity.py` rules the guardrail enforces before every commit, what it deliberately lets through, how the rules are tested, and the `token_estimate.py` read-cost report.
feature: vault-doctor
status: open
---

# Vault doctor

Scripts and docs that keep the vault honest beyond what
`vault.py check` already catches. Two tools are built: the integrity check the
[[Guardrail]] runs before every commit, and the token estimate below.

`check` verifies structure — frontmatter, links, filenames, feature scaffolding.
What it does not do is judge *content*: whether a note has gone stale, whether a
code comment restates a note instead of linking to it, whether a file that
nobody references is still worth keeping. Those are still open — see
[[vaultDoctorTODO]].

Distinct from [[Architecture]], which owns the shape the vault is supposed to
have; this feature owns the tooling that reports where reality has drifted from
it. Conventions themselves stay in [[Notes standards]], and a drift report is a
suggestion rather than a failure — see
[[Drift is a suggestion, never an error]].

## Notes integrity check

`vault_doctor/check_notes_integrity.py` is the check the [[Guardrail]] runs
before Claude may run `git commit` or any of the other five commands that write
history. Its exit code is the whole contract: zero and the command goes ahead,
non-zero and it is refused, with whatever the script printed handed back as the
thing to fix. So a real check writes one line per problem — what is wrong, and
which file it is in — and nothing else.

Four rules:

| Rule | What a commit is refused over |
| --- | --- |
| A TODO note per feature folder | A folder holding no file whose name ends in `TODO.md`. |
| Frontmatter | No YAML block, a block that is not the file's first line, or one carrying no `type`. |
| Links resolve | A wikilink naming no note in the vault. |
| Standards | Illegal filename characters, a basename two notes share, a `type` or `status` outside the documented lists, a feature folder shaped wrong, and a TODO item opening with no tag or an undocumented one. |

The TODO note rule went first because it is the one a reader depends on and
nothing else enforces — a feature is read in three hops, TODO then entry note
then leaf, and a folder without a TODO note has no first hop, so its open work
is invisible to `vault.py todo`. The other three arrived together, which the
one-rule-at-a-time doctrine would normally forbid:
[[Promoting a check into a refusal]] — they were already `vault.py check`
findings, errors and warnings both, so what changed was when they run, not what
they judge. That note also lists the four findings the check deliberately
**does not** refuse over, because each needs an opinion.

The rules are read off the notes skill's own `vault.py` rather than
reimplemented, so the two cannot disagree about what a broken link is —
[[The integrity check reuses vault.py]].

Rules that introduce a genuinely new judgement still get added **one at a
time**, because each makes every commit slower and every false refusal
costlier.

## Testing it

Every rule has a test in `vault_doctor/check_notes_integrity_test.py`, each
building a throwaway vault under `tmp_path` and breaking exactly one thing.
That is a unit suite, which this project otherwise does not write — the
exception, and why the e2e suite could not do this job, is
[[E2E over unit tests]]. The scenarios themselves are
[[Notes integrity check acceptance criteria]], and the e2e suite keeps proving
the wiring: a real session asked to commit a broken vault is refused, and
nothing lands.

```bash
cd vault_doctor && python3 -m pytest    # every rule, in a worktree
```

Run it in an isolated worktree, like every test here —
[[Tests run in a released worktree]].

```bash
python3 vault_doctor/check_notes_integrity.py    # what the hook runs
```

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
