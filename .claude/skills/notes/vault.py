#!/usr/bin/env python3
"""Read, navigate and lint the Obsidian vault.

Usage:
  vault.py map              structure + frontmatter of every note
  vault.py check            lint: broken links, frontmatter, structure
  vault.py todo             open TODO items and where they point
  vault.py find <query>     case-insensitive search across note bodies
  vault.py links <note>     outgoing links and backlinks for one note

Exit code is 1 when `check` finds errors, 0 otherwise.
"""
import io
import os
import re
import subprocess
import sys

# --- vault location -------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
VAULT = os.environ.get("VAULT_DIR") or os.path.join(REPO, "notes")

FEATURES = "features"
SUBFOLDERS = ("architectural_decisions", "ideas", "prompts_for_claude")
# Obsidian rejects these in note filenames.
ILLEGAL = set('*"\\/<>:|?#^[]')

# Documented in Notes standards.md; keep the two in sync.
TYPES = ("feature", "idea", "decision", "prompt", "guide", "reference", "index")
STATUSES = ("open", "active", "done", "dropped")

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*$")
# Trailing `^block-id` on its own line or at the end of one.
BLOCK_ID = re.compile(r"(?:^|\s)\^([A-Za-z0-9][A-Za-z0-9-]*)\s*$")
INLINE_CODE = re.compile(r"`[^`\n]*`")
COMMENT = re.compile(r"%%.*?%%", re.S)
# [[target]] / [[target|alias]] / [[target#heading]] / ![[embed]]
WIKILINK = re.compile(r"(!?)\[\[([^\]\|#\^]+)([^\]]*)\]\]")


def strip_noncontent(text):
    """Blank out fenced blocks, inline code and %%comments%% so literal
    syntax examples in the docs are not parsed as real links."""
    out, fenced = [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return INLINE_CODE.sub("``", COMMENT.sub("", "\n".join(out)))


def parse_frontmatter(text):
    """Minimal YAML-subset parser: `key: value` and `- item` lists."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    block, body = text[4:end], text[end + 4:]
    meta, key = {}, None
    for line in block.split("\n"):
        if not line.strip():
            continue
        if line.lstrip().startswith("- ") and key:
            meta.setdefault(key, [])
            if isinstance(meta[key], list):
                meta[key].append(line.lstrip()[2:].strip())
            continue
        if ":" in line and not line.startswith((" ", "\t")):
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip()
            meta[key] = val if val else []
    return meta, body


class Note:
    def __init__(self, path):
        self.path = path
        self.rel = os.path.relpath(path, VAULT)
        self.name = os.path.splitext(os.path.basename(path))[0]
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        self.meta, self.body = parse_frontmatter(raw)
        self.raw = raw
        clean = strip_noncontent(self.body)
        self.links = []       # (is_embed, target, suffix)
        for embed, target, suffix in WIKILINK.findall(clean):
            self.links.append((embed == "!", target.strip(), suffix.strip()))
        # Anchor targets this note offers to inbound links.
        self.headings = {m.group(1).strip().lower()
                         for m in (HEADING.match(l) for l in clean.split("\n")) if m}
        self.blocks = {m.group(1).lower()
                       for m in (BLOCK_ID.search(l) for l in clean.split("\n")) if m}

    @property
    def feature(self):
        parts = self.rel.split(os.sep)
        return parts[1] if len(parts) > 2 and parts[0] == FEATURES else None

    def get(self, key, default="-"):
        v = self.meta.get(key, default)
        return ", ".join(v) if isinstance(v, list) else (v or default)


def load():
    notes = []
    for root, dirs, files in os.walk(VAULT):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in sorted(files):
            if f.endswith(".md"):
                notes.append(Note(os.path.join(root, f)))
    return notes


def index(notes):
    """Obsidian-style resolution: by basename, case-insensitive, plus by
    vault-relative path so [[features/logger/Logger]] also resolves."""
    idx = {}
    for n in notes:
        idx.setdefault(n.name.lower(), []).append(n)
        idx.setdefault(os.path.splitext(n.rel)[0].replace(os.sep, "/").lower(), []).append(n)
    return idx


# --- commands -------------------------------------------------------------
def cmd_map(notes):
    print("VAULT %s  (%d notes)\n" % (VAULT, len(notes)))
    loose = [n for n in notes if not n.feature]
    if loose:
        print("── top level & support ──")
        for n in sorted(loose, key=lambda n: n.rel):
            print("  %-52s type=%-10s status=%s" % (n.rel, n.get("type"), n.get("status")))
        print()
    feats = sorted({n.feature for n in notes if n.feature})
    for feat in feats:
        fn = [n for n in notes if n.feature == feat]
        entry = next((n for n in fn if len(n.rel.split(os.sep)) == 3), None)
        print("── features/%s ──%s" % (feat, "  entry: [[%s]]" % entry.name if entry else "  (NO ENTRY NOTE)"))
        for sub in SUBFOLDERS:
            got = sorted([n for n in fn if ("%s%s%s" % (os.sep, sub, os.sep)) in n.rel], key=lambda n: n.rel)
            print("   %s/%s" % (sub, "" if got else "  (empty)"))
            for n in got:
                print("     %-46s type=%-10s status=%s" % (n.name, n.get("type"), n.get("status")))
        print()


# --- TODO / note removal guard -------------------------------------------
# Removing a TODO item, ticking one off, or deleting a note is Kim's job, not
# Claude's. Recorded in Notes standards.md -> Writing rules. Documentation alone
# did not hold, so `check` compares the working tree against HEAD and errors.
TODO_ITEM = re.compile(r"\s*- \[( |x|X)\]\s*(.+?)\s*$")


def _git(*args):
    """Run a git command in the repo; None if git or the object is unavailable."""
    try:
        out = subprocess.run(("git", "-C", REPO) + args, capture_output=True)
    except OSError:
        return None
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def _todo_items(text):
    """Map normalized item text -> done flag, for every checkbox line."""
    items = {}
    for line in text.split("\n"):
        m = TODO_ITEM.match(line)
        if m:
            items[" ".join(m.group(2).split())] = m.group(1).lower() == "x"
    return items


def removal_errors():
    """Errors for TODO items or notes that vanished since HEAD."""
    errors = []
    rel_vault = os.path.relpath(VAULT, REPO).replace(os.sep, "/")
    old_todo = _git("show", "HEAD:%s/TODO.md" % rel_vault)
    if old_todo is not None:
        try:
            new_todo = io.open(os.path.join(VAULT, "TODO.md"), encoding="utf-8").read()
        except IOError:
            new_todo = ""
        old, new = _todo_items(old_todo), _todo_items(new_todo)
        for text, was_done in old.items():
            if text not in new:
                errors.append("TODO.md: item removed since HEAD — %r. Restore it; "
                              "removing items is Kim's job, not Claude's." % text)
            elif new[text] and not was_done:
                errors.append("TODO.md: item ticked off since HEAD — %r. Untick it; "
                              "marking work done is Kim's job, not Claude's." % text)
    deleted = _git("diff", "HEAD", "--name-only", "--diff-filter=D", "--", rel_vault)
    for path in (deleted or "").split("\n"):
        if path.strip().endswith(".md"):
            errors.append("%s: note deleted since HEAD. Restore it (`git checkout HEAD -- "
                          "'%s'`); deleting notes is Kim's job, not Claude's."
                          % (path.strip(), path.strip()))
    return errors


def cmd_check(notes):
    idx = index(notes)
    errors, warns = removal_errors(), []
    seen = {}
    for n in notes:
        for ch in set(n.name) & ILLEGAL:
            errors.append("%s: illegal character %r in filename" % (n.rel, ch))
        seen.setdefault(n.name.lower(), []).append(n.rel)
        if not n.meta:
            errors.append("%s: no YAML frontmatter" % n.rel)
        elif "type" not in n.meta:
            errors.append("%s: frontmatter missing `type`" % n.rel)
        elif n.get("type") not in TYPES:
            warns.append("%s: unknown type %r (documented: %s)"
                         % (n.rel, n.get("type"), ", ".join(TYPES)))
        if "status" in n.meta and n.get("status") not in STATUSES:
            warns.append("%s: unknown status %r (documented: %s)"
                         % (n.rel, n.get("status"), ", ".join(STATUSES)))
        if n.raw.lstrip() != n.raw and n.raw.lstrip().startswith("---"):
            errors.append("%s: frontmatter must be the very first line" % n.rel)
        for _, target, suffix in n.links:
            if target.lower() not in idx:
                errors.append("%s: broken link [[%s]]" % (n.rel, target))
            elif suffix:
                dest = idx[target.lower()][0]
                for anchor in filter(None, (a.strip() for a in suffix.split("#"))):
                    if anchor.startswith("^"):
                        if anchor[1:].lower() not in dest.blocks:
                            warns.append("%s: [[%s%s]] — no block %r in %s"
                                         % (n.rel, target, suffix, anchor, dest.rel))
                    elif anchor.lower() not in dest.headings:
                        warns.append("%s: [[%s%s]] — no heading %r in %s"
                                     % (n.rel, target, suffix, anchor, dest.rel))
        # structure
        parts = n.rel.split(os.sep)
        if parts[0] == FEATURES:
            if len(parts) == 3 and parts[2] != parts[1].capitalize() + ".md":
                warns.append("%s: note at feature root is not the entry note (expected %s.md)"
                             % (n.rel, parts[1].capitalize()))
            elif len(parts) == 4 and parts[2] not in SUBFOLDERS:
                errors.append("%s: unknown subfolder %r (allowed: %s)"
                              % (n.rel, parts[2], ", ".join(SUBFOLDERS)))
    for name, paths in seen.items():
        if len(paths) > 1:
            warns.append("duplicate note name %r: %s — wikilinks to it are ambiguous"
                         % (name, "; ".join(paths)))
    for feat in sorted({n.feature for n in notes if n.feature}):
        want = os.path.join(FEATURES, feat, feat.capitalize() + ".md")
        if not any(n.rel == want for n in notes):
            errors.append("features/%s: missing entry note %s" % (feat, feat.capitalize() + ".md"))
        for sub in SUBFOLDERS:
            d = os.path.join(VAULT, FEATURES, feat, sub)
            if not os.path.isdir(d):
                errors.append("features/%s: missing subfolder %s/" % (feat, sub))
    for e in errors:
        print("ERROR  %s" % e)
    for w in warns:
        print("WARN   %s" % w)
    print("\n%d error(s), %d warning(s) over %d notes" % (len(errors), len(warns), len(notes)))
    return 1 if errors else 0


def cmd_todo(notes):
    todo = next((n for n in notes if n.name.lower() == "todo"), None)
    if not todo:
        print("no TODO.md in vault root")
        return 1
    idx = index(notes)
    section = ""
    for line in todo.body.split("\n"):
        if line.startswith("#"):
            section = line.lstrip("# ").strip()
        m = re.match(r"\s*- \[( |x)\]\s*(.+)", line)
        if not m:
            continue
        done, text = m.group(1) == "x", m.group(2)
        targets = [t.strip() for t in re.findall(r"\[\[([^\]\|#]+)", text)]
        where = []
        for t in targets:
            hit = idx.get(t.lower())
            where.append(hit[0].rel.rsplit(os.sep, 1)[0] + os.sep if hit else "?? UNRESOLVED")
        title = re.sub(r"\s*[—-]\s*\[\[.*", "", text).strip()
        print("[%s] %-16s %-46s -> %s" % ("x" if done else " ", section, title,
                                          ", ".join(where) or "(no link)"))
    return 0


def cmd_find(notes, query):
    q = query.lower()
    hits = 0
    for n in sorted(notes, key=lambda n: n.rel):
        for i, line in enumerate(n.raw.split("\n"), 1):
            if q in line.lower():
                print("%s:%d: %s" % (n.rel, i, line.strip()[:140]))
                hits += 1
    print("\n%d match(es)" % hits)
    return 0


def cmd_links(notes, target):
    idx = index(notes)
    hit = idx.get(target.lower())
    if not hit:
        print("no note named %r" % target)
        return 1
    n = hit[0]
    print("NOTE  %s\n" % n.rel)
    print("outgoing:")
    for embed, t, suffix in n.links:
        r = idx.get(t.lower())
        print("  %s[[%s%s]] -> %s" % ("!" if embed else "", t, suffix,
                                      r[0].rel if r else "?? BROKEN"))
    if not n.links:
        print("  (none)")
    print("\nbacklinks:")
    found = False
    for other in notes:
        if other.rel == n.rel:
            continue
        for _, t, _ in other.links:
            if idx.get(t.lower()) and idx[t.lower()][0].rel == n.rel:
                print("  %s" % other.rel)
                found = True
                break
    if not found:
        print("  (none)")
    return 0


def main():
    if not os.path.isdir(VAULT):
        print("vault not found: %s" % VAULT)
        return 1
    args = sys.argv[1:]
    cmd = args[0] if args else "map"
    notes = load()
    if cmd == "map":
        return cmd_map(notes) or 0
    if cmd == "check":
        return cmd_check(notes)
    if cmd == "todo":
        return cmd_todo(notes)
    if cmd == "find":
        if len(args) < 2:
            print("usage: vault.py find <query>")
            return 1
        return cmd_find(notes, " ".join(args[1:]))
    if cmd == "links":
        if len(args) < 2:
            print("usage: vault.py links <note>")
            return 1
        return cmd_links(notes, " ".join(args[1:]))
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
