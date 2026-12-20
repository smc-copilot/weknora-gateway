from wkg.domain.workspace import WorkspaceError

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
