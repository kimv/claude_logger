---
type: acceptance
description: The given-when-then scenarios for every rule check_notes_integrity.py enforces, the findings it deliberately lets through, and the exit code the guardrail reads.
feature: vault-doctor
status: active
---

# Notes integrity check acceptance criteria

What `vault_doctor/check_notes_integrity.py` must do, rule by rule. The rules
themselves and why there are four of them are in [[Vault-doctor]] and
[[Promoting a check into a refusal]]; what the guardrail does with the exit code
is [[Commit guard acceptance criteria]].

Every `Test:` here names a function in
`vault_doctor/check_notes_integrity_test.py` rather than in `tests/` — the
exception [[A scenario names its test]] now carries, for the reason in
[[E2E over unit tests]].

## Scenarios

**1 — A feature folder with no TODO note**
Given a feature folder holding no file whose name ends in `TODO.md`
When the check runs
Then the folder is reported by path, and the suffix it needs is named.
Test: `G_a_feature_folder_has_no_TODO_note_W_the_check_runs_T_the_folder_is_named`

**2 — A feature folder with nothing in it**
Given a feature folder holding no notes at all
When the check runs
Then it is reported, because the rule reads the filesystem and not the loaded
notes — an empty folder is exactly the case where the TODO note was never
written.
Test: `G_a_feature_folder_holds_no_notes_at_all_W_the_check_runs_T_it_is_still_reported`

**3 — Nothing to check**
Given a repo with no vault, or a vault with no `features` folder
When the check runs
Then it says so rather than passing silently, so "checked and found nothing"
cannot be mistaken for "checked nothing".
Test: `G_the_vault_has_no_features_folder_W_the_check_runs_T_it_says_nothing_was_checked`
Test: `G_there_is_no_vault_W_the_check_runs_T_it_says_nothing_was_checked`

**4 — A note with no frontmatter**
Given a note that opens with no YAML block
When the check runs
Then the note is named and told it needs one.
Test: `G_a_note_has_no_frontmatter_W_the_check_runs_T_the_note_is_named`

**5 — Frontmatter that is not the first line**
Given a note whose YAML block has a blank line above it
When the check runs
Then the report says the block is not the first line, rather than that there is
no block — the two look identical to a parser and not at all to a reader.
Test: `G_frontmatter_starts_on_the_second_line_W_the_check_runs_T_the_blank_line_is_the_problem`

**6 — Frontmatter with no `type`**
Given a note whose frontmatter parses but carries no `type`
When the check runs
Then the note is named and the documented types are listed.
Test: `G_frontmatter_carries_no_type_W_the_check_runs_T_the_documented_types_are_listed`

**7 — A wikilink that resolves to nothing**
Given a note linking to a name no note in the vault has
When the check runs
Then the note and the broken target are both named.
Test: `G_a_link_names_no_note_W_the_check_runs_T_the_broken_target_is_named`

**8 — A wikilink inside a code fence**
Given a note showing literal wikilink syntax inside a fenced block
When the check runs
Then it is not treated as a link, so the standards notes can keep their
examples.
Test: `G_a_broken_link_sits_inside_a_code_fence_W_the_check_runs_T_it_is_not_a_link`

**9 — A filename Obsidian would reject**
Given a note whose name holds one of the characters Obsidian rejects
When the check runs
Then the offending character is named.
Test: `G_a_note_name_holds_an_illegal_character_W_the_check_runs_T_the_character_is_named`

**10 — Two notes sharing a name**
Given two notes with the same basename anywhere in the vault
When the check runs
Then both are reported, each naming the other, because links resolve by
basename and every link to that name is now ambiguous.
Test: `G_two_notes_share_a_name_W_the_check_runs_T_each_names_the_other`

**11 — A `type` or `status` outside the documented vocabulary**
Given a note declaring a type or a status that is not documented
When the check runs
Then the value is quoted and the documented ones are listed.
Test: `G_a_note_declares_an_unknown_type_W_the_check_runs_T_the_documented_types_are_listed`
Test: `G_a_note_declares_an_unknown_status_W_the_check_runs_T_the_documented_statuses_are_listed`

**12 — A feature folder shaped wrong**
Given a feature folder with no entry note, or holding a subfolder outside the
four allowed ones, or holding a note at its root that is neither the entry note
nor the feature TODO
When the check runs
Then the expected name or the allowed set is given, not just the fact of being
wrong.
Test: `G_a_feature_folder_has_no_entry_note_W_the_check_runs_T_the_expected_filename_is_named`
Test: `G_a_feature_folder_holds_an_unknown_subfolder_W_the_check_runs_T_the_allowed_ones_are_listed`
Test: `G_a_stray_note_sits_at_a_feature_folder_root_W_the_check_runs_T_the_two_allowed_names_are_given`

**13 — A TODO item with no tag, or an undocumented one**
Given a TODO item whose line does not open with one of the documented tags
When the check runs
Then the item is quoted and the documented tags listed — the tag is what lets
an item be judged without opening the feature it belongs to.
Test: `G_a_TODO_item_opens_with_no_tag_W_the_check_runs_T_the_item_is_quoted`
Test: `G_a_TODO_item_carries_an_unknown_tag_W_the_check_runs_T_the_documented_tags_are_listed`
Test: `G_a_TODO_item_carries_a_documented_tag_W_the_check_runs_T_it_is_accepted`

**14 — What it does not refuse over**
Given an entry note with no `description`, or a leaf note nothing on the read
path links to
When the check runs
Then nothing is reported, because both need a judgement and
[[Drift is a suggestion, never an error]] says a judgement is not a failure.
`vault.py check` still warns on both.
Test: `G_an_entry_note_carries_no_description_W_the_check_runs_T_it_is_not_a_refusal`
Test: `G_a_leaf_note_is_linked_from_nowhere_W_the_check_runs_T_it_is_not_a_refusal`

**15 — This repo's own vault passes**
Given the vault in this repo, unmodified
When the check runs
Then it reports nothing. This is the guard against a rule that refuses a commit
on the day it lands, and it is what made adding three rules at once safe.
Test: `G_the_repo_vault_W_the_check_runs_T_it_passes`

**16 — The exit code is the whole answer**
Given a sound vault, and separately a broken one
When the script runs
Then a sound vault exits 0 with a line on stdout, and a broken one exits 1 with
one line per problem on stderr and nothing on stdout — the hook hands stderr
back to Claude verbatim.
Test: `G_the_vault_is_sound_W_the_script_runs_T_it_exits_zero_and_says_so_on_stdout`
Test: `G_the_vault_is_broken_W_the_script_runs_T_it_exits_one_and_prints_each_problem_on_stderr`
