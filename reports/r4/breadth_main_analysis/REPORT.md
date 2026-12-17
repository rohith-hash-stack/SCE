# Breadth main study: the frozen primary analysis (2026-12-01)

Run once on all 192 planned runs by `harness/experiments/r4/breadth/main_analysis.py` (committed in `958fb0bf` before it read
any result; its docstring fixes the choices the frozen text leaves open). Machine-readable: `analysis.json`; tables:
`per_task.csv`, `per_family.csv`. Quality results were not read before this analysis was complete.

## 1. Verdict

**INCONCLUSIVE.** Mean d = **+0.115**, 95% bootstrap CI **[-0.010, +0.250]** (32 tasks, 10,000
resamples). The mean reaches +0.10 but the CI's lower bound is not above 0 (GO not met); the upper bound is not below
+0.10 (NO-GO not met). The undeduplicated estimate (resolved runs / 3) is identical, so the verdicts agree.
**Tasks a decisive test would need** (pre-declared rule, the observed mean 0.115 and sd 0.394 taken as true):
**46** for the GO side (lower bound > 0).

## 2. Completeness

192 of 192 planned runs scored (96 per arm); 0 `error`, 0 missing, 0 protocol deviations, 0 resumed runs; the
counting rule's sensitivity analysis (error / missing left out) is therefore identical to the primary. Frozen inputs
checked first: task file `b4e4f4f4be8e…`, task list `ccd9641d46a0…`, every shard
at code `394b44f3` and configuration `a8740998`.

## 3. Primary outcome (`score.resolved`)

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Runs resolved | 64/96 | 75/96 |
| Distinct transcripts (identical repeats) | 94 (2) | 89 (7) |
| Tasks resolved at least once | 25/32 | 26/32 |
| Tasks resolved in every distinct transcript | 18/32 | 24/32 |
| Tasks never resolved | 7/32 | 6/32 |
| Resolved by seed 401 / 402 / 403 | 21 / 22 / 21 | 25 / 24 / 26 |

Per task: d_t > 0 on **7** tasks, < 0 on **4**, = 0 on **21** (sd of d_t 0.394).
Deduplication changed no task's share: every set of identical transcripts had the same outcome as the rest of its
task and arm.

## 4. Per task (resolved of 3; d_t deduplicated)

| Task | Family | Repository | BASELINE_LSP | PRISM_GW_C | d_t |
|---|---|---|---|---|---|
| bd-delete-01 | delete | pydantic | 1/3 | 0/3 | -0.333 |
| bd-delete-03 | delete | fastmcp | 3/3 | 3/3 | +0.000 |
| bd-delete-04 | delete | marshmallow | 3/3 | 3/3 | +0.000 |
| bd-delete-05 | delete | packaging | 0/3 | 0/3 | +0.000 |
| bd-delete-06 | delete | werkzeug | 3/3 | 3/3 | +0.000 |
| bd-delete-07 | delete | sqlglot | 0/3 | 0/3 | +0.000 |
| bd-delete-08 | delete | werkzeug | 2/3 | 1/3 | -0.333 |
| bd-delete-10 | delete | marshmallow | 3/3 | 3/3 | +0.000 |
| bd-move-01 | move | cattrs | 3/3 | 3/3 | +0.000 |
| bd-move-02 | move | cattrs | 0/3 | 0/3 | +0.000 |
| bd-move-03 | move | pendulum | 1/3 | 3/3 | +0.667 |
| bd-move-04 | move | pendulum | 3/3 | 3/3 | +0.000 |
| bd-move-05 | move | rich | 3/3 | 3/3 | +0.000 |
| bd-move-06 | move | rich | 3/3 | 3/3 | +0.000 |
| bd-move-07 | move | sqlglot | 3/3 | 3/3 | +0.000 |
| bd-move-08 | move | sqlglot | 3/3 | 3/3 | +0.000 |
| bd-signature-01 | signature | aiohttp | 3/3 | 3/3 | +0.000 |
| bd-signature-02 | signature | arrow | 3/3 | 3/3 | +0.000 |
| bd-signature-03 | signature | arrow | 3/3 | 3/3 | +0.000 |
| bd-signature-04 | signature | cattrs | 3/3 | 3/3 | +0.000 |
| bd-signature-05 | signature | cattrs | 3/3 | 2/3 | -0.333 |
| bd-signature-06 | signature | marshmallow | 3/3 | 3/3 | +0.000 |
| bd-signature-07 | signature | packaging | 0/3 | 0/3 | +0.000 |
| bd-signature-08 | signature | packaging | 3/3 | 3/3 | +0.000 |
| p3-hidden-05 | rename_hidden | fastmcp | 1/3 | 3/3 | +0.667 |
| p3-hidden-07 | rename_hidden | scrapy | 0/3 | 3/3 | +1.000 |
| p3-hidden-08 | rename_hidden | instructor | 0/3 | 3/3 | +1.000 |
| p3-hidden-09 | rename_hidden | pydantic-ai | 2/3 | 3/3 | +0.333 |
| p3-hidden-10 | rename_hidden | werkzeug | 1/3 | 3/3 | +0.667 |
| p3-hidden-11 | rename_hidden | aiohttp | 0/3 | 3/3 | +1.000 |
| p3-hidden-12 | rename_hidden | aiohttp | 2/3 | 0/3 | -0.667 |
| p3-hidden-14 | rename_hidden | pydantic-ai | 3/3 | 3/3 | +0.000 |

## 5. Per family (descriptive; never in the decision)

| Family | Resolved B / P (of 24) | Tasks resolved ≥1, B / P | Mean d (95% CI over its 8 tasks) | Secondary mean d |
|---|---|---|---|---|
| Hidden-dependency renames | 9 / 21 | 5 / 7 | +0.500 [+0.083, +0.833] | +0.583 [+0.167, +0.875] |
| Signature changes | 21 / 20 | 7 / 7 | -0.042 [-0.125, +0.000] | +0.042 [-0.167, +0.375] |
| Module/file moves | 19 / 21 | 7 / 7 | +0.083 [+0.000, +0.250] | +0.083 [+0.000, +0.250] |
| Deletions | 15 / 13 | 6 / 5 | -0.083 [-0.167, +0.000] | -0.125 [-0.250, -0.042] |

The gain is concentrated in the hidden-dependency renames; signature changes, moves and deletions are near zero
(deletions slightly negative). Eight tasks per family: wide intervals, descriptive only.

## 6. Secondary outcome (`resolved_and_completed`; descriptive)

BASELINE_LSP 57/96, PRISM_GW_C 71/96. Mean d = +0.146, 95% CI [+0.000, +0.302]
(d_t > 0 on 9 tasks, < 0 on 6, = 0 on 17). Not part of the decision.

## 7. Run endings

| Ending | BASELINE_LSP runs (resolved) | PRISM_GW_C runs (resolved) |
|---|---|---|
| done_accepted | 58 (57) | 74 (71) |
| turn_cap | 38 (7) | 22 (4) |
| budget | 0 (0) | 0 (0) |
| stuck_done | 0 (0) | 0 (0) |
| error | 0 (0) | 0 (0) |
| missing | 0 (0) | 0 (0) |

Turns: mean 39.6 (median 41.0) BASELINE_LSP, 29.6 (median 25.0) PRISM_GW_C. Tokens per run:
mean 198,983 and 215,803. `edit_fixes`: 5 in 1 runs and 59 in 18 runs. The gateway's
interventions (PRISM_GW_C only): 1508 in all.

## 8. Supporting model: `resolved ~ arm + (1 + arm | task)`

**Not estimable on these data.** The maximum-likelihood fit (pre-declared method) converged at the boundary: the
task standard deviations ran to 24.6 and 23.3 on the log-odds scale and the coefficients to the
optimiser's limits, because most tasks are resolved in all or none of an arm's runs (21 of 32 tasks have d_t = 0, most
at 3/3 or 0/3 in both arms). Its odds ratio and Wald CI are meaningless and are not reported as results (they are in
`analysis.json`, flagged `boundary_fit`). The same on all 192 runs. It was supporting only; the decision rests on the
task-level bootstrap as frozen.

## 9. Limits of this result

- 32 tasks × 3 seeds: the study was sized for a mean gain near +0.20 (power about 0.85); the observed +0.115 sits
  where it is often inconclusive (power about 0.55 near +0.13), as the design stated.
- Seeds within a task are not independent; temperature 0.2 gave 9 identical repeats (2 and 7).
- The family results are descriptive: they cannot change the verdict, and no family-level test was pre-registered.
- One model (devstral-small-2), Python only, 14 repositories.
