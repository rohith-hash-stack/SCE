# Task flags

Tasks with known defects. Every future run, and every future task list, checks this file. The frozen breadth files
(`harness/experiments/r4/breadth/`) are not edited; their analyses stay as frozen.

**Excluded from every future run and analysis:** `bd-signature-07`, `bd-delete-07`.

| Task | Flag | Action for future runs | Evidence |
|---|---|---|---|
| `bd-signature-07` | **answer-key defect** (the user, 2026-12-07) | **exclude**, or fix the answer key first and re-admit | see below |
| `bd-delete-07` | **answer-key defect** (confirmed by the user, 2026-12-07; found in `PUSH_ARCHITECTURE_ASSESSMENT.md` §1) | **exclude**, or drop the unrelated StarRocks hunks and the test change first and re-admit | see below |

## `bd-signature-07`

**The defect.** The answer key (`breadth/gold/bd-signature-07.patch`) also rewrites **9 calls to `session.error(...)`
in `noxfile.py`**. That is nox's own `Session.error`, a different function from the target
`_ErrorCollector.error`. The derived check counts them as calls that "still pass `error` positionally". A correct solution, one that
leaves unrelated code alone, therefore fails. **The only way to pass is to also rewrite those 9 unrelated calls.**

**Runs on record:**
- V1 and V2 breadth: 0/3 in both arms.
- V3 Stage B: 1/6, the V2 arm at seed 601. That run passed exactly by also editing `noxfile.py`.
- Every other Stage B run failed with "9 call(s) still pass `error` positionally".

**A genuine gap as well.** 2 real places (`collector.error(...)` in `metadata.py`, untyped receiver) were never in
PRISM's reference list. They count as `incomplete_discovery` (`OFFLINE_CONSUMPTION_AUDIT.md`).

**Fix if re-admitted:**
- regenerate the answer key without the `noxfile.py` hunk;
- re-run the frozen checks;
- apply admission rule (5) of `NEXT_CONTROLLED_STUDY_DESIGN_PROPOSAL.md`: the answer key changes no code unrelated to
  the target.

## `bd-delete-07`

**The defect.** The task is to remove `MySQL.Parser._parse_partition_bound_values`. Its hidden test patch rewrites
`tests/dialects/test_starrocks.py::test_partition` to expect `PARTITION BY col1` **without parentheses**. That output
comes from an unrelated StarRocks change in the answer-key commit: `partitionedbyproperty_sql` and a new
`_parse_partitioned_by`. No removal of the target produces it.

**Runs on record:** every bd-delete-07 run fails `test_partition`, **18 of 18**: V1 breadth 6, V2 breadth 6, V3
Stage B 6, in both arms. Some also fail `test_ddl`.

## `p3-hidden-07` (flagged 2026-12-09; kept in the study, fixed in `tasks_v4.json`)

**The defect.** The task renames class `scrapy.spiders.crawl.Rule`. The answer key covers 4 files. It misses two
places outside the code graph that use the same class:
- the spider template `scrapy/templates/spiders/crawl.tmpl` (lines 3, 11);
- spider source held in strings in `tests/test_command_parse.py` (lines 31, 164, 165, 184).

The scored tests are 4 downloader-middleware files, so a rename that breaks both places is scored resolved.

**Runs on record (V3 main study):** all 3 PRISM_GW_C runs were scored resolved. The quality evaluator's A2 check shows
29 repo tests in `tests/test_command_parse.py` that passed at START and failed at FINAL in each of them.

**Fix (`harness/experiments/r4/breadth/make_tasks_v4.py`, for the next study; `tasks.json` stays frozen):**
- the 29 tests are added to `pass_to_pass` and the file to `tests_run`;
- the 6 places are required `text_places`, checked by `runner.score` (`r4/text_places.py`);
- their files are added to `gold_files`.

**Reading the V3 result:** report p3-hidden-07 with "solved and clean" (`docs/r4/main_v3/report_tables.py`). By
that measure PRISM_GW_C has 0 of 3, not 3 of 3.
