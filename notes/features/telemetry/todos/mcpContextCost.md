---
type: todo
description: What an MCP server costs a session — 1,611 tokens measured for UnityMCP's 48-tool catalogue because Claude Code defers the schemas, and the per-call result a PostToolUse `mcp__.*` matcher can measure — plus the two `tool_response` shapes `tool_output.chars()` counts wrong and the schema text no payload carries.
feature: telemetry
status: open
kind: feature
---

# What an MCP server costs

Spiked 12 Sep 2026 against Kim's own UnityMCP server and 827 finished MCP calls
in the local transcripts. Two costs were asked about: what the tool catalogue
costs a session by being connected, and what each call's result costs. They have
different answers.

## The catalogue is deferred, and small

Claude Code does not put an MCP server's schemas in the context. It lists the
tools and fetches a schema on demand through `ToolSearch`, so the standing cost
is a stub per tool, not a schema per tool.

Measured two ways, same machine, same day:

- `tools/list` over the connected server — 48 tools, **98,749 characters** of
  name, description and `inputSchema`, which is 24.7k tokens at
  `panel/model_family.py`'s `CHARS_PER_TOKEN`.
- The same prompt run twice in an empty directory, once with
  `--strict-mcp-config` alone and once adding `--mcp-config`: **24,733 against
  26,344 tokens**. The catalogue costs **1,611 tokens**, about 34 per tool,
  identical across three paired runs.

So the figure the panel would want is 6% of what the schemas weigh, and the
widely repeated "MCP eats half your context" does not describe this version.
`ToolSearch` is what makes that true, and it is in use: 271 calls across the
dodger transcripts.

This cost is also **already in the `ctx` column**. `events.context_tokens` is
read off the transcript's `usage` ([[contextMeasuredReadsEstimated]]), which
counts the system prompt the catalogue sits in. It is measured, just not
attributed — and nothing on a hook payload separates it out.

## A result is measurable, and the hook already reads it

A live probe with a throwaway `--settings` file confirms the two things the
build depends on:

- **A regex matcher fires.** `"matcher": "mcp__.*"` under `PostToolUse` ran the
  hook for `mcp__UnityMCP__read_console`.
- **The payload is the ordinary one.** `tool_name`, `tool_input`,
  `tool_response`, `tool_use_id`, `session_id`, `transcript_path`, `cwd`,
  `effort`, plus `duration_ms`. Every field `panel/hook/payload.py` already
  names, so `HookPayload` needs nothing new.

## Two shapes `chars()` counts wrong

Across the 827 results in the transcripts, `tool_response` arrives in two
shapes, and only one of them is handled today:

- **A string** (778 of 827) — `tool_output.chars()` already returns its length.
  Median 250 characters.
- **A list of content blocks** (49 of 827) — falls through to the
  `json.dumps` fallback, which counts the block syntax and its escaping.

The list shape is the trap. Every one of those 49 is a screenshot: one `text`
block beside one `image` block whose base64 runs 80k to 260k characters. They
are 7.6M of the 8.0M characters measured in total, so the fallback would put
95% of a session's apparent MCP cost into image encodings the model was never
charged for. [[measureWhatReachedContext]] already settles what to do — an
image is left unmeasured rather than counted as its encoding — so this is a
shape to teach `panel/hook/tool_output.py`, not a new rule: sum the `text`
blocks, and let one unmeasurable block make the row NULL.

## The schema text nothing carries

A `ToolSearch` response is `{"matches": […], "query": …,
"total_deferred_tools": N}` — median 91 characters over 340 calls, maximum 991.
The `<functions>` block it actually puts in front of the model is not in it. So
a hook on `ToolSearch` measures the receipt, not the delivery, and undercounts
by roughly the schema size — `manage_physics` alone is 8,998 characters.

Pricing it means holding the catalogue: fetch `tools/list` once per server per
session, keep the per-tool character count, and charge each name in `matches`
against it. That is a second source beside the payload, and the first thing in
this feature that would make a hook talk to the network.

## What a row would say

The cheap half is one branch in `claude_hook.py`'s `_post_tool_route` and one
matcher in `~/.claude/settings.json` ([[hooksAreUserWide]]), writing a
`file_reads` row with `estimate_of` set to `OUTPUT_ESTIMATE`, which is what it
means.

Undecided, and worth deciding before any of it is written:

1. **What goes in `file_path`.** An MCP call reads no file. The server name,
   the tool name, or NULL — and NULL currently means "nothing could be found",
   which this is not.
2. **Whether `file_reads` is the right table at all.** [[readInOwnTable]] made
   it the table for reads; a tool call that is not a read may want its own, or
   the column that says which kind of row this is.
3. **What the panel's `files->` column then counts.** It says "files" and would
   be counting calls.

## The alternative source

`claude_code.tool_result` in Claude Code's OTEL export carries
`tool_result_size_bytes` and `mcp_server_scope`, and `tool_parameters` carries
`mcp_server_name` and `mcp_tool_name` under `OTEL_LOG_TOOL_DETAILS=1` —
[Monitoring](https://docs.claude.com/en/docs/claude-code/monitoring-usage). It
is bytes rather than characters and needs an exporter running, so it is the
route for the per-turn cost [[telemetry]] already lists as open, not for this.
