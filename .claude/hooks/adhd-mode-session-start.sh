#!/usr/bin/env sh
# SessionStart hook: injects the i-have-adhd plugin's ruleset into context on
# every session for this project, so it applies without the user typing
# /i-have-adhd first. Frontmatter-stripping logic mirrors the plugin's own
# reference hook (hooks/always-on.sh in the i-have-adhd plugin).
# Never blocks session start: any failure exits 0 with no output.

plugin_root=$(ls -d "$HOME"/.claude/plugins/cache/i-have-adhd/i-have-adhd/*/ 2>/dev/null | sort -V | tail -n1)
skill_path="${plugin_root}skills/i-have-adhd/SKILL.md"

[ -n "$plugin_root" ] && [ -f "$skill_path" ] || exit 0

body=$(awk '
  NR == FNR {
    if (NR == 1 && $0 ~ /^---[[:space:]]*$/) { in_fm = 1; next }
    if (in_fm && $0 ~ /^---[[:space:]]*$/)   { in_fm = 0; closed = 1 }
    next
  }
  FNR == 1 { strip = closed }
  strip && FNR == 1 && $0 ~ /^---[[:space:]]*$/ { skipping = 1; next }
  skipping && $0 ~ /^---[[:space:]]*$/          { skipping = 0; next }
  !skipping { print }
' "$skill_path" "$skill_path") || exit 0

printf 'ADHD MODE ACTIVE for this project (auto-loaded by .claude/settings.local.json SessionStart hook, not a manual /i-have-adhd invocation). The ruleset below applies to every response for the rest of the session. The reader can say "stop adhd mode" to turn it off for this session only; it will reactivate next session.\n\n%s\n' "$body"
