# Bug-fix task pool v2 (`tasks_bugfix_v2.json`)

Built 2026-12-20, local only (no GPU). `tasks_bugfix_v1.json` is unchanged (sha256 `823d88d8…`), and v2 is a separate
file.

## 0. Result

| | Count |
|---|---|
| Candidates mined (newest 14 per repo, 15 repos) | 210 |
| Gated | 210 (all) |
| Accepted | 127 |
| Kept in `tasks_bugfix_v2.json` (cap of 7 per repo, newest first) | **81** |
| Accepted but over the cap (reserve, listed in `verdicts_v2.json`) | 46 |
| Repos with at least one kept task | 15 of 15 |
| v1 tasks in v2 | all 26 non-excluded v1 tasks, identical in prompt, `fail_to_pass` and gold files |
| The v1 exclusion (aiohttp `34cd9bed`) | rejected again by v2's cutoff (90.1 s pre-check) |

**Files:**

- `harness/experiments/r4/bugfix/tasks_bugfix_v2_all.json`: all 127 accepted tasks (sha256 `13b9c8ac…`).
  - It was added for Option C (STUDY_PLAN §8), written by `--finalize` with no cap.
  - The 81 capped tasks in it are byte-identical to `tasks_bugfix_v2.json`.
- **The 46 reserve tasks pass the same limits as the 81:**
  - peak index RSS ≤ 1,083 MB;
  - start `run_tests` ≤ 28.7 s;
  - all leak-free under the same re-filtered rule;
  - done gate passed;
  - fix commit not in the start state's history.
  - pydantic-ai `d2863ab2` stays rejected for leakage.

- `harness/experiments/r4/bugfix/tasks_bugfix_v2.json`: 81 tasks, sha256 `71e9a6f64526…`
- `harness/experiments/r4/bugfix/verdicts_v2.json`: the verdict for each of the 210 candidates
- `harness/experiments/r4/bugfix/provenance_v2.json`: the commit subjects (kept out of the prompts)
- `reports/task_general/phase3/bugfix_v2/`:
  - `candidates.jsonl` and `funnel_mine.json`
  - `gate_summary.jsonl`: per-candidate gate records, with the task bodies removed
  - `gate.log`

**Rebuild:**

1. `python -m harness.experiments.r4.bugfix_mine_v2 …`
2. `python -m harness.experiments.r4.bugfix_tasks <clones> <instances> <suites> <out> --cache … --scratch … --candidates candidates.jsonl --out-name tasks_bugfix_v2.json --max-start-seconds 60 --cap-per-repo 7`
   - It resumes from `gate.jsonl`.
   - `--finalize` writes the file without gating more.

**Gating cost:** 9.9 worker-hours with 4 workers, a median of 135 s per accepted candidate. It was run in two passes
(149 + 61 candidates); the verdicts do not depend on the pass.

## 1. Rules (same as v1, plus the cutoff)

**Mining.** The rule is v1's (`task_general/mine.py`):

- the subject matches the fix pattern;
- at most 12 files changed;
- at least one source file and one test file changed;
- at least one function and one test function changed.

It is applied to the newest 1,500 commits per repo (fewer where the history is shorter), and the newest 14 qualifying
commits per repo are kept.

**Gate (R3 `gate_one`, unchanged).**

- Tests are run 3 times at the start state and 3 times at the commit. Tests that are flaky in either are dropped.
- The task needs at least one fail-to-pass test.
- The gold patch must score resolved and the empty patch unresolved.
- The done gate must pass gold and refuse empty.

**Leakage (as v1, two corrections).** The check looks for fix-added lines (≥ 20 characters, not in the parent), commit
message lines and the subject in four places:

- the prompt;
- the first `run_tests` answer;
- T's task and failure packets;
- the non-test corpus the agent can read.

The fix commit must not be in the start state's history. The two corrections:

1. Lines that `start_patch` itself adds (the visible test diff) do not count as leaks. This was a false positive on
   litestar `081f2cf9`.
2. The corpus is the allowed (non-test) files only.

**Pre-registered cutoff.** The first `run_tests` on the start state must finish in **≤ 60 s**.

- A single-run pre-check, each file capped at 90 s, rejects slow candidates before the 6-run gate.
- The cutoff was fixed before gating, from v1's one hang (483 s).

**Cap.** At most 7 tasks per repo, newest first.

- The cap was chosen during gating, before any arm has run on these tasks. It uses no outcome of R, T or BASELINE.
- It limits single-repo weight: 9 repos have 11–14 accepted tasks, 5 have 1–5.
- Leaving the cap off gives 127 tasks (§5).

**Prompt.** v1's template:

- up to 12 failing test ids;
- the instruction to fix the source, not the tests;
- no commit subject, no file or function name beyond what the test ids contain.

## 2. Funnel

### Mining (`funnel_mine.json`)

| Repo | Commits inspected | Qualified | Candidates |
|---|---|---|---|
| aiohttp | 1500 | 87 | 14 |
| arrow | 546 | 27 | 14 |
| cattrs | 883 | 41 | 14 |
| fastmcp | 1500 | 322 | 14 |
| instructor | 1408 | 77 | 14 |
| litestar | 1500 | 245 | 14 |
| marshmallow | 1500 | 68 | 14 |
| packaging | 965 | 95 | 14 |
| pendulum | 505 | 70 | 14 |
| pydantic | 1500 | 103 | 14 |
| pydantic-ai | 1500 | 41 | 14 |
| rich | 892 | 20 | 14 |
| scrapy | 1500 | 72 | 14 |
| sqlglot | 1500 | 579 | 14 |
| werkzeug | 1500 | 61 | 14 |
| **Total** | **18,699** | **1,908** | **210** |

Most commits fail on the subject: not a fix, or a tooling or CI subject. Per-reason counts are in the JSON.

### Gating: 210 candidates, 127 accepted, 83 rejected

| Reason | Count | Repos |
|---|---|---|
| Set-up: build backend or requirement resolution failed at the old commit | 26 | werkzeug 13, arrow 10, marshmallow 2, rich 1 |
| No fail-to-pass test after flaky tests are dropped | 23 | scrapy 9, pendulum 3, pydantic-ai 3, arrow 2, cattrs 2, marshmallow, packaging, pydantic, rich |
| Set-up: the repo requires uv ≥ 0.13; the local uv is 0.11.32 | 11 | pydantic 11 |
| Start `run_tests` over 60 s (pre-check: 60.3, 67.0, 68.6, 71.9, 90.0 ×2, 90.1, 92.8, 94.1, 151.1 s) | 10 | pydantic-ai 4, aiohttp 2, litestar 2, cattrs, instructor |
| Set-up: C-extension build failed | 9 | rich 9 |
| Hidden tests produce no results in this environment | 3 | fastmcp 2, pydantic-ai |
| Leakage | **1** | pydantic-ai `d2863ab2` |
| Done gate failure | **0** | — |

**The one leakage rejection is probably a false positive, rejected under the rule as written.**

- The flagged "fix line" is the endpoint URL
  `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent`.
- The fix adds it in a recorded HTTP fixture, outside the visible test files. The failing test's own request names the
  URL, so it appears in the first `run_tests` answer.
- The URL tells the agent nothing about the fix, but the rule is mechanical and was not relaxed after the fact.

**Limitation: 46 of the 83 rejections (55%) are set-up failures of this environment, not properties of the tasks.**

- The 11 pydantic rejections would very likely clear with a newer uv. The 2 accepted pydantic tasks are commits whose
  set-up did not require uv ≥ 0.13.
- I did not upgrade uv: that would change the environment v1 was built and gated in, and the Kaggle image would need
  the same uv.
- The 35 werkzeug, arrow, rich and marshmallow build failures are commits whose build tooling no longer resolves here.
  They were not investigated.
- The 9 scrapy "no fail-to-pass" rejections were not investigated either. A likely cause is tests that need network
  access or a Twisted reactor and are dropped as flaky or unparsed. This is unconfirmed.

## 3. Breakdowns of the 81 kept tasks

**Columns:**

- **Hint** = name-hint label of the prompt (`name_hints.classify`): exact / partial / none.
- **RT hint** = the same label on the first `run_tests` answer.
- **Traceback** = that answer contains a traceback.
- **Slice** = T's failure packet injects at least one slice definition.
- **Peak index RSS** = the PRISM index process alone, in MB.
- **Start s** = the first `run_tests` at the start state, in seconds.

| Repo | Accepted | Kept | Traceback | Slice | Hint | RT hint | Peak index RSS (MB) | Start s (max) |
|---|---|---|---|---|---|---|---|---|
| aiohttp | 12 | 7 | 7 | 5 | 5/2/0 | 5/2/0 | 455 | 11.3 |
| arrow | 2 | 2 | 2 | 2 | 1/1/0 | 1/1/0 | 145 | 3.8 |
| cattrs | 11 | 7 | 6 | 3 | 0/5/2 | 0/5/2 | 138 | 5.1 |
| fastmcp | 12 | 7 | 6 | 1 | 2/5/0 | 3/4/0 | 1,143 | 11.0 |
| instructor | 13 | 7 | 7 | 6 | 2/4/1 | 2/5/0 | 438 | 38.5 |
| litestar | 12 | 7 | 7 | 7 | 3/4/0 | 4/3/0 | 474 | 25.6 |
| marshmallow | 11 | 7 | 7 | 7 | 6/0/1 | 7/0/0 | 135 | 1.9 |
| packaging | 13 | 7 | 7 | 7 | 2/3/2 | 3/3/1 | 216 | 7.1 |
| pendulum | 11 | 7 | 6 | 4 | 6/0/1 | 7/0/0 | 166 | 1.4 |
| pydantic | 2 | 2 | 2 | 1 | 0/2/0 | 0/2/0 | 698 | 7.0 |
| pydantic-ai | 5 | 5 | 3 | 2 | 3/0/2 | 3/1/1 | 1,656 | 29.0 |
| rich | 3 | 3 | 3 | 3 | 2/1/0 | 2/1/0 | 195 | 1.5 |
| scrapy | 5 | 5 | 5 | 4 | 4/1/0 | 5/0/0 | 409 | 6.0 |
| sqlglot | 14 | 7 | 6 | 4 | 0/7/0 | 3/4/0 | 643 | 8.0 |
| werkzeug | 1 | 1 | 1 | 1 | 0/0/1 | 1/0/0 | 185 | 1.4 |
| **Total** | **127** | **81** | **75** | **57** | **36/35/10** | **46/31/4** | max **1,656** | max **38.5** |

### Traceback availability

75 of 81 first `run_tests` answers contain a traceback. The 6 without one:

- pendulum `24ff0e58`
- pydantic-ai `0a6aca75` and `fc9eb310`
- cattrs `304e3700`
- fastmcp `cf1aac13`
- sqlglot `fb46cd78`

These are assertion-only failures or failures in collection output. On them, T's failure packet has BM25 hits only,
with no traceback terms.

### Slice injection

57 of 81 failure packets carry at least one slice definition: 46 carry 3, 3 carry 2 and 8 carry 1. The other 24 get
BM25 only.

Comparison 2 tests T's packet as a whole. On those 24 tasks, only the BM25 part of T is exercised.

### Name hints

**Prompt:** exact 36, partial 35, none 10.

**First `run_tests` answer:** exact 46, partial 31, none 4.

**Cross-tabulation (prompt → `run_tests`):**

| Prompt → `run_tests` | Tasks |
|---|---|
| exact → exact | 34 |
| exact → partial | 2 |
| partial → exact | 8 |
| partial → partial | 27 |
| none → exact | 4 |
| none → partial | 2 |
| none → none | 4 |

Only 4 tasks stay without a name hint after the first `run_tests`. The pool tests locating a bug from a failing test,
with the symbol usually visible. It is not a paraphrase-retrieval benchmark (`FAIRNESS_AND_BENCHMARK_AUDIT.md` §1c).

**Caveats on the labels:**

- The first two gated records (aiohttp `dea24897`, `9df7b2bc`) got their `run_tests` label from the classifier before
  its run-together rule (`timedelta` = `TimeDelta`) was added. The answer text is not stored, so they were not
  relabelled. The older rule can only under-count `exact`.
- Prompt labels were recomputed with the current classifier: the counts are identical.
- The classifier is lexical and can be noisy. For example, the generic leaf `handler` counts as exact on litestar
  `686d14fc`.

### Memory

- The PRISM index's peak RSS is 1,656 MB at most (pydantic-ai: 4 tasks at 1.62–1.66 GB). The median is 394 MB and the
  90th percentile 1,136 MB.
- Kaggle's 29 GB host RAM is not a constraint. The model is served from GPU memory, and the test processes are
  short-lived.
- Not measured here: the RSS of the test runs themselves and of the agent process.

### Start `run_tests` seconds

- Median 3.5 s; 90th percentile 13.9 s; maximum 38.5 s (instructor `ee3fa1cf`). 11 tasks are over 10 s.
- At a 38.5 s worst case, every `run_tests` costs under a minute even unfixed. Compare v1's 483 s hang.

### Task size

- Fail-to-pass tests: median 3. Outliers: packaging `4d7875f8` 2,505 (parametrised), aiohttp `5d49a2be` 502, aiohttp
  `0373445e` 179.
- Pass-to-pass tests: median 57.
- Gold files: median 2. Gold functions: median 2.

## 4. Ceiling

**The 15 repos did not top out below 60.** All 210 candidates gave 127 accepted (60%), and 1,698 further qualifying
commits were never taken as candidates.

**The real limit is per repo, and it is environmental:**

| Group | Repos | Accepted each |
|---|---|---|
| Productive | aiohttp, cattrs, fastmcp, instructor, litestar, marshmallow, packaging, pendulum, sqlglot | 11–14 |
| Thin | pydantic-ai | 5 |
| Thin | scrapy | 5 |
| Thin | rich | 3 |
| Thin | arrow | 2 |
| Thin | pydantic | 2 |
| Thin | werkzeug | 1 |

Deeper mining would mostly add tasks to the productive nine, which concentrates weight there.

**Options if more tasks or more balance are needed (none tried here):**

1. **Mine deeper in the productive repos.** Cheapest. It adds weight to repos that already have 11–14.
2. **Upgrade uv** to unlock pydantic: about 11 more in a big, high-value repo.
   - This changes the build environment.
   - v1 and v2 would have to be re-gated under it (or verified unchanged).
   - The Kaggle image must match.
3. **Add repos** with modern packaging and fast tests, for example attrs, httpx, click, jinja2, more-itertools,
   pluggy.
   - Each needs a clone, `envcache` and the same gate.
   - It adds diversity, which matters more than count for task-level inference.
4. **A filtered public benchmark** (SWE-bench Verified / Lite Python subsets, SWE-Gym). Not recommended as the main
   source:
   - The issues and fixes are public and likely in the model's training data. That is a leakage channel the
     per-commit check cannot see.
   - Their prompts are issue texts, not failing tests, so the T vs R contrast changes meaning.
   - Several repos (django, sympy, astropy) have heavy environments: the 43-minute Django cache-hit `ImportRoots`
     rebuild is still open.
   - It could serve as a separate, clearly labelled external-validity set.

## 5. Shard plan (Kaggle: 12 h per session, ~30 GPU-h per week)

**Pace (STUDY_PLAN §4b, from the confirmation study):**

- An R + T block costs **≈ 25 min** on average.
- The slowest decile of runs (N's 90th percentile, 23.6 min of loop, plus 2 min of set-up and scoring) gives a
  **≈ 51 min** block.
- v2's start tests are at most 38.5 s, so the bug-fix pool should not be slower than this pace. This is an assumption
  until the first shard reports.

**Shard size stays at ≤ 12 blocks:**

- about 5 h expected;
- about 6.3 h at the confirmation study's slowest-shard factor of 1.25×;
- 10.2 h if every block ran at the slowest-decile pace, still under 12 h.

| Design | Blocks | Runs | Shards (≤ 12 blocks) | GPU-h expected (25 min) | +35% slower | Kaggle weeks at 30 GPU-h | Primary power at +10 / +14 pp |
|---|---|---|---|---|---|---|---|
| **A. K = 1, 81 tasks** (the file) | 81 | 162 | 7 (4 × 12 + 3 × 11) | **33.8** | 45.6 | 2 | 0.44 / 0.80 |
| **B. A + pre-registered K = 2 subset of 20** (STUDY_PLAN §4c) | 101 | 202 | 9 (2 × 12 + 7 × 11) | **42.1** | 56.8 | 2 | 0.44 / 0.80 (the subset is for flakiness and ICC only) |
| **C. K = 1, 127 tasks** (no cap) | 127 | 254 | 11 (6 × 12 + 5 × 11) | **52.9** | 71.4 | 2 (3 if slow) | **0.68 / 0.95** |
| D. K = 2, 81 tasks | 162 | 324 | 14 (8 × 12 + 6 × 11) | 67.5 | 91.1 | 3 | 0.62 / 0.93 at ICC 0.44 (0.58–0.69 / 0.90–0.96 over ICC 0.60–0.25) |

**Power** comes from `power.py`, section `v2_pool`: 20% discordance, 4,000 replicates, ±0.015
(`reports/task_general/phase3/power_clustered.json`). The file's earlier sections are byte-identical after the re-run.

**Reading:**

- **C beats D on both power and cost.** It has 127 independent tasks against 81 tasks × 2 seeds: 0.68 vs 0.62 at
  +10 pp, for 52.9 vs 67.5 GPU-h. Tasks buy power and seeds do not, as in STUDY_PLAN §4c.
- **C's catch is repo weight.**
  - Nine repos supply 11–14 tasks each, and werkzeug supplies 1.
  - `power.py` models tasks as independent, so it does not model repo-level clustering. If tasks within a repo are
    correlated, C's real power is lower than shown, and C is affected more than A because of its concentration.
- **A** (the capped file) is the balanced choice: 0.44 / 0.80, about 34 GPU-h.
- **Recommendation: B or C, chosen before any run.**
  - **B** if balance across repos is the priority.
  - **C** if +10 pp is the effect that matters. For C, pre-register:
    - the capped 81 as a sensitivity analysis;
    - a leave-one-repo-out check of the primary's sign.
- In every design, the primary stays the task-level sign-flip test.
