"""R3's index layer (amendment R3-5, Revision 1): now `prism.session.workspace.WorkspaceIndex`, the edit-aware
index PRISM's sessions own (docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md, Option A). Re-exported here under its R3
name so the harness, the replays and the tests keep importing it from where they always did."""
from prism.session.workspace import FileState, Refresh, _sha, error_nodes  # noqa: F401
from prism.session.workspace import WorkspaceIndex as WorkingIndex  # noqa: F401
