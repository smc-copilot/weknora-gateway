import re

import psycopg

from .auth import recheck, resolve
from .core import Error, audit, check, db, ident, lock, mac, one, uid
from .files import checked_url, consume
from .native import Native, catalog
from .read import meta, read_doc, search


def choose(api, bases, p, explicit):
    if explicit is not None or p["default_kb"]:
        target = explicit or p["default_kb"]
        check(bases.get(target, {}).get("writable"), "TARGET_INVALID")
        return target
    valid = [
        i for i, b in bases.items() if b["writable"] and i in api.item.get("verified_write_ids", [])
    ]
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


def _clear_rejected(c, ref, domain):
    c.execute("UPDATE attachments SET payload=NULL WHERE ref=%s AND domain=%s", (ref, domain))


def discard_upload(p, ref):
    """Commit quarantine outside the failed write transaction. One failed clear stays expired."""
    if not ref:
        return
    domain = p["domain"]
    with db() as c:
        c.execute(
            "UPDATE attachments SET expires=LEAST(expires,now()) "
            "WHERE ref=%s AND domain=%s AND payload IS NOT NULL",
            (ref, domain),
        )
        try:
            with c.transaction():
                _clear_rejected(c, ref, domain)
        except psycopg.Error:
            audit(c, "attachment.cleanup", "CLEANUP_FAILED", p, target=ref)
            if c.closed:
                raise


def write(api, p, name, args, op):
    check(p["allow_write"], "ACCESS_DENIED")
    if op is not None:
        check(re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", op))
    domain = p["domain"]
    explicit = args.get("knowledge_base_id")
    ref = args.get("attachment_ref")
    if name == "upload_document" and ref and p["cancel"].is_set():
        discard_upload(p, ref)
        raise Error("CANCELLED")
    try:
        bases, _ = catalog(p, api, "all")
    except Error as exc:
        if name == "upload_document" and exc.code == "SCOPE_INCOMPLETE":
            discard_upload(p, ref)
        raise
    if (
        name == "upload_document"
        and explicit is not None
        and not bases.get(explicit, {}).get("writable")
    ):
        discard_upload(p, ref)
        raise Error("TARGET_INVALID")
    # Select only on the first dispatch. A changed default never redirects a retry.
    file = None
    payload = dict(args)
    if name == "import_url":
        check(p["url_enabled"], "URL_DISABLED")
        payload["url"] = checked_url(args["url"], api.item)
    try:
        with db() as c:
            lock(c, "receipt/" + domain)
            recheck(c, p, True)
            if ref:
                f = one(c, "SELECT sha FROM attachments WHERE ref=%s AND domain=%s", ref, domain)
                check(f, "ATTACHMENT_INVALID")
                payload.update(sha256=f["sha"], version=1)
            fingerprint = mac("intent", [domain, name, explicit or "AUTO", payload])
            if op is not None:
                old = one(c, "SELECT * FROM receipts WHERE domain=%s AND op=%s", domain, op)
            else:
                old = one(
                    c,
                    """SELECT * FROM receipts WHERE domain=%s AND intent=%s AND implicit AND
                (state IN ('SENDING','UNKNOWN') OR updated>now()-interval '24 hours') ORDER BY created DESC LIMIT 1""",
                    domain,
                    fingerprint,
                )
            if old:
                check(old["intent"] == fingerprint, "IDEMPOTENCY_CONFLICT")
                check(bases.get(old["target"], {}).get("writable"), "ACCESS_DENIED")
                return result(old)
            target = choose(api, bases, p, explicit)
            implicit = op is None
            op = op or uid()
            check(not p["cancel"].is_set(), "CANCELLED")
            if ref:
                file = consume(c, p, ref)
            check(not p["cancel"].is_set(), "CANCELLED")
            c.execute(
                "INSERT INTO receipts(domain,op,intent,implicit,target,tool,state) VALUES(%s,%s,%s,%s,%s,%s,'SENDING')",
                (domain, op, fingerprint, implicit, target, name),
            )
            audit(c, name, "SENDING", p, "reserved", operation_id=op, target=target)
    except Error as exc:
        if name == "upload_document" and exc.code in (
            "TARGET_INVALID",
            "TARGET_REQUIRED",
            "CANCELLED",
            "ATTACHMENT_INVALID",
            "ACCESS_DENIED",
        ):
            discard_upload(p, ref)
        raise
    # Durable reservation before the only POST. A crash never grants another sender.
    state, doc, cause = "UNKNOWN", None, "UNAVAILABLE"
    sent = False
    try:
        fresh, _ = catalog(p, api, "all")
        check(fresh.get(target, {}).get("writable"), "TARGET_INVALID")
        with db() as c:
            recheck(c, p, True)
            check(not p["cancel"].is_set(), "CANCELLED")
            audit(c, name, "AUTHORIZED", p, "dispatch", operation_id=op, target=target)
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
    try:
        with db() as c:
            r = one(
                c,
                "UPDATE receipts SET state=%s,doc=%s,version=version+1,updated=now() WHERE domain=%s AND op=%s AND state='SENDING' RETURNING *",
                state,
                doc,
                domain,
                op,
            )
            check(r, "CONFLICT")
            audit(
                c,
                name,
                state,
                p,
                "receipt",
                operation_id=op,
                target=target,
                knowledge_id=doc,
                cause=cause,
            )
    except Exception:
        raise Error("SUBMISSION_UNKNOWN", operation_id=op, submission="UNKNOWN") from None
    if not sent:
        raise Error(cause, operation_id=op)
    return result(r)


def inspect_receipt(kid, op, actor, mode="inspect", evidence=None, doc=None, marker=None):
    check(mode in ("inspect", "accept", "not-sent", "verify"))
    with db() as c:
        p = resolve(c, kid=kid)
        domain = p["domain"]
        row = one(c, "SELECT * FROM receipts WHERE domain=%s AND op=%s", domain, op)
        check(row and p["allow_write"], "ACCESS_DENIED")
    api = Native(p)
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
            hits = search(
                api, bases, dict(query=marker, knowledge_base_ids=[target], match_count=50)
            )["hits"]
            check(any(h["knowledge_id"] == doc and marker in h["text"] for h in hits), "UNVERIFIED")
            args = {"knowledge_id": doc}
            while True:
                body = read_doc(api, p, {target: bases[target]}, args, False)
                if any(marker in k["text"] for k in body["chunks"]):
                    break
                check(body["next_cursor"], "UNVERIFIED")
                args.update(cursor=body["next_cursor"])
        with db() as c:
            recheck(c, p, True)
            if mode != "inspect":
                state = "REJECTED" if mode == "not-sent" else "ACCEPTED"
                row = one(
                    c,
                    "UPDATE receipts SET state=%s,doc=%s,verified=%s,updated=now(),version=version+1 WHERE domain=%s AND op=%s AND version=%s RETURNING *",
                    state,
                    doc,
                    mode == "verify",
                    domain,
                    op,
                    row["version"],
                )
                check(row, "VERSION_CONFLICT")
            audit(
                c,
                "receipt." + mode,
                row["state"],
                p,
                operation_id=op,
                actor=actor,
                evidence=evidence if mode in ("accept", "not-sent") else None,
            )
        return {k: row[k] for k in ("op", "state", "doc", "target", "verified", "version")}
    finally:
        api.close()
