"""Checks that the vault is sound before history is written.

The guardrail's commit hook runs this script before Claude is allowed to run
any of the six git commands that write history, and reads its exit code as the
whole answer: zero means the vault is sound and the command may run, non-zero
means it is not and the command is refused. What the script prints on failure
is handed back to Claude verbatim as the thing to fix, so it writes one line
per problem and nothing else.

One rule so far: **every feature folder holds a TODO note**, a file whose name
ends in `TODO.md`. It is the first rule because it is the one a reader of the
vault depends on and nothing else enforces. A feature is read in three hops —
TODO, then the entry note, then the leaf — so a feature folder without a TODO
has no first hop: its open work is invisible to `vault.py todo`, and the note
that would have listed it is never written, because the moment to write it is
the moment the folder is created. `vault.py check` does not catch this; it
errors on a missing entry note and says nothing about a missing TODO.

Deliberately narrow. Whether a note is stale, whether a comment duplicates a
note, whether a file has drifted off standard — all of that is open work in
notes/features/vault-doctor/vaultDoctorTODO.md, and every rule added here makes
every commit slower and every false refusal costlier, so they get added one at
a time and only when they are worth a refused commit.

Run it by hand the same way the hook runs it:

    python3 vault_doctor/check_notes_integrity.py
"""

import os
import sys

# Where the vault is, derived from this file rather than from the caller's cwd
# so the answer does not depend on where the hook happened to run it from.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FEATURES = os.path.join("notes", "features")

_TODO_SUFFIX = "TODO.md"

# Each names a folder and says what is missing, because that is all Claude gets
# — the hook hands these back on their own, with no path to this script and no
# other context. See notes/features/guardrail/Guardrail.md.
_NO_TODO = ("{}: the feature folder has no TODO note. Every feature folder "
            "needs a file whose name ends in {}, holding that feature's open "
            "work.")
_NO_FEATURES = ("{}: the vault has no features folder, so nothing could be "
                "checked.")

# Said on a pass rather than exiting silently, so a person running it by hand
# can tell "checked and found nothing" apart from "checked nothing". The hook
# ignores stdout on a pass.
_PASSED = "check_notes_integrity: every feature folder has a TODO note."

_PASS_EXIT_CODE = 0
_FAIL_EXIT_CODE = 1


def check(repo=_REPO):
    """Every problem found in the vault, as lines. Empty means sound.

    Each line stands on its own — what is wrong, and which folder it is in —
    because the hook joins them and hands them to Claude with nothing else.
    """
    features = os.path.join(repo, _FEATURES)
    if not os.path.isdir(features):
        return [_NO_FEATURES.format(_FEATURES)]
    problems = []
    for name in sorted(os.listdir(features)):
        folder = os.path.join(features, name)
        if not os.path.isdir(folder):
            continue
        if not any(entry.endswith(_TODO_SUFFIX) for entry in os.listdir(folder)):
            problems.append(_NO_TODO.format(
                os.path.join(_FEATURES, name), _TODO_SUFFIX))
    return problems


def main():
    problems = check()
    if not problems:
        print(_PASSED)
        sys.exit(_PASS_EXIT_CODE)
    for problem in problems:
        print(problem, file=sys.stderr)
    sys.exit(_FAIL_EXIT_CODE)


if __name__ == "__main__":
    main()
