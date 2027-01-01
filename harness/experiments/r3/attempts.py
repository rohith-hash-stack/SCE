"""A run's earlier attempts, kept; and the resume rule (the breadth study, `r4/breadth/FINAL_STATE.md` section 7).

`prepare(out, run_id)` runs before a run starts, when it has no score file. What an earlier attempt left decides how
the run starts:

| Left behind | Start | Earlier attempt's files |
|---|---|---|
| nothing | `fresh` | – |
| no loop summary (`<run>.json`): the attempt died before its loop ended, or the session cut it off | `fresh`: the run starts again, as the cell's existing re-run always did | **moved** to `OUT/attempts/<run>.<n>/` |
| the loop summary and its final-state record (`final_state/<run>.final.json`) | `resume`: the loop is not run again; its final state is rebuilt from the record and scored | **copied** to `OUT/attempts/<run>.<n>/` (the run continues from them) |
| the loop summary without a final-state record | **refused** (`ResumeError`): the loop's edits exist only in the record, so the run could only be scored on its start state | **copied** |

Before this rule, a resumed run reused the loop's summary, built a fresh worktree at the start, and scored that: the
start state, as if it were the run's result.

Each `attempts/<run>.<n>/` holds `attempt.json`: `n`, the kind (`rerun`, `resume`, `resume_refused`), the reason (the
earlier attempt's `error.json` stage, or "no summary and no error record": cut off), and the files kept. `n` counts
up from 1 and is never reused. Files are never overwritten or deleted except by moving them there.

The files of a run: `<run>.jsonl`, `<run>.json`, `<run>.error.json`, and `final_state/<run>.*`.
"""
from __future__ import annotations

import glob
import json
import os
import shutil

DIR = "attempts"


class ResumeError(RuntimeError):
    """A run whose loop finished cannot be scored: its final state was not recorded."""


def run_files(out: str, run_id: str) -> list[str]:
    """The files an attempt of `run_id` leaves in `out`, relative to `out`."""
    names = [f"{run_id}.jsonl", f"{run_id}.json", f"{run_id}.error.json"]
    found = [n for n in names if os.path.exists(os.path.join(out, n))]
    found += sorted(os.path.relpath(p, out) for p in glob.glob(os.path.join(out, "final_state", glob.escape(run_id) + ".*")))
    return found


def _next(out: str, run_id: str) -> int:
    used = [int(p.rsplit(".", 1)[1]) for p in glob.glob(os.path.join(out, DIR, glob.escape(run_id) + ".*"))
            if p.rsplit(".", 1)[1].isdigit()]
    return max(used, default=0) + 1


def keep(out: str, run_id: str, kind: str, move: bool) -> str | None:
    """Keep what earlier attempts left, in a new `attempts/<run>.<n>/`; return its path (None if nothing was left)."""
    files = run_files(out, run_id)
    if not files:
        return None
    err = os.path.join(out, f"{run_id}.error.json")
    reason = json.load(open(err)).get("stage") if os.path.exists(err) else None
    n = _next(out, run_id)
    dest = os.path.join(out, DIR, f"{run_id}.{n}")
    os.makedirs(dest)
    for rel in files:
        target = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        (shutil.move if move else shutil.copy2)(os.path.join(out, rel), target)
    with open(os.path.join(dest, "attempt.json"), "w") as fh:
        json.dump({"run": run_id, "n": n, "kind": kind, "files": files,
                   "reason": reason or ("loop finished" if os.path.exists(os.path.join(dest, f"{run_id}.json"))
                                        else "no summary and no error record: cut off"),
                   "moved": move}, fh, indent=1)
    return dest


def prepare(out: str, run_id: str) -> dict:
    """How the run starts (`fresh` or `resume`), after keeping earlier attempts; `ResumeError` when it cannot."""
    if not run_files(out, run_id):
        return {"kind": "fresh"}
    if not os.path.exists(os.path.join(out, f"{run_id}.json")):
        return {"kind": "fresh", "kept": keep(out, run_id, "rerun", move=True)}
    rec = os.path.join(out, "final_state", f"{run_id}.final.json")
    if os.path.exists(rec):
        return {"kind": "resume", "kept": keep(out, run_id, "resume", move=False), "record": json.load(open(rec))}
    kept = keep(out, run_id, "resume_refused", move=False)
    raise ResumeError(f"{run_id}: the loop finished, but its final state was not recorded, so the run could only be "
                      f"scored on its start state; not scored (earlier attempts kept in {kept})")
