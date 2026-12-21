"""Instance checks and authenticated resource operations."""

import os
from contextlib import contextmanager

import httpx

from wkg.domain.common import Error, check, compact, ident
from wkg.domain.workspace import WorkspaceError, _match_user
from wkg.infrastructure.approval import preflight, summary

from .client import _admin_session, _client, _platform_check
from .models import Models
from .tenants import _verify_space, change_member, create_space
from .users import _list_users, create_user


def check_instance(
    env_file,
    proof,
    run_id,
    approval_file=None,
    transport=None,
    simulate=False,
    mapping_file=None,
    email=None,
    *,
    resolve_workspace,
):
    try:
        permit = preflight(env_file, run_id, approval_file, simulate)
    except WorkspaceError as exc:
        return summary(run_id=run_id, status=exc.status, code=exc.code, **exc.fields), exc.http
    approval, parsed = permit.record, permit.parsed
    if simulate and transport is None:
        return summary(
            run_id=run_id,
            environment_ref=approval.get("environment_ref"),
            candidate_ref=approval.get("candidate_ref"),
            status="BLOCKED",
            code="SIMULATION_TRANSPORT_REQUIRED",
        ), 3
    client = _client(parsed, transport, simulate)
    try:
        login = client.post(
            "auth/login",
            json={
                "email": parsed["WEKNORA_ADMIN_USERNAME"],
                "password": parsed["WEKNORA_ADMIN_PASSWORD"],
            },
        )
        if login.status_code != 200:
            return _fail(approval, run_id, "ADMIN_AUTH_FAILED"), 1
        token = login.json().get("token")
        if not token or login.json().get("success") is not True:
            return _fail(approval, run_id, "ADMIN_AUTH_FAILED"), 1
        me = client.get("auth/me", headers={"Authorization": "Bearer " + token})
        user = (me.json().get("data") or {}).get("user") or {}
        if (
            me.status_code != 200
            or me.json().get("success") is not True
            or user.get("is_system_admin") is not True
        ):
            return _fail(approval, run_id, "ADMIN_ROLE_INVALID"), 1
        if not email:
            return summary(
                run_id=run_id,
                environment_ref=approval.get("environment_ref"),
                candidate_ref=approval.get("candidate_ref"),
                stage="VERIFY_IDENTITY",
                status="BLOCKED",
                code="WAIT_USER_EMAIL",
            ), 3

        resolved, resolved_code = resolve_workspace(
            env_file,
            {"email": email},
            run_id,
            approval_file,
            transport=transport,
            simulate=simulate,
            mapping_file=mapping_file or os.environ.get("WKG_MAPPING_FILE"),
            registry_file=os.environ.get("WKG_REGISTRY"),
            _permit=permit,
        )
        if resolved_code:
            return resolved, resolved_code
        space = str(resolved.get("tenant_id") or "")
        permit.recheck()
        platform = _client(parsed, transport, simulate)
        try:
            plat = platform.get(
                "auth/me",
                headers={
                    "X-API-Key": parsed["WEKNORA_PLATFORM_API_KEY"],
                    "X-Tenant-ID": space,
                },
            )
            tenant = ((plat.json().get("data") or {}).get("tenant") or {}).get("id")
            if (
                plat.status_code != 200
                or plat.json().get("success") is not True
                or str(tenant) != space
            ):
                return _fail(approval, run_id, "PLATFORM_CHECK_FAILED"), 1
        finally:
            platform.close()
        if proof and approval.get("proof_ref") and approval.get("proof_ref") != proof:
            return _fail(approval, run_id, "CREDENTIAL_SCOPE_INVALID"), 1
        return summary(
            run_id=run_id,
            environment_ref=approval.get("environment_ref"),
            candidate_ref=approval.get("candidate_ref"),
            stage="VERIFY_IDENTITY",
            status="PASS",
            code="ADMIN_PLATFORM_OK",
        ), 0
    except WorkspaceError as exc:
        return summary(run_id=run_id, status=exc.status, code=exc.code), exc.http
    except httpx.HTTPError:
        return _fail(approval, run_id, "UPSTREAM_CONTRACT_MISMATCH"), 1
    finally:
        client.close()


def _fail(approval, run_id, code):
    return summary(
        run_id=run_id,
        environment_ref=approval.get("environment_ref"),
        candidate_ref=approval.get("candidate_ref"),
        stage="VERIFY_IDENTITY",
        status="FAIL",
        code=code,
    )


def dumps(body):
    return compact(body)


@contextmanager
def models(rt, email):
    try:
        with _client(rt.parsed, rt.transport) as client:
            token, admin, cross = _admin_session(client, rt.parsed)
            check(cross, "UPSTREAM_DENIED")
            user, tenant = _match_user(_list_users(client, token, email), email)
            ident(user)
            _verify_space(client, token, tenant, user, admin, cross)
            _platform_check(rt.parsed, tenant, rt.transport)
            from wkg.domain.workspace import instance_id

            yield (instance_id(), tenant, user), Models(client, token, tenant)
    except httpx.HTTPError:
        raise Error("UPSTREAM_ERROR") from None


def change(rt, action, body, *, before_post=None):
    try:
        with _client(rt.parsed, rt.transport) as client:
            token, admin, cross = _admin_session(client, rt.parsed)
            check(cross, "UPSTREAM_DENIED")
            if action == "user.create":
                if before_post:
                    before_post()
                result = create_user(client, token, body)
                _verify_space(client, token, result["tenant_id"], result["user_id"], admin, cross)
                return result
            if action == "space.create":
                return create_space(client, token, admin, body)
            return change_member(client, token, action, body)
    except (httpx.HTTPError, KeyError, ValueError):
        raise Error("UPSTREAM_UNKNOWN") from None
