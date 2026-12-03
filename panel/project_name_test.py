"""Tests for panel.project_name: one path in, the stored form out, and the
form split back into its halves."""

import pytest

from panel import project_name

ROOT = "/home/someone/dev/claude_harness"
WORKTREES = ROOT + "/.claude/worktrees"


@pytest.mark.parametrize("cwd, stored", (
    (ROOT, "claude_harness"),
    (ROOT + "/", "claude_harness"),
    (WORKTREES + "/panel-search", "claude_harness/panel-search"),
    (WORKTREES + "/panel-search/", "claude_harness/panel-search"),
    (WORKTREES + "/panel-search/panel/hook", "claude_harness/panel-search"),
    (WORKTREES + "/outer/.claude/worktrees/inner/panel",
     "claude_harness/inner"),
    (WORKTREES + "/agent-ae817c5c6029dba2d",
     "claude_harness/agent-ae817c5c6029dba2d")))
def G_a_directory_W_of_T_the_project_and_any_worktree_after_it(cwd, stored):
    assert project_name.of(cwd) == stored


def G_a_worktree_made_outside_the_marker_W_of_T_an_ordinary_project():
    assert project_name.of("/home/someone/dev/harness-bugfix") == (
        "harness-bugfix")


@pytest.mark.parametrize("cwd", (None, "", "/", 7, [], {"cwd": ROOT},
                                 "/.claude/worktrees/rootless"))
def G_no_directory_or_one_naming_nothing_W_of_T_none(cwd):
    assert project_name.of(cwd) is None


def G_a_stored_project_W_halved_T_each_half_comes_back():
    assert project_name.base("claude_harness/panel-search") == "claude_harness"
    assert project_name.worktree("claude_harness/panel-search") == (
        "panel-search")


def G_a_stored_project_outside_a_worktree_W_halved_T_no_worktree():
    assert project_name.base("claude_harness") == "claude_harness"
    assert project_name.worktree("claude_harness") is None
