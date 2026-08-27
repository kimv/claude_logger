#!/usr/bin/env python3
# SessionStart hook: injects the i-have-adhd plugin's ruleset into context on
# every session for this project, so it applies without the user typing
# /i-have-adhd first. Frontmatter-stripping logic mirrors the plugin's own
# reference hook (hooks/always-on.sh in the i-have-adhd plugin).
# Never blocks session start: any failure exits 0 with no output.

import glob
import os
import sys


def strip_frontmatter(text):
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\n") != "---":
        return text
    for i in range(1, len(lines)):
        if lines[i].rstrip("\n") == "---":
            return "".join(lines[i + 1:])
    return text


def main():
    plugin_roots = sorted(
        glob.glob(os.path.expanduser("~/.claude/plugins/cache/i-have-adhd/i-have-adhd/*/"))
    )
    if not plugin_roots:
        return
    plugin_root = plugin_roots[-1]
    skill_path = os.path.join(plugin_root, "skills", "i-have-adhd", "SKILL.md")

    if not os.path.isfile(skill_path):
        return

    with open(skill_path, "r") as f:
        text = f.read()

    body = strip_frontmatter(text)

    sys.stdout.write(
        'ADHD MODE ACTIVE for this project (auto-loaded by .claude/settings.local.json '
        'SessionStart hook, not a manual /i-have-adhd invocation). The ruleset below '
        'applies to every response for the rest of the session. The reader can say '
        '"stop adhd mode" to turn it off for this session only; it will reactivate '
        'next session.\n\n' + body.rstrip("\n") + '\n'
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
