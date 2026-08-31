#!/usr/bin/env python3
"""Read, navigate and lint the Obsidian vault.

Usage:
  vault.py map              every note, with what the routing ones are about
  vault.py map --feature X  one feature, with a description on every leaf note
  vault.py map --full       every note with its description
  vault.py check            lint: broken links, frontmatter, structure
  vault.py todo [filters]   open TODO items and where the answers live
  vault.py find <query>     case-insensitive search across note bodies
  vault.py links <note>     outgoing links and backlinks for one note
  vault.py refine           TODO items and notes marked as needing refinement

`todo` filters — combine freely, unfiltered is the default:
  --feature <slug>          one feature's file only (`logger`, `agentIds`, `root`)
  --tag <tag>               one tag only (`bug`, `feat`, `chore`, `spike`,
                            `manual-test`, `automated-test`), or a marker
                            (`needs-refinement`)
  --section <name>          sections whose heading contains <name> ("to test")
  --open / --done           by checkbox state

Exit code is 1 when `check` finds errors, 0 otherwise.
"""
import os
import re
import sys

# --- vault location -------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
VAULT = os.environ.get("VAULT_DIR") or os.path.join(REPO, "notes")

FEATURES = "features"
SUBFOLDERS = ("adrs", "acceptanceCriteria", "todos", "promptsForClaude")

# Kim's own scratch file at the vault root. Gitignored and deliberately outside
# the conventions, so linting it produces one error on every run and no signal.
PRIVATE = ("local.md",)

# A feature entry note routes; it does not hold the detail. Past this many body
# lines it has stopped being a router — see notesStandards.md, "Entry notes
# stay routers". A warning, never an error.
ENTRY_MAX_LINES = 120


# A feature folder is camelCase and its entry note carries the folder's own
# name, so both filenames fall straight out of the slug — `agentIds/agentIds.md`
# and `agentIds/agentIdsTODO.md`. See notesStandards.md, "Names are camelCase".
def entry_name(slug):
    return slug + ".md"


def todo_name(slug):
    return slug + "TODO.md"


# Obsidian rejects these in note filenames.
ILLEGAL = set('*"\\/<>:|?#^[]')

# Documented in notesStandards.md; keep the two in sync.
TYPES = ("feature", "todo", "decision", "acceptance", "prompt", "guide",
         "reference", "index")
STATUSES = ("open", "active", "done", "dropped", "needs-refinement")
# The tag that opens every TODO item. Also read by
# vault_doctor/check_notes_integrity.py, which refuses a commit over an unknown
# one — one vocabulary, two readers.
TAGS = ("bug", "feat", "chore", "spike", "manual-test", "automated-test",
        "manual-and-automated-test")
# A marker sits after the kind tag and says something about the item's state
# rather than its kind; an item can carry more than one. A note says the same
# thing with `status: needs-refinement`; `refine` prints both.
MARKERS = ("needs-refinement", "quick-win")
# One tab nests a TODO item under the one above it. Deeper than that and the
# item has outgrown a TODO line — see notesStandards.md, "A TODO item nests
# one level deep".
MAX_TODO_DEPTH = 1

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*$")
# Trailing `^block-id` on its own line or at the end of one.
BLOCK_ID = re.compile(r"(?:^|\s)\^([A-Za-z0-9][A-Za-z0-9-]*)\s*$")
INLINE_CODE = re.compile(r"`[^`\n]*`")
COMMENT = re.compile(r"%%.*?%%", re.S)
# [[target]] / [[target|alias]] / [[target#heading]] / ![[embed]]
WIKILINK = re.compile(r"(!?)\[\[([^\]\|#\^]+)([^\]]*)\]\]")

# A TODO item and the mandatory tag that opens it.
ITEM = re.compile(r"\s*- \[( |x)\]\s*(.+)")
TAG = re.compile(r"^\[([a-z][a-z-]*)\]\s*")
# The whitespace before a TODO item's checkbox, and one level of nesting in it:
# a tab, or a run of up to four spaces. ITEM accepts either, so counting tabs
# alone read a space-indented sub-item as depth 0 and the nesting rule below
# never fired on it.
LEADING = re.compile(r"^[ \t]*")
INDENT = re.compile(r"\t| {1,4}")
# The routing line under a TODO section heading — see cmd_todo.
ANSWERS = re.compile(r"^\s*Answers live in:\s*(.+)$", re.I)


def indent_depth(line):
    """How deep a TODO item nests, counting a tab and four spaces alike."""
    return len(INDENT.findall(LEADING.match(line).group()))


def parse_item_tags(text):
    """Split a TODO item's body into its kind tag, its markers and its title.

    `[feat] [needs-refinement] refine the panel` becomes
    `("feat", ["needs-refinement"], "refine the panel")`; the kind is None when
    the item opens with no tag at all. One definition and three readers —
    `cmd_todo`, `cmd_check` and vault_doctor/check_notes_integrity.py — so a
    second tag cannot mean one thing to the renderer and another to the
    guardrail."""
    kind, markers = None, []
    hit = TAG.match(text)
    if hit:
        kind, text = hit.group(1), text[hit.end():]
        while True:
            hit = TAG.match(text)
            if not hit:
                break
            markers.append(hit.group(1))
            text = text[hit.end():]
    return kind, markers, text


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
    def __init__(self, path, vault=None):
        self.path = path
        self.rel = os.path.relpath(path, vault or VAULT)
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

    @property
    def description(self):
        """One line saying what the note covers and when you would need it.
        Printed by `map`, so a reader can skip the note without opening it."""
        d = self.meta.get("description", "")
        return (" ".join(d) if isinstance(d, list) else d).strip()

    def get(self, key, default="-"):
        v = self.meta.get(key, default)
        return ", ".join(v) if isinstance(v, list) else (v or default)


def load(vault=None):
    """Every note under `vault`, defaulting to this repo's own.

    The directory is a parameter and not only the module global because
    `vault_doctor/check_notes_integrity.py` reuses this loader over a vault of
    its own — the throwaway ones its tests build under `tmp_path`. See
    notes/features/vaultDoctor/adrs/checkReusesVaultPy.md."""
    vault = vault or VAULT
    notes = []
    for root, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in sorted(files):
            if f.endswith(".md") and os.path.relpath(
                    os.path.join(root, f), vault) not in PRIVATE:
                notes.append(Note(os.path.join(root, f), vault))
    return notes


def index(notes):
    """Obsidian-style resolution: by basename, case-insensitive, plus by
    vault-relative path so [[features/logger/logger]] also resolves."""
    idx = {}
    for n in notes:
        idx.setdefault(n.name.lower(), []).append(n)
        idx.setdefault(os.path.splitext(n.rel)[0].replace(os.sep, "/").lower(), []).append(n)
    return idx


def entry_note(notes, feat):
    return next((n for n in notes if n.rel == os.path.join(
        FEATURES, feat, entry_name(feat))), None)


def todo_note(notes, feat):
    return next((n for n in notes if n.rel == os.path.join(
        FEATURES, feat, todo_name(feat))), None)


def wrap(text, width, indent):
    """Wrap a description under its note line without pulling in textwrap."""
    out, line = [], indent
    for word in text.split():
        if len(line) + len(word) + 1 > width and line.strip():
            out.append(line)
            line = indent
        line += ("" if line == indent else " ") + word
    if line.strip():
        out.append(line)
    return out


# --- commands -------------------------------------------------------------
def _print_note(n, label, pad):
    print("  %-*s type=%-10s status=%s" % (pad, label, n.get("type"), n.get("status")))
    for line in wrap(n.description, 92, "      "):
        print(line)


def cmd_map(notes, feature=None, full=False):
    """Default: describe the notes that route — top level and feature entry
    notes — and list the leaves by name. A leaf's description is what decides
    whether to open it, so it is printed once the feature is known
    (`map --feature logger`) rather than for every note at once, which costs
    more than the entry note read it is meant to replace."""
    feats = sorted({n.feature for n in notes if n.feature})
    if feature:
        if feature not in feats:
            print("no feature %r (have: %s)" % (feature, ", ".join(feats)))
            return 1
        feats = [feature]
    leaves = full or bool(feature)
    print("VAULT %s  (%d notes)\n" % (VAULT, len(notes)))
    loose = [n for n in notes if not n.feature]
    if loose and not feature:
        print("── top level & support ──")
        for n in sorted(loose, key=lambda n: n.rel):
            _print_note(n, n.rel, 52)
        print()
    for feat in feats:
        fn = [n for n in notes if n.feature == feat]
        entry, todo = entry_note(notes, feat), todo_note(notes, feat)
        tag = "  entry: [[%s]]" % entry.name if entry else "  (NO ENTRY NOTE)"
        if todo:
            tag += "  todo: [[%s]]" % todo.name
        print("── features/%s ──%s" % (feat, tag))
        if entry and entry.description:
            for line in wrap(entry.description, 92, "   "):
                print(line)
        for sub in SUBFOLDERS:
            got = sorted([n for n in fn if ("%s%s%s" % (os.sep, sub, os.sep)) in n.rel],
                         key=lambda n: n.rel)
            print("   %s/%s" % (sub, "" if got else "  (empty)"))
            for n in got:
                print("     %-46s type=%-10s status=%s"
                      % (n.name, n.get("type"), n.get("status")))
                if leaves:
                    for line in wrap(n.description, 92, "       "):
                        print(line)
        print()
    if not leaves:
        print("Leaf descriptions: `map --feature <slug>` for one feature, "
              "`map --full` for every note.")
    return 0


def cmd_check(notes):
    idx = index(notes)
    errors, warns = [], []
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
            if len(parts) == 3 and parts[2] not in (
                    entry_name(parts[1]), todo_name(parts[1])):
                warns.append("%s: note at feature root is neither the entry note nor "
                             "the feature TODO (expected %s or %s)"
                             % (n.rel, entry_name(parts[1]), todo_name(parts[1])))
            elif len(parts) == 4 and parts[2] not in SUBFOLDERS:
                errors.append("%s: unknown subfolder %r (allowed: %s)"
                              % (n.rel, parts[2], ", ".join(SUBFOLDERS)))
    for name, paths in seen.items():
        if len(paths) > 1:
            warns.append("duplicate note name %r: %s — wikilinks to it are ambiguous"
                         % (name, "; ".join(paths)))
    # Every TODO item opens with one tag, and the tag is what lets the item be
    # judged without opening the feature it belongs to. `check` warns; the
    # guardrail refuses a commit over the same thing — see notesStandards.md.
    for n in notes:
        if not n.name.lower().endswith("todo"):
            continue
        for line in n.body.split("\n"):
            hit = ITEM.match(line)
            if not hit:
                continue
            kind, markers, _ = parse_item_tags(hit.group(2))
            if not kind:
                warns.append("%s: TODO item carries no tag: %s"
                             % (n.rel, hit.group(2)[:60]))
            elif kind not in TAGS:
                warns.append("%s: unknown tag %r (documented: %s)"
                             % (n.rel, kind, ", ".join(TAGS)))
            for m in markers:
                if m not in MARKERS:
                    warns.append("%s: unknown marker %r after the tag "
                                 "(documented: %s)" % (n.rel, m, ", ".join(MARKERS)))
            depth = indent_depth(line)
            if depth > MAX_TODO_DEPTH:
                warns.append("%s: TODO item indented %d levels (max %d) — split "
                             "it into its own note under todos/ instead: %s"
                             % (n.rel, depth, MAX_TODO_DEPTH, hit.group(2)[:60]))
    for feat in sorted({n.feature for n in notes if n.feature}):
        entry = entry_note(notes, feat)
        if not entry:
            errors.append("features/%s: missing entry note %s" % (feat, entry_name(feat)))
            continue
        # Routing: `map` prints the description instead of the reader opening
        # the note, so an entry note without one costs a read it should not.
        if not entry.description:
            warns.append("%s: no `description:` in frontmatter — `map` has nothing "
                         "to route with, so this note gets opened to find out what "
                         "it covers" % entry.rel)
        n_lines = len([l for l in entry.body.strip().split("\n")])
        if n_lines > ENTRY_MAX_LINES:
            warns.append("%s: entry note is %d lines (budget %d) — it has stopped "
                         "routing and started holding detail; split a section out "
                         "into its own note" % (entry.rel, n_lines, ENTRY_MAX_LINES))
    for e in errors:
        print("ERROR  %s" % e)
    for w in warns:
        print("WARN   %s" % w)
    print("\n%d error(s), %d warning(s) over %d notes" % (len(errors), len(warns), len(notes)))
    return 1 if errors else 0


def cmd_todo(notes, feature=None, tag=None, section=None, state=None):
    todos = [n for n in notes if n.name.lower().endswith("todo")]
    if not todos:
        print("no TODO file in vault")
        return 1
    idx, total = index(notes), 0
    for todo in sorted(todos, key=lambda n: n.rel):
        slug = todo.feature or "root"
        if feature and feature.lower() != slug.lower():
            continue
        rows, sect, answers = [], "", ""
        for line in todo.body.split("\n"):
            if line.startswith("#"):
                sect, answers = line.lstrip("# ").strip(), ""
                continue
            hit = ANSWERS.match(line)
            if hit:
                answers = hit.group(1).strip()
                continue
            hit = ITEM.match(line)
            if not hit:
                continue
            depth = indent_depth(line)
            done, text = hit.group(1) == "x", hit.group(2)
            itag, markers, title = parse_item_tags(text)
            itag = itag or ""
            if tag and tag.lower() != itag and tag.lower() not in markers:
                continue
            if section and section.lower() not in sect.lower():
                continue
            if state == "open" and done or state == "done" and not done:
                continue
            targets = [t.strip() for t in re.findall(r"\[\[([^\]\|#]+)", title)]
            where = [idx[t.lower()][0].rel if t.lower() in idx else "?? UNRESOLVED"
                     for t in targets]
            title = re.sub(r"\s*[—-]\s*\[\[.*", "", title).strip()
            rows.append((sect, answers, done, " ".join([itag] + markers).strip(),
                         title, where, depth))
        if not rows:
            continue
        print("── %s ──" % todo.rel)
        last = None
        for sect, answers, done, itag, title, where, depth in rows:
            if sect != last:
                print("  %s%s" % (sect, "   answers in: " + answers if answers else ""))
                last = sect
            print("    %s[%s] %-15s %s%s" % ("  " * depth, "x" if done else " ", itag,
                                             title, "  -> " + ", ".join(where) if where else ""))
            total += 1
        print()
    print("%d item(s)" % total)
    return 0


def cmd_refine(notes):
    """Everything waiting on refinement: TODO items carrying a
    `[needs-refinement]` marker after their kind tag, and notes saying the same
    in frontmatter. The marker is not exclusive to TODO items, so one command
    has to look in both places."""
    items = []
    for n in sorted(notes, key=lambda n: n.rel):
        if not n.name.lower().endswith("todo"):
            continue
        for i, line in enumerate(n.raw.split("\n"), 1):
            hit = ITEM.match(line)
            if not hit:
                continue
            kind, markers, title = parse_item_tags(hit.group(2))
            if "needs-refinement" in markers:
                items.append(("%s:%d" % (n.rel, i), kind or "", title))
    marked = [n for n in sorted(notes, key=lambda n: n.rel)
              if n.get("status", "") == "needs-refinement"]
    print("items:")
    for where, kind, title in items:
        print("  %-44s %-7s %s" % (where, kind, title[:90]))
    if not items:
        print("  (none)")
    print("\nnotes:")
    for n in marked:
        print("  %-44s %s" % (n.rel, n.description[:90]))
    if not marked:
        print("  (none)")
    print("\n%d item(s), %d note(s) needing refinement" % (len(items), len(marked)))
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


def parse_todo_flags(args):
    """`--feature logger --tag bug --section "to test" --open`. Returns the
    filters, or None on a bad flag."""
    opts = {"feature": None, "tag": None, "section": None, "state": None}
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--open", "--done"):
            opts["state"] = a[2:]
            i += 1
            continue
        key = a[2:] if a.startswith("--") else None
        if key not in ("feature", "tag", "section") or i + 1 >= len(args):
            print("usage: vault.py todo [--feature <slug>] [--tag <tag>] "
                  "[--section <name>] [--open|--done]")
            return None
        opts[key] = args[i + 1]
        i += 2
    return opts


def main():
    if not os.path.isdir(VAULT):
        print("vault not found: %s" % VAULT)
        return 1
    args = sys.argv[1:]
    cmd = args[0] if args else "map"
    notes = load()
    if cmd == "map":
        rest = args[1:]
        if rest == ["--full"]:
            return cmd_map(notes, full=True) or 0
        if len(rest) == 2 and rest[0] == "--feature":
            return cmd_map(notes, feature=rest[1]) or 0
        if rest:
            print("usage: vault.py map [--feature <slug>] [--full]")
            return 1
        return cmd_map(notes) or 0
    if cmd == "check":
        return cmd_check(notes)
    if cmd == "todo":
        opts = parse_todo_flags(args[1:])
        return 1 if opts is None else cmd_todo(notes, **opts)
    if cmd == "refine":
        if len(args) > 1:
            print("usage: vault.py refine")
            return 1
        return cmd_refine(notes)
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
