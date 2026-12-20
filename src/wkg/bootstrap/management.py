import os
from dataclasses import dataclass, field

from wkg.adapters.weknora import resources as remote
from wkg.application.models.service import ModelService
from wkg.application.workspace.management import Management
from wkg.domain.common import Error, check
from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure import admin_auth, approval, billing, models, resources

from . import authorization as admin
from .workspace import workspace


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
    return Environment(run, path, approval_file, os.getenv("WKG_REGISTRY"), parsed, transport)


def create_management(environment=runtime):
    return Management(
        admin_auth.authenticate,
        resources.log,
        environment,
        resources,
        workspace,
        ModelService(models),
        remote,
        admin,
        billing,
    )


management = create_management()
