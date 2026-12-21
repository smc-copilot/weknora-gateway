"""Scoped resource projections and durable operation reservations."""

from psycopg.types.json import Jsonb

from wkg.domain.common import Error, check, ident
from wkg.domain.grants import effective, fields, scope_spec
from wkg.domain.workspace import instance_id
from wkg.infrastructure.audit import audit
from wkg.infrastructure.database import db, live, lock, mac, one

from . import admin_auth, models
from .commands import active
from .enrollment import create_account as create_account
from .enrollment import email_tag, status_view


def log(actor, action, rid, code, stage, data=None, *, duration_ms=None):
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
            instance_id=actor.policy.get("instance_id", "primary") if actor else None,
            **({"duration_ms": duration_ms} if duration_ms is not None else {}),
        )


def authorize_ensure(actor, email, connection_id=None):
    from wkg.domain.workspace import WorkspaceError

    try:
        from .instances import ensure

        ensure()
        current = admin_auth.refresh(actor)
        current.require("actions", "workspace.ensure")
        current.require("emails", email)
        if connection_id:
            current.require("connections", connection_id)
        check(current.policy == actor.policy, "SCOPE_DENIED")
    except Error:
        raise WorkspaceError("SCOPE_DENIED") from None


def _control(action, body):
    return dict(
        instance=instance_id(),
        action=action,
        tenant=body.get("tenant_id"),
        user=body.get("user_id"),
        email=email_tag(body["email"]) if "email" in body else None,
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
            return {k: v for k, v in row["result"].items() if k != "_control"} | {"replayed": True}
        c.execute(
            "INSERT INTO resource_operations(op,actor,fingerprint,status,result) VALUES(%s,%s,%s,'SENDING',%s)",
            (op, actor.name, fingerprint, Jsonb({"_control": _control(action, body)})),
        )
        audit(c, action, "SENDING", operation_id=op, actor=actor.name)
        return None


def finish(actor, action, body, result):
    op = body["op_id"]
    with db() as c:
        check(
            c.execute(
                """UPDATE resource_operations SET status='DONE',result=%s,updated=now()
                    WHERE op=%s AND actor=%s AND status='SENDING'""",
                (Jsonb({**result, "_control": _control(action, body)}), op, actor.name),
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
    check(item and item["instance_id"] == instance_id(), "SCOPE_DENIED")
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
        registered = models.latest(c, row["instance_id"], row["space_ref"])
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
        d,
        "subject_id connection_id allow_write allow_shared_read kb_scope_mode",
        "allowed_kb_ids details",
    )
    actor.require("subjects", d["subject_id"])
    with db() as c:
        con = connection(actor, c, d["connection_id"])
        active(c, "subjects", d["subject_id"])
        check(con["enabled"], "ACCESS_DENIED")
    shared, write, scope = scope_spec(d)
    details = d.get("details", False)
    check(type(details) is bool)
    available = probe({**con, "subject_id": d["subject_id"]}, shared, write)
    if details:
        requested = scope or sorted(available)
        visible = [available[k] for k in requested if k in available]
        excluded = [dict(id=k, reason="NOT_VISIBLE") for k in requested if k not in available]
        readonly = [
            dict(id=b["id"], reason="READ_ONLY") for b in visible if write and not b["writable"]
        ]
        return dict(bases=visible, restrictions=excluded + readonly)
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
            return status_view(actor, c, row)
        else:
            raise Error("INVALID_INPUT")
        check(row, "NOT_FOUND")
        return {k: row[k] for k in keys.split()}
