# ============================================================
# PRISM Harness V2: real-model SMOKE TEST: one self-contained Kaggle cell (HARNESS_V2_SMOKE_TEST_PLAN.md).
# Approved scope only: S1-S6; S7 only if neither S3 nor S4 shows the R3 binding challenge; one model-free R4 V2
# repeat on the recorded bd-delete-08 final state. NOT breadth-study data; never pooled with it; the breadth study's
# INCONCLUSIVE verdict is unchanged. Results are pushed to the branch under reports/harness_v2_smoke/ only (every
# 15 minutes during a run, after each run, at the end or on a stop); the code checkout itself is only read.
#
# Kaggle settings: Accelerator "GPU T4 x2"; Internet ON; Add-ons > Secrets: GITHUB_TOKEN (attached to this notebook).
# Paste this whole file into ONE code cell and run it. Edit nothing. ~2-3 hours. If the session is cut, run the cell
# again (any session): it restores reports/harness_v2_smoke/ from the branch and skips every run that has output
# (never re-run, never overwritten); a run cut mid-way is reported, not retried. GITHUB_TOKEN needs write access.
# Built by kaggle/harness_v2_smoke/build_cell.py from cell_header.py + smoke_evidence.py + cell_main.py.
# ============================================================
import sys  # noqa
