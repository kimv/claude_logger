---
name: release
description: Release the claude-panel plugin from main — raise the last number of its version, commit, push, and update this machine's installed copy. Typed by Kim as /release.
disable-model-invocation: true
---

# release

On `main` itself, no worktree. One command does every step:

```bash
python3 .claude/skills/release/cut_release.py --trailer "<line>" --trailer "<line>"
```

Pass each attribution line your system reminder gives for commits as a
`--trailer`. The script raises the version in `.claude-plugin/plugin.json`
(0.3.0 → 0.3.1, 0.4.9 → 0.4.10), commits that file alone as
`Release <version>`, pushes `main`, runs `claude plugin marketplace update` and
`claude plugin update`, and checks the installed copy now has the new version.

- **`Release stopped:`** — say why in one line and stop. Running it again once
  the cause is fixed finishes a release that is already committed instead of
  raising the version a second time.
- **Otherwise** reply with the summary it printed and nothing else. A reply
  cannot be coloured, so the colours stay in the script's output: put the first
  line in bold, each commit as a list item with its time in backticks, and the
  last line as printed.
