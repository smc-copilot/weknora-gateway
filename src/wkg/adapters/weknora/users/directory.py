from wkg.domain.workspace import WorkspaceError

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
