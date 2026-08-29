---
type: idea
description: Draft of the rules the notes integrity check should enforce before a commit is allowed through.
feature: vault-doctor
status: open
kind: feature
---

# Integrity rules draft

What `check_notes_integrity.py` should enforce, once it is implemented:

- Every note starts with frontmatter on line 1.
- Every note carries a one-line `description`.
