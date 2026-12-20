"""Resource handoff: Admin JWT creates space, grants access, then maps to gateway."""

import httpx

from wkg.domain.common import Error
from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure.approval import preflight
from wkg.instance import summary
from wkg.mapping import load_mapping, save_mapping

from ..credentials.identity import _admin_session, _client
from ..users.directory import _list_users
from .resources import change_member, create_space


def handoff_mapping(
    env_file,
    mapping_file,
    approval,
    user_id,
    space_name,
    transport=None,
    simulate=False,
    *,
    approval_file=None,
    run_id=None,
):
    existing = load_mapping(mapping_file)
    if existing and existing.get("granted"):
        return summary(status="PASS", code="MAPPING_REUSED", stage="RESOURCE"), 0, existing
    actions = (approval or {}).get("actions") or []
    if "resource" not in actions:
        return summary(status="BLOCKED", code="WAIT_RESOURCE_APPROVAL", stage="RESOURCE"), 3, None
    if not user_id or not space_name:
        return summary(status="BLOCKED", code="WAIT_USER_EMAIL", stage="RESOURCE"), 3, None
    if simulate:
        tenant_id = str((approval or {}).get("simulate_tenant_id") or "1")
        mapping = save_mapping(
            mapping_file,
            dict(user_id=user_id, tenant_id=tenant_id, owner=True, granted=True),
        )
        return summary(status="PASS", code="MAPPING_SAVED", stage="RESOURCE"), 0, mapping
    if approval.get("approved") is not True or approval.get("live_read") is not True:
        return summary(status="BLOCKED", code="WAIT_MANUAL_CONFIG", stage="RESOURCE"), 3, None
    try:
        permit = preflight(env_file, run_id, approval_file, action="resource")
        if permit.record != approval:
            raise WorkspaceError("CONFIG_DRIFT")
        parsed = permit.parsed
    except WorkspaceError as exc:
        return summary(status=exc.status, code=exc.code, stage="RESOURCE"), exc.http, None
    try:
        with _client(parsed, transport) as client:
            token, admin, cross = _admin_session(client, parsed)
            if not cross:
                return summary(status="BLOCKED", code="WAIT_OWNER", stage="RESOURCE"), 3, None
            matches = [
                m
                for m in _list_users(client, token, "")
                if str(m["id"]) == user_id and m.get("is_active") is True and m.get("email")
            ]
            if len(matches) != 1:
                return summary(status="BLOCKED", code="USER_NOT_FOUND", stage="RESOURCE"), 3, None
            permit.recheck()
            space = create_space(client, token, admin, {"name": space_name})
            permit.recheck()
            change_member(
                client,
                token,
                "member.add",
                {
                    "tenant_id": space["tenant_id"],
                    "user_id": user_id,
                    "email": matches[0]["email"],
                    "role": "owner",
                },
            )
            mapping = save_mapping(
                mapping_file,
                dict(user_id=user_id, tenant_id=space["tenant_id"], owner=True, granted=True),
            )
            return summary(status="PASS", code="MAPPING_SAVED", stage="RESOURCE"), 0, mapping
    except (WorkspaceError, Error, httpx.HTTPError, ValueError):
        return summary(status="FAIL", code="RECONCILE_REQUIRED", stage="RESOURCE"), 1, None
