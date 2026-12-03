"""Release the claude-panel plugin from `main`: raise the patch version, commit
that alone, push, and bring this machine's installed copy up to it."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import plugin_version
from release_report import Commit, stopped, summary

BRANCH = "main"
MARKETPLACE = "claude-panel"
PLUGIN = "claude-panel@claude-panel"
INSTALLED = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
_MANIFEST = str(plugin_version.MANIFEST)
_DATE = "--date=format-local:%d %b %H:%M"


class ReleaseError(Exception):
    """A step that stopped the release, worded for Kim."""


def run(*command):
    """Run `command` and hand back its stdout; a failure becomes a ReleaseError."""
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0:
        said = (done.stderr or done.stdout).strip()
        raise ReleaseError(f"`{' '.join(command)}` failed: {said}")
    return done.stdout.strip()


def git(root, *args):
    """Run git inside `root`."""
    return run("git", "-C", str(root), *args)


def check_ready(root):
    """Stop unless `main` is checked out, already holds what origin has, and
    the manifest has no edit of its own waiting."""
    if git(root, "branch", "--show-current") != BRANCH:
        raise ReleaseError(f"check out {BRANCH} first")
    git(root, "fetch", "--quiet", "origin", BRANCH)
    behind = git(root, "rev-list", "--count", f"HEAD..origin/{BRANCH}")
    if behind != "0":
        raise ReleaseError(f"origin/{BRANCH} has {behind} commit(s) this checkout lacks; pull first")
    if git(root, "status", "--porcelain", "--", _MANIFEST):
        raise ReleaseError(f"{_MANIFEST} has uncommitted changes")


def plan(root):
    """The version to release, the commits it carries, and whether its commit
    is still to be made: HEAD already being the last version change means an
    earlier run stopped after committing, and this run finishes that one."""
    changes = git(root, "log", "-2", "--format=%H", "-G", '"version"', "--", _MANIFEST).split()
    if len(changes) < 2:
        raise ReleaseError(f"no earlier release in the history of {_MANIFEST}")
    version = plugin_version.current(root)
    if changes[0] == git(root, "rev-parse", "HEAD"):
        return version, commits_between(root, changes[1], "HEAD^"), False
    commits = commits_between(root, changes[0], "HEAD")
    if not commits:
        raise ReleaseError(f"nothing committed since {version}")
    return plugin_version.bumped(version), commits, True


def commits_between(root, base, tip):
    """Every commit after `base` up to `tip`, newest first."""
    out = git(root, "log", _DATE, "--format=%cd%x1f%s", f"{base}..{tip}")
    return [Commit(*line.split("\x1f", 1)) for line in out.splitlines()]


def commit_release(root, version, commits, trailers):
    """Write `version` into the manifest and commit that file alone, its body
    listing every commit the release carries."""
    body = f"Everything since {plugin_version.current(root)}:\n"
    body += "\n".join(f"- {c.title}" for c in commits)
    plugin_version.write(root, version)
    extra = [part for line in trailers for part in ("--trailer", line)]
    git(root, "commit", "--quiet", "-m", f"Release {version}", "-m", body,
        *extra, "--", _MANIFEST)


def update_installed(version):
    """Pull the pushed release into this machine's plugin and check it took."""
    run("claude", "plugin", "marketplace", "update", MARKETPLACE)
    run("claude", "plugin", "update", PLUGIN)
    installed = json.loads(INSTALLED.read_text())["plugins"][PLUGIN][0]["version"]
    if installed != version:
        raise ReleaseError(f"pushed {version}, but the installed plugin is still {installed}")


def release(root, args):
    """Every step in order; hands back the summary's headline and commits."""
    check_ready(root)
    version, commits, to_commit = plan(root)
    if args.dry_run:
        return f"Dry run, nothing changed. Would release: {version}", commits
    if to_commit:
        commit_release(root, version, commits, args.trailer)
    git(root, "push", "--quiet", "origin", BRANCH)
    update_installed(version)
    return f"Version released: {version}", commits


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trailer", action="append", default=[],
                        help="a 'Key: value' line for the release commit; repeatable")
    parser.add_argument("--dry-run", action="store_true",
                        help="check and print the summary without committing, pushing or installing")
    return parser.parse_args()


def main():
    """Run the release and print its summary, or why it stopped."""
    args = parse_args()
    try:
        root = Path(git(Path(__file__).parent, "rev-parse", "--show-toplevel"))
        headline, commits = release(root, args)
    except (ReleaseError, ValueError) as reason:
        print(stopped(reason))
        return 1
    print(summary(headline, commits))
    return 0


if __name__ == "__main__":
    sys.exit(main())
