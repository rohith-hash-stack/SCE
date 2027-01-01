"""Dense code-embedding indexes for `BASE_IDE` and Phase A1 (docs/r4/phase4/NO_ANCHOR_DESIGN.md §2.3).

**Encoder:** `jinaai/jina-embeddings-v2-base-code` (Apache-2.0), the official ONNX export from its own Hugging Face
repository (`onnx/model.onnx`) and its `tokenizer.json`, run with `onnxruntime` (CUDA when available, else CPU), mean
pooling over the attention mask and L2 normalisation, as the model card specifies. The revision (commit) and the
sha256 of both files are recorded. No PyTorch. Kept for continuity with the earlier retrieval tournament; Jina's
newer `jina-code-embeddings-0.5b` supersedes it.

**Chunks:** exactly the chunks of BASELINE's lexical search (`r3/baseline_tools.BaselineTools._chunk`): every Python
function, method and class head, module-level code between them, and other text files in 40-line windows. A chunk's
text is `path`, its name, then its lines; at most `MAX_TOKENS` tokens are embedded (the head of a longer chunk).

**One index per task start state** = (repository, revision). The no-anchor track's start state is the revision
itself: no failing test is applied (§2.4). Chunks are deduplicated by the sha256 of their text across the revisions of
a repository, so vectors are computed once per distinct text.

**Output** (`OUT/`): `manifest.json` (encoder, files, runtimes, counts, seconds, agreement check), per repository
`<repo>/vectors.f16.npy` (N x 768, float16, L2-normalised) and `<repo>/texts.jsonl` (row -> sha256, characters), and
per start state `<repo>/chunks_<rev12>.jsonl` (path, lo, hi, name, row).

    python -m harness.experiments.r4.noanchor.dense_index plan <tasks...> --out PLAN.json
    python -m harness.experiments.r4.noanchor.dense_index build PLAN.json CLONES OUT [--deadline EPOCH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

MODEL_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_FILE = "onnx/model.onnx"                     # fp32: the reference, and the CPU query encoder
GPU_BUILD_FILE = "onnx/model_fp16.onnx"            # the index is built with it on CUDA (the same official weights)
VARIANTS = ("onnx/model_fp16.onnx", "onnx/model_quantized.onnx")     # measured as CPU query encoders
MAX_TOKENS = 1024
BATCH = 32
DIM = 768
FIDELITY_N = 256


def plan(task_files: list[str]) -> dict:
    """The distinct (repository, revision) start states of the no-anchor track's tasks."""
    states: dict[str, set] = {}
    for f in task_files:
        data = json.load(open(f))
        for t in data.get("tasks", data):
            states.setdefault(t["repo"], set()).add(t["parent"])
    return {"states": {r: sorted(v) for r, v in sorted(states.items())},
            "n_states": sum(len(v) for v in states.values()), "task_files": task_files}


def chunk_texts(work: str) -> list[dict]:
    """The lexical tool's chunks of the tree at `work`, with the text to embed."""
    from harness.experiments.r3.baseline_tools import BaselineTools
    bt = BaselineTools(work)
    out = []
    for f, lo, hi, name, _words in bt._index():
        lines = bt._read(f)
        text = f"{f}\n{name}\n" + "\n".join(lines[lo - 1:hi])
        out.append({"path": f, "lo": lo, "hi": hi, "name": name, "text": text,
                    "sha": hashlib.sha256(text.encode()).hexdigest()})
    return out


class Encoder:
    """The official ONNX export, mean-pooled and normalised."""

    def __init__(self, model_path: str, tokenizer_path: str, providers=None, model_file: str | None = None):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tok = Tokenizer.from_file(tokenizer_path)
        self.tok.enable_truncation(MAX_TOKENS)
        self.tok.enable_padding()
        avail = ort.get_available_providers()
        self.providers = providers or [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in avail]
        self.sess = ort.InferenceSession(model_path, providers=self.providers)
        self.providers = self.sess.get_providers()           # what the session really uses
        self.inputs = [i.name for i in self.sess.get_inputs()]
        self.model_path, self.model_file = model_path, model_file

    def encode(self, texts: list[str]):
        import numpy as np
        enc = self.tok.encode_batch(texts)
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        hidden = self.sess.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0].astype(np.float32)
        m = mask[..., None].astype(np.float32)
        vec = (hidden * m).sum(1) / np.clip(m.sum(1), 1e-9, None)
        return vec / np.clip(np.linalg.norm(vec, axis=1, keepdims=True), 1e-12, None)


def fetch_model(cache: str) -> dict:
    """The official files from the model's own repository, with its revision and the files' sha256."""
    from huggingface_hub import HfApi, hf_hub_download
    info = HfApi().model_info(MODEL_REPO, files_metadata=False)
    rev, listed = info.sha, {f.rfilename for f in info.siblings or []}
    required = (MODEL_FILE, GPU_BUILD_FILE, "tokenizer.json")
    missing = [f for f in required if listed and f not in listed]
    if missing:
        raise FileNotFoundError(f"{MODEL_REPO}@{rev} has no {missing}; files: {sorted(listed)[:40]}")
    names = list(required) + [v for v in VARIANTS if v not in required and (not listed or v in listed)]
    files = {name: hf_hub_download(MODEL_REPO, name, revision=rev, cache_dir=cache) for name in names}
    return {"repo": MODEL_REPO, "revision": rev, "paths": files, "listed_onnx": sorted(f for f in listed
                                                                                     if f.endswith(".onnx")),
            "sha256": {k: hashlib.sha256(open(p, "rb").read()).hexdigest() for k, p in files.items()}}


def _git(cwd, *args):
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=True).stdout


def build(plan_path: str, clones: str, out: str, encoder: Encoder, model_meta: dict,
          deadline: float | None = None) -> dict:
    """Embed every start state's chunks; resumable per start state (a finished `chunks_<rev>.jsonl` is kept)."""
    import numpy as np
    p = json.load(open(plan_path))
    os.makedirs(out, exist_ok=True)
    stats = {"states": 0, "chunks": 0, "embedded": 0, "seconds": 0.0, "per_repo": {}}
    t_all = time.time()
    for repo, revs in p["states"].items():
        rdir = os.path.join(out, repo)
        os.makedirs(rdir, exist_ok=True)
        vec_path, txt_path = os.path.join(rdir, "vectors.f16.npy"), os.path.join(rdir, "texts.jsonl")
        rows = [json.loads(x) for x in open(txt_path)] if os.path.exists(txt_path) else []
        vecs = list(np.load(vec_path)) if os.path.exists(vec_path) else []
        row_of = {r["sha"]: i for i, r in enumerate(rows)}
        work = os.path.join(clones, repo)
        t_repo, n_repo = time.time(), 0
        for rev in revs:
            dst = os.path.join(rdir, f"chunks_{rev[:12]}.jsonl")
            if os.path.exists(dst):
                continue
            if deadline is not None and time.time() > deadline:
                break
            _git(work, "checkout", "-q", "-f", rev)
            _git(work, "clean", "-fdxq")
            chunks = chunk_texts(work)
            new = [c for c in {c["sha"]: c for c in chunks}.values() if c["sha"] not in row_of]
            new.sort(key=lambda c: len(c["text"]))           # similar lengths per batch: less padding
            for i in range(0, len(new), BATCH):
                part = new[i:i + BATCH]
                for c, v in zip(part, encoder.encode([c["text"] for c in part])):
                    row_of[c["sha"]] = len(rows)
                    rows.append({"sha": c["sha"], "chars": len(c["text"])})
                    vecs.append(v.astype(np.float16))
            n_repo += len(new)
            sample = os.path.join(out, "fidelity_sample.jsonl")
            if not os.path.exists(sample) and new:              # the first new chunks, for `index_fidelity`
                with open(sample, "w") as fh:
                    fh.writelines(json.dumps({"repo": repo, "row": row_of[c["sha"]], "text": c["text"]}) + "\n"
                                  for c in new[:: max(1, len(new) // FIDELITY_N)][:FIDELITY_N])
            np.save(vec_path, np.stack(vecs) if vecs else np.zeros((0, DIM), np.float16))
            with open(txt_path, "w") as fh:
                fh.writelines(json.dumps(r) + "\n" for r in rows)
            with open(dst + ".tmp", "w") as fh:                # written last: its presence marks the state done
                fh.writelines(json.dumps({k: c[k] for k in ("path", "lo", "hi", "name")} | {"row": row_of[c["sha"]]})
                              + "\n" for c in chunks)
            os.replace(dst + ".tmp", dst)
            stats["states"] += 1
            stats["chunks"] += len(chunks)
            print(f"{repo} {rev[:8]}: {len(chunks)} chunks, {len(new)} new, {len(rows)} vectors", flush=True)
        stats["embedded"] += n_repo
        stats["per_repo"][repo] = {"vectors": len(rows), "seconds": round(time.time() - t_repo, 1)}
    stats["seconds"] = round(time.time() - t_all, 1)
    manifest = {"model": {k: v for k, v in model_meta.items() if k != "paths"},
                "index_file": getattr(encoder, "model_file", None),
                "max_tokens": MAX_TOKENS,
                "pooling": "mean over the attention mask, L2-normalised", "providers": encoder.providers,
                "chunker": "harness/experiments/r3/baseline_tools.py BaselineTools._chunk", "plan": p,
                "stats": stats, "runtimes": _versions(),
                "complete": all(os.path.exists(os.path.join(out, r, f"chunks_{v[:12]}.jsonl"))
                                for r, vs in p["states"].items() for v in vs)}
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    return manifest


def agreement(model_meta: dict, queries: list[str], out: str, k: int = 10, repo: str | None = None) -> dict:
    """The CPU query variants against the indexing model: top-k overlap of their rankings over one repository's
    vectors, per query (the step A1-0 check; it reads no gold)."""
    import numpy as np
    repo = repo or sorted(d for d in os.listdir(out) if os.path.isdir(os.path.join(out, d)))[0]
    V = np.load(os.path.join(out, repo, "vectors.f16.npy")).astype(np.float32)
    ref = Encoder(model_meta["paths"][MODEL_FILE], model_meta["paths"]["tokenizer.json"], ["CPUExecutionProvider"])
    res = {"repo": repo, "queries": len(queries), "k": k}
    base = ref.encode(queries) @ V.T
    top = [set(np.argsort(-r)[:k]) for r in base]
    for var in [v for v in VARIANTS if v in model_meta["paths"]]:
        t0 = time.time()
        enc = Encoder(model_meta["paths"][var], model_meta["paths"]["tokenizer.json"], ["CPUExecutionProvider"])
        q = enc.encode(queries)
        secs = (time.time() - t0) / max(len(queries), 1)
        got = [set(np.argsort(-r)[:k]) for r in q @ V.T]
        res[var] = {"mean_topk_overlap": round(float(np.mean([len(a & b) / k for a, b in zip(top, got)])), 3),
                    "seconds_per_query_cpu": round(secs, 4)}
    t0 = time.time()
    ref.encode(queries[:20])
    res[MODEL_FILE] = {"seconds_per_query_cpu": round((time.time() - t0) / max(min(20, len(queries)), 1), 4)}
    return res


def index_fidelity(model_meta: dict, out: str) -> dict:
    """The stored (GPU-built) vectors against the fp32 reference re-embedded on CPU, for the sample `build` kept
    (`fidelity_sample.jsonl`: up to FIDELITY_N chunk texts and their rows): cosine per chunk, 1.0 = identical."""
    import numpy as np
    path = os.path.join(out, "fidelity_sample.jsonl")
    rows = [json.loads(x) for x in open(path)] if os.path.exists(path) else []
    if not rows:
        return {"n": 0}
    ref = Encoder(model_meta["paths"][MODEL_FILE], model_meta["paths"]["tokenizer.json"], ["CPUExecutionProvider"])
    V = np.load(os.path.join(out, rows[0]["repo"], "vectors.f16.npy")).astype(np.float32)
    cos = []
    for i in range(0, len(rows), BATCH):
        part = rows[i:i + BATCH]
        q = ref.encode([r["text"] for r in part])
        cos += [float(q[k] @ V[r["row"]]) for k, r in enumerate(part)]
    return {"n": len(cos), "repo": rows[0]["repo"], "cosine_min": round(min(cos), 5),
            "cosine_mean": round(sum(cos) / len(cos), 5)}


def _versions() -> dict:
    out = {"python": sys.version.split()[0]}
    for mod in ("onnxruntime", "tokenizers", "numpy", "huggingface_hub"):
        try:
            out[mod] = __import__(mod).__version__
        except Exception:                                   # noqa: BLE001
            out[mod] = None
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    p1 = sub.add_parser("plan")
    p1.add_argument("tasks", nargs="+")
    p1.add_argument("--out", required=True)
    p2 = sub.add_parser("build")
    p2.add_argument("plan")
    p2.add_argument("clones")
    p2.add_argument("out")
    p2.add_argument("--cache", default=os.path.expanduser("~/.cache/hf"))
    p2.add_argument("--deadline", type=float)
    a = ap.parse_args(argv)
    if a.mode == "plan":
        pl = plan(a.tasks)
        json.dump(pl, open(a.out, "w"), indent=1)
        print(json.dumps({"n_states": pl["n_states"], "per_repo": {r: len(v) for r, v in pl["states"].items()}}))
        return 0
    meta = fetch_model(a.cache)
    enc = Encoder(meta["paths"][GPU_BUILD_FILE], meta["paths"]["tokenizer.json"],
                  ["CUDAExecutionProvider", "CPUExecutionProvider"], model_file=GPU_BUILD_FILE)
    print(json.dumps(build(a.plan, a.clones, a.out, enc, meta, a.deadline)["stats"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
