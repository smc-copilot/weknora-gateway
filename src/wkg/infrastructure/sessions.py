import time

from wkg.domain.common import check, uid
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, live, mac, one
from wkg.infrastructure.database import seal as seal
from wkg.infrastructure.database import unseal as unseal
from wkg.infrastructure.identity import recheck, resolve


def authenticate(token):
    with db() as c:
        return resolve(c, token=token)


def begin(p, name):
    with db() as c:
        recheck(c, p)
        audit(c, name, "AUTHORIZED", p, "begin")


def verify(p):
    with db() as c:
        recheck(c, p)


def finish(p, code, started):
    with db() as c:
        audit(
            c,
            p.get("action", "transport"),
            code,
            p,
            duration_ms=int(1000 * (time.monotonic() - started)),
            calls=p.get("calls", 0),
            target=p.get("target"),
            operation_id=p.get("operation", p["request_id"]),
        )


def open_session(p, protocol):
    sid = uid()
    with db() as c:
        recheck(c, p)
        c.execute("DELETE FROM sessions WHERE last_seen < now()-interval '15 minutes'")
        c.execute(
            "INSERT INTO sessions(id,key_id,stamp,protocol) VALUES(%s,%s,%s,%s)",
            (mac("sid", sid), p["key_id"], p["stamp"], protocol),
        )
    return sid


def use_session(p, sid, protocol, method, delete):
    session = mac("sid", sid)
    with db() as c:
        s = one(
            c,
            """UPDATE sessions SET last_seen=now() WHERE id=%s AND stamp=%s
        AND last_seen>now()-interval '15 minutes' RETURNING *""",
            session,
            p["stamp"],
        )
        check(s, "SESSION_INVALID")
        check(s["protocol"] == protocol)
        if delete:
            c.execute("DELETE FROM sessions WHERE id=%s", (session,))
            return session, 204
        if method == "notifications/initialized":
            c.execute("UPDATE sessions SET initialized=true WHERE id=%s", (session,))
            return session, 202
        check(s["initialized"])
    return session, None


def ready():
    from .observability import coverage

    with db() as c:
        live(c)
        total, bad = coverage(c)
        check(not total or bad < total, "PROOF_MISSING")


def verified(p, kb, doc):
    with db() as c:
        return bool(
            one(
                c,
                "SELECT 1 FROM receipts WHERE domain=%s AND target=%s AND doc=%s AND verified",
                p["domain"],
                kb,
                doc,
            )
        )


def maintain():
    with db() as c:
        c.execute("DELETE FROM sessions WHERE last_seen < now()-interval '15 minutes'")
        c.execute("UPDATE attachments SET payload=NULL WHERE expires<=now() AND payload IS NOT NULL")
        for row in c.execute(
            "UPDATE receipts SET state='UNKNOWN',version=version+1,updated=now() WHERE state='SENDING' AND created<now()-interval '4 minutes' RETURNING op,target"
        ).fetchall():
            audit(c, "receipt.timeout", "UNKNOWN", operation_id=row["op"], target=row["target"])
