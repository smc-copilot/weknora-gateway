"""Explicitly authorized tenant and membership mutations with readback."""

from wkg.domain.common import check, ident

from .members import _members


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
        from wkg.adapters.weknora.users.directory import _list_users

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
