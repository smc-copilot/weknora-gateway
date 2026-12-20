"""Tenants, memberships and approved handoff."""

import httpx

from wkg.domain.common import Error, check, ident
from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure.approval import preflight, summary
from wkg.infrastructure.mapping import load_mapping, save_mapping

from .client import _admin_session, _client
from .users import _list_users

MEMBER_PAGE = 100


def _members(client, token, tenant_id):
    headers = {"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id}
    page = 1
    collected = []
    seen = set()
    total = None
    while True:
        response = client.get(
            f"tenants/{tenant_id}/members",
            params={"page": page, "page_size": MEMBER_PAGE},
            headers=headers,
        )
        if response.status_code in (401, 403):
            raise WorkspaceError("ADMIN_TARGET_DENIED", status="FAIL", http=1)
        if response.status_code != 200 or response.json().get("success") is not True:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        data = response.json().get("data") or {}
        members = data.get("members")
        if not isinstance(members, list):
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        current_total = data.get("total")
        if not isinstance(current_total, int) or current_total < 0:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if total is None:
            total = current_total
        elif current_total != total:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if not members and len(collected) < total:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        for row in members:
            member_id = str(row.get("user_id") or "")
            if not member_id or member_id in seen:
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
            seen.add(member_id)
            collected.append(row)
        if len(collected) >= total:
            break
        page += 1
        if page > 1000:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    if len(collected) != total:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    return collected


def _verify_space(client, token, tenant_id, user_id, admin_id, cross_tenant):
    headers = {"Authorization": "Bearer " + token, "X-Tenant-ID": tenant_id}
    current = client.get("tenants/current", headers=headers)
    if current.status_code in (401, 403):
        raise WorkspaceError("ADMIN_TARGET_DENIED", status="FAIL", http=1)
    data = current.json().get("data") or {}
    if current.status_code != 200 or current.json().get("success") is not True:
        raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
    if str(data.get("id")) != tenant_id:
        raise WorkspaceError("ADMIN_TARGET_DENIED", status="FAIL", http=1)
    members = _members(client, token, tenant_id)
    employee = None
    for row in members:
        member_id = str(row.get("user_id") or "")
        if member_id == user_id:
            employee = row
        elif member_id == admin_id and cross_tenant:
            continue
        elif row.get("status") == "active":
            raise WorkspaceError("PERSONAL_SPACE_CONFLICT")
    if not employee or employee.get("status") != "active" or employee.get("role") != "owner":
        raise WorkspaceError("PERSONAL_SPACE_CONFLICT")
    return True


def create_space(client, token, admin, body):
    auth = {"Authorization": "Bearer " + token}
    response = client.post("tenants", headers=auth, json={"name": body["name"]})
    check(
        response.status_code in (200, 201) and response.json().get("success") is True,
        "UPSTREAM_UNKNOWN",
    )
    space = str(response.json()["data"]["id"])
    check(space.isascii() and space.isdigit() and int(space) > 0, "UPSTREAM_UNKNOWN")
    members = _members(client, token, space)
    owners = [
        str(m["user_id"]) for m in members if m.get("status") == "active" and m.get("role") == "owner"
    ]
    check(admin in owners, "RECONCILE_REQUIRED")
    return dict(code="SPACE_CREATED", tenant_id=space, owner_id=admin)


def change_member(client, token, action, body):
    space = body["tenant_id"]
    headers = {"Authorization": "Bearer " + token, "X-Tenant-ID": space}
    path = f"tenants/{space}/members"
    resp = client.get("tenants/current", headers=headers)
    check(
        resp.status_code == 200
        and resp.json().get("success") is True
        and str(resp.json()["data"]["id"]) == space,
        "MISDIRECTED_TARGET",
    )
    # Only explicit independent spaces. Never adjust a personal owner's role.
    members = _members(client, token, space)
    user = body["user_id"]
    member = next((m for m in members if str(m["user_id"]) == user), None)
    if action == "member.add":
        matches = [
            r for r in _list_users(client, token, body["email"]) if r.get("email") == body["email"]
        ]
        check(
            len(matches) == 1
            and str(matches[0]["id"]) == user
            and matches[0].get("is_active") is True,
            "IDENTITY_CONFLICT",
        )
        check(not member, "MEMBER_CONFLICT")
        resp = client.post(path, headers=headers, json={"email": body["email"], "role": body["role"]})
    else:
        check(
            member and member["role"] != "owner" and member.get("role") == body["expected_role"],
            "MEMBER_CONFLICT",
        )
        path += "/" + ident(user)
        if action == "member.remove":
            resp = client.delete(path, headers=headers)
        else:
            resp = client.put(path, headers=headers, json={"role": body["role"]})
    check(resp.status_code in (200, 201) and resp.json().get("success") is True, "UPSTREAM_UNKNOWN")
    current = next((m for m in _members(client, token, space) if str(m["user_id"]) == user), None)
    if action == "member.remove":
        check(not current, "RECONCILE_REQUIRED")
    else:
        check(
            current and current["role"] == body["role"] and current["status"] == "active",
            "RECONCILE_REQUIRED",
        )
    return dict(code="MEMBERSHIP_CONFIRMED", tenant_id=space, user_id=user, role=body.get("role"))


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
