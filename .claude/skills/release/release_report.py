"""What a release prints: the version in green, the commits it carries, and
the step left for sessions already open, in grey; or why it stopped, in red."""

from dataclasses import dataclass

SHOWN = 6
_GREEN = "\033[1;32m"
_CYAN = "\033[1;36m"
_YELLOW = "\033[33m"
_GREY = "\033[90m"
_RED = "\033[1;31m"
_RESET = "\033[0m"
_RELOAD = "Run /reload-plugins in any open session to use latest version."


@dataclass(frozen=True)
class Commit:
    """One commit as the summary lists it."""

    when: str
    title: str


def summary(headline, commits):
    """The whole summary under a green `headline`, newest commit first."""
    return "\n".join([
        f"{_GREEN}{headline}{_RESET}",
        *_commit_lines(commits),
        f"{_GREY}{_RELOAD}{_RESET}",
    ])


def stopped(reason):
    """Why the release stopped, in red."""
    return f"{_RED}Release stopped:{_RESET} {reason}"


def _commit_lines(commits):
    """A heading with the total, at most SHOWN commits, and how many it left out."""
    noun = "commit" if len(commits) == 1 else "commits"
    lines = [f"{_CYAN}Commits from last release{_RESET} "
             f"{_GREY}({len(commits)} {noun}){_RESET}"]
    lines += [f"  {_CYAN}•{_RESET} {_YELLOW}{c.when}{_RESET}  {c.title}"
              for c in commits[:SHOWN]]
    if len(commits) > SHOWN:
        lines.append(f"  {_GREY}… and {len(commits) - SHOWN} more{_RESET}")
    return lines
