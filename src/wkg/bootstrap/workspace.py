"""Stable operator entry points and composition of the workspace use case."""

from wkg.adapters.weknora import management
from wkg.application.workspace.service import Workspace
from wkg.domain.workspace import WorkspaceError, parse_email_input  # noqa:F401
from wkg.infrastructure import approval
from wkg.infrastructure import workspace as storage

workspace = Workspace(management, storage, approval)
resolve_workspace = workspace.resolve_workspace
ensure_workspace_key = workspace.ensure_workspace_key
