# ============================================================
# THE NO-ANCHOR DENSE INDEX AS A PRIVATE KAGGLE DATASET (docs/r4/phase4/NO_ANCHOR_DESIGN.md §10). CPU only.
# Nothing goes to GitHub: the large files stay on Kaggle.
#
# Reads the `noanchor_index` folder of the first Kaggle run from this notebook's attached input
# (Add Input -> Notebook Output Files -> that run; it appears under /kaggle/input/...), checks it against its own
# manifest.json (complete, 147 start states, 281,819 vectors, the encoder revision), packs it into ONE uncompressed
# tar (about 660 MB; a single file keeps the per-repository folders intact), and creates a PRIVATE Kaggle dataset
# (DATASET_SLUG) holding the tar, its .sha256 and the manifest, with the Kaggle API. It then waits until the dataset
# is ready, downloads the tar back and checks its SHA-256. Re-running is safe: an existing dataset is not replaced
# unless NEW_VERSION is set.
# Later notebooks: Add Input -> Datasets -> DATASET_SLUG; extract once with
#   tar -xf /kaggle/input/<slug>/noanchor_index_516f4baf.tar -C /kaggle/working
# Settings: Accelerator None (CPU), Internet ON, secrets KAGGLE_USERNAME and KAGGLE_KEY (Kaggle -> Settings ->
# API -> Create New Token gives both), the first run's output attached as an input. Paste this file into ONE cell.
# ============================================================

import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time

DATASET_SLUG = "noanchor-index-jina-v2"
DATASET_TITLE = "No-anchor index: jina-embeddings-v2-base-code"
NEW_VERSION = False          # True: upload a new version of an existing dataset
EXPECT = {"complete": True, "states": 147, "vectors": 281819,
          "revision": "516f4baf13dec4ddddda8631e019b5737c8bc250", "index_file": "onnx/model_fp16.onnx"}
INDEX_DIR = None             # None: found under /kaggle/input; or set the path of the attached noanchor_index folder
WORK = "/kaggle/working"
STAGE = f"{WORK}/dataset_upload"


def abort(msg):
    print(f"[ABORT] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def kaggle(*args, check=True):
    r = subprocess.run(["kaggle", *args], capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip()
    print(f"$ kaggle {' '.join(args)}\n{out[-1500:]}", flush=True)
    failed = r.returncode != 0 or re.search(r"\b(40[0-9]|50[0-9]) Client Error|\b40[0-9] |error", out, re.I)
    if "403" in out and "Forbidden" in out:              # never retried: the account or the token is wrong
        abort(f"Kaggle refused the request (403) for {args[:3]}: check that KAGGLE_USERNAME is your exact "
              f"username and KAGGLE_KEY its current key (Settings -> API -> Create New Token)")
    if check and failed:
        abort(f"kaggle {args[0]} {args[1] if len(args) > 1 else ''} failed (exit {r.returncode})")
    r.failed = bool(failed)
    return r


# ---------- credentials ----------
for key in ("KAGGLE_USERNAME", "KAGGLE_KEY"):
    if not os.environ.get(key):
        try:
            from kaggle_secrets import UserSecretsClient
            os.environ[key] = UserSecretsClient().get_secret(key)
        except Exception as exc:
            abort(f"secret {key} unavailable: {exc}")
    os.environ[key] = os.environ[key].strip()           # a pasted secret can carry spaces or a newline
user = os.environ["KAGGLE_USERNAME"]
if not re.fullmatch(r"[A-Za-z0-9_-]{3,}", user):
    abort(f"KAGGLE_USERNAME {user!r} does not look like a Kaggle username")
if not re.fullmatch(r"[0-9a-fA-F]{32}|KGAT_[A-Za-z0-9_-]+", os.environ["KAGGLE_KEY"]):
    print("[warn] KAGGLE_KEY does not look like a Kaggle API key (32 hex characters)", flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "kaggle"], check=True)   # 2.0.2 is outdated
ref = f"{user}/{DATASET_SLUG}"

# ---------- the index, checked ----------
if INDEX_DIR is None:
    hits = sorted({os.path.dirname(p) for p in glob.glob("/kaggle/input/**/manifest.json", recursive=True)
                   if os.path.basename(os.path.dirname(p)) == "noanchor_index"})
    if len(hits) != 1:
        abort(f"expected one attached noanchor_index folder under /kaggle/input, found {hits}; set INDEX_DIR")
    INDEX_DIR = hits[0]
man = json.load(open(os.path.join(INDEX_DIR, "manifest.json")))
n_vec = 0
for repo_dir in sorted(d for d in glob.glob(os.path.join(INDEX_DIR, "*")) if os.path.isdir(d)):
    with open(os.path.join(repo_dir, "texts.jsonl")) as fh:
        n_vec += sum(1 for _ in fh)
got = {"complete": man.get("complete"), "states": man["stats"]["states"], "vectors": n_vec,
       "revision": man["model"]["revision"], "index_file": man.get("index_file")}
chunk_files = len(glob.glob(os.path.join(INDEX_DIR, "*", "chunks_*.jsonl")))
print(f"[index] {INDEX_DIR}: {got}, {chunk_files} start-state files", flush=True)
if got != EXPECT or chunk_files != EXPECT["states"]:
    abort(f"the attached index differs from the one the run reported: {got} vs {EXPECT}")

# ---------- one tar, its sha, the manifest ----------
os.makedirs(STAGE, exist_ok=True)
name = f"noanchor_index_{EXPECT['revision'][:8]}.tar"
arc = os.path.join(STAGE, name)
t0 = time.time()
if not os.path.exists(arc):
    with tarfile.open(arc + ".tmp", "w") as tar:
        tar.add(INDEX_DIR, arcname="noanchor_index")
    os.replace(arc + ".tmp", arc)
digest = sha256(arc)
print(f"[archive] {name}: {os.path.getsize(arc) / 1e6:.1f} MB, sha256 {digest} ({time.time() - t0:.0f} s)", flush=True)
with open(arc + ".sha256", "w") as fh:
    fh.write(f"{digest}  {name}\n")
shutil.copy(os.path.join(INDEX_DIR, "manifest.json"), os.path.join(STAGE, "manifest.json"))
json.dump({"title": DATASET_TITLE, "id": ref, "licenses": [{"name": "other"}],
           "description": (f"Dense code-embedding index for the no-anchor track (SCE, NO_ANCHOR_DESIGN.md §2.3). "
                           f"jinaai/jina-embeddings-v2-base-code @ {EXPECT['revision']} ({EXPECT['index_file']}), "
                           f"{EXPECT['states']} start states, {EXPECT['vectors']} float16 vectors. {name} sha256 "
                           f"{digest}.")},
          open(os.path.join(STAGE, "dataset-metadata.json"), "w"), indent=1)

# ---------- the private dataset ----------
exists = not kaggle("datasets", "status", ref, check=False).failed
if not exists:
    kaggle("datasets", "create", "-p", STAGE)              # private unless --public is given
elif NEW_VERSION:
    kaggle("datasets", "version", "-p", STAGE, "-m", f"{name} sha256 {digest}")
else:
    print(f"[dataset] {ref} exists; checking it (set NEW_VERSION = True to replace it)", flush=True)
for _ in range(60):                                       # Kaggle processes the upload before it can be read
    r = kaggle("datasets", "status", ref, check=False)
    if "ready" in (r.stdout + r.stderr).lower():
        break
    if "error" in (r.stdout + r.stderr).lower() and "not found" not in (r.stdout + r.stderr).lower():
        abort(f"Kaggle reports an error for {ref}; see the output above")
    time.sleep(20)
else:
    abort(f"{ref} did not become ready in 20 minutes; check it on kaggle.com")

# ---------- verify: download the tar back ----------
back = "/tmp/dataset_check"
shutil.rmtree(back, ignore_errors=True)
kaggle("datasets", "download", ref, "-f", name, "-p", back)
files = glob.glob(os.path.join(back, name + "*"))
if files and files[0].endswith(".zip"):                    # single-file downloads can arrive zipped
    subprocess.run(["unzip", "-o", "-q", files[0], "-d", back], check=True)
if not os.path.exists(os.path.join(back, name)) or sha256(os.path.join(back, name)) != digest:
    abort("the downloaded tar's SHA-256 differs from the archive's (or it is missing)")
print(f"[ok] private dataset {ref}: {name} sha256 {digest} verified after download.\n"
      f"Use it: Add Input -> Datasets -> {DATASET_SLUG}; then tar -xf /kaggle/input/{DATASET_SLUG}/{name} "
      f"-C /kaggle/working", flush=True)
