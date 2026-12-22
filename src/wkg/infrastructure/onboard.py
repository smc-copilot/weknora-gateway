"""Email enrolment. Journal intent before dispatch, revalidate before each write."""

import os

import httpx
import psycopg

from wkg.domain.common import Error, check, ident
from wkg.domain.workspace import WorkspaceError, _capabilities, _issue_scope, instance_id

from .admin_auth import onboarding_target, refresh
from .control import follows_rotation
from .database import db, mac, one
from .enrollment import account_guard, control, record, reserve
from .instances import same_runtime


def outcome(
    code,
    op=None,
    stage="PRECHECK",
    *,
    user=None,
    tenant=None,
    verified=False,
    identity="UNKNOWN",
    key="UNKNOWN",
    connection=None,
    version=None,
):
    ok = code == "CONNECTION_BOUND"
    action = "VERIFY_IDENTITY"
    if code in {"IN_PROGRESS", "CONFIRM_PENDING"}:
        action = "READ_BACK"
    elif code == "WAIT_SECRET_BINDING":
        action = "RETRY_PROBE"
    elif code.startswith(("WAIT_", "ISSUE_SCOPE", "SCOPE_")):
        action = "WAIT_APPROVAL"
    elif code.startswith(("REGISTRY_", "CONFIG_")):
        action = "CHECK_CONFIG"
    elif code.endswith(("CONFLICT", "UNKNOWN", "REQUIRED")):
        action = "RECONCILE"
    failed = code in ("UPSTREAM_CONTRACT_MISMATCH", "UPSTREAM_ERROR", "INTERNAL")
    return dict(
        operation_id=op,
        status="PASS" if ok else ("FAIL" if failed else "BLOCKED"),
        code=code,
        complete=ok,
        stage="CONFIRMED" if ok else stage,
        user_status=identity,
        user_id=user,
        tenant_id=tenant,
        space_verified=verified,
        key_status=key,
        connection_ref=connection if ok else None,
        connection_version=version if ok else None,
        consistency="CONSISTENT"
        if ok
        else ("INCONSISTENT" if code.endswith("CONFLICT") else "UNKNOWN"),
        reason_codes=[] if ok else [code],
        next_action="NONE" if ok else action,
        knowledge_write_authorized=False,
    )


def onboard(workspace, actor, email, operation_id, runtime, *, employee=None):
    op = ident(operation_id)
    facade = employee and employee.facade
    try:
        permit = (
            workspace.policy.daily_permit(
                runtime.path,
                "employee.models" if employee.action == "employee.models" else "employee.ensure",
            )
            if facade
            else workspace.policy.preflight(
                runtime.path, runtime.run, runtime.approval_path, False
            )
        )
        actions = permit.record["actions"]
        if not {"bind", "provision"} <= set(actions):
            return outcome("WAIT_BIND_APPROVAL"), 3
        scope = _issue_scope(permit.record)
        source = workspace.storage.resolve_registry_source(runtime.registry)
        if source.state == "UNREADABLE":
            return outcome("REGISTRY_UNREADABLE"), 3
        target_ref = permit.record.get("target_ref")
        check(isinstance(target_ref, str) and target_ref, "SCOPE_NOT_APPROVED")
        target = (
            employee.target(target_ref) if facade else onboarding_target(actor, email, target_ref)
        )
        meta = control(email, target, "workspace.onboard")
        if employee:
            employee.prepare(permit, target, meta)
            meta["action"] = "employee.ensure" if facade else "employee.onboard"
        fingerprint = mac(
            "workspace-onboard-v2",
            [
                actor.name,
                email,
                target_ref,
                permit.parsed["normalized_base_url"],
                scope,
                _capabilities(permit.record),
            ]
            + ([employee.fingerprint] if employee else []),
        )
        with account_guard(op, meta, aliases=employee.aliases() if facade else ()):
            old = reserve(actor, op, fingerprint, meta, validate=employee.start if employee else None)
            meta.update({k: v for k, v in old.get("_control", {}).items() if v is not None})
            if facade:
                meta["current_action"] = employee.action
            result, rc = _run(
                workspace, actor, email, op, runtime, permit, target, meta, old, employee
            )
            if employee and not rc:
                return employee.finish(), 0
            return result, rc
    except WorkspaceError as exc:
        return outcome(exc.code), exc.http
    except Error as exc:
        if exc.code in {"IN_PROGRESS", "RECONCILE_REQUIRED", "IDEMPOTENCY_CONFLICT"}:
            return outcome(exc.code), 3
        raise


def _run(workspace, actor, email, op, rt, permit, target, meta, old, employee):
    identity = old.get("user_status", "UNKNOWN")
    user, tenant = old.get("user_id"), old.get("tenant_id")
    key_state = "UNKNOWN"
    stage = "LOOKUP"
    verified = False

    def authorize(connection_id=None):
        permit.recheck()
        try:
            current = refresh(actor)
            if not facade:
                current.require("actions", "workspace.onboard")
                current.require("actions", "workspace.ensure")
            current.require("emails", email)
            if employee:
                employee.guard()
            if connection_id:
                current.require("connections", connection_id)
            if meta.get("creating") and not facade:
                current.require("actions", "user.create")
            if meta.get("connection"):
                current.require("connections", meta["connection"])
            check(current.policy == actor.policy, "SCOPE_DENIED")
            check(
                same_runtime(rt),
                "CONFIG_DRIFT",
            )
        except Error as exc:
            raise WorkspaceError(
                "CONFIG_DRIFT" if exc.code == "CONFIG_DRIFT" else "SCOPE_DENIED"
            ) from None

    def save(code, state, connection=None, version=None):
        result = outcome(
            code,
            op,
            stage,
            user=user,
            tenant=tenant,
            identity=identity,
            key=key_state,
            verified=verified,
            connection=connection,
            version=version,
        )
        if employee and ("upgrade_expiry" in meta or meta.get("kb_post")):
            state = "PENDING"
        record(actor, op, meta, state, result)
        return result, 0 if result["complete"] else 3

    facade = employee and employee.facade
    confirmed = None

    def finalize(c, child, connection, version, key_status):
        # The child confirmation, parent result and checkpoint audit commit together.
        nonlocal confirmed
        authorize(connection)
        saved = dict(meta, child=child, connection=connection, version=version, issued=True)
        confirmed = outcome(
            "CONNECTION_BOUND",
            op,
            user=user,
            tenant=tenant,
            verified=True,
            identity=identity,
            key="ISSUED" if key_status == "KEY_STORED" else "REUSED",
            connection=connection,
            version=version,
        )
        if employee:
            meta.update(saved)
            # The administrative operation remains pending until the recipient confirms.
            record(
                actor,
                op,
                saved,
                "PENDING",
                {**confirmed, "code": "IN_PROGRESS", "complete": False},
                transaction=c,
            )
        else:
            record(actor, op, saved, "DONE", confirmed, transaction=c)

    def check_connection():
        ref = os.getenv("WKG_CONNECTION_ID") if instance_id() == "primary" else None
        if tenant:
            with db() as c:
                row = one(
                    c,
                    "SELECT id FROM connections WHERE instance_id=%s AND space_ref=%s",
                    meta["instance"],
                    tenant,
                )
                if row:
                    ref = row["id"]
        # A generated identifier requires delegated scope. A pinned one must be in scope.
        authorize(ident(ref) if ref else "*")

    def lookup(username=None):
        authorize()
        return workspace.resolve_workspace(
            rt.path,
            {"email": email},
            rt.run,
            rt.approval_path,
            transport=rt.transport,
            registry_file=rt.registry,
            _permit=permit,
            expected_username=employee.expected_username if facade else username,
        )[0]

    try:
        if meta.get("connection"):
            with db() as c:
                conn = one(c, "SELECT * FROM connections WHERE id=%s", meta["connection"])
                if conn and follows_rotation(c, meta["connection"], meta["version"], conn["version"]):
                    meta["version"] = conn["version"]
            if not (
                conn
                and conn["enabled"]
                and conn["space_ref"] == tenant
                and conn["instance_id"] == meta["instance"]
                and conn["version"] == meta["version"]
            ):
                stage = "CONFIRM"
                return save("BINDING_CONFLICT", "REJECTED")
        if meta.get("creating") and not target:
            return save("USER_CREATE_UNKNOWN", "UNKNOWN")
        body = lookup(target["username"] if meta.get("creating") else None)
        if body["code"] == "USER_NOT_FOUND":
            if employee:
                if "upgrade_key_id" in employee.p or "kb_id" in employee.p:
                    return save("IDENTITY_CONFLICT", "REJECTED")
                employee.before_issue()
            if meta.get("creating"):
                stage = "CREATE_USER"
                return save("USER_CREATE_UNKNOWN", "UNKNOWN")
            if user or meta.get("issued"):
                return save("IDENTITY_CONFLICT", "REJECTED")
            if not target:
                return save("WAIT_TRUSTED_USERNAME", "WAITING")
            if (
                target["create_if_missing"] is not True
                or "user.create" not in permit.record["actions"]
            ):
                raise Error("SCOPE_DENIED")
            if not facade:
                actor.require("actions", "user.create")
            check_connection()
            stage = "CREATE_USER"
            meta["creating"] = True
            authorize()
            save("IN_PROGRESS", "CREATING_USER")
            try:
                created = workspace.remote.create_employee(
                    permit.parsed,
                    rt.transport,
                    False,
                    target["username"],
                    email,
                    before_post=authorize,
                )
            except Error as exc:
                if exc.code == "IDENTITY_CONFLICT":
                    meta["creating"] = False
                    return save("IDENTITY_CONFLICT", "REJECTED")
                return save("USER_CREATE_UNKNOWN", "UNKNOWN")
            except (httpx.HTTPError, KeyError, TypeError, ValueError, WorkspaceError):
                return save("USER_CREATE_UNKNOWN", "UNKNOWN")
            user, tenant = created["user_id"], created["tenant_id"]
            identity = "CREATED" if created["code"] == "USER_CREATED" else "EXISTING"
            if facade:
                employee.created = identity == "CREATED"
            meta["creating"] = False
            stage = "VERIFY_SPACE"
            save("IN_PROGRESS", "VERIFYING")
            body = lookup()
        if not body.get("space_verified"):
            if meta.get("creating"):
                return save("USER_CREATE_UNKNOWN", "UNKNOWN")
            return save(body["code"], "WAITING")
        if user and (user, tenant) != (body["user_id"], body["tenant_id"]):
            return save("IDENTITY_CONFLICT", "REJECTED")
        user, tenant = body["user_id"], body["tenant_id"]
        meta["creating"] = False
        if identity == "UNKNOWN":
            identity = "EXISTING"
        stage = "CHECK_KEY"
        verified = True
        check_connection()
        if employee:
            employee.identify(user, tenant)
        save("IN_PROGRESS", "SENDING")
        result, _ = workspace.ensure_workspace_key(
            rt.path,
            {"email": email},
            rt.run,
            rt.approval_path,
            transport=rt.transport,
            registry_file=rt.registry,
            expected_target=(user, tenant),
            expected_permit=permit,
            authorize=authorize,
            finalize=finalize,
            employee=employee,
        )
        if result.get("operation_id"):
            meta["child"] = result["operation_id"]
        stage = result.get("stage")
        if stage not in {"ISSUE", "PROBE", "BIND", "CONFIRM", "CHECK_KEY"}:
            stage = "CHECK_KEY"
        code = result["code"]
        if code == "SCOPE_DENIED":
            raise Error(code)
        if code != "CONNECTION_BOUND":
            if code == "KEY_RECONCILIATION_REQUIRED":
                key_state = "CONFLICT"
            elif code == "WAIT_SECRET_BINDING":
                key_state = "CANDIDATE"
            pending = code in {"WAIT_SECRET_BINDING", "PROVISION_UNKNOWN", "CONFIRM_PENDING"}
            return save(code, "PENDING" if pending else "WAITING")
        if confirmed is None:
            return save("CONFIRM_PENDING", "PENDING")
        return confirmed, 0
    except (WorkspaceError, Error) as exc:
        if exc.code in {"SCOPE_DENIED", "UNAUTHORIZED", "ADMIN_DISABLED"}:
            save("SCOPE_DENIED", "UNKNOWN" if meta.get("creating") else "REJECTED")
            raise Error("SCOPE_DENIED") from None
        return save(exc.code, "PENDING" if meta.get("child") else "WAITING")
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        return save("UPSTREAM_ERROR", "PENDING")
    except (psycopg.Error, OSError):
        return save("CONFIRM_PENDING", "PENDING")
