import re

from wkg.domain.common import Error, check, ident
from wkg.domain.knowledge import result

from .catalog import catalog
from .read import meta, read_doc, search


def write(store, api, p, name, args, op):
    check(p["allow_write"], "ACCESS_DENIED")
    if op is not None:
        check(re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", op))
    explicit = args.get("knowledge_base_id")
    ref = args.get("attachment_ref")
    if name == "upload_document" and ref and p["cancel"].is_set():
        store.discard_upload(p, ref)
        raise Error("CANCELLED")
    try:
        bases, _ = catalog(p, api, "all")
    except Error as exc:
        if name == "upload_document" and exc.code == "SCOPE_INCOMPLETE":
            store.discard_upload(p, ref)
        raise
    if explicit is not None and not bases.get(explicit, {}).get("writable"):
        if name == "upload_document":
            store.discard_upload(p, ref)
        raise Error("TARGET_INVALID")
    # Select only on the first dispatch. A changed default never redirects a retry.
    file = None
    payload = dict(args)
    if name == "import_url":
        check(p["url_enabled"], "URL_DISABLED")
        payload["url"] = store.checked_url(args["url"], api.item)
    old, op, target, file = store.reserve(
        p, name, payload, bases, api.item.get("verified_write_ids", []), explicit, op, ref
    )
    if old:
        return result(old)
    # Durable reservation before the only POST. A crash never grants another sender.
    state, doc, cause = "UNKNOWN", None, "UNAVAILABLE"
    sent = False
    try:
        fresh, _ = catalog(p, api, "all")
        check(fresh.get(target, {}).get("writable"), "TARGET_INVALID")
        store.authorize_dispatch(p, name, op, target)
        sent = True
        if name == "write_knowledge":
            r = api.create_knowledge_from_text(target, args["title"], args["content"])
        elif name == "upload_document":
            r = api.upload(target, file)
        else:
            r = api.create_knowledge_from_url(target, payload["url"], False)
        value = r["data"]
        check(
            isinstance(value, dict) and value.get("knowledge_base_id", target) == target,
            "UPSTREAM_INVALID",
        )
        doc = ident(value.get("id"))
        state, cause = "ACCEPTED", "OK"
    except Exception as exc:
        if not sent:
            state = "REJECTED"
        if isinstance(exc, Error):
            cause = exc.code
    finally:
        file = None
    r = store.complete(p, name, op, state, doc, target, cause)
    if not sent:
        raise Error(cause, operation_id=op)
    return result(r)


def inspect_receipt(
    store,
    state_store,
    factory,
    billing,
    kid,
    op,
    actor,
    mode="inspect",
    evidence=None,
    doc=None,
    marker=None,
):
    check(mode in ("inspect", "accept", "not-sent", "verify"))
    p, row = store.fetch(kid, op)
    api = factory(p)
    try:
        bases, _ = catalog(p, api, "all")
        target = row["target"]
        check(target in bases, "ACCESS_DENIED")
        if mode in ("accept", "not-sent"):
            check(
                row["state"] == "UNKNOWN" and re.fullmatch("[0-9a-f]{64}", evidence or ""),
                "PROOF_REQUIRED",
            )
            if mode == "accept":
                meta(api, ident(doc), {target: bases[target]})
            else:
                check(doc is None)
        if mode == "verify":
            check(row["state"] == "ACCEPTED" and marker and marker.strip(), "INVALID_INPUT")
            doc = row["doc"]
            with billing(p, "search_knowledge"):
                hits = search(
                    api, bases, dict(query=marker, knowledge_base_ids=[target], match_count=50)
                )["hits"]
            check(any(h["knowledge_id"] == doc and marker in h["text"] for h in hits), "UNVERIFIED")
            args = {"knowledge_id": doc}
            while True:
                body = read_doc(api, p, {target: bases[target]}, args, False, state_store)
                if any(marker in k["text"] for k in body["chunks"]):
                    break
                check(body["next_cursor"], "UNVERIFIED")
                args.update(cursor=body["next_cursor"])
        return store.update(p, row, mode, op, doc, actor, evidence)
    finally:
        api.close()
