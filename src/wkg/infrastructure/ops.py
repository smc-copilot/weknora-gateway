"""Operator-only recovery and audit utilities."""

from datetime import datetime

from wkg.domain.common import check
from wkg.infrastructure.audit import audit, verify_chain
from wkg.infrastructure.database import db, lock, mac, one, schema


def gate(mode, actor, checkpoint=None):
    schema()
    with db() as c:
        lock(c, "management")
        lock(c, "audit")
        if mode == "close":
            c.execute("UPDATE wkg_schema SET ready=false")
            c.execute("DELETE FROM sessions")
            audit(c, "close", "OK", actor=actor)
            return {"ready": False}
        if mode == "open":
            if not checkpoint:
                check(not one(c, "SELECT 1 FROM events"), "CHECKPOINT_REQUIRED")
            else:
                check(
                    checkpoint.get("proof") == mac("checkpoint", checkpoint["head"]),
                    "CHECKPOINT_INVALID",
                )
            verify_chain(c, checkpoint["head"] if checkpoint else None)
            check(not one(c, "select 1 from receipts where state='SENDING'"), "WRITES_IN_FLIGHT")
            c.execute("UPDATE wkg_schema SET ready=true")
            audit(c, "open", "OK", actor=actor)
            return {"ready": True}
        mark = verify_chain(c)
        return {"head": mark, "proof": mac("checkpoint", mark)}


def metrics(start, end):
    a, b = map(datetime.fromisoformat, (start, end))
    check(a.tzinfo and b.tzinfo and a < b)
    with db() as c:
        rows = c.execute(
            "SELECT data FROM events WHERE stamp>=%s and stamp<%s ORDER BY seq", (a, b)
        ).fetchall()
        events = [x["data"] for x in rows]
        req = [
            x
            for x in events
            if x["channel"] == "business" and x["stage"] == "end" and "duration_ms" in x
        ]
        success = {
            "OK",
            "ACCEPTED",
            "ATTACHMENT_STAGED",
            "NO_AVAILABLE_KB",
            "NO_MATCH",
            "HTTP_200",
            "HTTP_202",
            "HTTP_204",
        }
        deny = {
            "UNAUTHORIZED",
            "ACCESS_DENIED",
            "ORIGIN",
            "UPSTREAM_DENIED",
            "SESSION_INVALID",
            "TARGET_INVALID",
        }
        n = len(req)
        return {
            "requests": n,
            "denied_rate": sum(r["code"] in deny for r in req) / n if n else None,
            "failed_rate": sum(r["code"] not in deny | success for r in req) / n if n else None,
            "upstream_calls": sum(r.get("calls", 0) for r in req),
            "writes": one(
                c,
                "select count(*) n from receipts where created>=%s and created<%s and state='ACCEPTED'",
                a,
                b,
            )["n"],
            "open_unknown_now": one(
                c, "select count(*) n from receipts where state in ('SENDING','UNKNOWN')"
            )["n"],
            "verified_ms": [
                r["ms"]
                for r in c.execute(
                    "select (extract(epoch from updated-created)*1000)::bigint ms from receipts where verified and updated>=%s and updated<%s",
                    (a, b),
                )
            ],
        }


def events(after, limit):
    check(1 <= limit <= 1000 and after >= 0)
    with db() as c:
        return c.execute(
            "SELECT seq,data,checksum FROM events WHERE seq>%s order by seq limit %s", (after, limit)
        ).fetchall()


def ack(seq, checksum):
    with db() as c:
        check(
            one(c, "SELECT 1 FROM events WHERE seq=%s AND checksum=%s", seq, checksum), "ACK_INVALID"
        )
        check(
            c.execute("UPDATE outbox_state SET ack=%s WHERE ack<=%s", (seq, seq)).rowcount,
            "ACK_STALE",
        )
        return {"ack": seq}


def inventory(actor):
    """Restricted CLI projection, omitting all secret locators and verifiers."""
    queries = {
        "subjects": "SELECT id,kind,source,enabled,version FROM subjects ORDER BY id",
        "connections": "SELECT id,instance_id,space_ref,enabled,version FROM connections ORDER BY id",
        "grants": "SELECT id,subject_id,connection_id,allow_write,allow_shared_read,allowed,default_kb,expires::text,enabled,version FROM grants ORDER BY id",
        "keys": "SELECT id,grant_id,app,recipient,limits,read_only,expires::text,state,previous,version FROM business_keys ORDER BY id",
        "outbox": "SELECT ack FROM outbox_state",
    }
    with db() as c:
        result = {k: c.execute(v).fetchall() for k, v in queries.items()}
        audit(c, "inventory", "OK", actor=actor)
        return result
