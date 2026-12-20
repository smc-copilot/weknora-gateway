"""Native user directory and account creation."""

from wkg.domain.common import Error, check, ident
from wkg.domain.workspace import WorkspaceError, _match_user

PAGE = 50


def _list_users(client, token, email):
    headers = {"Authorization": "Bearer " + token}
    offset = 0
    collected = []
    seen = {}
    while True:
        response = client.get(
            "system/admin/users",
            params={"q": email, "offset": offset, "limit": PAGE},
            headers=headers,
        )
        if response.status_code != 200:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        body = response.json()
        users = body.get("users")
        if not isinstance(users, list) or body.get("offset") != offset:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        if not users and body.get("has_more") is True:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        for row in users:
            if not isinstance(row, dict) or not row.get("id"):
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
            row_id = str(row["id"])
            previous = seen.get(row_id)
            snapshot = (row.get("email"), row.get("is_active"), row.get("tenant_id"))
            if previous and previous != snapshot:
                raise WorkspaceError("USER_AMBIGUOUS")
            if previous:
                raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
            seen[row_id] = snapshot
            collected.append(row)
        if body.get("has_more") is False:
            break
        if body.get("has_more") is not True:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        nxt = offset + int(body.get("limit") or PAGE)
        if nxt <= offset or nxt > 1000000:
            raise WorkspaceError("UPSTREAM_CONTRACT_MISMATCH", status="FAIL", http=1)
        offset = nxt
    return collected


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
