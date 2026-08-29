#!/usr/bin/env python3
# SessionStart hook: injects one or more skills' rulesets into context on
# every session for this project, so they apply without the user typing
# /<skill> first. Looks first for a plugin skill, then a project skill under
# this repo's .claude/skills/. Frontmatter-stripping logic mirrors the
# i-have-adhd plugin's own reference hook (hooks/always-on.sh).
# Skill names to load are passed as argv, e.g. `... adhd-mode-session-start.py
# i-have-adhd`. Never blocks session start: any failure exits 0 with no output.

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


def find_plugin_skill_path(name):
    plugin_roots = sorted(
        glob.glob(os.path.expanduser(f"~/.claude/plugins/cache/{name}/{name}/*/"))
    )
    if not plugin_roots:
        return None
    skill_path = os.path.join(plugin_roots[-1], "skills", name, "SKILL.md")
    return skill_path if os.path.isfile(skill_path) else None


def find_project_skill_path(name):
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill_path = os.path.join(project_root, "skills", name, "SKILL.md")
    return skill_path if os.path.isfile(skill_path) else None


def find_skill_path(name):
    return find_plugin_skill_path(name) or find_project_skill_path(name)


def load_skill(name):
    skill_path = find_skill_path(name)
    if skill_path is None:
        return None

    with open(skill_path, "r") as f:
        text = f.read()

    body = strip_frontmatter(text).rstrip("\n")

    return (
        f'{name.upper()} MODE ACTIVE for this project (auto-loaded by '
        '.claude/settings.local.json SessionStart hook, not a manual '
        f'/{name} invocation). The ruleset below applies to every response '
        'for the rest of the session.\n\n' + body + '\n'
    )


def main(skill_names):
    blocks = [b for b in (load_skill(name) for name in skill_names) if b]
    sys.stdout.write('\n'.join(blocks))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception:
        pass
    sys.exit(0)
