# ============================================================
# PRISM Harness V2: real-model SMOKE TEST: one self-contained Kaggle cell (HARNESS_V2_SMOKE_TEST_PLAN.md).
# Approved scope only: S1-S6; S7 only if neither S3 nor S4 shows the R3 binding challenge; one model-free R4 V2
# repeat on the recorded bd-delete-08 final state. NOT breadth-study data; never pooled with it; the breadth study's
# INCONCLUSIVE verdict is unchanged. Nothing is pushed or committed; the repository is only read.
#
# Kaggle settings: Accelerator "GPU T4 x2"; Internet ON; Add-ons > Secrets: GITHUB_TOKEN (attached to this notebook).
# Paste this whole file into ONE code cell and run it. Edit nothing. ~2-3 hours. Then download
# /kaggle/working/harness_v2_smoke.tar.gz from the Output panel. If the session is cut, run the cell again: finished
# runs are skipped (never re-run, never overwritten); a run cut mid-way is reported, not retried.
# Built by kaggle/harness_v2_smoke/build_cell.py from cell_header.py + smoke_evidence.py + cell_main.py.
# ============================================================
import sys  # noqa
