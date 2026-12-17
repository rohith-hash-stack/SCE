# Main study (V3 harness): final report

**Setup.**
- 30 tasks × 3 seeds (801–803) × 2 arms = 180 runs, all scored: 0 errors, 0 missing, 0 protocol deviations.
- Arms: BASELINE_LSP (jedi references, semantic search, ast-grep, shell) and PRISM_GW_C (PRISM graph tools plus gateway).
- Harness V3: V2 plus loop breaker Step 1, with `edit_lines` off.
- Code pin `966e0e15`; config sha `1e2c5dbf…`; plan sha `5669a4ef…` (`PLAN.md`).
- Quality: frozen local evaluator (commit `394b44f3`) on all 180 runs. Each shard produced 240 ok checks with no errors.

Sources:
- `reports/r4/v3_main_analysis/analysis.json`: primary analysis.
- `reports/r4/v3_main_analysis/report_tables.json`: tables below, built with `docs/r4/main_v3/report_tables.py`.
- `reports/r4/v3_main_shard{1..6}_quality/`: findings.

## 1. Verdict

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Solved | 72/90 (80%) | **77/90 (86%)** |
| Mean turns | 37.3 | **29.0** |
| Mean tokens | **211K** | 248K |
| Mean minutes | 6.4 | 6.8 |

Primary estimate (mean per-task difference, PRISM − BASELINE): **d = +0.056, 95% CI [−0.056, +0.189]**.

**Pre-registered verdict: INCONCLUSIVE.**
- GO needed d ≥ +0.10 with a CI lower bound > 0. NO-GO needed a CI upper bound < +0.10.
- 6 tasks favour PRISM, 6 favour BASELINE, and 18 are tied.
- The deduplicated and undeduplicated estimates agree.
- Settling a NO-GO at this effect size would take about 225 tasks.

## 2. Solve rate, patch precision, efficiency: side by side

### All runs

| Family | Arm | Solved | Turns | Tokens | Broken repo tests (runs) | Lint / run | Out-of-scope files / run |
|---|---|---|---|---|---|---|---|
| **All** | BASELINE | 72/90 | 37.3 | 211K | 18 | 1.53 | 0.93 |
| | PRISM | **77/90** | **29.0** | 248K | **16** | **0.93** | **0.02** |
| Rename | BASELINE | 14/24 | 56.1 | 342K | 6 | 1.62 | 2.46 |
| | PRISM | **23/24** | **34.5** | 340K | 4 | **0.00** | **0.00** |
| Signature | BASELINE | **20/21** | 30.9 | **154K** | 4 | 0.33 | 0.71 |
| | PRISM | 18/21 | 28.0 | 228K | 3 | **0.00** | **0.00** |
| Move | BASELINE | 22/24 | 23.9 | 107K | 3 | 3.00 | 0.42 |
| | PRISM | 22/24 | **17.6** | 114K | 2 | 2.62 | 0.08 |
| Delete | BASELINE | **16/21** | 37.6 | **236K** | **5** | 0.95 | 0.00 |
| | PRISM | 14/21 | 36.7 | 315K | 7 | 1.00 | 0.00 |

### Solved runs only

This table shows patch precision when the task passed.
- *File F1*: overlap between the files changed and the answer key's files.
- *Function F1*: the same overlap at function level.

| Family | Arm | Turns | Tokens | File F1 | Function F1 | Files changed | Broken repo tests (runs) | Lint / run |
|---|---|---|---|---|---|---|---|---|
| **All** | BASELINE (72) | 31.6 | **163K** | 0.744 | 0.738 | 5.69 | 4 | 0.92 |
| | PRISM (77) | **24.0** | 183K | **0.817** | **0.764** | **4.99** | 4 | **0.83** |
| Rename | BASELINE | 53.3 | 315K | 0.776 | **0.816** | 9.07 | 0 | 0.00 |
| | PRISM | **33.3** | 315K | **0.897** | 0.776 | **6.13** | 3 ⚠ | 0.00 |
| Signature | BASELINE | 29.4 | 143K | 0.724 | 0.752 | 5.25 | 3 | 0.35 |
| | PRISM | **22.7** | 143K | **0.780** | **0.807** | **4.44** | **0** | **0.00** |
| Move | BASELINE | 20.6 | 77K | 0.890 | 0.976 | 6.41 | 1 | 2.50 |
| | PRISM | **13.7** | **65K** | **0.930** | **0.991** | **5.86** | **0** | 2.77 |
| Delete | BASELINE | 30.6 | **174K** | 0.539 | 0.327 | 2.31 | **0** | 0.25 |
| | PRISM | **26.4** | 201K | 0.551 | 0.332 | 2.43 | 1 | 0.21 |

⚠ All 3 are p3-hidden-07; see §3.3.

No security findings were raised in any run. A complexity increase appears in BASELINE 5 runs vs PRISM 4, all in the Delete family.

### What the tables say

- **Fewer turns.** PRISM uses about 22% fewer turns overall and about 24% fewer on solved runs. It is faster in every family, and on Rename it needs 39% fewer turns.
- **More tokens.** PRISM still spends about 17% more tokens. Its tool outputs (graph context, worklists) are larger per turn. The worst gap is Delete (+33%).
- **Tighter patches.** PRISM's patches match the answer key better (file F1 0.817 vs 0.744) and touch fewer files (5.0 vs 5.7 on solved runs).
- **Narrower reach, not just cleaner edits.** PRISM's near-zero out-of-scope files are partly cleaner edits and partly narrower reach. Of BASELINE's 84 out-of-scope file edits:
  - 49 were **docs** (`.rst`/`.md`, e.g. `docs/topics/spiders.rst`, `CHANGES.rst`);
  - 7 were non-Python sources (`.pyi` stubs, a `.tmpl` template);
  - 22 were tests;
  - only 6 were unrelated `.py` files.
  Many of these are *useful* updates the answer key happens not to include. "Out of scope" therefore means "outside the answer key", not "junk".
- **Lint.** Leftover lint is lower for PRISM: 0.93 vs 1.53 per run, and 2 vs 6 runs with high-severity lint. Most of the remaining lint on both arms is in Move tasks, where moved code carries its existing import style.

## 3. Where PRISM's awareness fell short

### 3.1 The four PRISM-trailing Delete/Signature runs

These are the runs where PRISM failed and BASELINE solved the same task on the same seed. That makes up the whole Delete/Signature gap: −2 tasks per family.

| Run | What PRISM gave the AI | What went wrong | Cause |
|---|---|---|---|
| bd-delete-05, seed 802 | Full function body at turn 1. `find_references`: 6 refs covering all 7 places. | 44 read turns before acting. The function was deleted at turn 21 *before* its callers were fixed. Caller edits then hit gateway syntax blocks. Turn cap reached with 3 of 7 places pending, so the remaining sites raise `NameError` and 419 repo tests break. | AI: over-exploration and wrong edit order. PRISM had every reference. |
| bd-delete-08, seed 801 | All 4 places at turn 1. `change_context` at turn 10 showed the exact code, `return [sys.executable, *sys.orig_argv[1:]]`. | The AI wrote `[sys.executable] + sys.argv[1:]` (`argv` instead of `orig_argv`), in the source and in the test. 3 reloader tests fail. The same mis-copy happened in V2. | AI: mis-copied code PRISM had shown it. |
| bd-signature-03, seed 803 | 0 resolved references and 4 "possible" ones: calls on untyped receivers, most of them the standard library's `datetime.astimezone`. | The AI grep'd and converted calls itself. A collateral edit turned `dt_datetime.now().astimezone().tzinfo` into `...astimezone()`, dropping `.tzinfo`, so `test_fromtimestamp` fails. | AI: careless edit. PRISM's weak result here is a real limit (untyped receivers), but it did not cause the failure. |
| bd-signature-05, seed 802 | All 25 places; the worklist named the pending ones until the end. | 18 of 35 edits failed (old text didn't match the file). Turn cap with 5 places pending in `typeddicts.py`, so 17 tests break. | AI: edit mechanics and volume. PRISM had everything. |

**Conclusion: in all four runs the AI ignored or misused what PRISM gave it. None was a PRISM blind spot.**

The failure modes are model-side:
- reading instead of acting;
- deleting before fixing callers;
- mis-copying code it had been shown;
- edit text that no longer matches the file.

The broader numbers fit. On Delete, PRISM's *failed* runs also broke more repo tests (7 vs 5 runs), because a half-finished delete leaves dangling references.

### 3.2 Real PRISM limits seen in this study

1. **Untyped receivers** (bd-signature-03, and bd-signature-07 in V2). When the receiver of `x.method()` has no inferable type, PRISM can only list "possible" references. That is honest, but it gives the AI no more than grep would.
2. **Non-Python text that holds code** (p3-hidden-07, §3.3). Code inside templates, strings, docs and `.pyi` stubs is outside PRISM's graph. BASELINE's grep reaches these files; PRISM does not.

### 3.3 p3-hidden-07: "solved" but broken

The task: rename class `Rule` to `RuleImpl` in scrapy.

PRISM solved it 3/3, matching the answer key exactly (4 files). But `Rule` is also used in two places PRISM's graph cannot see:
- `scrapy/templates/spiders/crawl.tmpl`, a spider template that imports `Rule`;
- spider source embedded as strings in `tests/test_command_parse.py`.

So after PRISM's rename:
- **29 repo tests fail** in every PRISM run;
- `scrapy genspider -t crawl` would generate a spider that fails to import.

The answer key has the same gap, so the scorer marked these runs resolved.

BASELINE found and updated the template, the docs and the test file in all 3 runs. It still failed the task each time by hitting the turn cap, after 8 files of edits.

This is the clearest case in the study of PRISM giving the AI *less* repository-wide awareness than plain search.

## 4. Why BASELINE is strong now

| Harness | BASELINE | PRISM |
|---|---|---|
| V1 | 71% | ~84% |
| V2 (`edit_lines` on) | 63% | ~84% |
| V3 (this study) | **80%** | **86%** |

The harness is neutral and uses no PRISM data. V3's loop breaker cut repeated-action loops, and removing `edit_lines` removed a tool that hurt BASELINE most. Together they took BASELINE from 63% to 80%, while PRISM stayed about where it was. The harness fixes closed most of the gap that PRISM's tooling had been covering. What remains is concentrated in hidden-dependency renames (+0.375, CI [+0.083, +0.708]).

## 5. Recommendations

1. **Make PRISM's reference search reach non-Python files.** This is the most direct improvement to repository-wide awareness. Add a text pass over `.tmpl`/`.pyi`/`.rst`/`.md` files and string literals for the symbol's name, reported as a separate "text mentions" category the AI can review. It would have caught p3-hidden-07 and the docs and stub updates BASELINE made.
2. **Order deletes: callers first, definition last.** Have the gateway refuse (or warn about) deleting a definition while worklist places are pending. This addresses bd-delete-05 directly.
3. **Cut token cost per turn.** PRISM's turn savings are not turning into token savings. Trim `prism_read`/`change_context` payloads, especially in Delete tasks (+33% tokens).
4. **Untyped receivers:** rank "possible" references by evidence (import path, attribute chain), so the AI does not convert standard-library calls such as `datetime.astimezone`.
5. **Evaluation:** fix the p3-hidden-07 answer key (add the template and `test_command_parse.py`), and score "broken repo tests" alongside `resolved`. Then a run cannot count as solved while it breaks other tests.
