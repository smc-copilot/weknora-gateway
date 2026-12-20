from wkg.domain.common import Error, check, ident
from wkg.domain.knowledge import permission


def catalog(p, api, scope="all", partial=False):
    check(scope != "shared" or p["allow_shared_read"], "ACCESS_DENIED")
    found = {}
    conflicts = set()
    complete = True
    for source, query in (
        ("own", api.list_knowledge_bases),
        ("shared", api.list_shared_knowledge_bases),
    ):
        if scope not in (source, "all") or (source == "shared" and not p["allow_shared_read"]):
            continue
        try:
            rows = query()["data"]
            check(isinstance(rows, list), "UPSTREAM_INVALID")
            new = {}
            for row in rows:
                kb = row if source == "own" else row.get("knowledge_base")
                check(isinstance(kb, dict), "UPSTREAM_INVALID")
                i = ident(kb.get("id"))
                if source == "own" and kb.get("tenant_id") is not None:
                    check(str(kb["tenant_id"]) == p["space_ref"], "SPACE_MISMATCH")
                entry = permission(p, kb, i, source, api.item.get("verified_write_ids", []))
                if entry is not None:
                    if i in found or i in new:
                        conflicts.add(i)
                    new[i] = entry
            found.update(new)
        except Error as e:
            if e.code in ("SPACE_MISMATCH", "CANCELLED"):
                raise
            if scope != "all" and e.code == "UPSTREAM_DENIED":
                raise
            if not partial:
                raise Error("SCOPE_INCOMPLETE") from None
            complete = False
    for i in conflicts:
        found.pop(i, None)
    if conflicts and not partial:
        raise Error("SCOPE_INCOMPLETE")
    return found, complete and not conflicts
