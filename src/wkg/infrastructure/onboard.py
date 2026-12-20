"""Parent-operation orchestration for email onboarding."""

from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure.admin_auth import onboarding_target
from wkg.infrastructure.database import mac
from wkg.infrastructure.resources import finish_parent, reserve_parent


def onboard(workspace, actor, email, operation_id, runtime):
    try:
        permit = workspace.policy.preflight(runtime.path, runtime.run, runtime.approval_path, False)
    except WorkspaceError as exc:
        return dict(code=exc.code, complete=False), exc.http
    if not operation_id:
        return dict(code="IDEMPOTENCY_REQUIRED", complete=False), 3
    actions = permit.record.get("actions") or []
    if "bind" not in actions or "provision" not in actions:
        return dict(code="WAIT_BIND_APPROVAL", complete=False, operation_id=operation_id), 3
    fingerprint = mac("onboard", [actor.name, email])
    prior = reserve_parent(actor.name, operation_id, fingerprint)
    if prior:
        prior["complete"] = prior.get("code") == "CONNECTION_BOUND"
        return prior, 0 if prior.get("code") == "CONNECTION_BOUND" else 3
    created = False
    body, code = workspace.resolve_workspace(
        runtime.path,
        {"email": email},
        runtime.run,
        runtime.approval_path,
        transport=runtime.transport,
        registry_file=runtime.registry,
        _permit=permit,
    )
    if body.get("code") == "USER_NOT_FOUND":
        target = onboarding_target(actor, email, permit.record.get("target_ref"))
        if not target:
            result = dict(code="WAIT_TRUSTED_USERNAME", complete=False, operation_id=operation_id)
            finish_parent(actor.name, operation_id, result)
            return result, 3
        if target.get("create_if_missing") is not True or "user.create" not in actions:
            result = dict(code="SCOPE_DENIED", complete=False, operation_id=operation_id)
            finish_parent(actor.name, operation_id, result)
            return result, 3
        actor.require("actions", "user.create")
        created_user = workspace.remote.create_employee(
            permit.parsed, runtime.transport, False, target["username"], email
        )
        created = created_user.get("code") == "USER_CREATED"
        body, code = workspace.resolve_workspace(
            runtime.path,
            {"email": email},
            runtime.run,
            runtime.approval_path,
            transport=runtime.transport,
            registry_file=runtime.registry,
            _permit=permit,
        )
    if code not in (0, 3) or not body.get("space_verified"):
        result = dict(body, complete=False, operation_id=operation_id)
        finish_parent(actor.name, operation_id, result)
        return result, code or 3
    ensured, ensure_code = workspace.ensure_workspace_key(
        runtime.path,
        {"email": email},
        runtime.run,
        runtime.approval_path,
        transport=runtime.transport,
        registry_file=runtime.registry,
    )
    complete = ensured.get("code") == "CONNECTION_BOUND"
    result = dict(
        ensured,
        operation_id=operation_id,
        complete=complete,
        user_status="CREATED" if created else "EXISTING",
        consistency="CONSISTENT" if complete else "UNKNOWN",
        reason_codes=[],
        next_action="NONE" if complete else "READ_BACK",
        knowledge_write_authorized=False,
        stage="CONFIRMED" if complete else ensured.get("stage"),
    )
    finish_parent(actor.name, operation_id, result)
    return result, 0 if complete else ensure_code
