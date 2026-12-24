from .common import Error, check, ident


def permission(p, kb, i, source, verified):
    if p.get("scope_kind") == "employee_dynamic":
        check(p.get("employee_user"), "ACCESS_DENIED")
        if source == "own":
            check(str(kb.get("tenant_id")) == p["space_ref"], "SPACE_MISMATCH")
            check(kb.get("creator_id"), "SCOPE_INCOMPLETE")
            if kb["creator_id"] != p["employee_user"] or kb.get("is_shared"):
                return None
    if any(limit is not None and i not in limit for limit in (p.get("allowed"), p.get("limits"))):
        return None
    writable = (
        source == "own"
        and p["allow_write"]
        and kb.get("type") == "document"
        and (str(kb.get("tenant_id")) == p["space_ref"] or i in verified)
        and kb.get("is_shared") is not True
        and kb.get("writable") is not False
    )
    return {
        "id": i,
        "name": str(kb.get("name", "")),
        "type": kb.get("type", "document"),
        "source": source,
        "writable": writable,
    }


def filtered(bases, ids):
    if ids is None:
        return sorted(bases)
    check(all(ident(i) in bases for i in ids), "ACCESS_DENIED")
    return sorted(set(ids))


def choose(verified, bases, p, explicit):
    if p.get("scope_kind") == "employee_dynamic":
        check(explicit is not None, "TARGET_REQUIRED")
    if explicit is not None or p["default_kb"]:
        target = explicit or p["default_kb"]
        check(bases.get(target, {}).get("writable"), "TARGET_INVALID")
        return target
    valid = [i for i, b in bases.items() if b["writable"] and i in verified]
    check(len(valid) == 1, "TARGET_REQUIRED")
    return valid[0]


def result(r):
    data = dict(operation_id=r["op"], knowledge_base_id=r["target"], submission=r["state"])
    if r["state"] == "ACCEPTED":
        return dict(
            **data,
            code="ACCEPTED",
            knowledge_id=r["doc"],
            retrieval_verified=r.get("verified", False),
        )
    if r["state"] == "REJECTED":
        raise Error("SUBMISSION_REJECTED", **data)
    data["submission"] = "UNKNOWN"
    raise Error("SUBMISSION_UNKNOWN", **data)
