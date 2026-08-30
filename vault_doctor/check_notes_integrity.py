"""Checks that the vault is sound before history is written.

The guardrail's commit hook runs this script before Claude is allowed to run
any of the six git commands that write history, and reads its exit code as the
whole answer: zero means the vault is sound and the command may run, non-zero
means it is not and the command is refused. What the script prints on failure
is handed back to Claude verbatim as the thing to fix, so it writes one line
per problem and nothing else.

Four rules:

1. **Every feature folder holds a TODO note**, a file whose name ends in
   `TODO.md`. A feature is entered through its TODO note, so a folder without
   one has no way in: its open work is invisible to `vault.py todo`, and the
   note that would have listed it is never written, because the moment to write
   it is the moment the folder is created.
2. **Every note starts with frontmatter, on the file's first line, carrying a
   `type`.** A blank line above the block silently breaks it, and a note whose
   frontmatter does not parse is invisible to every `vault.py` command.
3. **Every wikilink resolves.** A broken link is a dead end on the read path.
4. **Every note conforms to the standards** that can be judged without an
   opinion — filename characters, unique basenames, the `type` and `status`
   vocabularies, a feature folder's shape, and the tag that opens every TODO
   item.

Rules 2, 3 and 4 are not new checks. `vault.py check` has always reported them;
what changed is that they now run before every commit rather than when someone
remembers. That is why four rules could land together — see
notes/features/vaultDoctor/adrs/checkIntoRefusal.md, which
also says what still lands one at a time.

What this deliberately does not refuse over: an entry note with no
`description` or past its line budget, a leaf nothing on the read path reaches,
and a dead heading anchor. Each needs a judgement, and a judgement is not a
failure — see notes/features/architecture/adrs/. `vault.py check` still warns
on all four.

The rules are read off `vault.py`, the notes skill's own tool, rather than
reimplemented here, so there is one definition of a broken link and one tag
vocabulary — see
notes/features/vaultDoctor/adrs/checkReusesVaultPy.md.

Run it by hand the same way the hook runs it:

    python3 vault_doctor/check_notes_integrity.py
"""

import os
import sys

# Where the vault is, derived from this file rather than from the caller's cwd
# so the answer does not depend on where the hook happened to run it from.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_NOTES = "notes"
_FEATURES = os.path.join(_NOTES, "features")

# The notes skill's own tool. Imported rather than run as a subprocess so the
# rules below work on parsed notes instead of on printed text.
sys.path.insert(0, os.path.join(_REPO, ".claude", "skills", "notes"))
import vault  # noqa: E402

_TODO_SUFFIX = "TODO.md"

# Each names a file and says what is wrong with it, because that is all Claude
# gets — the hook hands these back on their own, with no path to this script
# and no other context. See notes/features/guardrail/guardrail.md.
_NO_TODO = ("{}: the feature folder has no TODO note. Every feature folder "
            "needs a file whose name ends in {}, holding that feature's open "
            "work.")
_NO_FEATURES = ("{}: the vault has no features folder, so nothing could be "
                "checked.")
_NO_VAULT = "{}: there is no vault here, so nothing could be checked."
_NO_FRONTMATTER = ("{}: no frontmatter. Every note opens with a YAML block "
                   "giving at least a `type` and a `description`.")
_LATE_FRONTMATTER = ("{}: frontmatter is not the first line of the file. A "
                     "blank line above it silently breaks it.")
_NO_TYPE = "{}: frontmatter has no `type`. One of: {}."
_BROKEN_LINK = "{}: broken link [[{}]] — no note of that name in the vault."
_ILLEGAL_CHAR = ("{}: illegal character {!r} in the filename. Obsidian rejects "
                 "any of * \" \\ / < > : | ? # ^ [ ].")
_DUPLICATE = ("{}: another note is also named {!r} ({}). Wikilinks resolve by "
              "basename, so every link to that name is ambiguous.")
_UNKNOWN_TYPE = "{}: unknown type {!r}. One of: {}."
_UNKNOWN_STATUS = "{}: unknown status {!r}. One of: {}."
_NO_ENTRY_NOTE = ("{}: the feature folder has no entry note. Every feature "
                  "folder needs {}, the note its TODO items link to.")
_UNKNOWN_SUBFOLDER = "{}: unknown subfolder {!r}. One of: {}."
_STRAY_AT_ROOT = ("{}: a note at a feature folder's root is either the entry "
                  "note or the feature TODO. Expected {} or {}.")
_UNTAGGED_ITEM = "{}: this TODO item opens with no tag: {!r}. One of: {}."
_UNKNOWN_TAG = "{}: unknown tag {!r} on a TODO item. One of: {}."
_UNKNOWN_MARKER = ("{}: unknown marker {!r} after a TODO item's tag. "
                   "One of: {}.")

# Said on a pass rather than exiting silently, so a person running it by hand
# can tell "checked and found nothing" apart from "checked nothing". The hook
# ignores stdout on a pass.
_PASSED = "check_notes_integrity: {} rules passed over {} notes."

_PASS_EXIT_CODE = 0
_FAIL_EXIT_CODE = 1


class _Vault:
    """The vault under check: where it is, its notes, and its link index.

    Built once and handed to every rule, so the notes are read off disk one
    time however many rules there are.
    """

    def __init__(self, repo):
        self.repo = repo
        self.dir = os.path.join(repo, _NOTES)
        self.features_dir = os.path.join(repo, _FEATURES)
        self.notes = vault.load(self.dir) if os.path.isdir(self.dir) else []
        self.index = vault.index(self.notes)

    def where(self, rel):
        """A note's path as the reader of the refusal will type it."""
        return os.path.join(_NOTES, rel)

    def feature_folders(self):
        """Feature slugs, from the filesystem rather than from the notes, so a
        folder holding no notes at all is still seen."""
        if not os.path.isdir(self.features_dir):
            return []
        return [name for name in sorted(os.listdir(self.features_dir))
                if os.path.isdir(os.path.join(self.features_dir, name))]


def todo_note_per_feature(v):
    """Every feature folder holds a file whose name ends in TODO.md."""
    if not os.path.isdir(v.features_dir):
        return [_NO_FEATURES.format(_FEATURES)]
    problems = []
    for name in v.feature_folders():
        folder = os.path.join(v.features_dir, name)
        if not any(entry.endswith(_TODO_SUFFIX) for entry in os.listdir(folder)):
            problems.append(_NO_TODO.format(
                os.path.join(_FEATURES, name), _TODO_SUFFIX))
    return problems


def frontmatter(v):
    """Every note opens with a parsed frontmatter block carrying a `type`."""
    problems = []
    for n in v.notes:
        where = v.where(n.rel)
        if not n.meta:
            # An indented or late block parses as nothing, which is the same
            # symptom as no block at all — so say which of the two it is.
            if n.raw.lstrip() != n.raw and n.raw.lstrip().startswith("---"):
                problems.append(_LATE_FRONTMATTER.format(where))
            else:
                problems.append(_NO_FRONTMATTER.format(where))
        elif "type" not in n.meta:
            problems.append(_NO_TYPE.format(where, ", ".join(vault.TYPES)))
    return problems


def links_resolve(v):
    """Every wikilink names a note that exists."""
    return [_BROKEN_LINK.format(v.where(n.rel), target)
            for n in v.notes
            for _, target, _ in n.links
            if target.lower() not in v.index]


def standards(v):
    """The conventions that can be judged without an opinion.

    Filenames, the `type` and `status` vocabularies, the shape of a feature
    folder, and the tag that opens every TODO item. Anything needing a
    judgement stays a `vault.py check` warning — see this module's docstring.
    """
    problems = []
    by_name = {}
    for n in v.notes:
        by_name.setdefault(n.name.lower(), []).append(n)
    for n in v.notes:
        where = v.where(n.rel)
        for ch in sorted(set(n.name) & vault.ILLEGAL):
            problems.append(_ILLEGAL_CHAR.format(where, ch))
        others = [o for o in by_name[n.name.lower()] if o.rel != n.rel]
        if others:
            problems.append(_DUPLICATE.format(
                where, n.name, ", ".join(v.where(o.rel) for o in others)))
        if n.meta.get("type") and n.get("type") not in vault.TYPES:
            problems.append(_UNKNOWN_TYPE.format(
                where, n.get("type"), ", ".join(vault.TYPES)))
        if "status" in n.meta and n.get("status") not in vault.STATUSES:
            problems.append(_UNKNOWN_STATUS.format(
                where, n.get("status"), ", ".join(vault.STATUSES)))
        problems.extend(_feature_shape(v, n, where))
        if n.name.lower().endswith("todo"):
            problems.extend(_item_tags(n, where))
    for slug in v.feature_folders():
        if not vault.entry_note(v.notes, slug):
            problems.append(_NO_ENTRY_NOTE.format(
                os.path.join(_FEATURES, slug), vault.entry_name(slug)))
    return problems


def _feature_shape(v, n, where):
    """Where a note sits inside its feature folder."""
    parts = n.rel.split(os.sep)
    if parts[0] != vault.FEATURES:
        return []
    if len(parts) == 3 and parts[2] not in (
            vault.entry_name(parts[1]), vault.todo_name(parts[1])):
        return [_STRAY_AT_ROOT.format(where, vault.entry_name(parts[1]),
                                      vault.todo_name(parts[1]))]
    if len(parts) == 4 and parts[2] not in vault.SUBFOLDERS:
        return [_UNKNOWN_SUBFOLDER.format(
            where, parts[2], ", ".join(vault.SUBFOLDERS))]
    return []


def _item_tags(n, where):
    """Every TODO item opens with one of the documented tags — it is what lets
    an item be judged without opening the feature it belongs to — and may carry
    a documented marker after it. `vault.parse_item_tags` is the one splitter,
    so a second tag cannot mean one thing here and another to `vault.py todo`."""
    problems = []
    for line in n.body.split("\n"):
        item = vault.ITEM.match(line)
        if not item:
            continue
        kind, markers, _ = vault.parse_item_tags(item.group(2))
        if not kind:
            problems.append(_UNTAGGED_ITEM.format(
                where, item.group(2)[:60], ", ".join(vault.TAGS)))
        elif kind not in vault.TAGS:
            problems.append(_UNKNOWN_TAG.format(
                where, kind, ", ".join(vault.TAGS)))
        for marker in markers:
            if marker not in vault.MARKERS:
                problems.append(_UNKNOWN_MARKER.format(
                    where, marker, ", ".join(vault.MARKERS)))
    return problems


# In the order a reader would want them: the folder that is missing a file
# first, then what is wrong inside the files.
RULES = (todo_note_per_feature, frontmatter, links_resolve, standards)


def _problems(v):
    """Every rule run over one already-loaded vault.

    Each rule's own findings are sorted, so the same vault always reports in
    the same order — the rules stay in the order RULES lists them.
    """
    if not os.path.isdir(v.dir):
        return [_NO_VAULT.format(_NOTES)]
    problems = []
    for rule in RULES:
        problems.extend(sorted(rule(v)))
    return problems


def check(repo=_REPO):
    """Every problem found in the vault, as lines. Empty means sound.

    Each line stands on its own — what is wrong, and which file it is in —
    because the hook joins them and hands them to Claude with nothing else.
    """
    return _problems(_Vault(repo))


def main():
    # Loaded once and used for both the problems and the count, so a passing
    # run reads the vault one time rather than twice.
    v = _Vault(_REPO)
    problems = _problems(v)
    if not problems:
        print(_PASSED.format(len(RULES), len(v.notes)))
        sys.exit(_PASS_EXIT_CODE)
    for problem in problems:
        print(problem, file=sys.stderr)
    sys.exit(_FAIL_EXIT_CODE)


if __name__ == "__main__":
    main()
