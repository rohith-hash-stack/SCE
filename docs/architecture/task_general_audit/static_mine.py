"""Replay every applied edit of every run on the task's start tree (text only, no model) and check, after each edit,
for static errors the edit introduced: syntax errors, undefined names (pyflakes), broken `from X import Y` of repo
modules, and same-repo call arity mismatches. Read-only: works on `git show` of the clones."""
import ast, json, glob, os, re, subprocess, sys, collections
from multiprocessing import Pool
import pyflakes.api, pyflakes.reporter, pyflakes.messages as PM
REPOS = sys.argv[1]
T = {t["id"]: t for t in json.load(open("/home/user/SCE/harness/experiments/r4/breadth/tasks_v4.json"))["tasks"]}
EDITED = re.compile(r"^edited (\S+) at line (\d+): replaced (\d+) lines? with (\d+)")
CREATED = re.compile(r"^created (\S+)")


def is_test(p):
    b = p.rsplit("/", 1)[-1]
    return p.startswith(("tests/", "test/")) or "/tests/" in p or b.startswith("test_") or b == "conftest.py"


def modnames(p):
    q = p[:-3]
    out = set()
    for pre in ("", "src/", "lib/"):
        if q.startswith(pre):
            m = q[len(pre):].replace("/", ".")
            m = m[:-9] if m.endswith(".__init__") else m
            out.add(m)
    return out


class Rep(pyflakes.reporter.Reporter):
    def __init__(self):
        self.msgs, self.syntax = [], None
    def flake(self, m): self.msgs.append(m)
    def syntaxError(self, f, msg, lineno, off, text): self.syntax = (lineno, msg)
    def unexpectedError(self, f, msg): self.syntax = (0, msg)


import functools


@functools.lru_cache(maxsize=4096)
def flakes(text):
    r = Rep()
    pyflakes.api.check(text, "x.py", r)
    if r.syntax:
        return {("syntax", "")}
    return {("undefined", m.message_args[0]) for m in r.msgs if isinstance(m, PM.UndefinedName)}


@functools.lru_cache(maxsize=4096)
def top_names(text):
    try:
        t = ast.parse(text)
    except SyntaxError:
        return None
    names = set()
    def walk(body):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.add(n.name)
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                for a in n.names:
                    names.add((a.asname or a.name).split(".")[0])
            elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                for tg in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    for x in ast.walk(tg):
                        if isinstance(x, ast.Name):
                            names.add(x.id)
            elif isinstance(n, (ast.If, ast.Try, ast.With)):
                walk(getattr(n, "body", []) + getattr(n, "orelse", []) + [y for h in getattr(n, "handlers", []) for y in h.body]
                     + getattr(n, "finalbody", []))
            if isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Call):
                pass
    walk(t.body)
    if re.search(r"^\s*def __getattr__\(", text, re.M) or "import *" in text:
        names.add("*")
    return names


@functools.lru_cache(maxsize=4096)
def sigs(text):
    """top-level functions: name -> (max positional or None if *args, required positional count, kw names or None)."""
    try:
        t = ast.parse(text)
    except SyntaxError:
        return {}
    out = {}
    for n in t.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.decorator_list:
            a = n.args
            pos = a.posonlyargs + a.args
            req = len(pos) - len(a.defaults)
            kwreq = {k.arg for k, d in zip(a.kwonlyargs, a.kw_defaults) if d is None}
            out[n.name] = (None if a.vararg else len(pos), req, None if a.kwarg else {x.arg for x in pos + a.kwonlyargs},
                           kwreq, {x.arg for x in a.posonlyargs})
    return out


def arity_errors(text, defs):
    """calls in `text` to names in `defs` (name -> sig) that cannot bind."""
    try:
        t = ast.parse(text)
    except SyntaxError:
        return set()
    errs = set()
    for c in ast.walk(t):
        if not isinstance(c, ast.Call) or not isinstance(c.func, ast.Name) or c.func.id not in defs:
            continue
        if any(isinstance(a, ast.Starred) for a in c.args) or any(k.arg is None for k in c.keywords):
            continue
        mx, req, kws, kwreq, posonly = defs[c.func.id]
        npos = len(c.args)
        given = {k.arg for k in c.keywords}
        bad = (mx is not None and npos > mx) or (kws is not None and not given <= kws) or (given & posonly)
        if not bad:
            pos_names = None
            bad = bool(kwreq - given)
        if bad:
            errs.add(("arity", c.func.id))
    return errs


class Repo:
    def __init__(self, path, rev):
        self.path, self.rev, self.cache = path, rev, {}
        self.files = set(subprocess.run(["git", "-C", path, "ls-tree", "-r", "--name-only", rev],
                                        capture_output=True, text=True).stdout.split())
    def start(self, f):
        if f not in self.cache:
            r = subprocess.run(["git", "-C", self.path, "show", f"{self.rev}:{f}"], capture_output=True)
            self.cache[f] = r.stdout.decode("utf8", "replace") if r.returncode == 0 else None
        return self.cache[f]


def analyse(run_path):
    run = os.path.basename(run_path)[:-6]
    task_id, arm, seed = run.split("__")
    t = T[task_id]
    repo = Repo(os.path.join(REPOS, t["repo"]), t["parent"])
    L = [json.loads(l) for l in open(run_path)]
    state = {}                                       # file -> current text
    def cur(f):
        return state[f] if f in state else repo.start(f)
    py = sorted(f for f in repo.files if f.endswith(".py"))
    mod2file = {}
    for f in py:
        for m in modnames(f):
            mod2file.setdefault(m, f)
    importers_cache = {}
    def importers(f):
        """files importing names from f's module (at start or edited)"""
        if f in importers_cache:
            return importers_cache[f]
        ms = modnames(f)
        leaf = sorted(ms)[0].rsplit(".", 1)[-1] if ms else ""
        if leaf in ("__init__", ""):
            importers_cache[f] = set()
            return set()
        r = subprocess.run(["git", "-C", repo.path, "grep", "-l", "-E", rf"^\s*(from\s+\S*\b{leaf}\b\S*\s+import|import\s+\S*\b{leaf}\b)",
                            repo.rev, "--", "*.py"], capture_output=True, text=True).stdout.split()
        importers_cache[f] = {x.split(":", 1)[1] for x in r}
        return importers_cache[f]
    def resolve_from(f, node):
        if node.level:
            base = f.split("/")[:-1]
            if node.level > 1:
                base = base[:-(node.level - 1)]
            pkgs = [m for m in modnames("/".join(base + ["__init__.py"]))]
            cands = [(p + "." + node.module) if node.module else p for p in pkgs]
        else:
            cands = [node.module] if node.module else []
        for c in cands:
            if c in mod2file:
                return mod2file[c], c
        return None, None
    def import_errors(f, text):
        try:
            tr = ast.parse(text)
        except SyntaxError:
            return set()
        errs = set()
        for n in ast.walk(tr):
            if isinstance(n, ast.ImportFrom):
                src, mname = resolve_from(f, n)
                if not src:
                    continue
                txt = cur(src)
                if txt is None:
                    continue
                names = top_names(txt)
                if names is None or "*" in names:
                    continue
                for a in n.names:
                    if a.name == "*" or a.name in names:
                        continue
                    if (mname + "." + a.name) in mod2file:          # a submodule
                        continue
                    errs.add(("import", f"{a.name} from {mname}"))
        return errs
    def errors(f):
        txt = cur(f)
        if txt is None:
            return set()
        e = flakes(txt)
        if ("syntax", "") in e:
            return e
        e |= import_errors(f, txt)
        defs = sigs(txt)
        try:
            tr = ast.parse(txt)
            for n in tr.body:
                if isinstance(n, ast.ImportFrom):
                    src, _m = resolve_from(f, n)
                    if src and cur(src):
                        s2 = sigs(cur(src))
                        for a in n.names:
                            if a.name in s2 and (a.asname or a.name) not in defs:
                                defs[a.asname or a.name] = s2[a.name]
        except SyntaxError:
            pass
        return e | arity_errors(txt, defs)
    base = {}                                        # file -> errors at the start
    live = {}                                        # (file, err) -> introduced turn
    events = []
    drift = 0
    tests_turns = [x["turn"] for x in L if x.get("tool") == "run_tests"]
    done_turns = [x["turn"] for x in L if x.get("tool") == "done"]
    for x in L:
        if x.get("tool") not in ("edit_file", "edit_lines"):
            continue
        h = x.get("output_head") or ""
        a = x.get("args") or {}
        m, c = EDITED.match(h), CREATED.match(h)
        if not (m or c):
            continue
        f = (m or c).group(1)
        if not f.endswith(".py"):
            continue
        old, new = str(a.get("old", "")), str(a.get("new", ""))
        txt = cur(f)
        if c and not txt:
            newtxt = new
        else:
            if txt is None:
                drift += 1
                continue
            k = a.get("occurrence") or 1
            idx, pos = -1, -1
            for _ in range(int(k) if str(k).isdigit() else 1):
                pos = txt.find(old, pos + 1) if old else -1
                if pos < 0:
                    break
            if old and pos >= 0 and txt.count(old) >= 1:
                newtxt = txt[:pos] + new + txt[pos + len(old):]
            else:                                    # by the line numbers the tool reported
                drift += 1
                lines = txt.splitlines(keepends=True)
                L0, A = int(m.group(2)), int(m.group(3))
                nl = new if new.endswith("\n") or not new else new + "\n"
                newtxt = "".join(lines[:L0 - 1]) + nl + "".join(lines[L0 - 1 + A:])
        check = {f}
        if f not in base:
            base[f] = errors(f)
        for g in importers(f):
            if g not in base and g in repo.files:
                base[g] = errors(g)
        api_before = (top_names(txt or ""), tuple(sorted(sigs(txt or "").items())))
        state[f] = newtxt
        api_after = (top_names(newtxt), tuple(sorted(sigs(newtxt).items())))
        targets = {f} | (importers(f) | {g for (g, _e) in live} if api_before != api_after else {g for (g, _e) in live})
        for g in targets:
            if g not in repo.files and g != f:
                continue
            now = errors(g)
            for e in now - base.get(g, set()):
                if (g, e) not in live:
                    live[(g, e)] = x["turn"]
                    events.append({"file": g, "kind": e[0], "name": e[1], "turn": x["turn"], "edit_file": f,
                                   "in_test": is_test(g), "fixed_turn": None})
            for (gg, e), t0 in list(live.items()):
                if gg == g and e not in now:
                    for ev in events:
                        if ev["file"] == g and (ev["kind"], ev["name"]) == e and ev["fixed_turn"] is None:
                            ev["fixed_turn"] = x["turn"]
                    del live[(gg, e)]
    for ev in events:
        ev["next_tests"] = next((t for t in tests_turns if t > ev["turn"]), None)
        ev["next_done"] = next((t for t in done_turns if t > ev["turn"]), None)
        ev["persisted"] = ev["fixed_turn"] is None
    s = json.load(open(run_path[:-6] + ".score.json"))
    return {"run": run, "study": "ablation" if "delete_ablation" in run_path else "confirm", "arm": arm, "task": task_id, "family": t["family"], "resolved": s["score"]["resolved"],
            "turns": len(L), "events": events, "drift": drift}


if __name__ == "__main__":
    paths = sorted(glob.glob("/home/user/SCE/reports/r4/confirm_shard[1-6]/*.jsonl")
                   + glob.glob("/home/user/SCE/reports/r4/delete_ablation_shard[12]/*__*__*.jsonl"))
    paths = [p for p in paths if p.count("__") == 2]
    res = []
    with Pool(4) as pool:
        for i, r in enumerate(pool.imap_unordered(analyse, paths), 1):
            res.append(r)
            if i % 20 == 0:
                print(i, flush=True)
    json.dump(res, open(sys.argv[2], "w"), indent=1)
    print(len(res), "runs")
