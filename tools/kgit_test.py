"""The commit subject kgit generates, at every boundary of the three-file cap,
and whether it reads a stand-in vault doctor script's pass or fail correctly."""

import textwrap

from kgit import commit_subject, vault_doctor_problems


def G_one_file_changed_W_the_subject_is_built_T_it_is_named_alone():
    assert commit_subject(["one.txt"]) == "Updated [one.txt]"


def G_three_files_changed_W_the_subject_is_built_T_all_three_are_named_with_no_ellipsis():
    assert commit_subject(["a", "b", "c"]) == "Updated [a, b, c]"


def G_four_files_changed_W_the_subject_is_built_T_the_first_three_are_named_then_an_ellipsis():
    assert commit_subject(["a", "b", "c", "d"]) == "Updated [a, b, c, ...]"


def G_a_file_sits_in_a_folder_W_the_subject_is_built_T_the_path_is_kept_whole():
    assert commit_subject(["pkg/c.txt"]) == "Updated [pkg/c.txt]"


def _script(tmp_path, body):
    path = tmp_path / "check.py"
    path.write_text(textwrap.dedent(body))
    return str(path)


def G_the_vault_doctor_script_exits_zero_W_it_is_run_T_there_are_no_problems(tmp_path):
    script = _script(tmp_path, "raise SystemExit(0)\n")
    assert vault_doctor_problems(str(tmp_path), script) == ""


def G_the_vault_doctor_script_exits_nonzero_W_it_is_run_T_what_it_printed_is_returned(tmp_path):
    script = _script(tmp_path, """
        import sys
        print("notes/broken.md: no frontmatter.", file=sys.stderr)
        raise SystemExit(1)
        """)
    assert vault_doctor_problems(str(tmp_path), script) == (
        "notes/broken.md: no frontmatter."
    )
