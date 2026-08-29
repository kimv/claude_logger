---
type: reference
description: Only the Obsidian Markdown behaviours that are easy to get wrong — property quoting, deprecated key names, tag and filename rules, and where Obsidian diverges from CommonMark. Look it up for a specific syntax question, not as a matter of course.
audience: claude
status: active
title: Obsidian Markdown Reference
tags:
  - reference
  - obsidian
source:
  - https://help.obsidian.md/syntax
  - https://help.obsidian.md/advanced-syntax
  - https://help.obsidian.md/properties
  - https://help.obsidian.md/tags
  - https://help.obsidian.md/links
  - https://help.obsidian.md/obsidian-flavored-markdown
verified: 2026-08-23
obsidian_version: "1.13.7 desktop (2026-08-12) / 1.13.8 mobile (2026-08-20)"
---

# Obsidian Markdown Reference

**Scope: only the things a competent Markdown writer gets wrong.** Ordinary
syntax — emphasis, headings, lists, tables, code fences, blockquotes, external
links — is CommonMark + GFM and behaves exactly as expected; it is not repeated
here. For anything not listed below, follow the `source:` links above rather
than guessing. Conventions for *this* vault live in [[Notes standards]].

Obsidian syntax below is fenced so this file does not create live links, tags or
embeds when opened.

## What Obsidian adds on top of CommonMark + GFM

| Syntax | Adds |
|---|---|
| `[[Link]]` | Internal link |
| `[[Link\|Alias]]`, `[[Note#Heading]]` | Aliased / heading-targeted link |
| `![[Link]]` | File embed |
| `^id` / `[[Note#^id]]` | Block identifier / block reference |
| `%%Text%%` | Comment (**not** `<!-- -->`) |
| `==Text==` | Highlight |
| `> [!note]` | Callout |
| `[^id]` | Footnote |

## Frontmatter and properties

- The `---` block must be the **literal first bytes** of the file. One leading
  blank line voids it — the Properties panel goes blank and the YAML may or may
  not still be parsed behind the scenes. Prepend, never append.
- A bare `---` anywhere else in the body is a horizontal rule. Only line 1
  position makes it frontmatter.
- Internal links used as property **values** must be quoted: `link: "[[Note]]"`.
  The Properties UI auto-quotes; hand-written YAML does not, and unquoted breaks
  parsing.
- Singular `tag` / `alias` / `cssclass` were deprecated in 1.4 and **stopped
  being recognized in 1.9**. Use plural `tags` / `aliases` / `cssclasses`.
- No nested properties, and no Markdown formatting inside property values.
- Hashtags inside a Text-type property do not register as real tags.

## Links and filenames

- Link resolution is **by basename and case-insensitive**, so note names must be
  unique vault-wide.
- Non-Markdown files need their extension (`[[Figure 1.png]]`); notes do not.
- Folder paths are always forward-slash from the vault root, even on Windows.
- Characters that break link parsing in a target: `# | ^ : %% [[ ]]` — avoid
  them in note titles, even where the OS would allow them in a filename.
- Filenames: Obsidian enforces the **host OS's** rules, not one universal set.
  Cross-platform-safe means avoiding `* " \ / < > : | ? # ^ [ ]` and a leading
  `.`.
- Obsidian's own rename command rewrites inbound wikilinks; `mv` and `git mv` do
  not.

## Tags

- Letters, numbers, `_`, `-`, `/` (nesting), Unicode. **No spaces.**
- Must contain at least one non-numeric character: `#1984` is invalid,
  `#y1984` is valid.
- Case-insensitive for matching; `tag:inbox` also matches nested `#inbox/to-read`.

## Rendering divergences

- A single `Enter` renders as a **visible line break** by default, unlike
  CommonMark's soft wrap. The "Strict line breaks" setting opts back into
  standard behaviour.
- A literal `|` inside a table cell — from an aliased link or a resized embed —
  must be escaped as `\|` or it breaks column parsing.
- Markdown is inert inside raw HTML blocks: `**bold**` in a `<div>` stays literal.
- Repeated spaces and repeated blank lines collapse to one in Reading view.
- Unrecognized callout types silently fall back to the plain `note` style rather
  than erroring. Type identifiers are case-insensitive.
- Inline footnotes (`^[...]`) render only in Reading view, not Live Preview.
- You cannot block-reference a single table row or a single line inside a quote
  or callout — only the block as a whole.
- Escaping: backslash the character, but for numbered-list-looking text escape
  the **period** (`1\.`), not the digit.
