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
    commands,
    models,
    receipts,
    resources,
    sessions,
)
from wkg.infrastructure import workspace as storage
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db
from wkg.infrastructure.employee import enroll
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
    permit: approval.Permit | None = field(default=None, repr=False)


def runtime(action, transport=None):
    from wkg.domain.workspace import instance_id
    from wkg.infrastructure.instances import descriptor

    cfg = descriptor(instance_id())
    path = cfg["env_file"]
    daily = action in approval.DAILY_ACTIONS
    approval_file = None if daily else cfg["approval_file"]
    run = None if daily else os.getenv("WKG_RUN_ID")
    check(path and (daily or (approval_file and run)), "WAIT_MANUAL_CONFIG")
    try:
        permit = (
            approval.daily_permit(path, action)
            if daily
            else approval.preflight(path, run, approval_file, action=action)
        )
        parsed = permit.parsed
    except WorkspaceError as exc:
        raise Error(exc.code) from None
    from wkg.infrastructure.instances import verify_pin
    from wkg.infrastructure.registry_source import resolve_registry_source

    if not daily:
        verify_pin(parsed)
    source = resolve_registry_source(None)
    registry = source.path if source.state in {"LOADED", "EMPTY"} else os.getenv("WKG_REGISTRY")
    return Environment(permit.run, path, permit.approval_file, registry, parsed, transport, permit)


def create_management(environment=runtime):
    from wkg.infrastructure import directory, facade, governance, instances, observability, rotation

    return Management(
        admin_auth.authenticate,
        resources.log,
        environment,
        resources,
        workspace,
        ModelService(models),
        instance,
        SimpleNamespace(apply=apply, probe=probe),
        onboard_workspace,
        enroll,
        SimpleNamespace(
            instances=instances,
            directory=directory,
            facade=facade,
            observability=observability,
            governance=governance,
            rotation=rotation,
        ),
    )


management = create_management()


knowledge = Knowledge(sessions, receipts, Native)
