"""Serialize account creation across both admin routes. No cleartext email in the journal."""

from contextlib import contextmanager, nullcontext

from psycopg.types.json import Jsonb

from wkg.domain.common import Error, check
from wkg.domain.workspace import PURPOSE, instance_id

from .admin_auth import onboarding_target, refresh
from .audit import audit
from .control import follows_rotation
from .database import db, live, lock, mac, one


def email_tag(email):
    return mac("account", [instance_id(), email])


def control(email, target, action):
    return dict(
        instance=instance_id(),
        action=action,
        email=email_tag(email),
        employee=mac("employee", [instance_id(), target["employee_ref"]]) if target else None,
        target=mac("trusted-target", target) if target else None,
    )


@contextmanager
def account_guard(op, meta, *, aliases=()):
    # A separate connection owns only transaction locks. Journal updates commit independently.
    with db() as c:
        live(c)
        for ref in ("operation:" + op, meta["email"], meta["employee"], *aliases):
            if ref:
                got = one(
                    c,
                    "SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0)) AS ok",
                    "account:" + ref,
                )
                check(got["ok"], "IN_PROGRESS")
        yield


def reserve(actor, op, fingerprint, meta, *, validate=None):
    with db() as c:
        live(c)
        lock(c, "resource:" + op)
        previous = one(c, "SELECT * FROM resource_operations WHERE op=%s FOR UPDATE", op)
        if previous:
            check(previous["actor"] == actor.name, "SCOPE_DENIED")
            check(previous["fingerprint"] == fingerprint, "IDEMPOTENCY_CONFLICT")
            result = previous["result"]
            old = result.get("_control")
            check(old and old["action"] == meta["action"], "RECONCILE_REQUIRED")
            if old.get("target"):
                check(old["target"] == meta.get("target"), "IDEMPOTENCY_CONFLICT")
            if old.get("connection"):
                actor.require("connections", old["connection"])
        other = one(
            c,
            """SELECT status FROM resource_operations WHERE op<>%s AND
            (result->'_control'->>'email'=%s OR result->'_control'->>'employee'=%s)
            AND status NOT IN ('DONE','REJECTED','WAITING') LIMIT 1""",
            op,
            meta["email"],
            meta["employee"],
        )
        check(not other, "RECONCILE_REQUIRED")
        if validate:
            validate(c, previous["result"]["_control"] if previous else None)
        if previous:
            return result
        if meta["action"] == "user.create":
            check(
                not one(
                    c,
                    """SELECT 1 FROM resource_operations WHERE
                (result->'_control'->>'email'=%s OR result->'_control'->>'employee'=%s)
                AND (status='DONE' OR result->>'user_id' IS NOT NULL)""",
                    meta["email"],
                    meta["employee"],
                ),
                "IDENTITY_CONFLICT",
            )
        result = {"_control": meta, "code": "IN_PROGRESS", "stage": "LOOKUP", "complete": False}
        c.execute(
            """INSERT INTO resource_operations(op,actor,fingerprint,status,result)
                  VALUES(%s,%s,%s,'SENDING',%s)""",
            (op, actor.name, fingerprint, Jsonb(result)),
        )
        return {}


def record(actor, op, meta, status, result, *, transaction=None):
    with db() if transaction is None else nullcontext(transaction) as c:
        check(
            c.execute(
                """UPDATE resource_operations SET status=%s,result=%s,updated=now()
               WHERE op=%s AND actor=%s""",
                (status, Jsonb({**result, "_control": meta}), op, actor.name),
            ).rowcount
            == 1,
            "RECONCILE_REQUIRED",
        )
        audit(
            c,
            meta.get("current_action", meta["action"]),
            result["code"],
            actor=actor.name,
            operation_id=op,
            stage="checkpoint",
            target=result.get("tenant_id"),
        )


def active_delivery(c, result):
    """A completed operation alone is insufficient for today's access decision."""
    from . import identity, models

    try:
        p = identity.resolve(c, kid=result["key_id"])
        kb = result["default_write_kb_id"]
        if not (
            p["instance_id"] == instance_id()
            and p["subject_id"] == result["subject_id"]
            and p["grant_id"] == result["grant_id"]
            and p["app"] == result["app_instance"]
            and p["connection_id"] == result["connection_ref"]
            and p["space_ref"] == result["tenant_id"]
            and follows_rotation(
                c, p["connection_id"], result["connection_version"], p["connection_version"]
            )
            and p["allow_write"]
            and p["allowed"] == p["limits"] == [kb]
            and p["default_kb"] == kb
        ):
            return False
        model = models.latest(c, p["instance_id"], p["space_ref"])
        return bool(
            model
            and model["state"] == "CONFIGURED"
            and model["subject_id"] == p["subject_id"]
            and model["user_id"] == result["user_id"]
            and model["revision"] == result["model_revision"]
        )
    except (Error, KeyError):
        return False


def status_view(actor, c, row):
    result = row.get("result") or {}
    meta = result.get("_control")
    check(meta and meta.get("action"), "SCOPE_DENIED")
    check(meta.get("instance", "primary") == instance_id(), "SCOPE_DENIED")
    actor.require("actions", meta["action"])
    if meta["action"] == "employee.onboard" and meta.get("email"):
        from .directory import by_tag

        actor = by_tag(actor, meta["email"])
    if meta["action"] == "employee.onboard":
        actor.require("actions", "workspace.onboard")
        actor.require("actions", "workspace.ensure")
        if meta.get("connection"):
            actor.require("connections", meta["connection"])
        for key, field in (("subject_id", "subjects"), ("app_instance", "apps")):
            if result.get(key):
                actor.require(field, result[key])
    if meta["action"] == "workspace.onboard":
        actor.require("actions", "workspace.ensure")
    if meta["action"] in ("workspace.onboard", "user.create", "member.add"):
        check(meta.get("email"), "SCOPE_DENIED")
    allowed = actor.policy.get("emails", [])
    if meta.get("email"):
        check(
            isinstance(allowed, list)
            and (
                "*" in allowed
                or any(isinstance(x, str) and email_tag(x) == meta["email"] for x in allowed)
            ),
            "SCOPE_DENIED",
        )
    if meta.get("target"):
        check(
            any(
                isinstance(t, dict) and mac("trusted-target", t) == meta["target"]
                for t in actor.policy.get("onboarding_targets", [])
            ),
            "SCOPE_DENIED",
        )
    if meta["action"] != "workspace.onboard":
        if meta["action"].startswith("member."):
            actor.require("independent_spaces", meta.get("tenant"))
            actor.require("users", meta.get("user"))
        complete = row["status"] == "DONE"
        if complete and meta["action"] == "employee.onboard" and not active_delivery(c, result):
            complete = False
            row = dict(row, status="BLOCKED")
            result = dict(
                result, code="RECONCILE_REQUIRED", next_action="RECONCILE", stage="DELIVERY"
            )
        return dict(
            op=row["op"],
            operation_id=row["op"],
            complete=complete,
            status=row["status"],
            stage=result.get("stage") or ("CONFIRMED" if complete else "PRECHECK"),
            code=result.get("code") or "IN_PROGRESS",
            next_action=result.get("next_action") or ("NONE" if complete else "READ_BACK"),
            connection_ref=None,
            connection_version=None,
            child_stage=None,
            child_operation_id=None,
        )
    ref = meta.get("connection") or result.get("connection_ref")
    child = None
    if meta.get("child") and result.get("tenant_id") and result.get("user_id"):
        child = one(
            c,
            """SELECT stage,connection_id,operation_id FROM workspace_ops
                  WHERE instance_id=%s AND space_ref=%s AND user_id=%s AND purpose=%s""",
            instance_id(),
            result["tenant_id"],
            result["user_id"],
            PURPOSE,
        )
        if child and meta.get("child") and child["operation_id"] != meta["child"]:
            raise Error("RECONCILE_REQUIRED")
    completed = row["status"] == "DONE" and result.get("complete") is True
    code = result.get("code") or "IN_PROGRESS"
    next_action = result.get("next_action") or "READ_BACK"
    if child and child["connection_id"]:
        actor.require("connections", child["connection_id"])
    if ref:
        actor.require("connections", ref)
        connection = one(
            c, "SELECT enabled,version,instance_id,space_ref FROM connections WHERE id=%s", ref
        )
        if not (
            connection
            and connection["enabled"]
            and connection["instance_id"] == instance_id()
            and connection["space_ref"] == result.get("tenant_id")
            and follows_rotation(c, ref, result.get("connection_version"), connection["version"])
            and child
            and child["connection_id"] == ref
            and child["stage"] == "CONFIRMED"
        ):
            completed = False
            code, next_action = "BINDING_CONFLICT", "RECONCILE"
    return dict(
        op=row["op"],
        operation_id=row["op"],
        complete=completed,
        status=row["status"] if completed or row["status"] != "DONE" else "BLOCKED",
        stage=result.get("stage") or "PRECHECK",
        code=code,
        next_action=next_action,
        connection_ref=ref if completed else None,
        connection_version=connection["version"] if completed and ref else None,
        child_stage=child["stage"] if child else None,
        child_operation_id=child["operation_id"] if child else None,
    )


def create_account(actor, data, runtime, remote):
    """Explicit user creation shares the same durable identity guard as onboard."""
    op, email = data["op_id"], data["email"]
    rt = runtime("user.create")
    target = onboarding_target(actor, email, None)
    if target:
        check(target["username"] == data["username"], "IDENTITY_CONFLICT")
    meta = control(email, target, "user.create")
    fingerprint = mac("admin-action", [actor.name, "user.create", data, meta])
    with account_guard(op, meta):
        previous = reserve(actor, op, fingerprint, meta)
        if previous:
            check(previous.get("complete"), "RECONCILE_REQUIRED")
            return {k: v for k, v in previous.items() if k != "_control"} | {"replayed": True}

        def authorize():
            current = refresh(actor)
            current.require("actions", "user.create")
            current.require("emails", email)
            check(current.policy == actor.policy and runtime("user.create") == rt, "SCOPE_DENIED")

        record(
            actor,
            op,
            meta,
            "CREATING_USER",
            dict(code="IN_PROGRESS", stage="CREATE_USER", complete=False),
        )
        try:
            result = remote.change(rt, "user.create", data, before_post=authorize)
        except Exception as exc:
            conflict = isinstance(exc, Error) and exc.code in (
                "IDENTITY_CONFLICT",
                "SCOPE_DENIED",
                "UNAUTHORIZED",
            )
            code = exc.code if conflict else "USER_CREATE_UNKNOWN"
            record(
                actor,
                op,
                meta,
                "REJECTED" if conflict else "UNKNOWN",
                dict(code=code, complete=False, stage="CREATE_USER", next_action="RECONCILE"),
            )
            raise Error(code) from None
        result.update(op_id=op, complete=True, stage="VERIFY_SPACE", next_action="NONE")
        record(actor, op, meta, "DONE", result)
        return result
