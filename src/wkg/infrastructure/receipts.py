import psycopg

from wkg.auth import recheck, resolve
from wkg.core import Error, audit, check, db, lock, mac, one, uid
from wkg.domain.knowledge import choose
from wkg.files import checked_url, consume  # noqa: F401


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


def reserve(p, name, payload, bases, verified, explicit, op, ref):
    domain = p["domain"]
    file = None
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
                return old, None, None, None
            target = choose(verified, bases, p, explicit)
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
    return None, op, target, file


def authorize_dispatch(p, name, op, target):
    with db() as c:
        recheck(c, p, True)
        check(not p["cancel"].is_set(), "CANCELLED")
        audit(c, name, "AUTHORIZED", p, "dispatch", operation_id=op, target=target)


def complete(p, name, op, state, doc, target, cause):
    domain = p["domain"]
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
    return r


def fetch(kid, op):
    with db() as c:
        p = resolve(c, kid=kid)
        domain = p["domain"]
        row = one(c, "SELECT * FROM receipts WHERE domain=%s AND op=%s", domain, op)
        check(row and p["allow_write"], "ACCESS_DENIED")
    return p, row


def update(p, row, mode, op, doc, actor, evidence):
    domain = p["domain"]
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


def write(api, p, name, args, op):
    from wkg.bootstrap.services import knowledge

    return knowledge.write(api, p, name, args, op)


def inspect_receipt(*args, **kwargs):
    from wkg.bootstrap.services import knowledge

    return knowledge.inspect(*args, **kwargs)
