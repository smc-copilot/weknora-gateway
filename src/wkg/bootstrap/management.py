import os
from dataclasses import dataclass, field

from wkg.adapters.weknora import resources as remote
from wkg.application.models.service import ModelService
from wkg.application.workspace.management import Management
from wkg.domain.common import Error, check
from wkg.infrastructure import admin_auth, approval, billing, models, resources
from wkg.infrastructure.opsenv import ConfigError, normalize_base_url, parse_env_file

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
    allowed = approval._approval_or_wait(approval_file, run, False)
    check(action in allowed["actions"] and allowed.get("expires_at"), "SCOPE_DENIED")
    try:
        parsed = parse_env_file(path)
        check(
            allowed.get("base_url")
            and normalize_base_url(allowed["base_url"]) == parsed["normalized_base_url"],
            "CONFIG_DRIFT",
        )
    except ConfigError as e:
        raise Error(e.code) from None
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
