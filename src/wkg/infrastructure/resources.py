"""Scoped resource projections and durable operation reservations."""

from psycopg.types.json import Jsonb

from wkg.domain.common import Error, check, ident
from wkg.domain.grants import effective, fields, scope_spec
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, live, lock, mac, one

from . import billing
from .commands import active


def log(actor, action, rid, code, stage, data=None):
    data = data or {}
    with db() as c:
        if stage == "begin":
            live(c)
        audit(
            c,
            action,
            code,
            stage=stage,
            actor=actor.name if actor else None,
            request_id=rid,
            operation_id=data.get("op_id") or data.get("operation_id") or rid,
            target=data.get("id") or data.get("tenant_id"),
            protocol="admin",
        )


def reserve(actor, action, body):
    op = body["op_id"]
    fingerprint = mac("admin-action", [actor.name, action, body])
    with db() as c:
        live(c)
        lock(c, "resource:" + op)
        row = one(c, "SELECT * FROM resource_operations WHERE op=%s", op)
        if row:
            check(row["fingerprint"] == fingerprint, "IDEMPOTENCY_CONFLICT")
            check(row["status"] == "DONE", "RECONCILE_REQUIRED")
            return {**row["result"], "replayed": True}
        c.execute(
            "INSERT INTO resource_operations(op,actor,fingerprint,status) VALUES(%s,%s,%s,'SENDING')",
            (op, actor.name, fingerprint),
        )
        audit(c, action, "SENDING", operation_id=op, actor=actor.name)
        return None


def reserve_parent(actor_name, op, fingerprint):
    with db() as c:
        live(c)
        lock(c, "resource:" + op)
        row = one(c, "SELECT * FROM resource_operations WHERE op=%s", op)
        if row:
            check(row["actor"] == actor_name, "SCOPE_DENIED")
            check(row["fingerprint"] == fingerprint, "IDEMPOTENCY_CONFLICT")
            if row["status"] == "DONE":
                return {**row["result"], "replayed": True}
            raise Error("IN_PROGRESS")
        c.execute(
            "INSERT INTO resource_operations(op,actor,fingerprint,status) VALUES(%s,%s,%s,'SENDING')",
            (op, actor_name, fingerprint),
        )
        return None


def finish_parent(actor_name, op, result):
    with db() as c:
        c.execute(
            """UPDATE resource_operations SET status='DONE',result=%s,updated=now()
                WHERE op=%s AND actor=%s""",
            (Jsonb(result), op, actor_name),
        )


def finish(actor, action, body, result):
    op = body["op_id"]
    with db() as c:
        check(
            c.execute(
                """UPDATE resource_operations SET status='DONE',result=%s,updated=now()
                    WHERE op=%s AND actor=%s AND status='SENDING'""",
                (Jsonb(result), op, actor.name),
            ).rowcount
            == 1,
            "RECONCILE_REQUIRED",
        )
        audit(
            c,
            action,
            result["code"],
            actor=actor.name,
            operation_id=op,
            target=result.get("tenant_id"),
        )


def connection(actor, c, cid):
    actor.require("connections", cid)
    item = one(c, "SELECT * FROM connections WHERE id=%s", ident(cid))
    check(item and item["instance_id"] == "primary", "SCOPE_DENIED")
    return item


def grant(actor, c, gid):
    row = one(c, "SELECT * FROM grants WHERE id=%s", ident(gid))
    check(row, "NOT_FOUND")
    actor.require("subjects", row["subject_id"])
    connection(actor, c, row["connection_id"])
    return row


def key(actor, c, kid):
    row = one(c, "SELECT * FROM business_keys WHERE id=%s", ident(kid))
    check(row, "NOT_FOUND")
    grant(actor, c, row["grant_id"])
    actor.require("apps", row["app"])
    return row


def guard(actor, c, d):
    live(c)
    action = d["action"]
    obj = d["id"]
    if action.startswith("subject."):
        actor.require("subjects", obj)
    elif action.startswith("connection."):
        row = connection(actor, c, obj)
        if action == "connection.resume":
            d["proof_ref"] = row["proof_ref"]
    elif action == "grant.publish":
        actor.require("subjects", d["subject_id"])
        row = connection(actor, c, d["connection_id"])
        registered = billing.latest(c, row["instance_id"], row["space_ref"])
        if registered:
            check(registered["subject_id"] == d["subject_id"], "BINDING_CONFLICT")
    elif action == "grant.revoke":
        grant(actor, c, obj)
    elif action == "key.issue":
        grant(actor, c, d["grant_id"])
        actor.require("apps", d["app_instance"])
    elif action.startswith("key."):
        key(actor, c, d["previous"] if action == "key.rotate" else obj)
    else:
        raise Error("SCOPE_DENIED")


def preview(actor, d, probe):
    fields(
        d, "subject_id connection_id allow_write allow_shared_read kb_scope_mode", "allowed_kb_ids"
    )
    actor.require("subjects", d["subject_id"])
    with db() as c:
        con = connection(actor, c, d["connection_id"])
        active(c, "subjects", d["subject_id"])
        check(con["enabled"], "ACCESS_DENIED")
    shared, write, scope = scope_spec(d)
    available = probe({**con, "subject_id": d["subject_id"]}, shared, write)
    return {"bases": effective(available, scope, write)}


def status(actor, d):
    kind = d["kind"]
    obj = ident(d["id"])
    with db() as c:
        if kind == "connection":
            row = connection(actor, c, obj)
            keys = "id instance_id space_ref enabled version"
        elif kind == "subject":
            actor.require("subjects", obj)
            row = one(c, "SELECT * FROM subjects WHERE id=%s", obj)
            keys = "id kind source enabled version"
        elif kind == "grant":
            row = grant(actor, c, obj)
            keys = "id subject_id connection_id enabled version allowed allow_write allow_shared_read default_kb"
        elif kind == "key":
            row = key(actor, c, obj)
            keys = "id grant_id app state read_only limits version"
        elif kind == "operation":
            row = one(
                c,
                "SELECT op,status,result FROM resource_operations WHERE op=%s AND actor=%s",
                obj,
                actor.name,
            )
            check(row, "NOT_FOUND")
            result = row.get("result") or {}
            return dict(
                op=row["op"],
                status=row["status"],
                code=result.get("code"),
                stage=result.get("stage"),
                next_action=result.get("next_action"),
                connection_ref=result.get("connection_ref"),
            )
        else:
            raise Error("INVALID_INPUT")
        check(row, "NOT_FOUND")
        return {k: row[k] for k in keys.split()}


def usage(actor, d):
    fields(d, "subject_id connection_id", "after limit")
    actor.require("subjects", ident(d["subject_id"]))
    after = d.get("after", 0)
    limit = d.get("limit", 50)
    check(type(after) is int and 0 <= after < 2**63 and type(limit) is int and 0 < limit <= 200)
    with db() as c:
        connection(actor, c, d["connection_id"])
        rows = c.execute(
            """SELECT seq,data FROM events WHERE seq>%s AND data->>'subject_id'=%s
                  AND data->>'connection_id'=%s AND data->>'channel'='business' AND data->>'stage'='end'
                  AND data->>'billing_ref' IS NOT NULL ORDER BY seq LIMIT %s""",
            (after, d["subject_id"], d["connection_id"], limit),
        ).fetchall()
    keys = "ts action code app subject_id instance_id connection_id space_ref billing_ref billing_revision allocation_ref request_id operation_id protocol"
    items = []
    for row in rows:
        data = row["data"]
        actor.require("accounts", data["billing_ref"])
        actor.require("apps", data["app"])
        items.append(dict(seq=row["seq"], **{k: data.get(k) for k in keys.split()}))
    return dict(items=items, after=rows[-1]["seq"] if rows else after, source="WKG_ACCESS_ONLY")
