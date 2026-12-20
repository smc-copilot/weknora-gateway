"""Application composition shared by the CLI and HTTP server."""

import os
from dataclasses import dataclass, field
from functools import partial
from types import SimpleNamespace

from wkg.application import authorization as usecases
from wkg.application.knowledge import Knowledge
from wkg.application.management import Management
from wkg.application.models import ModelService
from wkg.application.workspace import Workspace
from wkg.domain.common import Error, check
from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure import (
    admin_auth,
    approval,
    billing,
    commands,
    models,
    receipts,
    resources,
    sessions,
)
from wkg.infrastructure import workspace as storage
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db
from wkg.infrastructure.onboard import onboard as onboard_workspace
from wkg.weknora import credentials, instance
from wkg.weknora.knowledge import Native

probe = partial(usecases.probe, Native)
apply = partial(usecases.apply, commands, probe)


def apply_operator(request, actor):
    try:
        return apply(request, actor)
    except Exception as exc:
        with db() as c:
            audit(
                c, "management.denied", exc.code if isinstance(exc, Error) else "FAILED", actor=actor
            )
        raise


workspace = Workspace(
    credentials, storage, approval, partial(storage._bind_connection, apply=apply, probe=probe)
)
resolve_workspace = workspace.resolve_workspace
ensure_workspace_key = workspace.ensure_workspace_key


check_instance = partial(instance.check_instance, resolve_workspace=resolve_workspace)


@dataclass(frozen=True)
class Environment:
    run: str
    path: str
    approval_path: str
    registry: str | None
    parsed: dict = field(repr=False)
    transport: object = None


def runtime(action, transport=None):
    path = os.getenv("WKG_ADMIN_ENV_FILE")
    approval_file = os.getenv("WKG_APPROVAL_FILE")
    run = os.getenv("WKG_RUN_ID")
    check(path and approval_file and run, "WAIT_MANUAL_CONFIG")
    try:
        parsed = approval.preflight(path, run, approval_file, action=action).parsed
    except WorkspaceError as exc:
        raise Error(exc.code) from None
    from wkg.infrastructure.registry_source import resolve_registry_source

    source = resolve_registry_source(None)
    registry = source.path if source.state in {"LOADED", "EMPTY"} else os.getenv("WKG_REGISTRY")
    return Environment(run, path, approval_file, registry, parsed, transport)


def create_management(environment=runtime):
    return Management(
        admin_auth.authenticate,
        resources.log,
        environment,
        resources,
        workspace,
        ModelService(models),
        instance,
        SimpleNamespace(apply=apply, probe=probe),
        billing,
        onboard_workspace,
    )


management = create_management()


knowledge = Knowledge(sessions, receipts, Native, billing.admission)
