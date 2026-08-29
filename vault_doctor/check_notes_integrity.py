"""Checks that the vault is sound before history is written. Not implemented yet.

The guardrail's commit hook runs this script before Claude is allowed to run
any of the six git commands that write history, and reads its exit code as the
whole answer: zero means the vault is sound and the command may run, non-zero
means it is not and the command is refused. What the script prints on failure
is handed back to Claude verbatim as the thing to fix, so a real check writes
one line per problem and nothing else.

Today it checks nothing and exits zero. That is deliberate and staged: the hook
and its escalation are the thing being built first, and a check that always
passes is what lets that wiring be proved end to end without also having to
settle what "sound" means. The open item that fills this in is in
notes/features/vault-doctor/vaultDoctorTODO.md, and
notes/features/guardrail/Guardrail.md says the same thing where a reader of the
guardrail will meet it.

Until then the guardrail is real and the check behind it is a stub: every
commit is allowed, and nothing here is evidence that the vault is in good
shape.

Run it by hand the same way the hook runs it:

    python3 vault_doctor/check_notes_integrity.py
"""

import sys

# Said on a pass rather than exiting silently, so a person running it by hand
# can tell "checked and found nothing" apart from "checked nothing" — which
# today is what it is. The hook ignores stdout on a pass.
_NOT_IMPLEMENTED = ("check_notes_integrity: no checks implemented yet - "
                    "passing. See vaultDoctorTODO.")

_PASS_EXIT_CODE = 0
_FAIL_EXIT_CODE = 1


def check():
    """Every problem found in the vault, as lines. Empty means sound.

    A real check appends one line per problem here. The hook joins them and
    hands them to Claude, so each line has to stand on its own: what is wrong,
    and which file it is in.
    """
    return []


def main():
    problems = check()
    if not problems:
        print(_NOT_IMPLEMENTED)
        sys.exit(_PASS_EXIT_CODE)
    for problem in problems:
        print(problem, file=sys.stderr)
    sys.exit(_FAIL_EXIT_CODE)


if __name__ == "__main__":
    main()
