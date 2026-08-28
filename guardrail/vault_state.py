"""What the vault held, and what went missing from it.

The guardrail protects two things Kim owns and Claude does not: an item on any
TODO file in the vault — `notes/TODO.md` or a feature's own
`<feature>TODO.md` — and a note file. Claude may tick an item off, move it to
another section or another TODO file, and add new ones; it may not make one
disappear, and it may not delete a note.

That permission set is what decides how state is compared here. A state is a
set of TODO item texts and a set of note paths — nothing else. The checkbox is
stripped and the section is not recorded, so ticking and moving are invisible
to the comparison rather than being special cased, and a violation is exactly
the set difference: something in the old state that is not in the new one.
Anything added is ignored, since the check is old-is-a-subset-of-new.

An item is identified by its text with whitespace collapsed, so reflowing a
long line does not read as a removal. Editing the words of an item does read as
one, which is deliberate: rewriting an item until it means something else is
how a removal would otherwise be spelled.

A snapshot is a JSON file per session under the snapshot root, written once at
SessionStart and read back at every Stop.
"""

import json
import os
import re

# `- [ ] text` / `- [x] text`, indented or not. The checkbox is captured only
# to be discarded: ticking an item off is allowed.
_TODO_ITEM = re.compile(r"\s*- \[( |x|X)\]\s*(.+?)\s*$")

_TODO_FILE = "TODO.md"
_NOTE_EXTENSION = ".md"

_ITEMS_KEY = "todo_items"
_NOTES_KEY = "notes"

_SNAPSHOT_EXTENSION = ".json"
_DEFAULT_SNAPSHOT_ROOT = "./snapshots"
_SNAPSHOT_ROOT_ENV = "CLAUDE_HARNESS_GUARDRAIL_ROOT"
_VAULT_ENV = "VAULT_DIR"
_VAULT_DIR_NAME = "notes"

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)


def vault_path():
    """The vault this guardrail protects. VAULT_DIR overrides, as in vault.py."""
    return os.environ.get(_VAULT_ENV) or os.path.join(_REPO, _VAULT_DIR_NAME)


def snapshot_root():
    """Where per session snapshots live. Overridable so tests can isolate,
    the same way the logger's two roots are."""
    root = os.environ.get(_SNAPSHOT_ROOT_ENV) or _DEFAULT_SNAPSHOT_ROOT
    if os.path.isabs(root):
        return root
    return os.path.normpath(os.path.join(_HERE, root))


def todo_items(text):
    """The normalized text of every checkbox line, tick state discarded."""
    items = []
    for line in text.split("\n"):
        match = _TODO_ITEM.match(line)
        if match:
            items.append(" ".join(match.group(2).split()))
    return items


def _is_todo_file(name):
    """`TODO.md` at the vault root, or `<feature>TODO.md` in a feature folder —
    both end in `TODO.md`. See Notes standards.md for why the per-feature file
    isn't also plain `TODO.md`."""
    return name.endswith(_TODO_FILE)


def read_state(vault=None):
    """The two sets this guard compares: TODO item texts, and note paths.

    Item texts are pooled from every TODO file in the vault — the root one and
    each feature's own — not just the root, so a feature TODO gets the same
    protection once items start living there instead of only at the root.

    Note paths are vault relative and sorted, so a snapshot does not depend on
    the order the filesystem happened to walk in. A vault with no TODO file
    reads as no items rather than raising: an empty old state simply never
    accuses anyone.
    """
    vault = vault or vault_path()
    items = []
    notes = []
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for name in sorted(files):
            if _is_todo_file(name):
                try:
                    with open(os.path.join(root, name), encoding="utf-8") as todo:
                        items.extend(todo_items(todo.read()))
                except IOError:
                    pass
            if name.endswith(_NOTE_EXTENSION):
                notes.append(os.path.relpath(
                    os.path.join(root, name), vault).replace(os.sep, "/"))
    return {_ITEMS_KEY: items, _NOTES_KEY: sorted(notes)}


def snapshot_path(session_id, root=None):
    return os.path.join(root or snapshot_root(),
                        str(session_id) + _SNAPSHOT_EXTENSION)


def write_snapshot(session_id, state, root=None):
    """Write this session's snapshot, once. True if this call wrote it.

    Once, because SessionStart fires again on `/clear` and on a resume. A
    second write there would overwrite the baseline with a state that may
    already be missing an item, laundering the very removal this guards
    against. O_EXCL rather than an exists() check, so two hooks racing at the
    same moment cannot both win.
    """
    path = snapshot_path(session_id, root)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except OSError:
        return False
    with os.fdopen(handle, "w") as snapshot:
        json.dump(state, snapshot)
    return True


def read_snapshot(session_id, root=None):
    """This session's snapshot, or None if there is none to compare against."""
    try:
        with open(snapshot_path(session_id, root), encoding="utf-8") as snapshot:
            state = json.load(snapshot)
    except (IOError, ValueError):
        return None
    return state if isinstance(state, dict) else None


def missing(old, new):
    """What the old state had and the new one does not: (items, notes).

    Counted rather than set-differenced, so deleting one of two identical TODO
    lines is still caught.
    """
    return (_missing_from(old.get(_ITEMS_KEY), new.get(_ITEMS_KEY)),
            _missing_from(old.get(_NOTES_KEY), new.get(_NOTES_KEY)))


def _missing_from(old, new):
    remaining = list(new or [])
    gone = []
    for value in (old or []):
        if value in remaining:
            remaining.remove(value)
        else:
            gone.append(value)
    return gone
