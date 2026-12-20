"""Admin-only user creation. Drop any generated password before returning."""

from wkg.domain.common import Error, check, ident
from wkg.domain.workspace import _match_user

from .directory import _list_users


def create_user(client, token, body):
    email = body["email"]
    response = client.post(
        "system/admin/users/create",
        headers={"Authorization": "Bearer " + token},
        json={"username": body["username"], "email": email},
    )
    if response.status_code == 409:
        raise Error("IDENTITY_CONFLICT")
    check(response.status_code in (200, 201), "UPSTREAM_UNKNOWN")
    record = response.json()["user"]
    user = ident(str(record.get("id") or ""))
    check(record.get("email") == email, "IDENTITY_CONFLICT")
    rows = _list_users(client, token, email)
    actual, tenant = _match_user(rows, email)
    check(user == actual, "IDENTITY_CONFLICT")
    return dict(
        code="USER_CREATED" if response.status_code == 201 else "USER_EXISTS",
        user_id=user,
        tenant_id=tenant,
    )
