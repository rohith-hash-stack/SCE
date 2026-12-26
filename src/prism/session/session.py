"""PRISM sessions: an edit-aware index per workspace, owned by an explicit handle (docs/architecture/
SINGLE_VS_MULTI_TURN_AUDIT.md, Option A).

The single-turn surface (`prism.mcp.cache.GraphCache`) indexes a repository once and serves that snapshot until
`reindex_repo`. A **session** is the multi-turn counterpart. It owns:

- its own index of a workspace (`WorkspaceIndex`): a shadow tree that follows the workspace's edits. After an edit,
  only the edited files and those depending on them are re-indexed (`prism.graph.incremental`); a file left
  unparsable keeps its last parsable version;
- the `RepoContext` the tools read, rebuilt for each new index. Its expensive parts (tags, contracts, hierarchy,
  distance engine) are computed on first read when `lazy`;
- the post-edit static guardrail (`prism.gateway.static_guard.StaticGuard`). `notify_edit` reports what an edit
  introduced: syntax errors, undefined names, broken imports, calls that no longer bind;
- per-index services the tools reuse across calls (`RepoContext.services`: the change-context builder, the
  question index).

Nothing here touches the MCP server's own cache or another session: two sessions never share mutable state. The
derived caches they read (`prism.traversal._cache_keys`) are content-keyed and LRU-bounded, so a session never
needs to clear them.

**Handles, not connections.** A session is addressed by an explicit `session_id` (`SessionRegistry`), passed with
every call. This matches stateless transports (Streamable HTTP: any request may reach any server process holding the
registry), and is just as simple over stdio or from the CLI. `SESSIONS` is the process's registry; a caller that
wants isolation, such as a test or an embedding host, makes its own `SessionRegistry`.
"""
from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field

from prism.session.workspace import Refresh, WorkspaceIndex

_UNSET = object()


def build_repo_context(index, lazy: bool = True):
    """The `RepoContext` for `index`'s current builder (`index.builder`, rooted at `index.shadow`). With `lazy`, the
    tag matrix, metamodel, distance engine, contracts and hierarchy are computed on first read; none of the editing
    tools reads them (`prism.slice` / `prism.blast_radius` do)."""
    from prism.mcp.cache import RepoContext
    from prism.traversal._cache_keys import snapshot_signature
    b, root = index.builder, index.shadow
    if not lazy:
        from prism.graph.hierarchy import compute_hierarchical_profile
        from prism.graph.metamodel import SemanticMetamodel
        from prism.runtime.contract_cache import compute_or_load_contracts
        from prism.slicer.distance import DistanceConfig, DistanceEngine
        tags = index.tag_matrix
        metamodel = SemanticMetamodel()
        contracts = compute_or_load_contracts(b, root)
        return RepoContext(repo_root=root, builder=b, tag_matrix=tags, metamodel=metamodel,
                           distance_engine=DistanceEngine(metamodel, tags, DistanceConfig()), runtime_state={},
                           contracts=contracts, hierarchy=compute_hierarchical_profile(b, contracts, root),
                           snapshot_signature=snapshot_signature(b))

    class _LazyRepoContext(RepoContext):
        _lazy_names = ("tag_matrix", "metamodel", "distance_engine", "contracts", "hierarchy")

        def __getattribute__(self, name):
            if name in object.__getattribute__(self, "_lazy_names"):
                store = object.__getattribute__(self, "__dict__")
                if store.get(name, _UNSET) is _UNSET:
                    store[name] = object.__getattribute__(self, "_compute")(name)
                return store[name]
            return object.__getattribute__(self, name)

        def _compute(self, name):
            from prism.graph.hierarchy import compute_hierarchical_profile
            from prism.graph.metamodel import SemanticMetamodel
            from prism.runtime.contract_cache import compute_or_load_contracts
            from prism.slicer.distance import DistanceConfig, DistanceEngine
            if name == "tag_matrix":
                return index.tag_matrix
            if name == "metamodel":
                return SemanticMetamodel()
            if name == "distance_engine":
                return DistanceEngine(self.metamodel, self.tag_matrix, DistanceConfig())
            if name == "contracts":
                return compute_or_load_contracts(self.builder, self.repo_root)
            return compute_hierarchical_profile(self.builder, self.contracts, self.repo_root)

    return _LazyRepoContext(repo_root=root, builder=b, tag_matrix=_UNSET, metamodel=_UNSET,
                            distance_engine=_UNSET, runtime_state={}, contracts=_UNSET, hierarchy=_UNSET,
                            snapshot_signature=snapshot_signature(b))


@dataclass
class EditReport:
    """What `Session.notify_edit` found: the files whose bytes changed, those left unparsable (their last parsable
    version is what the index shows), whether the index was rebuilt, and the guardrail's notes per edited file."""
    changed: list[str] = field(default_factory=list)
    gated: list[str] = field(default_factory=list)
    rebuilt: bool = False
    seconds: float = 0.0
    notes: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"changed": self.changed, "gated": self.gated, "rebuilt": self.rebuilt,
                "seconds": round(self.seconds, 3), "notes": self.notes}


class Session:
    """One workspace's edit-aware index, its tool context and its guardrail (see the module docstring)."""

    def __init__(self, index, *, owns_index: bool = False, lazy: bool = True, guard: bool = True, is_test=None,
                 scratch: str | None = None):
        self.index = index
        self.owns_index = owns_index
        self.lazy = lazy
        self.scratch = scratch
        self.guard = None
        if guard:
            from prism.gateway.static_guard import StaticGuard
            self.guard = StaticGuard(index.shadow, is_test=is_test)
        self._ctx = None
        self._ctx_builder = None
        self._lock = threading.RLock()
        self.last_refresh: Refresh | None = None
        self.closed = False
        #: refresh before every answer the MCP server gives from this session (`prism.session_open(auto_refresh=)`);
        #: a host that refreshes on its own (the R3 harness) leaves it off
        self.auto_refresh = False

    @classmethod
    def open(cls, workspace: str, *, incremental: bool = True, lazy: bool = True, guard: bool = True,
             language_tier: str | None = None, scratch_dir: str | None = None) -> "Session":
        """A session over `workspace` (a directory, a git checkout or not) with its own shadow tree in a fresh
        scratch directory, removed by `close`."""
        workspace = os.path.abspath(workspace)
        if not os.path.isdir(workspace):
            raise FileNotFoundError(f"workspace does not exist or is not a directory: {workspace}")
        scratch = tempfile.mkdtemp(prefix="prism-session-", dir=scratch_dir)
        try:
            index = WorkspaceIndex(workspace, os.path.join(scratch, "shadow"), language_tier=language_tier,
                                   incremental=incremental, lazy_tags=lazy)
        except Exception:
            shutil.rmtree(scratch, ignore_errors=True)
            raise
        return cls(index, owns_index=True, lazy=lazy, guard=guard, scratch=scratch)

    # ------------------------------------------------------------------ what the tools read
    @property
    def root(self) -> str:
        """Where the index's paths live (the shadow tree; its relative paths are the workspace's)."""
        return self.index.shadow

    @property
    def workspace(self) -> str:
        return self.index.workdir

    @property
    def builder(self):
        return self.index.builder

    def context(self):
        """The `RepoContext` for the current index (built once per index)."""
        with self._lock:
            self._check_open()
            if self._ctx is None or self._ctx_builder is not self.index.builder:
                self._ctx = build_repo_context(self.index, lazy=self.lazy)
                self._ctx_builder = self.index.builder
            return self._ctx

    def context_is_current(self) -> bool:
        return self._ctx is not None and self._ctx_builder is self.index.builder

    # ------------------------------------------------------------------ edits
    def refresh(self) -> Refresh:
        """Bring the index up to date with the workspace (`WorkspaceIndex.refresh`: the edited files and their
        dependents re-indexed when `incremental`). The tool context follows on its next read."""
        with self._lock:
            self._check_open()
            r = self.index.refresh()
            self.last_refresh = r
            return r

    def notify_edit(self, paths=None, check_unchanged: bool = False) -> EditReport:
        """After the caller edited the workspace: refresh, then run the guardrail on each edited file (`paths`,
        workspace-relative; None: every file whose bytes changed) against the index before and after the edit.
        `check_unchanged` also checks a named path whose bytes this refresh did not see change (an earlier refresh
        already picked the edit up)."""
        with self._lock:
            self._check_open()
            t = time.perf_counter()
            rels = None if paths is None else [self._relpath(p) for p in paths]
            before: dict[str, str | None] = {}
            if self.guard is not None:
                for rel in rels if rels is not None else list(self.index.files):
                    before[rel] = _read(os.path.join(self.index.shadow, rel))
            prev = self.index.builder
            r = self.refresh()
            report = EditReport(changed=list(r.changed), gated=list(r.gated), rebuilt=r.rebuilt)
            if self.guard is not None:
                for rel in (rels if rels is not None else r.changed):
                    if rel not in r.changed and not check_unchanged:
                        continue
                    st = self.index.files.get(rel)
                    try:
                        note = self.guard.check(prev, self.index.builder, rel, before.get(rel),
                                                _read(os.path.join(self.index.workdir, rel)),
                                                gated=bool(st is not None and st.gated))
                    except Exception as exc:  # noqa: BLE001 - the guardrail never breaks a refresh
                        note = f"(PRISM check skipped: {type(exc).__name__})"
                    if note:
                        report.notes[rel] = note
            report.seconds = time.perf_counter() - t
            return report

    def _relpath(self, path: str) -> str:
        """A workspace-relative path: an absolute path must lie inside the workspace; `..` is never accepted."""
        p = str(path).replace("\\", "/")
        if os.path.isabs(p):
            ws = self.index.workdir.replace("\\", "/").rstrip("/") + "/"
            if not p.startswith(ws):
                raise ValueError(f"{path!r} is outside the session's workspace")
            p = p[len(ws):]
        p = p.removeprefix("./")
        if ".." in p.split("/"):
            raise ValueError(f"{path!r} leaves the session's workspace")
        return p

    # ------------------------------------------------------------------ lifecycle
    def close(self) -> None:
        """Drop this session's context and its parse-cache entries; remove its shadow tree if it owns it."""
        with self._lock:
            if self.closed:
                return
            self.closed = True
            self._ctx = self._ctx_builder = None
            from prism.parser import cache as parse_cache
            prefix = self.index.shadow.replace("\\", "/").rstrip("/") + "/"     # keyed "path:sha256"
            with parse_cache._lock:
                for k in [k for k in parse_cache._cache if k.startswith(prefix)]:
                    del parse_cache._cache[k]
            if self.owns_index:
                self.index.close()
                if self.scratch:
                    shutil.rmtree(self.scratch, ignore_errors=True)

    def _check_open(self) -> None:
        if self.closed:
            raise SessionClosedError("this PRISM session is closed")


class SessionClosedError(RuntimeError):
    pass


class UnknownSessionError(KeyError):
    pass


class SessionRegistry:
    """Sessions by handle. `open` / `attach` return a new opaque `session_id`; every later call names it. At most
    `max_sessions` live at once: opening one more closes the least recently used."""

    def __init__(self, max_sessions: int = 16):
        self.max_sessions = max_sessions
        self._sessions: OrderedDict[str, Session] = OrderedDict()
        self._lock = threading.RLock()

    def open(self, workspace: str, **kw) -> str:
        return self.attach(Session.open(workspace, **kw))

    def attach(self, session: Session) -> str:
        """Register an existing session (one whose index another owner manages, such as the R3 harness's)."""
        sid = uuid.uuid4().hex
        with self._lock:
            self._sessions[sid] = session
            while len(self._sessions) > self.max_sessions:
                _old, s = self._sessions.popitem(last=False)
                s.close()
        return sid

    def get(self, session_id: str) -> Session:
        with self._lock:
            s = self._sessions.get(session_id)
            if s is None:
                raise UnknownSessionError(f"no open PRISM session {session_id!r}")
            self._sessions.move_to_end(session_id)
            return s

    def close(self, session_id: str) -> bool:
        with self._lock:
            s = self._sessions.pop(session_id, None)
        if s is None:
            return False
        s.close()
        return True

    def ids(self) -> list[str]:
        with self._lock:
            return list(self._sessions)

    def __len__(self) -> int:
        return len(self._sessions)


def _read(path: str) -> str | None:
    try:
        with open(path, encoding="utf8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


#: The process's session registry (the MCP server's `prism.session_*` tools use it).
SESSIONS = SessionRegistry()
