"""Read personal-space membership separately from all knowledge operations."""

import httpx

from wkg.domain.common import Error, check
from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure.config import ConfigError, normalize_base_url, parse_env_file
from wkg.infrastructure.instances import descriptor

from .client import _admin_session, _client
from .tenants import _verify_space


def verify(p, item, session):
    try:
        path = descriptor(p["instance_id"])["env_file"]
        check(path, "CONFIG_DRIFT")
        cfg = parse_env_file(path)
        check(cfg["normalized_base_url"] == normalize_base_url(item["base_url"]), "CONFIG_DRIFT")
        with _client(cfg, p.get("transport"), p.get("simulate", False)) as client:
            token, admin, cross = session or _admin_session(client, cfg)
            _verify_space(client, token, p["space_ref"], p["employee_user"], admin, cross)
            return token, admin, cross
    except WorkspaceError as exc:
        raise Error(
            "ACCESS_DENIED" if exc.code == "PERSONAL_SPACE_CONFLICT" else "SCOPE_INCOMPLETE"
        ) from None
    except (httpx.HTTPError, ConfigError, ValueError, KeyError, OSError, TypeError, AttributeError):
        raise Error("SCOPE_INCOMPLETE") from None
