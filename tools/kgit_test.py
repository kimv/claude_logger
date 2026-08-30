"""The commit subject kgit generates, at every boundary of the three-file cap."""

from kgit import commit_subject


def G_one_file_changed_W_the_subject_is_built_T_it_is_named_alone():
    assert commit_subject(["one.txt"]) == "Updated [one.txt]"


def G_three_files_changed_W_the_subject_is_built_T_all_three_are_named_with_no_ellipsis():
    assert commit_subject(["a", "b", "c"]) == "Updated [a, b, c]"


def G_four_files_changed_W_the_subject_is_built_T_the_first_three_are_named_then_an_ellipsis():
    assert commit_subject(["a", "b", "c", "d"]) == "Updated [a, b, c, ...]"


def G_a_file_sits_in_a_folder_W_the_subject_is_built_T_the_path_is_kept_whole():
    assert commit_subject(["pkg/c.txt"]) == "Updated [pkg/c.txt]"
