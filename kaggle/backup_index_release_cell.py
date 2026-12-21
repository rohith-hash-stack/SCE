# ============================================================
# BACKUP: the no-anchor dense index as a GitHub Release asset (docs/r4/phase4/NO_ANCHOR_DESIGN.md §10). CPU only.
#
# Reads the `noanchor_index` folder of the first Kaggle run from the notebook's attached output
# (Add Input -> Notebook Output Files -> that run; it appears under /kaggle/input/...), checks it against its own
# manifest.json (complete, 147 start states, 281,819 vectors, the encoder revision), packs it into ONE uncompressed
# tar (about 660 MB; the vectors are float16 and do not compress), computes its SHA-256, and uploads it with the
# sha and the manifest to a GitHub Release of this repository via the Releases API, using GITHUB_TOKEN. It then
# downloads the asset back and checks its SHA-256. Re-running is safe: a release or asset already there with the
# same sha is kept. The repository must be private (a public repository's releases are public): the cell stops
# otherwise unless ALLOW_PUBLIC is set.
# Settings: Accelerator None (CPU), Internet ON, secret GITHUB_TOKEN, the first run's output attached as an input.
# Paste this whole file into ONE cell.
# ============================================================

import glob
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import time
import urllib.request

OWNER, REPO = "rohith-hash-stack", "SCE"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
TAG = "noanchor-index-v1"
TARGET_COMMIT = "5d00c229c6655fcbcd492d4e289a32e964d937bf"    # the code that built the index
EXPECT = {"complete": True, "states": 147, "vectors": 281819,
          "revision": "516f4baf13dec4ddddda8631e019b5737c8bc250", "index_file": "onnx/model_fp16.onnx"}
INDEX_DIR = None             # None: found under /kaggle/input; or set the path of the attached noanchor_index folder
ALLOW_PUBLIC = False
WORK = "/kaggle/working"
API = f"https://api.github.com/repos/{OWNER}/{REPO}"


def abort(msg):
    print(f"[ABORT] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(1)


token = os.environ.get("GITHUB_TOKEN")
if not token:
    try:
        from kaggle_secrets import UserSecretsClient
        token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
HDR = {"Authorization": f"token {token}", "Accept": "application/vnd.github+json",
       "X-GitHub-Api-Version": "2022-11-28"}


def api(method, url, body=None, headers=None, ok=(200, 201, 204)):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={**HDR, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw and r.headers.get_content_type() == "application/json" else raw)
    except urllib.error.HTTPError as e:
        if e.code in ok:
            return e.code, None
        return e.code, e.read().decode(errors="replace")[:500]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


# ---------- checks ----------
st, who = api("GET", "https://api.github.com/user")
if st != 200 or who.get("login") != EXPECTED_GITHUB_USER:
    abort(f"token check failed: {st} {who if st != 200 else who.get('login')}")
st, repo = api("GET", API)
if st != 200:
    abort(f"cannot read the repository: {st} {repo}")
if not repo.get("private") and not ALLOW_PUBLIC:
    abort("the repository is public, so its releases are public; set ALLOW_PUBLIC = True to upload anyway")

if INDEX_DIR is None:
    hits = sorted({os.path.dirname(p) for p in glob.glob("/kaggle/input/**/manifest.json", recursive=True)
                   if os.path.basename(os.path.dirname(p)) == "noanchor_index"})
    if len(hits) != 1:
        abort(f"expected one attached noanchor_index folder under /kaggle/input, found {hits}; set INDEX_DIR")
    INDEX_DIR = hits[0]
man = json.load(open(os.path.join(INDEX_DIR, "manifest.json")))
got = {"complete": man.get("complete"), "states": man["stats"]["states"], "vectors": None,
       "revision": man["model"]["revision"], "index_file": man.get("index_file")}
n_vec = 0
for repo_dir in sorted(d for d in glob.glob(os.path.join(INDEX_DIR, "*")) if os.path.isdir(d)):
    with open(os.path.join(repo_dir, "texts.jsonl")) as fh:
        n_vec += sum(1 for _ in fh)
got["vectors"] = n_vec
chunk_files = len(glob.glob(os.path.join(INDEX_DIR, "*", "chunks_*.jsonl")))
print(f"[index] {INDEX_DIR}: {got}, {chunk_files} start-state files", flush=True)
if got != EXPECT or chunk_files != EXPECT["states"]:
    abort(f"the attached index differs from the one the run reported: {got} vs {EXPECT}")

# ---------- the archive ----------
name = f"noanchor_index_{EXPECT['revision'][:8]}.tar"
arc = os.path.join(WORK, name)
t0 = time.time()
if not os.path.exists(arc):
    with tarfile.open(arc + ".tmp", "w") as tar:
        tar.add(INDEX_DIR, arcname="noanchor_index")
    os.replace(arc + ".tmp", arc)
digest = sha256(arc)
size = os.path.getsize(arc)
print(f"[archive] {name}: {size / 1e6:.1f} MB, sha256 {digest} ({time.time() - t0:.0f} s)", flush=True)
if size >= 2 * 1024 ** 3:
    abort("the archive is 2 GiB or more: over GitHub's per-asset limit")
with open(arc + ".sha256", "w") as fh:
    fh.write(f"{digest}  {name}\n")

# ---------- the release ----------
st, rel = api("GET", f"{API}/releases/tags/{TAG}", ok=(200,))
if st == 404 or not isinstance(rel, dict):
    body = (f"No-anchor dense index (docs/r4/phase4/NO_ANCHOR_DESIGN.md §2.3, §9.1): "
            f"jinaai/jina-embeddings-v2-base-code @ {EXPECT['revision']} ({EXPECT['index_file']}), "
            f"{EXPECT['states']} start states, {EXPECT['vectors']} vectors (float16, L2-normalised), built by "
            f"{TARGET_COMMIT[:8]}.\n\n`{name}` sha256 `{digest}` ({size} bytes).")
    st, rel = api("POST", f"{API}/releases", {"tag_name": TAG, "target_commitish": TARGET_COMMIT, "name": TAG,
                                               "body": body, "draft": False, "prerelease": True})
    if st != 201:
        abort(f"could not create the release: {st} {rel}")
print(f"[release] {rel['html_url']}", flush=True)


def upload(path, ctype):
    fname = os.path.basename(path)
    for a in rel.get("assets", []):
        if a["name"] == fname:
            if a["size"] == os.path.getsize(path):
                print(f"[asset] {fname} already there ({a['size']} bytes)", flush=True)
                return a
            api("DELETE", f"{API}/releases/assets/{a['id']}")
    url = rel["upload_url"].split("{")[0] + f"?name={fname}"
    r = subprocess.run(["curl", "-sS", "--fail-with-body", "-X", "POST", "-H", f"Authorization: token {token}",
                        "-H", f"Content-Type: {ctype}", "--data-binary", f"@{path}", url],
                       capture_output=True, text=True)
    if r.returncode:
        abort(f"upload of {fname} failed: {r.stderr[-300:]} {r.stdout[-300:]}")
    a = json.loads(r.stdout)
    print(f"[asset] uploaded {fname}: {a['size']} bytes", flush=True)
    return a


t0 = time.time()
asset = upload(arc, "application/x-tar")
upload(arc + ".sha256", "text/plain")
mpath = os.path.join(WORK, "noanchor_index_manifest.json")
json.dump(man, open(mpath, "w"), indent=1)
upload(mpath, "application/json")
print(f"[upload] {time.time() - t0:.0f} s", flush=True)

# ---------- verify: download the asset back ----------
back = os.path.join("/tmp", name)
r = subprocess.run(["curl", "-sSL", "--fail", "-H", f"Authorization: token {token}", "-H",
                    "Accept: application/octet-stream", "-o", back, f"{API}/releases/assets/{asset['id']}"],
                   capture_output=True, text=True)
if r.returncode:
    abort(f"could not download the asset back: {r.stderr[-300:]}")
if sha256(back) != digest:
    abort("the downloaded asset's SHA-256 differs from the archive's")
print(f"[ok] {name} on release {TAG}: sha256 {digest} verified after download", flush=True)
