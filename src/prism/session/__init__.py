"""PRISM sessions: an edit-aware index, tool context and post-edit guardrail per workspace, addressed by an explicit
handle (`prism.session.session`; docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md, Option A)."""
from prism.session.session import (  # noqa: F401
    SESSIONS,
    EditReport,
    Session,
    SessionClosedError,
    SessionRegistry,
    UnknownSessionError,
    build_repo_context,
)
from prism.session.workspace import Refresh, WorkspaceIndex  # noqa: F401
