---
type: reference
audience: claude
status: active
title: Obsidian Markdown Reference
tags:
  - reference
  - obsidian
source:
  - https://help.obsidian.md/syntax
  - https://help.obsidian.md/advanced-syntax
  - https://help.obsidian.md/callouts
  - https://help.obsidian.md/properties
  - https://help.obsidian.md/tags
  - https://help.obsidian.md/links
  - https://help.obsidian.md/embeds
  - https://help.obsidian.md/aliases
  - https://help.obsidian.md/obsidian-flavored-markdown
  - https://help.obsidian.md/html
  - https://help.obsidian.md/attachments
  - https://help.obsidian.md/file-formats
  - https://help.obsidian.md/manage-notes
  - https://help.obsidian.md/data-storage
  - https://help.obsidian.md/settings
verified: 2026-08-23
obsidian_version: "1.13.7 desktop (2026-08-12) / 1.13.8 mobile (2026-08-20)"
---

# Obsidian Markdown Reference

Verified 2026-08-23 against `help.obsidian.md` (redirects to `obsidian.md/help`) and cross-checked against the raw source in the official `obsidianmd/obsidian-help` GitHub repo (page commits dated 2026-03-26 through 2026-08-08). Dense lookup reference for an AI agent reading/writing Obsidian notes — not a tutorial. All Obsidian-syntax examples below are code-fenced deliberately so this file itself doesn't create live links/tags/embeds when opened in Obsidian.

## Text Formatting

| Style | Syntax | Notes |
|---|---|---|
| Bold | `** **` or `__ __` | |
| Italic | `* *` or `_ _` | |
| Bold + italic | `*** ***` or `___ ___` | |
| Strikethrough | `~~ ~~` | GFM-standard |
| Highlight | `== ==` | Obsidian/MDX extension, not in CommonMark or GFM |

```md
**Bold text**
*Italic text*
***Bold and italic text***
~~Strikethrough text~~
==Highlighted text==
**Bold text and _nested italic_ text**
```

Force literal display of markup by escaping with `\`:

```md
\*\*This line will not be bold\*\*
```

## Code

Inline code: single backticks. If the inline code itself contains a backtick, wrap with double backticks instead.

```md
Text inside `backticks` is code. Use ``double backticks if it contains a ` `` itself.
```

Fenced code block: 3+ backticks or tildes, optional language hint immediately after the opening fence (syntax highlighting via Prism.js — only rendered in Reading view, not Source mode/Live Preview):

````md
```js
function foo() {
  return true;
}
```
````

Indented code block: indent with a `Tab` or 4 spaces (no fence needed).

Nesting a fenced block inside another: the **outer** fence must use *more* backtick/tilde characters than the innermost fence (or a different fence character entirely, e.g. tildes outside / backticks inside).

## Headings

`#` through `######` (H1–H6), one space before the text. Obsidian builds the Outline pane from these.

```md
# Heading 1
## Heading 2
###### Heading 6
```

## Lists

Unordered: `-`, `*`, or `+`. Ordered: number + `.` or number + `)`.

```md
- First item
- Second item

1. First item
2. Second item

1) First item
2) Second item
```

Nesting: indent with `Tab`/`Shift+Tab`. Any list type nests under any other type.

```md
1. First item
   1. Ordered nested item
2. Second item
   - Unordered nested item
```

## Task Lists

```md
- [ ] Incomplete task
- [x] Completed task
```

Any character works inside the brackets (not just `x`) and renders as a distinct status if styled:

```md
- [x] Milk
- [?] Eggs
- [-] Eggs
```

Nest task lists like any other list (indent with `Tab`):

```md
- [ ] Task item 1
	- [ ] Subtask 1
- [ ] Task item 2
```

## Blockquotes

Prefix each line with `>`.

```md
> Human beings face ever more complex and urgent problems.
```

Add `[!type]` as the quote's first line to turn it into a [[obsidian-markdown-reference#Callouts|callout]] instead.

## Horizontal Rules

Three or more `*`, `-`, or `_` alone on a line (may be space-separated):

```md
***
---
___
* * *
```

Note: `---` is only frontmatter when it is the literal first line of the file; anywhere else in the body it's a horizontal rule (see [[obsidian-markdown-reference#Gotchas|Gotchas]]).

## Line Breaks

Paragraphs are separated by a **blank line**. Multiple adjacent spaces, and multiple blank lines between paragraphs, collapse to a single space/break in Reading view and on Publish (use `&nbsp;` or `<br>` HTML to prevent that).

**Default behavior (factory setting, "Strict line breaks" OFF):** a single `Enter` press within a paragraph *is* rendered as a visible line break. This is Obsidian's deviation from the CommonMark spec.

**Settings → Editor → Strict line breaks** (off by default) makes Obsidian follow the standard Markdown spec instead:

| Source | With Strict line breaks ON | With it OFF (default) |
|---|---|---|
| Single `Enter`, no trailing spaces | Lines merge, rendered with a single space (no visible break) | Rendered as a visible line break |
| Single `Enter`, 2+ trailing spaces, or `Shift+Enter` | Hard break (`<br>`) | Hard break (`<br>`) |
| Double `Enter` (blank line) | New paragraph (`<p>`) | New paragraph (`<p>`) |

```md
line one
line two
```

To force a break within a paragraph regardless of the setting: add two trailing spaces before `Enter`, or press `Shift+Enter`.

## Internal Links

Two equivalent formats — both link to the same note and render the same way:

```md
[[Three laws of motion]]
[[Three laws of motion.md]]
[Three laws of motion](Three%20laws%20of%20motion.md)
```

Default is Wikilink format. Toggle at **Settings → Files and Links → "Use \[\[Wikilinks\]\]"**. Even with it disabled, typing `[[` still autocompletes but inserts a Markdown-style link instead.

**Folder paths** — always forward-slash, from vault root, even on Windows:

```md
[[Projects/Three laws of motion]]
```

**Non-Markdown files need their extension**; Markdown notes don't:

```md
[[Figure 1.png]]
[[My Note]]
```

**Display text / aliasing a single link:**

```md
[[Example|Custom name]]
[[Example#Details|Section name]]
[Custom name](Example.md)
[Section name](Example.md#Details)
```

**Heading links** (anchor links):

```md
[[#Heading in this note]]
[[Note Name#Heading]]
[[Note Name#Heading#Subheading]]
```

Search headings vault-wide by typing `[[##` followed by search text.

**Block links** — see [[obsidian-markdown-reference#Block Identifiers|Block Identifiers]] for how to define the target:

```md
[[Note Name#^block-id]]
```

Search blocks vault-wide by typing `[[^^` followed by search text.

**Embeds**: prefix any internal link with `!` — see [[obsidian-markdown-reference#Embeds|Embeds]].

**URL-encoding spaces** (Markdown-link format only): spaces → `%20`, or wrap the whole destination in angle brackets instead of encoding:

```md
[My Note](My%20Note.md)
[My Note](<obsidian://open?vault=MainVault&file=My Note.md>)
```

**Characters that may break link parsing** in a link target: `# | ^ : %% [[ ]]` — avoid these in note titles you intend to link to.

## External Links & Images

```md
[Obsidian Help](https://help.obsidian.md)
![Engelbart](https://example.com/Engelbart.jpg)
![Engelbart|100x145](https://example.com/Engelbart.jpg)
![Engelbart|100](https://example.com/Engelbart.jpg)
```

`|widthxheight` or `|width` after the alt text resizes the image (width-only preserves aspect ratio).

## Block Identifiers

Define a block so it can be linked/embedded (`^id`). Allowed characters: **Latin letters, numbers, and dashes only**.

Simple paragraph — space, then `^id`, at the end of the line:

```md
Some paragraph text that I want to reference later. ^my-block-id
```

Structured block (list, quote, callout, table) — `^id` alone on its own line, blank line before and after:

```md
> A quoted paragraph.

^quote-id

Next paragraph.
```

Specific list item — `^id` indented as a continuation line under that bullet:

```md
- First item
  ^item-id
- Second item
```

You cannot link to a specific row/cell of a table, or a specific line inside a quote/callout — only the whole block. Block references are Obsidian-specific, not standard Markdown — they don't resolve in other tools.

## Embeds

Prefix an internal link with `!`. Works for any [[obsidian-markdown-reference#Illegal Filename Characters|accepted file format]].

```md
![[Note Name]]
![[Note Name#Heading]]
![[Note Name#^block-id]]
```

**Image**, with optional sizing (same syntax as a wikilink):

```md
![[image.png]]
![[image.png|300]]
![[image.png|300x200]]
```

Externally hosted image, sized via the alt-text slot:

```md
![250](https://example.com/image.jpg)
```

**Audio / video** — inline player, any [[obsidian-markdown-reference#Illegal Filename Characters|accepted format]]:

```md
![[recording.mp3]]
![[clip.mp4]]
```

**PDF**, optionally at a page and/or with a fixed viewer height:

```md
![[Document.pdf]]
![[Document.pdf#page=3]]
![[Document.pdf#height=400]]
```

**Canvas** (shapes only — card text isn't shown; open the canvas directly to see it):

```md
![[My canvas.canvas]]
```

**List** — first give the list a block ID, then embed by that ID:

```md
- list item 1
- list item 2

^my-list-id
```

```md
![[My note#^my-list-id]]
```

**Search results** — a `query` fenced code block, not a wikilink-style embed. Not supported on Obsidian Publish:

````md
```query
embed OR search
```
````

Accepted formats: images `.avif .bmp .gif .jpeg .jpg .png .svg .webp`; audio `.flac .m4a .mp3 .ogg .wav .webm .3gp`; video `.mkv .mov .mp4 .ogv .webm`; `.pdf`; `.canvas`. Audio/video codec support depends on the OS.

## Callouts

Blockquote where the first line starts with `[!type]`:

```md
> [!info] Here's a callout title
> Here's a callout block. Supports **Markdown**, [[wikilinks]], and embeds.
```

Default title = type identifier in title case if no title text is given; omit the body for a title-only callout. Type identifier is **case-insensitive**; an unrecognized type silently falls back to the default `note` style (unless defined via custom CSS).

**Foldable** — `+` (expanded by default) or `-` (collapsed by default) right after the type:

```md
> [!faq]- Are callouts foldable?
> Yes! Contents are hidden when collapsed.
```

**Nesting** — additional `>` levels:

```md
> [!question] Can callouts be nested?
> > [!todo] Yes, they can.
> > > [!example] Multiple levels too.
```

**All supported types** (type is case-insensitive; any alias renders identically to its parent type):

| Type | Aliases |
|---|---|
| `note` | — |
| `abstract` | `summary`, `tldr` |
| `info` | — |
| `todo` | — |
| `tip` | `hint`, `important` |
| `success` | `check`, `done` |
| `question` | `help`, `faq` |
| `warning` | `caution`, `attention` |
| `failure` | `fail`, `missing` |
| `danger` | `error` |
| `bug` | — |
| `example` | — |
| `quote` | `cite` |

Custom callout types via CSS snippet:

```css
.callout[data-callout="custom-type"] {
    --callout-color: #000000;
    --callout-icon: lucide-alert-circle;
}
```

## Properties

YAML block at the very top of the file, delimited by `---`.

```yaml
---
name: value
---
```

Name/value order doesn't matter; each name must be **unique per note** (no duplicate `tags` properties, etc.). Default properties: `tags`, `aliases`, `cssclasses` (all List type).

### Property types

**Text** — single line, no Markdown rendering, hashtags do NOT become tags. Internal links must be quoted:

```yaml
---
title: A New Hope
link: "[[Episode IV]]"
url: https://www.example.com
---
```

**List** — one value per line, `- ` prefix. Internal links in list items must be quoted:

```yaml
---
cast:
  - Mark Hamill
  - Harrison Ford
links:
  - "[[Link]]"
  - "[[Link2]]"
---
```

**Number** — literal integer or decimal only, not an expression:

```yaml
---
year: 1977
pie: 3.14
---
```

**Checkbox** — `true`/`false`; a blank value is an indeterminate state (commonly treated as false):

```yaml
---
favorite: true
reply: false
last:
---
```

**Date**:

```yaml
---
date: 2020-08-21
---
```

**Date & time** (no timezone in the documented format):

```yaml
---
time: 2020-08-21T10:30:00
---
```

**Tags** — dedicated type, usable ONLY on the `tags` property, formatted as a list:

```yaml
---
tags:
  - journal
  - personal
---
```

JSON is also accepted as an alternate input format, but gets normalized and saved back as YAML:

```json
---
{
  "tags": ["journal"],
  "publish": false
}
---
```

### Reserved / special property names

| Property | Type | Purpose |
|---|---|---|
| `tags` | List | See [[obsidian-markdown-reference#Tags|Tags]] |
| `aliases` | List | Alternate note names for linking/search |
| `cssclasses` | List | Apply CSS snippet classes to this note |
| `publish` | — | Obsidian Publish: include/exclude this note |
| `permalink` | — | Obsidian Publish: custom URL |
| `description` | — | Obsidian Publish: social preview text |
| `image` / `cover` | — | Obsidian Publish: social preview image |

**Deprecated** (as of Obsidian 1.4; stopped being recognized as defaults in **Obsidian 1.9**): `tag` → use `tags`; `alias` → use `aliases`; `cssclass` → use `cssclasses`.

**Not supported:** nested properties, bulk-editing in the UI, Markdown formatting inside property values.

## Tags

Inline: `#` immediately followed by a keyword.

```md
#meeting
```

Or via the `tags` property (list format, no `#` prefix on the values):

```yaml
---
tags:
  - recipe
  - cooking
---
```

**Allowed characters:** letters, numbers, `_`, `-`, `/` (nesting), and "commonly accepted Unicode" including emoji. **No spaces** — use `#camelCase`, `#PascalCase`, `#snake_case`, or `#kebab-case` instead.

**Must contain at least one non-numerical character** — `#1984` is invalid, `#y1984` is valid.

Case-insensitive for matching (`#tag` == `#TAG`); displays using whichever casing was used first.

**Nested tags** via `/`:

```md
#inbox/to-read
#inbox/processing
```

Searching `tag:inbox` matches `#inbox` and all nested children (`#inbox/to-read`, etc.). In Bases, `file.hasTag("a")` matches both `#a` and `#a/b`.

## Footnotes

```md
This is a simple footnote[^1].

[^1]: This is the referenced text.
[^2]: Add 2 spaces at the start of each new line.
  This lets the footnote span multiple lines.
[^note]: Named footnotes still render as numbers, but are easier to identify in source.
```

Inline footnote — no separate definition; note the caret is **outside** the brackets. Renders only in Reading view, not Live Preview:

```md
You can also use inline footnotes. ^[This is an inline footnote.]
```

## Tables

`|`-delimited columns, `-`-delimited header separator row (minimum 2 hyphens per column; outer pipes optional):

```md
| First name | Last name |
| ---------- | --------- |
| Max        | Planck    |
```

Minimal form also works:

```md
First name | Last name
-- | --
Max | Planck
```

Alignment via colons in the separator row:

```md
Left | Center | Right
:-- | :--: | --:
a | b | c
```

Escape a literal `|` inside a cell (needed for an aliased link or a resized image embed) with `\|`:

```md
First column | Second column
-- | --
[[Note\|Display name]] | ![[image.png\|200]]
```

## Math

MathJax + LaTeX notation. Inline with single `$`, block with `$$`:

```md
This is inline math: $e^{2i\pi} = 1$.

$$
\begin{vmatrix}a & b\\
c & d
\end{vmatrix}=ad-bc
$$
```

## Diagrams

[Mermaid](https://mermaid.js.org/) in a `mermaid`-tagged fenced code block. Supports flowcharts, sequence diagrams, timelines, and whatever else Mermaid itself supports.

````md
```mermaid
graph TD
Biology --> Chemistry
```
````

Make a diagram node an internal link by attaching the `internal-link` class (doesn't appear in Graph view). Quote node names containing special characters:

```
class Biology,Chemistry internal-link;
class "special char" internal-link;
```

## Comments

Wrap text with `%%`. Visible only in Editing view (Source mode / Live Preview) — hidden in Reading view and on Publish.

```md
This is an %%inline%% comment.

%%
This is a block comment.
Can span multiple lines.
%%
```

For tools with limited support for `%%` comments (e.g. Pandoc), fall back to `<!-- HTML comment -->`.

## HTML

Obsidian sanitizes HTML (e.g. strips `<script>`) but renders common safe tags.

- **No Markdown inside HTML block elements** — `**bold**` inside a `<div>` stays literal text.
- **HTML blocks must be self-contained** — a blank line inside a multi-line HTML block breaks it.
- Useful inline tags: `<u>underline</u>`, `<s>strikethrough</s>`, `<span style="...">`, `<br>` (hard break), `&nbsp;` (non-collapsing space).

```md
<div>
This **will not** be bold.
</div>
```

## Escaping Special Characters

Backslash before the character to force literal display:

```md
Asterisk: \*
Underscore: \_
Hashtag: \#
Backtick: \`
Pipe: \|
Tilde: \~
```

Numbered-list-looking text — escape the **period**, not the number:

```md
1\. This won't become a list item.
```

## Illegal Filename Characters

Official docs don't enumerate a fixed universal list — Obsidian simply **enforces whatever the host OS enforces**, and recommends cross-platform-safe names if you sync across devices ([[obsidian-markdown-reference#Gotchas|see Gotchas]]).

Practical list currently enforced in-app (community-verified via forum reports and in-app tooltips, Obsidian v1.8.10, 2025 — not from help.obsidian.md itself, included here because it's the best available answer):

| Scope | Forbidden characters |
|---|---|
| All platforms | `[ ] # ^ \|` |
| + macOS / iOS / iPadOS / Linux | `\ / :` |
| + Windows | `* " \ / < > : \| ?` |
| + Android | `\ / : * ? < > "` |

Filenames also can't start with a `.` (dot creates a hidden file on most OSes).

Separately, the characters that can break **wikilink parsing** of a target (may be legal in a filename but still fail to resolve as a link) are: `# | ^ : %% [[ ]]`.

## Differences from CommonMark and GitHub Flavored Markdown

Per Obsidian's own "Obsidian Flavored Markdown" doc: Obsidian layers CommonMark + GitHub Flavored Markdown + LaTeX, and adds these extensions on top:

| Syntax | Adds |
|---|---|
| `[[Link]]` | Internal links (not in CommonMark/GFM at all) |
| `![[Link]]` | File embeds |
| `![[Link#^id]]` | Block-reference embed |
| `^id` | Block definition |
| `[^id]` | Footnotes (GFM doesn't spec these; MMD/pandoc extension) |
| `%%Text%%` | Comments (Obsidian-specific; not `<!-- -->`) |
| `==Text==` | Highlights (not CommonMark/GFM) |
| `> [!note]` | Callouts (not CommonMark/GFM) |

Other notable divergences:

- **Line breaks**: by default a single `Enter` renders as a visible break — CommonMark/GFM treat a single newline as a soft wrap (no visible break) unless the line ends in 2+ spaces or a backslash. Obsidian's "Strict line breaks" setting opts back into the CommonMark-standard behavior.
- **No Markdown parsing inside raw HTML blocks** — an intentional, stricter-than-some-implementations limitation.
- Tags (`#tag`), task lists (`- [ ]`), strikethrough (`~~`), and tables are GFM-standard and behave the same in Obsidian, just listed here since Obsidian's own docs group them alongside its own extensions.

## Gotchas

- **Frontmatter position**: the `---` block must be the literal first bytes of the file. Even one leading blank line breaks the Properties UI panel (and per community bug reports, in some cases the YAML is still parsed silently behind the scenes while not being displayed — inconsistent enough to just never risk it).
- A bare `---` anywhere else in the body is a **horizontal rule**, not frontmatter — only file position (line 1) makes it frontmatter.
- Deprecated singular property names `tag` / `alias` / `cssclass` stopped working as recognized defaults in **Obsidian 1.9** — use the plural `tags` / `aliases` / `cssclasses`.
- Internal links used as YAML property **values** must be quoted (`"[[Note]]"`). The Properties UI auto-quotes them for you; hand-written YAML or template output will not, and can break parsing.
- Hashtags inside a **Text**-type property, or inside quoted text, do NOT register as real tags — only bare `#tag` in the note body or entries in a `tags`-type property count.
- A tag that is only digits (`#2024`) is invalid — it needs at least one non-numeric character somewhere in the string.
- Link targets containing `# | ^ : %% [[ ]]` may fail to resolve — avoid these characters in note titles you plan to link to.
- Non-Markdown file links need an explicit extension (`[[image.png]]`); Markdown note links don't need `.md`.
- Block references (`^id`, `#^id`) are Obsidian-specific — not standard Markdown, won't resolve in other tools/Pandoc.
- You can't block-reference a single row of a table or a single line inside a quote/callout — only the block as a whole.
- Inline footnotes (`^[...]`) render only in Reading view, not in Live Preview.
- A literal `|` inside a table cell (from an aliased link or a resized image embed) must be escaped as `\|` or it breaks the column parsing.
- Multiple adjacent spaces, and multiple blank lines between paragraphs, collapse to one in Reading view/Publish — use `&nbsp;`/`<br>` HTML to preserve them.
- Markdown formatting is inert inside raw HTML block elements (`**bold**` inside `<div>` stays literal).
- Callout type identifiers are case-insensitive; an unrecognized type silently falls back to the plain `note` style rather than erroring.
- Filenames: Obsidian enforces the **host OS's** rules, not one fixed universal set — see [[obsidian-markdown-reference#Illegal Filename Characters|Illegal Filename Characters]] for the practical list, and favor cross-platform-safe names if you sync across devices/OSes.
