"""§16.21: the no-anchor track's mechanism checklist, as data. One manifest (`ITEMS`) says, for every mechanism the
study depends on, how it is checked:

- `pytest`: a named test (`file::test`), run with the no-anchor tests (`tests/test_noanchor*.py`; a few live in older,
  slower PRISM suites and are named as such). `missing_tests()` fails if a named test does not exist, so the checklist
  can never point at nothing.
- `preflight`: a check the Kaggle cell makes before any GPU time, stopping the cell when it fails.
- `audit`: a check made on the finished runs, by `post_run_rows()` from the sweep's status record (`sweep.py`) or a
  smoke audit report (`smoke_audit.py`), and printed as the "Mechanism checklist" section of `SWEEP_STATUS.md` and
  `SMOKE_AUDIT.md`.
- `manual`: left to a person (paper wording, interpreting a failure).

An item may have several checks. The checklist document, `docs/r4/phase4/noanchor_mechanism_checklist.md`, is generated
from this manifest (`python -m harness.experiments.r4.noanchor.mechanisms --write-doc`), and a test fails when the
committed document differs, so the two never drift apart.
"""
from __future__ import annotations

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
DOC = "docs/r4/phase4/noanchor_mechanism_checklist.md"
KINDS = ("pytest", "preflight", "audit", "manual")
GROUPS = {
    "S": "Setup & dual index",
    "F": "Fairness & isolation",
    "P": "Active vs inactive PRISM mechanisms",
    "H": "Harness v3 & safety guards",
    "G": "Gateway & done gate",
    "A": "Scoring & audits",
}
#: the slow PRISM-pipeline suites (each several minutes): named, not run with the no-anchor tests
SLOW_SUITES = ("tests/test_prism_gateway.py", "tests/test_phase1.py", "tests/test_poc2_guards.py")
#: the live tools of each arm (beside the shared ones), as `arms.arm_docs` builds them
LIVE_TOOLS = {
    "BASE_IDE": ["semantic_search", "lexical_search", "outline", "go_to_definition", "hover", "workspace_symbol",
                 "get_errors", "ast_search", "run_shell", "find_references"],
    "PRISM_GW_U": ["semantic_search", "lexical_search", "outline", "go_to_definition", "hover", "workspace_symbol",
                   "get_errors", "ast_search", "run_shell", "prism_find_references", "prism_change_context"],
}

T_SWEEP = "tests/test_noanchor_sweep.py"
T_V2 = "tests/test_noanchor_v2.py"
T_GW = "tests/test_noanchor_gateway_v2.py"
T_MECH = "tests/test_noanchor_mechanisms.py"
T_SMOKE = "tests/test_noanchor_smoke.py"
T_ARMS = "tests/test_noanchor_arms.py"
T_PREP = "tests/test_noanchor_v2_prep.py"
T_PROMPTS = "tests/test_noanchor_prompts.py"


def _t(path: str, *names: str) -> list[tuple[str, str]]:
    return [("pytest", f"{path}::{n}") for n in names]


ITEMS: list[dict] = [
    # ---------------------------------------------------------------- S: setup & dual index
    {"id": "S1", "item": "Pinned runtime: CPython 3.12.13, uv 0.13.10, Rust 1.97.0 (same pins in every cell)",
     "checks": _t(T_MECH, "test_pinned_constants") + [
         ("preflight", "cell: pyruntime.prepare and install_rust stop the cell on any other version")]},
    {"id": "S2", "item": "Every one of the 72 start states is in v1's index or v2's; any missing one stops the cell "
                         "before the model loads",
     "checks": _t(T_SWEEP, "test_dual_index_lookup_resolves_each_task_v1_first",
                  "test_missing_start_state_aborts_naming_the_task") + [
         ("preflight", "cell: sweep.resolve_indexes before `ollama serve`")]},
    {"id": "S3", "item": "v2's index is a new dataset (never a version of v1's), built with the same encoder files",
     "checks": _t(T_SWEEP, "test_pick_index_dirs_needs_both_and_distinct_datasets",
                  "test_indexes_are_found_by_their_manifest_whatever_the_slug",
                  "test_encoder_check_compares_only_the_files_the_runs_use") + _t(T_PREP, "test_index_dir_for")
     + [("preflight", "cell: each index found by its manifest's plan sha256; both complete, same revision and "
                      "sha256 of the encoder files the runs use; pinned state/vector counts")]},
    {"id": "S4", "item": "The expected-test filter: computed once per task on CPU before either arm, read by both "
                         "(source `pre-step`, identical before / after / dropped)",
     "checks": _t(T_SWEEP, "test_collect_expected_copies_once_and_lists_the_missing",
                  "test_filter_parity_flags_in_run_filters_and_arm_differences")
     + _t(T_V2, "test_v2_run_reads_the_pre_step_filter_or_flags_its_own",
          "test_start_expected_only_intersects_and_logs_every_drop")
     + [("preflight", "cell: every task has expected/<id>.json before `ollama serve`"),
        ("audit", "filter_parity")]},
    {"id": "S5", "item": "Python 3.11 routing only for its three bug-fix tasks (none in the sweep)",
     "checks": _t(T_V2, "test_python_311_routing_is_only_for_the_three_tasks") + _t(T_MECH, "test_pinned_constants")},
    {"id": "S6", "item": "Frozen inputs pinned by sha256 (v1 prompts, v2 prompts and tasks, code trees); an unpinned "
                         "cell refuses to run",
     "checks": _t(T_SWEEP, "test_cell_stops_before_any_network_or_gpu_step_without_a_token",
                  "test_cell_pins_match_the_repository", "test_pinned_tasks_resolve_in_the_two_indexes")
     + [("preflight", "cell: sha256 of the frozen files and `git rev-parse` of the src and harness trees")]},
    {"id": "S7", "item": "The task set is v1's 27 + v2's 45 refactors, each once per seed; seeds 911-913 (910 was "
                         "the smoke test)",
     "checks": _t(T_SWEEP, "test_sweep_tasks_are_27_plus_45_refactors",
                  "test_schedule_is_seed_major_with_every_task_once_per_seed",
                  "test_cell_runs_every_run_with_v2_and_the_pinned_settings")},
    # ---------------------------------------------------------------- F: fairness & isolation
    {"id": "F1", "item": "Prompt scrub: no names, paths, lines, backticks or copied docstrings; no prompt that "
                         "reveals the target; no hidden-test name",
     "checks": _t(T_PROMPTS, "test_names_paths_lines_and_backticks_are_rejected", "test_copied_docstring_is_rejected",
                  "test_neutral_names_share_nothing_with_the_target")
     + _t(T_PREP, "test_reveals_target_flag_fails_the_prompt_gate", "test_prompt_leaks")},
    {"id": "F2", "item": "Workspace isolation: the hidden tests are unreachable at every start state",
     "checks": _t(T_SMOKE, "test_isolation_finds_no_hidden_test_and_refuses_every_escape",
                  "test_isolation_fails_when_the_start_state_holds_a_hidden_test")
     + [("preflight", "cell: isolation.run over the 72 tasks"), ("audit", "check_4")]},
    {"id": "F3", "item": "`run_shell` reads only inside the repository (no absolute paths, `..`, `~`, `$`, symlinks "
                         "out)",
     "checks": _t(T_SMOKE, "test_shell_guard_keeps_run_shell_inside_the_tree",
                  "test_shell_guard_refuses_a_symlink_out_of_the_tree") + [("audit", "check_4")]},
    {"id": "F4", "item": "No progress ledger in either arm (its goal line would name the target)",
     "checks": _t(T_MECH, "test_inactive_prism_mechanisms_are_never_called_in_u")},
    {"id": "F5", "item": "Arm parity: the menus differ only in the reference tools; same prompt, filter, turn cap, "
                         "flags and window",
     "checks": _t(T_ARMS, "test_menus_differ_only_in_the_reference_tools", "test_both_arms_end_to_end")
     + _t(T_MECH, "test_live_tools_match_the_checklist")},
    {"id": "F6", "item": "Arm order counterbalanced: per seed and family each arm goes first on half the tasks, "
                         "flipped by seed",
     "checks": _t(T_SWEEP, "test_first_arm_is_balanced_per_family_and_flips_by_seed")},
    {"id": "F7", "item": "Scratch tests: allowed in both arms, invisible to the gateway, the static guard and the "
                         "done-cap reset, and deleted before review and scoring",
     "checks": _t(T_V2, "test_is_scratch", "test_scratch_files_are_not_definitions_to_track",
                  "test_scratch_tests_verified_on_four_layouts")
     + _t(T_GW, "test_no_static_guard_note_on_scratch_tests",
          "test_a_scratch_test_edit_does_not_reset_the_blocked_done_count")
     + [("audit", "scratch_removed")]},
    {"id": "F8", "item": "No leak in any harness text (gate verdicts, gateway blocks, notes, worklists)",
     "checks": _t(T_SMOKE, "test_audit_fails_on_a_leak_and_a_missed_commit")
     + _t(T_V2, "test_refined_leak_rule_clears_the_smoke_false_positive_and_logs_the_original",
          "test_widened_leak_check_catches_the_first_smokes_packaging_rejection") + [("audit", "check_4")]},
    # ---------------------------------------------------------------- P: active vs inactive PRISM
    {"id": "P1", "item": "PRISM_GW_U's live tools are exactly the documented menu (LIVE_TOOLS)",
     "checks": _t(T_MECH, "test_live_tools_match_the_checklist")},
    {"id": "P2", "item": "`prism_change_context` finds callers with `walk_callers` (0-1 BFS, up to 6 hops)",
     "checks": _t(T_MECH, "test_inactive_prism_mechanisms_are_never_called_in_u")},
    {"id": "P3", "item": "OFF in U: four-axis tags (the index is built with `lazy_tags=True`; the tagger never runs)",
     "checks": _t(T_MECH, "test_inactive_prism_mechanisms_are_never_called_in_u")},
    {"id": "P4", "item": "OFF in U: Dijkstra / D_hybrid distances (`DistanceEngine`, `continuous_dijkstra`)",
     "checks": _t(T_MECH, "test_inactive_prism_mechanisms_are_never_called_in_u")},
    {"id": "P5", "item": "OFF in U: knapsack packers (`ContextKnapsackPacker`, `submodular_knapsack`) and the "
                         "sibling exemplar",
     "checks": _t(T_MECH, "test_inactive_prism_mechanisms_are_never_called_in_u")},
    {"id": "P6", "item": "OFF in U: `capture_pre_snapshot` (delete packets D1-D3)",
     "checks": _t(T_MECH, "test_inactive_prism_mechanisms_are_never_called_in_u",
                  "test_capture_pre_snapshot_is_not_wired")},
    {"id": "P7", "item": "`static_guard`: after applied edits only, advisory (never blocks); arity on confident CALLS "
                         "edges only (no TENTATIVE_CALL, name_match or INSTANTIATES)",
     "checks": [("pytest", "tests/test_phase1.py::test_static_guard_hook_runs_on_applied_edits_only"),
                ("pytest", "tests/test_phase1.py::test_guard_arity_after_a_signature_change")]
     + _t(T_MECH, "test_static_guard_skips_uncertain_edges")},
    {"id": "P8", "item": "`prism_find_references` lists places in file order with no scoring",
     "checks": [("manual", "read `_prism_find_references` when the reference tool changes; paper wording")]},
    {"id": "P9", "item": "Frozen code untouched: `src/prism`, `harness/experiments/r3`, R4's `pyruntime.py`, the "
                         "R4 records, `tasks_bugfix_v1.json`, v1's frozen files",
     "checks": _t(T_MECH, "test_frozen_code_is_untouched")},
    # ---------------------------------------------------------------- H: harness v3 & safety
    {"id": "H1", "item": "Compaction keeps the 6 newest tool outputs whole and never cuts a reference list",
     "checks": _t(T_MECH, "test_pinned_constants")
     + [("pytest", "tests/test_poc2_guards.py::test_reference_lists_are_kept_whole_with_guards")]},
    {"id": "H2", "item": "Window: the window rule trims at 28,672 (v2); Ollama's num_ctx stays 32,768; the tool "
                         "schemas (~1,250 tokens) and the 4,096 answer tokens fit in the difference",
     "checks": _t(T_V2, "test_v2_window_ceiling_keeps_ollamas_num_ctx_and_adds_the_scratch_line_to_both_arms")
     + _t(T_MECH, "test_pinned_constants")},
    {"id": "H3", "item": "Truncation guard: a server prompt above 30,720 fails the run; the 95 % shortfall rule only "
                         "where a cut is possible (estimate >= 20,000, or a drop >= 2,048 to within 600 of 16,386); "
                         "no `truncating input prompt` in any session's Ollama log",
     "checks": _t(T_V2, "test_truncation_guard", "test_guard_replay_on_smoke_logs",
                  "test_v2_audit_fails_on_truncation_in_the_ollama_log_and_on_the_bar")
     + _t(T_SWEEP, "test_ollama_logs_join_in_session_order",
          "test_a_guard_error_run_is_flagged_and_quarantined_to_run_fresh",
          "test_truncations_are_counted_in_the_server_log",
          "test_cell_pushes_every_run_halts_on_check_3_and_pushes_new_filters")
     + [("preflight", "cell: after every run, a guard error or a logged truncation halts the cell (sticky HALT.json; "
                      "the run quarantined to run fresh), never retried or given up"), ("audit", "check_3")]},
    {"id": "H4", "item": "Loop breaker: 24-call cycle window; step 1 re-samples at 0.7 / 0.85 / 1.0 with a run cap "
                         "of 30; the loop mask and `edit_lines` off",
     "checks": _t(T_V2, "test_cycle_trigger_fires_on_a_repeat_within_the_window_and_resets_on_an_edit",
                  "test_cycle_trigger_judges_resampled_candidates_and_leaves_old_calls_out_of_the_window")
     + _t(T_MECH, "test_pinned_constants") + [("audit", "cycle")]},
    {"id": "H5", "item": "Sampling and budget: temperature 0.2, turn cap 60, one request at a time "
                         "(OLLAMA_NUM_PARALLEL=1), 3 neutral done rejections end a run",
     "checks": _t(T_MECH, "test_pinned_constants") + _t(T_SWEEP, "test_cell_runs_every_run_with_v2_and_the_pinned_settings")},
    # ---------------------------------------------------------------- G: gateway & done gate
    {"id": "G1", "item": "Only start-tree definitions become targets (a new file or a temporary helper never does; "
                         "a file absent at the start never falls back to the gateway's first-edit text)",
     "checks": _t(T_GW, "test_removing_a_definition_from_a_created_file_commits_nothing",
                  "test_removing_a_temporary_helper_of_an_existing_file_commits_nothing",
                  "test_deleting_a_start_tree_definition_still_commits_and_blocks",
                  "test_git_show_reader_treats_a_new_file_as_absent_without_fallback")
     + [("audit", "check_5")]},
    {"id": "G2", "item": "Blocked-done cap: 3 consecutive gateway blocks, then done goes to the neutral gate; any "
                         "applied edit resets it, except a scratch-test edit",
     "checks": _t(T_GW, "test_blocked_done_cap_lets_the_next_done_through",
                  "test_an_applied_edit_resets_the_blocked_done_count",
                  "test_a_scratch_test_edit_does_not_reset_the_blocked_done_count", "test_legacy_gateway_never_caps")
     + [("audit", "blocked_done_cap")]},
    {"id": "G3", "item": "An applied edit's definition changes are looked up on the pre-edit index, before the "
                         "static guard re-indexes",
     "checks": _t(T_GW, "test_whitespace_fixed_delete_is_resolved_before_the_reindex",
                  "test_legacy_whitespace_fixed_delete_misses_the_target")},
    {"id": "G4", "item": "PRISM's possible references are listed but never block done",
     "checks": _t(T_MECH, "test_possible_references_never_block_done")},
    {"id": "G5", "item": "Look-alike rule: an edit of a same-named non-reference is blocked once, then allowed; a "
                         "comment mention is free",
     "checks": [("pytest", "tests/test_prism_gateway.py::test_lookalike_edit_is_blocked_then_overridden"),
                ("pytest", "tests/test_prism_gateway.py::test_comment_mention_on_a_lookalike_line_is_free")]},
    {"id": "G6", "item": "The done gate and the gateway never name a target or hidden test; U never reads the prompt",
     "checks": _t(T_ARMS, "test_gate_names_no_target_and_no_hidden_test",
                  "test_u_never_reads_the_prompt_and_commits_a_rename_from_the_edit") + [("audit", "check_4")]},
    # ---------------------------------------------------------------- A: scoring & audits
    {"id": "A1", "item": "Move Option (a): the hidden tests and the move check follow the agent's chosen module "
                         "(`module_of`, nested layouts included)",
     "checks": _t(T_V2, "test_retarget_move_points_the_hidden_tests_and_the_move_check_at_the_agents_module",
                  "test_retarget_move_refuses_what_is_not_a_move_into_a_new_module",
                  "test_move_option_a_verified_on_the_four_smoke_move_runs", "test_module_of_nested_layout")
     + _t(T_PREP, "test_move_dry_check_nested_pydantic_ai_layout")},
    {"id": "A2", "item": "Outcome-gated: `resolved` needs done + every scored test + the derived check",
     "checks": _t(T_MECH, "test_outcome_is_gated_on_done")},
    {"id": "A3", "item": "Checks 3 / 4 / 5 per seed, check 5 including spurious commits",
     "checks": _t(T_SMOKE, "test_audit_fails_on_a_leak_and_a_missed_commit")
     + _t(T_SWEEP, "test_run_record_counts_gateway_events_cycles_mismatches_and_scratch")
     + [("audit", "check_3"), ("audit", "check_4"), ("audit", "check_5")]},
    {"id": "A4", "item": "Audit reports go to a caller-given folder; a committed report is never overwritten",
     "checks": _t(T_SWEEP, "test_audit_never_overwrites_a_committed_report",
                  "test_audit_writes_to_the_callers_report_dir")},
    {"id": "A5", "item": "Resume and soft stop: continue at the first unfinished run; no pair after 10.5 h or past "
                         "11 h; a run killed at 11.25 h is not a failure; 2 failures give a run up; every finished run pushed at once "
                         "(retried pushes); v1's new filters pushed as soon as computed",
     "checks": _t(T_SWEEP, "test_resume_continues_with_the_first_unfinished_run",
                  "test_a_run_is_given_up_after_two_failures_but_a_kill_does_not_count",
                  "test_soft_stop_and_the_run_estimate",
                  "test_cell_pushes_every_run_halts_on_check_3_and_pushes_new_filters",
                  "test_push_retries_transient_failures") + [("audit", "given_up")]},
    {"id": "A6", "item": "This checklist: every named test exists; the document is generated from the manifest; the "
                         "post-run section is in every status report",
     "checks": _t(T_MECH, "test_manifest_tests_exist", "test_checklist_doc_is_generated_from_the_manifest",
                  "test_post_run_checklist_section")},
    {"id": "A7", "item": "Paper wording matches the live architecture (§16.20); each failing post-run row is read "
                         "and explained before the next session",
     "checks": [("manual", "per session: read SWEEP_STATUS.md's checklist; at write-up: §16.20 vs the paper")]},
]


def missing_tests(root: str = ROOT) -> list[str]:
    """The `pytest` references whose file or test function does not exist."""
    out = []
    for it in ITEMS:
        for kind, ref in it["checks"]:
            if kind != "pytest":
                continue
            path, name = ref.split("::")
            p = os.path.join(root, path)
            if not os.path.exists(p) or not re.search(rf"^def {re.escape(name)}\(", open(p).read(), re.M):
                out.append(ref)
    return out


# ------------------------------------------------------------------------------------------------ post-run
def _audit_values(status: dict | None, smoke: dict | None) -> dict:
    """audit key -> (ok: bool | None, detail). From the sweep's status record (`status`) or a smoke audit (`smoke`)."""
    v: dict = {}
    if status is not None:
        by_seed = status.get("checks_by_seed") or {}
        for k, name in (("check_3", "3_context"), ("check_4", "4_leaks"), ("check_5", "5_gateway")):
            fails = {s: c[name].get("runs_failing", []) for s, c in by_seed.items() if not c[name]["pass"]}
            v[k] = (not fails if by_seed else None, f"failing by seed: {fails}" if fails else
                    f"{len(by_seed)} seed(s) audited")
        cum = status.get("cumulative") or {}
        fp = cum.get("filter_parity") or {}
        v["filter_parity"] = (None, "no pair yet") if not fp else (
            not fp["failing"], f"{fp['pairs']} pair checks, {len(fp['failing'])} failing")
        made = sum((cum.get(a) or {}).get("scratch", {}).get("scratch_created", 0) for a in LIVE_TOOLS)
        gone = sum((cum.get(a) or {}).get("scratch", {}).get("scratch_removed", 0) for a in LIVE_TOOLS)
        v["scratch_removed"] = (gone >= made if cum else None, f"{made} created, {gone} removed before scoring")
        g = cum.get("gateway") or {}
        v["blocked_done_cap"] = (None, f"{g.get('blocked_done_cap', 0)} cap hit(s); "
                                       f"{g.get('not_in_start', 0)} not_in_start skipped; "
                                       f"{g.get('target_unresolved', 0)} target_unresolved (informational)")
        cyc = {a: (cum.get(a) or {}).get("cycle") for a in LIVE_TOOLS}
        v["cycle"] = (None, f"{cyc} (informational)")
        v["given_up"] = (not status.get("given_up"), f"given up: {status.get('given_up') or 'none'}")
    elif smoke is not None:
        c = smoke["checks"]
        v["check_3"] = (c["3_context"]["pass"], "")
        v["check_4"] = (c["4_leaks"]["pass"], f"{len(c['4_leaks']['runs_failing'])} run(s) failing")
        v["check_5"] = (c["5_gateway"]["pass"], f"{[x['run'] for x in c['5_gateway']['runs_failing']]}")
    return v


def post_run_rows(status: dict | None = None, smoke: dict | None = None) -> list[dict]:
    """One row per (item, audit key) the results can answer: PASS / FAIL / INFO / NOT RUN."""
    vals = _audit_values(status, smoke)
    rows = []
    for it in ITEMS:
        for kind, key in it["checks"]:
            if kind != "audit" or key not in vals:
                continue
            ok, detail = vals[key]
            rows.append({"id": it["id"], "key": key, "item": it["item"],
                         "result": "INFO" if ok is None and "informational" in detail else
                         "NOT RUN" if ok is None else "PASS" if ok else "FAIL", "detail": detail})
    return rows


def post_run_markdown(status: dict | None = None, smoke: dict | None = None) -> str:
    rows = post_run_rows(status, smoke)
    L = ["", "## Mechanism checklist (post-run; `mechanisms.py`, `" + DOC + "`)", "",
         "| item | audit | result | detail |", "|---|---|---|---|"]
    L += [f"| {r['id']} | `{r['key']}` | {r['result']} | {r['detail'][:300]} |" for r in rows]
    n_fail = sum(r["result"] == "FAIL" for r in rows)
    L += ["", f"{n_fail} failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual "
              f"items: {', '.join(i['id'] for i in ITEMS if any(k == 'manual' for k, _ in i['checks']))}."]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------ the document
def coverage() -> dict:
    by_kind = {k: sum(1 for it in ITEMS if any(c == k for c, _ in it["checks"])) for k in KINDS}
    auto = sum(1 for it in ITEMS if any(c != "manual" for c, _ in it["checks"]))
    only_manual = [it["id"] for it in ITEMS if all(c == "manual" for c, _ in it["checks"])]
    return {"items": len(ITEMS), "automated": auto, "manual_only": only_manual, "by_kind": by_kind,
            "pytest_refs": sum(c == "pytest" for it in ITEMS for c, _ in it["checks"])}


def render_doc() -> str:
    cov = coverage()
    L = ["# No-anchor mechanism checklist",
         "",
         "Generated from `harness/experiments/r4/noanchor/mechanisms.py` (`python -m "
         "harness.experiments.r4.noanchor.mechanisms --write-doc`). Do not edit by hand: "
         "`tests/test_noanchor_mechanisms.py` fails when this file and the manifest differ, and when a named test does "
         "not exist. Design record: `NO_ANCHOR_DESIGN.md` §16.21.",
         "",
         "**How each item is checked:**",
         "- **pytest:** a named test, run with `python3 -m pytest -q tests/test_noanchor*.py`. Tests in "
         + ", ".join(f"`{s}`" for s in SLOW_SUITES) + " are in the slow PRISM suites (several minutes each); "
         "run them when the code they cover changes.",
         "- **preflight:** the Kaggle cell checks it before any GPU time and stops on a failure.",
         "- **audit:** checked on the finished runs; the result is the \"Mechanism checklist\" section of "
         "`SWEEP_STATUS.md` (every session) and `SMOKE_AUDIT.md`.",
         "- **manual:** left to a person.",
         "",
         f"**Coverage:** {cov['items']} items. {cov['automated']} have at least one automated check, and "
         f"{len(cov['manual_only'])} are manual only ({', '.join(cov['manual_only']) or 'none'}). Items per kind: "
         + ", ".join(f"{k} {v}" for k, v in cov["by_kind"].items()) + f". {cov['pytest_refs']} test references.",
         "",
         "**PRISM_GW_U's live tools** (besides the shared tools): "
         + ", ".join(f"`{t}`" for t in LIVE_TOOLS["PRISM_GW_U"]) + ". **BASE_IDE's:** "
         + ", ".join(f"`{t}`" for t in LIVE_TOOLS["BASE_IDE"]) + "."]
    for g, title in GROUPS.items():
        L += ["", f"## {g}. {title}", "", "| id | mechanism | checked by |", "|---|---|---|"]
        for it in (x for x in ITEMS if x["id"].startswith(g)):
            checks = "<br>".join(f"**{k}:** `{r}`" if k == "pytest" else f"**{k}:** {r}" for k, r in it["checks"])
            L.append(f"| {it['id']} | {it['item']} | {checks} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    import sys
    if "--write-doc" in sys.argv:
        open(os.path.join(ROOT, DOC), "w").write(render_doc())
    print(coverage())
    print("missing tests:", missing_tests())
