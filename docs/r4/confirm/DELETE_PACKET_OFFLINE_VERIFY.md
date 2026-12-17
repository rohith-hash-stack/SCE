# Delete packet (D1–D3): offline verification

This is a prototype of three task-agnostic Delete improvements, prompted by `QUALITY_AND_DELETE_AUDIT.md` (`731eb225`), and checked offline only. No Kaggle or GPU job was run.

The frozen confirmation record is untouched:
- `reports/r4/confirm_shard1..6/`
- `docs/r4/confirm/REPORT.md`
- `docs/r4/confirm/QUALITY_AND_DELETE_AUDIT.md`

## Summary

- **D1, the upfront deletion packet.**
  - **When it fires:** on the edit that removes the target, in all 14 failed Delete runs, at the same turn the deletion happened.
  - **What it shows:** the whole deleted code, with no 30-line cut, so all 57 lines of `_get_args_for_reloading` and the `arg_refs` branch of `get_type_ref` are visible. It also lists the imports, constants and callees the body actually used.
  - **Timing against the call-site rewrites:** it came before the first call-site rewrite in 11 of the 14 runs. The 3 exceptions are explained in §3.
  - **bd-delete-01:** the packet lists the real dependencies of `get_type_ref` and never `get_ref`. It arrives before the first `get_ref` swap in all 5 runs that made that swap.
- **D2, the same-name helper lookup.** It lists `src/packaging/_ranges.py:306: def _coerce_version(...)` in all 5 failed bd-delete-05 runs. In 4 of them this was before any call site was rewritten.
- **D3, the test-timeout warning.**
  - **When it fires:** on every logged test timeout in the 3 failed bd-delete-08 runs (8 of 8).
  - **What it names:** the changed caller line (`subprocess.call(sys.argv, …)` or `args = sys.argv`) in `_reloader.py`, with the hint that a hang points to changed source behaviour.
  - **Where else:** on none of the other 87 PRISM_GW_N runs.
- **Budget.** Over all 90 PRISM_GW_N runs, mean prompt tokens per turn rise from 6,269 to 6,400 (+2.1%). The rise is confined to the 21 Delete runs (+6.1%); Move, Signature and Hidden-rename runs are unchanged (0.00%). The largest single-turn addition is 1,982 tokens (bd-delete-08/905). These token counts are the replay's own measure (see §1.4).
- **What this does not show.** The replay holds the model's replies fixed. It shows that the right information arrives at the right turn and what it costs, not whether the model would act on it. That needs model runs.

## 1. What was built

### 1.1 Where the code is

Everything is behind one switch, `Gateway.delete_packet`. It is off by default and only works on top of `loop_fixes`. With the switch off, PRISM_GW_N and every other arm behave exactly as before, and no arm turns the switch on yet.

| File | What changed |
|---|---|
| `src/prism/gateway/gateway.py` | `capture_delete_facts`, `_delete_packet`, `_source_changes`, `_timeout_note`, and the hooks in `after()`. With the switch on, F2's checklist shows the whole deleted code (cap 200 instead of 30). |
| `harness/experiments/r3/tools.py` | `ToolLayer.symbol_facts(symbol)`: the callees and same-name definitions, read from PRISM's index. |
| `harness/experiments/r3/runner.py` | `delete_packet_gateway(gateway, layer)`: PRISM_GW_N's gateway with D1–D3 on. Only the replay calls it. |
| `tests/test_prism_loopfix.py` | 6 new tests (15 in the file). |

### 1.2 Behaviour

**D1, the upfront deletion packet.**

What it contains:
- **Before the run starts:** the gateway records the target's dependencies from the pre-edit AST of its file:
  - each name the body reads that is bound by a module-level import, together with that import statement;
  - same-file helpers, shown whole up to 12 lines, otherwise only their `def` line;
  - module constants.
- **From PRISM's graph:** the resolved callees in other files, each with `file:line` and its `def` line. Calls matched only by name are left out.
- **When the target is removed from its file:** the agent's own non-test edits so far, as they read now. This uses the same rule as F2's pointer: the `def` is gone and its body is not elsewhere.

When it is shown:
- in the answer to the edit that removed the target, so the agent sees it before its next action;
- once per run;
- for delete tasks only.

The deleted code is shown whole, up to a 200-line guard. No function in the task set comes close to that.

**D2, the same-name helper lookup.** It goes in the same note as D1.

What it lists:
- every other function or method with the target's bare name in PRISM's pre-edit symbol index (`candidates_for_simple_name`);
- test files are left out, and so is the target itself;
- each is shown as `file:line` with its `def` line, at most 6.

How the hint is worded: it does not claim the helper is equivalent. It asks the agent to read it first, then choose between importing it and rewriting the code at each call site.

Without an index (the unit tests), a `git grep` for `def <name>` stands in for it.

**D3, the test-timeout source-diff warning.**

When it fires:
- on any `run_tests` answer that says the run was stopped: `produced no results (exit 124)`, `it was stopped after N`, or `(stopped after N s)`;
- only once source files have changed since the start;
- in every task family.

What it lists:
- each changed range in non-test Python files, comparing the file before its first edit with now;
- ranges at most 2 lines apart are merged;
- at most 8 ranges, each with up to 3 of its lines as they read now, or "N line(s) removed here".

It adds: "A test that hangs usually means changed source code now behaves differently …, not that the test file is wrong."

If the same changes time out again, a one-line reminder replaces the full list.

### 1.3 Unit tests

`tests/test_prism_loopfix.py`, 15 tests, all pass. The 6 new ones:

| Test | What it checks |
|---|---|
| `test_d1_packet_on_the_deleting_edit_has_the_full_code_and_what_it_used` | The packet is not shown before the target is gone; it is shown once on the deleting edit. The 55-line body is shown whole. It lists imports (`import os`, `from pkg.util import norm as _norm`), a constant, a same-file helper's code, a same-name definition outside tests (test file left out) and the agent's earlier replacement. An unused function is not listed. |
| `test_d1_d2_use_prism_index_facts_when_given` | Index callees are listed with their `def` line. A same-file helper is listed once. Index homonyms in test files are left out. |
| `test_d3_timeout_after_source_edits_names_the_changed_source_lines` | No note before any change, or when only a test file changed. Then the changed source line and the hint. A repeat with the same changes gets the short reminder; a passing run gets nothing. |
| `test_d3_applies_to_every_family` | It also fires on a signature task. |
| `test_d1_d3_are_off_by_default` | Nothing changes without the switch. |
| `test_d1_checklist_shows_the_deleted_code_whole` | F2's checklist shows all 55 lines with the switch on. |

The related suites also pass, 91 tests in all: `test_prism_gateway`, `test_gateway_families`, `test_prism_menu`, `test_r3_loop`, `test_r3_shared_tools_edit` and `test_tools_test_file_rule`.

### 1.4 How the replay works

The replay uses the method of `LOOPFIX_VERIFY.md`, adapted by `docs/r4/confirm/delete_packet/replay_dp.py`.

What is held fixed:
- **Agent replies:** each run's recorded replies are replayed through the harness's own `run_task`, under harness version 3, with PRISM_GW_N's tools and gateway.
- **Test results:** `run_tests` returns its recorded answer, which is the logged 300-character head.
- **done gate:** the gate returns its recorded verdict.

Two variants:
- **P:** D1–D3 on.
- **N:** unchanged PRISM_GW_N.

Runs replayed:
- **The 14 failed Delete runs:** 8 PRISM_GW_N and 6 BASELINE_LSP, replayed under P.
  - The BASELINE replays ask a different question: what would PRISM's gateway have shown on the same actions? BASELINE's 2 `find_references` and 2 `run_shell` calls get an unknown-tool answer in the replay; neither edits a file.
- **The token comparison:** all 90 PRISM_GW_N runs under P, and the 21 Delete runs also under N. In the other 69 runs P added no note at all (checked per run), so P's prompts there are N's by construction.

How prompt tokens are measured: the prompt as rendered for the model, counted with the replay tokenizer, the same measure as `LOOPFIX_VERIFY.md` §6.3. It is not the logged `prompt_tokens`, so compare P with N here, not with the study's 7,190 per turn.

Completeness: 96 + 21 replays, every one to its last recorded turn, with no errors.

Outputs:
- the per-run summary, `reports/r4/delete_packet_verify/summary.json`;
- the P and N logs of the bd-delete-01, 05 and 08 runs, in the same directory;
- the analysis script, `docs/r4/confirm/delete_packet/analyze.py`.

## 2. The 14 failed Delete runs

"Def gone" is the turn the edit removed the target. "Call-site edits" are applied non-test edits other than that one.

| Run | Def gone = packet turn | First call-site edit | Call-site edits before / after packet | Whole body | What the run needed, and whether it arrived in time |
|---|---|---|---|---|---|
| bd-delete-01 / BASELINE 904 | 14 | 17 | 0 / 8 | yes | Real dependencies listed (`get_origin`, `get_args`, `is_generic_alias`, `typing_objects`, `_repr`, `display_as_type`); no `get_ref`; `arg_refs` branch shown. First `get_ref` swap at turn 24: **after the packet** |
| bd-delete-01 / BASELINE 905 | 9 | 10 | 0 / 8 | yes | Same packet. This run inlined a short form that drops the generic-args branch; the packet shows that branch whole: **in time** |
| bd-delete-01 / BASELINE 906 | 12 | 13 | 0 / 7 | yes | Same. First `get_ref` swap at turn 14: **after the packet** |
| bd-delete-01 / PRISM 904 | 10 | 11 | 0 / 9 | yes | Same. `get_ref` swap at turn 12: **after the packet** |
| bd-delete-01 / PRISM 905 | 17 | 18 | 0 / 8 | yes | Same. `get_ref` swap at turn 22: **after the packet** |
| bd-delete-01 / PRISM 906 | 15 | 16 | 0 / 8 | yes | Same. `get_ref` swap at turn 17: **after the packet** |
| bd-delete-05 / BASELINE 905 | 22 | 40 | 0 / 8 | yes | `_ranges.py:306` listed: **in time** (18 turns before the first rewrite) |
| bd-delete-05 / BASELINE 906 | 29 | 30 | 0 / 9 | yes | `_ranges.py:306` listed: **in time** |
| bd-delete-05 / PRISM 904 | 19 | 23 | 0 / 13 | yes | `_ranges.py:306` listed: **in time** |
| bd-delete-05 / PRISM 905 | 14 | 24 | 0 / 10 | yes | `_ranges.py:306` listed: **in time** |
| bd-delete-05 / PRISM 906 | 25 | 13 | 6 / 8 | yes | `_ranges.py:306` listed, and the packet also lists the 6 replacements already made. **Late:** this run rewrote call sites before deleting the def |
| bd-delete-08 / BASELINE 905 | 11 | 12 | 0 / 1 | yes | Packet before the `args = sys.argv` edit, with line 176 (`[sys.executable, *sys.orig_argv[1:]]`). D3 at both timeouts (turns 17, 23), naming `_reloader.py:216 args = sys.argv`: **in time** |
| bd-delete-08 / PRISM 904 | 7 | 6 | 1 / 0 | yes | Caller already edited at turn 6, so the packet at turn 7 is one turn late. It lists that edit (`_reloader.py:218: exit_code = subprocess.call(sys.argv, …)`) next to the full code. D3 at all 4 timeouts (turns 10, 13, 20, 26): the full note at turn 10 names the same line, and reminders follow. In the logged run the agent turned to the test files instead |
| bd-delete-08 / PRISM 905 | 7 | 6 | 1 / 0 | yes | Same as 904. D3 at both timeouts (turns 10, 13) |

### 2.1 Totals

| Check | Result |
|---|---|
| Packet on the deleting edit | 14 / 14 |
| Deleted code shown whole | 14 / 14 (the F2 checklist also whole: 8 / 8 checklist events) |
| bd-delete-01: real dependencies listed and no `get_ref` | 6 / 6 |
| bd-delete-01: packet before the `get_ref` swap | 5 / 5 runs that swapped |
| bd-delete-05: `_ranges._coerce_version` listed | 5 / 5 |
| bd-delete-05: listed before any call-site rewrite | 4 / 5 |
| bd-delete-08: D3 on each logged timeout | 8 / 8 timeouts in 3 / 3 runs |
| bd-delete-08: D3 names the changed caller line | 3 / 3 runs |
| Packet before the first call-site edit, all 14 runs | 11 / 14 (exceptions: bd-delete-05 / PRISM 906, bd-delete-08 / PRISM 904 and 905) |

### 2.2 Where D1–D3 fired across all 90 PRISM_GW_N runs

| Note | Runs |
|---|---|
| Packet | the 21 Delete runs only, once each |
| D3 | the 2 failed PRISM bd-delete-08 runs only (6 notes: 2 full, 4 one-line reminders) |
| Move, Signature, Hidden renames | no note (69 runs) |

D3's 6 notes: in both runs the first note (turn 10) was full. The later ones (904: turns 13, 20, 26; 905: turn 13) were one-line reminders, because between timeouts only test files changed. In the BASELINE replay of bd-delete-08/905, turn 17 was full and turn 23 a reminder. The other runs logged no timeout after a source edit.

**Packets on the 4 Delete tasks that both arms solve (03, 04, 06, 10):**
- **Size:** 185–292 tokens.
- **Dependencies listed:** one or two each (`Request`, `typing` with `_UNKNOWN_VALUES`, `WSGIEnvironment`, `dt`).
- **Same-name definitions:** none, because none exist for these targets.
- **Methods:** bd-delete-03's target is a method (`Context.request`), and the packet works for it.

## 3. Limits

1. **The packet is tied to the deletion turn.** If a run rewrites call sites before deleting the definition, the guidance comes late:
   - bd-delete-05 / PRISM 906 made 6 rewrites first;
   - in bd-delete-08 / PRISM 904 and 905, the caller was edited one turn before the deletion.

   In those runs the packet lists the replacements already made next to the full code, but it cannot prevent them. To cover this case, a variant could fire on the first applied edit to a tracked call site of a delete target, as well as on the deletion. That would be a change to the trigger, outside this prototype, and was not tested.
2. **Dependencies cover module-level names, plus callees from the graph.** Attributes on `self` or `cls` inside a deleted method (sibling methods, attributes) are not listed separately. Any that the graph resolved as callees still appear.
3. **D2 lists same-name definitions without judging them.** It does not check that a homonym does the same thing. The note asks the agent to read it first; the `_ranges` helper happens to be equivalent, but another repository's might not be.
4. **The replay cannot show behaviour change.** Whether the model imports the listed helper, copies the shown branch, or acts on the timeout hint can only be measured by model runs.

## 4. Cost

Mean prompt tokens per turn, replay measure, P against N:

| Family | Runs | Runs with a note | N per turn | P per turn | Change |
|---|---|---|---|---|---|
| All | 90 | 21 | 6,269 | 6,400 | +130 (+2.08%) |
| Delete | 21 | 21 | 6,635 | 7,040 | +6.11% |
| Move | 24 | 0 | 4,826 | 4,826 | 0.00% |
| Signature | 21 | 0 | 4,550 | 4,550 | 0.00% |
| Hidden renames | 24 | 0 | 7,533 | 7,533 | 0.00% |

The largest single-turn addition per Delete task:

| Task | Largest addition (tokens) |
|---|---|
| bd-delete-01 | 867–921 |
| bd-delete-05 | 326–502 |
| bd-delete-08 | 1,026–1,982 |
| other Delete tasks | 185–292 |

For bd-delete-08 the packet is about 1,000 tokens, carrying the 57-line body, and the timeout notes add more. The packet stays in the history once shown, so its cost repeats on every later turn of the run. Run means rise by 112–1,155 tokens per turn, the most in bd-delete-08/905 (7,609 → 8,764).

## 5. Addendum: the early call-site trigger (commit `aa300ac0`)

### 5.1 What changed

D1/D2 now fire once per target on whichever comes first:
- **the first applied edit that changes or removes a line holding one of PRISM's confirmed uses of the target.** These are the rows of `reference_places` whose label is not `definition`, `import*` or `export*`, recorded at the start and followed across edits like the gateway's other tracked lines.
- **the edit that removes the target from its file**, as before.

When the call-site edit comes first, the note opens "you are replacing a use of `Q`, which this task removes". Its content is the same as before: the full pre-edit code, what the code used, same-name definitions, and the agent's edits so far, including the one just made. The intervention records which trigger fired (`trigger`: `call site` / `deletion`). D3 is unchanged.

The arm `PRISM_GW_P` turns the switch on (`runner.delete_packet_gateway`). Its prompt and tool definitions are byte-identical to PRISM_GW_N's.

### 5.2 Unit tests

`tests/test_prism_loopfix.py`, 17 tests, all pass. Two are new:

| Test | What it checks |
|---|---|
| `test_d1_packet_fires_on_the_first_call_site_edit_before_the_deletion` | An edit elsewhere in the file does not fire. The edit of the target's call site fires the packet, with the full code, the same-name definition and the edit just made, and with `trigger == "call site"`. The later deletion does not fire again. |
| `test_d1_an_import_edit_alone_does_not_fire_the_packet` | An import edit alone does not fire; the deletion does, with `trigger == "deletion"`. |

The related suites also pass: 101 tests across the gateway, menu, loop, edit and baseline-tool test files.

### 5.3 Replay

The method is §1.4's, on 27 runs:
- the 14 failed Delete runs;
- the other 13 PRISM_GW_N Delete runs, which were solved in the study.

Summary: `reports/r4/delete_packet_verify/early/early_summary.json`.

| Run | Packet turn (trigger) | Deletion-only packet turn (§2) | First source edit | Deletion |
|---|---|---|---|---|
| **bd-delete-05 / PRISM 906** | **13 (call site)** | 25 | 13 | 25 |
| **bd-delete-08 / PRISM 904** | **6 (call site)** | 7 | 6 | 7 |
| **bd-delete-08 / PRISM 905** | **6 (call site)** | 7 | 6 | 7 |
| bd-delete-08 / PRISM 906 (solved) | 5 (call site) | 6 | 5 | 6 |
| bd-delete-06 / PRISM 904–906 (solved) | 7, 6, 7 (call site: the test file's use, edited first) | 8, 7, 8 | 8, 7, 8 | 8, 7, 8 |
| the other 18 runs | unchanged (deletion): the deletion was their first edit | same | same | same |

**What changed for the 3 runs the trigger was meant for:**
- **bd-delete-05 / 906:** the packet, with `src/packaging/_ranges.py:306: def _coerce_version(...)`, arrives with the first of the 7 call-site rewrites (turn 13) instead of after all of them (turn 25).
- **bd-delete-08 / 904 and 905:** the packet arrives on the caller edit itself (turn 6), one turn before the deletion. It shows all 57 lines, including line 176 `return [sys.executable, *sys.orig_argv[1:]]`, beside the edit just made (`_reloader.py:274: exit_code = subprocess.call(sys.argv, …)`).

**Before or after the first rewrite?** The packet is part of the answer to that first call-site edit. The model therefore sees it before its next action: before every later rewrite and before the deletion.
- **bd-delete-05 / 906:** 6 of 7 rewrites come after the packet.
- **bd-delete-08:** there is one call site, so its rewrite is the trigger; the packet shows it next to the original code.

Arriving before the first rewrite would need a note before any edit, for example on the first read of the target. That is outside this request and was not built.

**Coverage:** in all 27 runs the packet arrives no later than the first source edit. The D3 notes and the bd-delete-01 / 05 content checks are unchanged from §2.

### 5.4 Cost

On the 21 PRISM_GW_N Delete runs (877 turns), prompt tokens per turn:

| Variant | Tokens per turn |
|---|---|
| N | 6,635 |
| D1–D3, deletion trigger only | 7,040 |
| D1–D3, early trigger | 7,047 |

The early trigger moves the same note earlier, so it adds 7 tokens per turn. Over all 90 runs: 6,269 → 6,402 per turn (+2.1%). The other families are unchanged: none of the three notes fires there.
