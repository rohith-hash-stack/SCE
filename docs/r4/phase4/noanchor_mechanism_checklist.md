# No-anchor mechanism checklist

Generated from `harness/experiments/r4/noanchor/mechanisms.py` (`python -m harness.experiments.r4.noanchor.mechanisms --write-doc`). Do not edit by hand: `tests/test_noanchor_mechanisms.py` fails when this file and the manifest differ, and when a named test does not exist. Design record: `NO_ANCHOR_DESIGN.md` §16.21.

**How each item is checked:**
- **pytest:** a named test, run with `python3 -m pytest -q tests/test_noanchor*.py`. Tests in `tests/test_prism_gateway.py`, `tests/test_phase1.py`, `tests/test_poc2_guards.py` are in the slow PRISM suites (several minutes each); run them when the code they cover changes.
- **preflight:** the Kaggle cell checks it before any GPU time and stops on a failure.
- **audit:** checked on the finished runs; the result is the "Mechanism checklist" section of `SWEEP_STATUS.md` (every session) and `SMOKE_AUDIT.md`.
- **manual:** left to a person.

**Coverage:** 42 items. 40 have at least one automated check, and 2 are manual only (P8, A7). Items per kind: pytest 40, preflight 6, audit 12, manual 2. 92 test references.

**PRISM_GW_U's live tools** (besides the shared tools): `semantic_search`, `lexical_search`, `outline`, `go_to_definition`, `hover`, `workspace_symbol`, `get_errors`, `ast_search`, `run_shell`, `prism_find_references`, `prism_change_context`. **BASE_IDE's:** `semantic_search`, `lexical_search`, `outline`, `go_to_definition`, `hover`, `workspace_symbol`, `get_errors`, `ast_search`, `run_shell`, `find_references`.

## S. Setup & dual index

| id | mechanism | checked by |
|---|---|---|
| S1 | Pinned runtime: CPython 3.12.13, uv 0.13.10, Rust 1.97.0 (same pins in every cell) | **pytest:** `tests/test_noanchor_mechanisms.py::test_pinned_constants`<br>**preflight:** cell: pyruntime.prepare and install_rust stop the cell on any other version |
| S2 | Every one of the 72 start states is in v1's index or v2's; any missing one stops the cell before the model loads | **pytest:** `tests/test_noanchor_sweep.py::test_dual_index_lookup_resolves_each_task_v1_first`<br>**pytest:** `tests/test_noanchor_sweep.py::test_missing_start_state_aborts_naming_the_task`<br>**preflight:** cell: sweep.resolve_indexes before `ollama serve` |
| S3 | v2's index is a new dataset (never a version of v1's), built with the same encoder files | **pytest:** `tests/test_noanchor_sweep.py::test_pick_index_dirs_needs_both_and_distinct_datasets`<br>**pytest:** `tests/test_noanchor_v2_prep.py::test_index_dir_for`<br>**preflight:** cell: both manifests complete, same revision and encoder sha256, pinned state/vector counts |
| S4 | The expected-test filter: computed once per task on CPU before either arm, read by both (source `pre-step`, identical before / after / dropped) | **pytest:** `tests/test_noanchor_sweep.py::test_collect_expected_copies_once_and_lists_the_missing`<br>**pytest:** `tests/test_noanchor_sweep.py::test_filter_parity_flags_in_run_filters_and_arm_differences`<br>**pytest:** `tests/test_noanchor_v2.py::test_v2_run_reads_the_pre_step_filter_or_flags_its_own`<br>**pytest:** `tests/test_noanchor_v2.py::test_start_expected_only_intersects_and_logs_every_drop`<br>**preflight:** cell: every task has expected/<id>.json before `ollama serve`<br>**audit:** filter_parity |
| S5 | Python 3.11 routing only for its three bug-fix tasks (none in the sweep) | **pytest:** `tests/test_noanchor_v2.py::test_python_311_routing_is_only_for_the_three_tasks`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_pinned_constants` |
| S6 | Frozen inputs pinned by sha256 (v1 prompts, v2 prompts and tasks, code trees); an unpinned cell refuses to run | **pytest:** `tests/test_noanchor_sweep.py::test_unpinned_cell_stops_before_any_network_or_gpu_step`<br>**preflight:** cell: sha256 of the frozen files and `git rev-parse` of the src and harness trees |
| S7 | The task set is v1's 27 + v2's 45 refactors, each once per seed; seeds 911-913 (910 was the smoke test) | **pytest:** `tests/test_noanchor_sweep.py::test_sweep_tasks_are_27_plus_45_refactors`<br>**pytest:** `tests/test_noanchor_sweep.py::test_schedule_is_seed_major_with_every_task_once_per_seed`<br>**pytest:** `tests/test_noanchor_sweep.py::test_cell_runs_every_run_with_v2_and_the_pinned_settings` |

## F. Fairness & isolation

| id | mechanism | checked by |
|---|---|---|
| F1 | Prompt scrub: no names, paths, lines, backticks or copied docstrings; no prompt that reveals the target; no hidden-test name | **pytest:** `tests/test_noanchor_prompts.py::test_names_paths_lines_and_backticks_are_rejected`<br>**pytest:** `tests/test_noanchor_prompts.py::test_copied_docstring_is_rejected`<br>**pytest:** `tests/test_noanchor_prompts.py::test_neutral_names_share_nothing_with_the_target`<br>**pytest:** `tests/test_noanchor_v2_prep.py::test_reveals_target_flag_fails_the_prompt_gate`<br>**pytest:** `tests/test_noanchor_v2_prep.py::test_prompt_leaks` |
| F2 | Workspace isolation: the hidden tests are unreachable at every start state | **pytest:** `tests/test_noanchor_smoke.py::test_isolation_finds_no_hidden_test_and_refuses_every_escape`<br>**pytest:** `tests/test_noanchor_smoke.py::test_isolation_fails_when_the_start_state_holds_a_hidden_test`<br>**preflight:** cell: isolation.run over the 72 tasks<br>**audit:** check_4 |
| F3 | `run_shell` reads only inside the repository (no absolute paths, `..`, `~`, `$`, symlinks out) | **pytest:** `tests/test_noanchor_smoke.py::test_shell_guard_keeps_run_shell_inside_the_tree`<br>**pytest:** `tests/test_noanchor_smoke.py::test_shell_guard_refuses_a_symlink_out_of_the_tree`<br>**audit:** check_4 |
| F4 | No progress ledger in either arm (its goal line would name the target) | **pytest:** `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u` |
| F5 | Arm parity: the menus differ only in the reference tools; same prompt, filter, turn cap, flags and window | **pytest:** `tests/test_noanchor_arms.py::test_menus_differ_only_in_the_reference_tools`<br>**pytest:** `tests/test_noanchor_arms.py::test_both_arms_end_to_end`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_live_tools_match_the_checklist` |
| F6 | Arm order counterbalanced: per seed and family each arm goes first on half the tasks, flipped by seed | **pytest:** `tests/test_noanchor_sweep.py::test_first_arm_is_balanced_per_family_and_flips_by_seed` |
| F7 | Scratch tests: allowed in both arms, invisible to the gateway, the static guard and the done-cap reset, and deleted before review and scoring | **pytest:** `tests/test_noanchor_v2.py::test_is_scratch`<br>**pytest:** `tests/test_noanchor_v2.py::test_scratch_files_are_not_definitions_to_track`<br>**pytest:** `tests/test_noanchor_v2.py::test_scratch_tests_verified_on_four_layouts`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_no_static_guard_note_on_scratch_tests`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_a_scratch_test_edit_does_not_reset_the_blocked_done_count`<br>**audit:** scratch_removed |
| F8 | No leak in any harness text (gate verdicts, gateway blocks, notes, worklists) | **pytest:** `tests/test_noanchor_smoke.py::test_audit_fails_on_a_leak_and_a_missed_commit`<br>**pytest:** `tests/test_noanchor_v2.py::test_refined_leak_rule_clears_the_smoke_false_positive_and_logs_the_original`<br>**pytest:** `tests/test_noanchor_v2.py::test_widened_leak_check_catches_the_first_smokes_packaging_rejection`<br>**audit:** check_4 |

## P. Active vs inactive PRISM mechanisms

| id | mechanism | checked by |
|---|---|---|
| P1 | PRISM_GW_U's live tools are exactly the documented menu (LIVE_TOOLS) | **pytest:** `tests/test_noanchor_mechanisms.py::test_live_tools_match_the_checklist` |
| P2 | `prism_change_context` finds callers with `walk_callers` (0-1 BFS, up to 6 hops) | **pytest:** `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u` |
| P3 | OFF in U: four-axis tags (the index is built with `lazy_tags=True`; the tagger never runs) | **pytest:** `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u` |
| P4 | OFF in U: Dijkstra / D_hybrid distances (`DistanceEngine`, `continuous_dijkstra`) | **pytest:** `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u` |
| P5 | OFF in U: knapsack packers (`ContextKnapsackPacker`, `submodular_knapsack`) and the sibling exemplar | **pytest:** `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u` |
| P6 | OFF in U: `capture_pre_snapshot` (delete packets D1-D3) | **pytest:** `tests/test_noanchor_mechanisms.py::test_inactive_prism_mechanisms_are_never_called_in_u`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_capture_pre_snapshot_is_not_wired` |
| P7 | `static_guard`: after applied edits only, advisory (never blocks); arity on confident CALLS edges only (no TENTATIVE_CALL, name_match or INSTANTIATES) | **pytest:** `tests/test_phase1.py::test_static_guard_hook_runs_on_applied_edits_only`<br>**pytest:** `tests/test_phase1.py::test_guard_arity_after_a_signature_change`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_static_guard_skips_uncertain_edges` |
| P8 | `prism_find_references` lists places in file order with no scoring | **manual:** read `_prism_find_references` when the reference tool changes; paper wording |
| P9 | Frozen code untouched: `src/prism`, `harness/experiments/r3`, R4's `pyruntime.py`, the R4 records, `tasks_bugfix_v1.json`, v1's frozen files | **pytest:** `tests/test_noanchor_mechanisms.py::test_frozen_code_is_untouched` |

## H. Harness v3 & safety guards

| id | mechanism | checked by |
|---|---|---|
| H1 | Compaction keeps the 6 newest tool outputs whole and never cuts a reference list | **pytest:** `tests/test_noanchor_mechanisms.py::test_pinned_constants`<br>**pytest:** `tests/test_poc2_guards.py::test_reference_lists_are_kept_whole_with_guards` |
| H2 | Window: the window rule trims at 28,672 (v2); Ollama's num_ctx stays 32,768; the tool schemas (~1,250 tokens) and the 4,096 answer tokens fit in the difference | **pytest:** `tests/test_noanchor_v2.py::test_v2_window_ceiling_keeps_ollamas_num_ctx_and_adds_the_scratch_line_to_both_arms`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_pinned_constants` |
| H3 | Truncation guard: a server prompt above 30,720 fails the run; the 95 % shortfall rule only where a cut is possible (estimate >= 20,000, or a drop >= 2,048 to within 600 of 16,386); no `truncating input prompt` in any session's Ollama log | **pytest:** `tests/test_noanchor_v2.py::test_truncation_guard`<br>**pytest:** `tests/test_noanchor_v2.py::test_guard_replay_on_smoke_logs`<br>**pytest:** `tests/test_noanchor_v2.py::test_v2_audit_fails_on_truncation_in_the_ollama_log_and_on_the_bar`<br>**pytest:** `tests/test_noanchor_sweep.py::test_ollama_logs_join_in_session_order`<br>**audit:** check_3 |
| H4 | Loop breaker: 24-call cycle window; step 1 re-samples at 0.7 / 0.85 / 1.0 with a run cap of 30; the loop mask and `edit_lines` off | **pytest:** `tests/test_noanchor_v2.py::test_cycle_trigger_fires_on_a_repeat_within_the_window_and_resets_on_an_edit`<br>**pytest:** `tests/test_noanchor_v2.py::test_cycle_trigger_judges_resampled_candidates_and_leaves_old_calls_out_of_the_window`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_pinned_constants`<br>**audit:** cycle |
| H5 | Sampling and budget: temperature 0.2, turn cap 60, one request at a time (OLLAMA_NUM_PARALLEL=1), 3 neutral done rejections end a run | **pytest:** `tests/test_noanchor_mechanisms.py::test_pinned_constants`<br>**pytest:** `tests/test_noanchor_sweep.py::test_cell_runs_every_run_with_v2_and_the_pinned_settings` |

## G. Gateway & done gate

| id | mechanism | checked by |
|---|---|---|
| G1 | Only start-tree definitions become targets (a new file or a temporary helper never does; a file absent at the start never falls back to the gateway's first-edit text) | **pytest:** `tests/test_noanchor_gateway_v2.py::test_removing_a_definition_from_a_created_file_commits_nothing`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_removing_a_temporary_helper_of_an_existing_file_commits_nothing`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_deleting_a_start_tree_definition_still_commits_and_blocks`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_git_show_reader_treats_a_new_file_as_absent_without_fallback`<br>**audit:** check_5 |
| G2 | Blocked-done cap: 3 consecutive gateway blocks, then done goes to the neutral gate; any applied edit resets it, except a scratch-test edit | **pytest:** `tests/test_noanchor_gateway_v2.py::test_blocked_done_cap_lets_the_next_done_through`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_an_applied_edit_resets_the_blocked_done_count`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_a_scratch_test_edit_does_not_reset_the_blocked_done_count`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_legacy_gateway_never_caps`<br>**audit:** blocked_done_cap |
| G3 | An applied edit's definition changes are looked up on the pre-edit index, before the static guard re-indexes | **pytest:** `tests/test_noanchor_gateway_v2.py::test_whitespace_fixed_delete_is_resolved_before_the_reindex`<br>**pytest:** `tests/test_noanchor_gateway_v2.py::test_legacy_whitespace_fixed_delete_misses_the_target` |
| G4 | PRISM's possible references are listed but never block done | **pytest:** `tests/test_noanchor_mechanisms.py::test_possible_references_never_block_done` |
| G5 | Look-alike rule: an edit of a same-named non-reference is blocked once, then allowed; a comment mention is free | **pytest:** `tests/test_prism_gateway.py::test_lookalike_edit_is_blocked_then_overridden`<br>**pytest:** `tests/test_prism_gateway.py::test_comment_mention_on_a_lookalike_line_is_free` |
| G6 | The done gate and the gateway never name a target or hidden test; U never reads the prompt | **pytest:** `tests/test_noanchor_arms.py::test_gate_names_no_target_and_no_hidden_test`<br>**pytest:** `tests/test_noanchor_arms.py::test_u_never_reads_the_prompt_and_commits_a_rename_from_the_edit`<br>**audit:** check_4 |

## A. Scoring & audits

| id | mechanism | checked by |
|---|---|---|
| A1 | Move Option (a): the hidden tests and the move check follow the agent's chosen module (`module_of`, nested layouts included) | **pytest:** `tests/test_noanchor_v2.py::test_retarget_move_points_the_hidden_tests_and_the_move_check_at_the_agents_module`<br>**pytest:** `tests/test_noanchor_v2.py::test_retarget_move_refuses_what_is_not_a_move_into_a_new_module`<br>**pytest:** `tests/test_noanchor_v2.py::test_move_option_a_verified_on_the_four_smoke_move_runs`<br>**pytest:** `tests/test_noanchor_v2.py::test_module_of_nested_layout`<br>**pytest:** `tests/test_noanchor_v2_prep.py::test_move_dry_check_nested_pydantic_ai_layout` |
| A2 | Outcome-gated: `resolved` needs done + every scored test + the derived check | **pytest:** `tests/test_noanchor_mechanisms.py::test_outcome_is_gated_on_done` |
| A3 | Checks 3 / 4 / 5 per seed, check 5 including spurious commits | **pytest:** `tests/test_noanchor_smoke.py::test_audit_fails_on_a_leak_and_a_missed_commit`<br>**pytest:** `tests/test_noanchor_sweep.py::test_run_record_counts_gateway_events_cycles_mismatches_and_scratch`<br>**audit:** check_3<br>**audit:** check_4<br>**audit:** check_5 |
| A4 | Audit reports go to a caller-given folder; a committed report is never overwritten | **pytest:** `tests/test_noanchor_sweep.py::test_audit_never_overwrites_a_committed_report`<br>**pytest:** `tests/test_noanchor_sweep.py::test_audit_writes_to_the_callers_report_dir` |
| A5 | Resume and soft stop: continue at the first unfinished run; no pair after 10.5 h or past 11 h; a run killed at 11.25 h is not a failure; 2 failures give a run up | **pytest:** `tests/test_noanchor_sweep.py::test_resume_continues_with_the_first_unfinished_run`<br>**pytest:** `tests/test_noanchor_sweep.py::test_a_run_is_given_up_after_two_failures_but_a_kill_does_not_count`<br>**pytest:** `tests/test_noanchor_sweep.py::test_soft_stop_and_the_run_estimate`<br>**audit:** given_up |
| A6 | This checklist: every named test exists; the document is generated from the manifest; the post-run section is in every status report | **pytest:** `tests/test_noanchor_mechanisms.py::test_manifest_tests_exist`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_checklist_doc_is_generated_from_the_manifest`<br>**pytest:** `tests/test_noanchor_mechanisms.py::test_post_run_checklist_section` |
| A7 | Paper wording matches the live architecture (§16.20); each failing post-run row is read and explained before the next session | **manual:** per session: read SWEEP_STATUS.md's checklist; at write-up: §16.20 vs the paper |
