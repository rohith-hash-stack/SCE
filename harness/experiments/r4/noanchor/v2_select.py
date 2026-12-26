"""§16.18: the v2 candidate list from the inventory's round 2 (CPU only; no prompts, no index).

    python -m harness.experiments.r4.noanchor.v2_select INV_DIR OUT.json

**Rules (user, 2026-12-25):**
- **Callers:** every candidate has >= 2 non-test caller files (`refactor_inventory.MIN_CALLERS`).
- **One task per target:** no (repo, target) twice. Round 2 already skips a target that passed under another family;
  here the derived families and the deletes are de-duplicated too, and v1's 27 targets are excluded.
- **Names:** derived candidates come from round 2 only (`validated2_*.jsonl`), so moves and renames carry
  `rederive.py`'s non-revealing names.
- **Deletes:** from both delete builds, minus the commit of bug-fix task `bf-instructor-e9d5b84c`, with fresh ids
  `v2-delete-NN` (never v1's `bd-delete-NN`).
- **Ids:** `v2-<family>-NN` for every candidate.

The list is longer than the 45 the pre-registration needs (§16.18 allows ~10 % loss at the prompt stage). The 45 are
picked after the prompt pass, by the pre-registered order in `pick_order` (round-robin over families, then pilot /
held-out repositories, then the generator's own rank), so the pick does not depend on any run.
"""
from __future__ import annotations

import collections
import json
import os
import sys

from harness.experiments.r4.noanchor.refactor_inventory import (HELD_OUT, MIN_CALLERS, PILOT, REPOS, _is_test, _list,
                                                                _used, caller_bin, v1_refactors)

COLLIDING = ("e9d5b84c",)                  # the commit of bug-fix task bf-instructor-e9d5b84c
FAMILY_ORDER = ("rename", "signature", "move", "delete")      # rename covers plain and hidden renames


def _family(f: str) -> str:
    return "rename" if f in ("rename", "rename_hidden") else f


def select(inv: str) -> dict:
    quals, v1_commits = _used(v1_refactors())
    rows, seen = [], set()
    for repo in REPOS:
        p = os.path.join(inv, f"validated2_{repo}.jsonl")
        if not os.path.exists(p):
            continue
        for x in map(json.loads, open(p)):
            if not x.get("ok") or x["callers"] < MIN_CALLERS or x["qname"] in quals or (repo, x["qname"]) in seen:
                continue
            seen.add((repo, x["qname"]))
            rows.append({"repo": repo, "family": _family(x["family"]), "kind": x["family"], "target": x["qname"],
                         "callers": x["callers"], "neutral": x.get("neutral"), "derived": x.get("derived")})
    pool = {c["commit"]: c for c in json.load(open(os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
        "experiments/r4/candidates/candidates_delete.json")))}
    for name in ("delete_tasks.json", "delete_tasks2.json"):
        p = os.path.join(inv, name)
        if not os.path.exists(p):
            continue
        for t in json.load(open(p))["tasks"]:
            c = pool[t["commit"]]
            callers = len([f for f in _list(c.get("caller_files_at_parent")) if not _is_test(f)])
            target = c["anchor"].split("::", 1)[1]
            if (t["commit"].startswith(COLLIDING) or t["commit"] in v1_commits or callers < MIN_CALLERS
                    or (t["repo"], target) in seen or target in quals):
                continue
            seen.add((t["repo"], target))
            rows.append({"repo": t["repo"], "family": "delete", "kind": "delete", "target": target,
                         "callers": callers, "commit": t["commit"], "built_as": t["id"]})
    n = collections.Counter()
    for r in sorted(rows, key=lambda r: (FAMILY_ORDER.index(r["family"]), r["repo"], r["target"])):
        n[r["family"]] += 1
        r["id"] = f"v2-{r['family']}-{n[r['family']]:02d}"
    order = pick_order(rows)
    for i, r in enumerate(order):
        r["pick_rank"] = i + 1
    tab = {f: {"pilot": sum(1 for r in rows if r["family"] == f and r["repo"] in PILOT),
               "held_out": sum(1 for r in rows if r["family"] == f and r["repo"] in HELD_OUT),
               "bins": dict(collections.Counter(caller_bin(r["callers"]) for r in rows if r["family"] == f))}
           for f in FAMILY_ORDER}
    return {"candidates": sorted(rows, key=lambda r: r["pick_rank"]), "n": len(rows), "by_family": tab,
            "by_repo": dict(collections.Counter(r["repo"] for r in rows)),
            "kinds": dict(collections.Counter(r["kind"] for r in rows))}


def family_queue(rows: list[dict]) -> list[dict]:
    """One family's (or kind's) order, with the §16.19 tie-breaks locked:
    1. alternate pilot / held-out repositories; when one side runs out, the other side continues (a held-out candidate
       of the same family fills a pilot turn, and the reverse);
    2. inside each side, repositories in turn (round-robin, in `PILOT` / `HELD_OUT` order), so no repository clusters;
    3. inside a repository, most caller files first, then the target name."""
    by_repo = collections.defaultdict(list)
    for r in sorted(rows, key=lambda r: (-r["callers"], r["target"])):
        by_repo[r["repo"]].append(r)
    sides = [collections.deque(x for x in PILOT if x in by_repo), collections.deque(x for x in HELD_OUT if x in by_repo)]
    seq, turn = [], 0
    while any(by_repo.values()):
        side = sides[turn % 2] if any(by_repo[x] for x in sides[turn % 2]) else sides[(turn + 1) % 2]
        for _ in range(len(side)):
            x = side.popleft()
            side.append(x)
            if by_repo[x]:
                seq.append(by_repo[x].pop(0))
                break
        turn += 1
    return seq


def pick_order(rows: list[dict]) -> list[dict]:
    """Round-robin over the 4 families (`FAMILY_ORDER`), each in its `family_queue` order. The rename family takes
    hidden renames first (v1's rename family is all hidden renames, where PRISM's resolved places matter); plain
    renames only after every hidden rename (§16.19, locked)."""
    queues = {}
    for f in FAMILY_ORDER:
        fam = [r for r in rows if r["family"] == f]
        if f == "rename":
            queues[f] = family_queue([r for r in fam if r["kind"] == "rename_hidden"]) + \
                family_queue([r for r in fam if r["kind"] != "rename_hidden"])
        else:
            queues[f] = family_queue(fam)
    out = []
    while any(queues.values()):
        for f in FAMILY_ORDER:
            if queues[f]:
                out.append(queues[f].pop(0))
    return out


QUOTA = {"rename": 12, "signature": 11, "move": 11, "delete": 11}       # 45 (§16.19, locked)


def freeze(order: list[dict], passed, quota: dict | None = None) -> list[dict]:
    """The new tasks: in each family, the first candidates of its queue (pick order) that pass the gate
    (`passed(candidate) -> bool`: prompt accepted, leak / isolation and set-up checks), up to its quota (`QUOTA`, 45
    in all), filled round-robin over `FAMILY_ORDER`. A family whose queue runs out gives its remaining slots to the
    others, again round-robin. `passed` is called in that order and only as far as needed, so no candidate beyond the
    freeze is ever gated."""
    need = dict(quota or QUOTA)
    queues = {f: collections.deque(r for r in order if r["family"] == f) for f in FAMILY_ORDER}
    taken: list[dict] = []

    def take(f) -> bool:
        while queues[f]:
            r = queues[f].popleft()
            if passed(r):
                taken.append(r)
                return True
        return False
    while any(need[f] > 0 and queues[f] for f in FAMILY_ORDER):
        for f in FAMILY_ORDER:
            if need[f] > 0 and take(f):
                need[f] -= 1
    spare = sum(need.values())
    while spare > 0 and any(queues.values()):
        for f in FAMILY_ORDER:
            if spare > 0 and take(f):
                spare -= 1
    rank = {id(r): k for k, r in enumerate(order)}
    return sorted(taken, key=lambda r: rank[id(r)])


if __name__ == "__main__":
    o = select(sys.argv[1])
    json.dump(o, open(sys.argv[2], "w"), indent=1)
    print(json.dumps({k: o[k] for k in ("n", "by_family", "by_repo", "kinds")}, indent=1))
