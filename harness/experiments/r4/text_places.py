"""Text places: uses of a task's target outside Python code that must change with it (eval hygiene for the next study,
docs/r4/MENU_REPLAY.md section 4).

The rule, the same for every rename and move task (`tasks_v4.json`):
- **required**: code that runs and names the target outside the code graph: a `.pyi` stub of the target's module,
  and an import of the target from its package inside a template, another non-Python, non-docs file, or a string
  literal of a `.py` file (tiers T1 and T2 of `prism.gateway.text_mentions`, docs excluded);
- **optional**: documentation (docs files, docstrings, comments: T2 in docs and T3). Not required, and an edit to a
  docs file is not counted as out of scope.

`derive(task, root)` lists a task's required places from its start tree; `check(task, work)` scores a final tree:
every required place's start text must be gone from its file and, for a rename, the same line with the new name must
be there. A task without `text_places` is scored as before.
"""
from __future__ import annotations

import os
import re


def target_of(task: dict) -> tuple[str, str | None, str]:
    """(leaf, owner class or None, the target's file) from a task record."""
    a = task.get("anchor") or ""
    if "::" in a:
        path, name = a.split("::", 1)
    else:
        path = (task.get("derived") or {}).get("file") or a
        name = (task.get("derived") or {}).get("qualname") or (task.get("anchor_qname") or "").rsplit(".", 1)[-1]
    parts = name.split(".")
    return parts[-1], (parts[-2] if len(parts) > 1 else None), path


def new_name(task: dict) -> str | None:
    d = task.get("derived") or {}
    if d.get("kind") == "rename_sites" and d.get("new"):
        return d["new"]
    m = re.search(r"\bto `(\w+)`", task.get("prompt", ""))
    return m.group(1) if m and task.get("family") in ("rename", "rename_hidden") else None


def derive(task: dict, root: str) -> dict:
    """{"required": [{file, line, text, kind, expected}], "optional_files": [...]} for the tree at `root`."""
    from prism.gateway.text_mentions import mentions
    leaf, owner, path = target_of(task)
    m = mentions(root, path, leaf, owner, set())
    new = new_name(task)
    req, opt = [], set()
    for tier in ("T1", "T2"):
        for x in m["tiers"][tier]:
            if x["kind"] == "docs":
                opt.add(x["file"])
                continue
            raw = open(os.path.join(root, x["file"]), encoding="utf8", errors="replace").read().splitlines()[x["line"] - 1]
            req.append({"file": x["file"], "line": x["line"], "text": raw, "kind": x["kind"],
                        "expected": re.sub(rf"\b{re.escape(leaf)}\b", new, raw) if new else None})
    opt |= {x["file"] for x in m["tiers"]["T3"]}
    return {"required": req, "optional_files": sorted(opt - {r["file"] for r in req})}


def check(task: dict, work: str) -> dict:
    """{"ok", "remaining": ["file:line"]} for the final tree in `work`."""
    remaining = []
    for p in (task.get("text_places") or {}).get("required", []):
        f = os.path.join(work, p["file"])
        text = open(f, encoding="utf8", errors="replace").read() if os.path.isfile(f) else ""
        lines = text.splitlines()
        gone = p["text"] not in lines
        done = gone and (p.get("expected") is None or p["expected"] in lines)
        if not done:
            remaining.append(f"{p['file']}:{p['line']}")
    return {"ok": not remaining, "remaining": remaining}
