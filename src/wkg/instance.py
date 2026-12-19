"""Ops identity checks. Instance verification does not require a space key."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import httpx

from .core import compact
from .opsenv import ConfigError, parse_env_file


def _now():
    return datetime.now(UTC).isoformat()


def summary(**fields):
    return dict(
        schema_version=1,
        run_id=fields.get("run_id"),
        environment_ref=fields.get("environment_ref"),
        candidate_ref=fields.get("candidate_ref"),
        stage=fields.get("stage", "LOCAL_CHECK"),
        status=fields.get("status", "BLOCKED"),
        code=fields.get("code", "WAIT_MANUAL_CONFIG"),
        missing_fields=sorted(set(fields.get("missing_fields") or [])),
        request_id=fields.get("request_id"),
        checked_at=_now(),
    )


def load_approval(path, run_id):
    if not path or not Path(path).is_file():
        return None
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    if record.get("run_id") != run_id or record.get("approved") is not True:
        return None
    if "read" not in record.get("actions", []):
        return None
    expires = record.get("expires_at")
    if expires:
        stamp = datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
        if stamp <= datetime.now(UTC):
            return None
    return record


def check_instance(
    env_file,
    proof,
    run_id,
    approval_file=None,
    transport=None,
    simulate=False,
    mapping_file=None,
    email=None,
):
    approval = load_approval(approval_file or os.environ.get("WKG_APPROVAL_FILE"), run_id)
    if not approval:
        return summary(run_id=run_id, status="BLOCKED", code="WAIT_MANUAL_CONFIG"), 3
    try:
        parsed = parse_env_file(env_file)
    except ConfigError as exc:
        return summary(
            run_id=run_id,
            environment_ref=approval.get("environment_ref"),
            candidate_ref=approval.get("candidate_ref"),
            status="FAIL",
            code=exc.code,
            missing_fields=exc.missing,
        ), 3
    if not approval.get("candidate_ref") or not approval.get("environment_ref"):
        return summary(run_id=run_id, status="BLOCKED", code="SCOPE_NOT_APPROVED"), 3
    if not simulate and not approval.get("live_read"):
        return summary(
            run_id=run_id,
            environment_ref=approval.get("environment_ref"),
            candidate_ref=approval.get("candidate_ref"),
            status="BLOCKED",
            code="WAIT_MANUAL_CONFIG",
        ), 3
    if simulate and transport is None:
        return summary(
            run_id=run_id,
            environment_ref=approval.get("environment_ref"),
            candidate_ref=approval.get("candidate_ref"),
            status="BLOCKED",
            code="SIMULATION_TRANSPORT_REQUIRED",
        ), 3
    client = httpx.Client(
        base_url=parsed["normalized_base_url"] + "/",
        timeout=8,
        follow_redirects=False,
        transport=transport,
        trust_env=False,
    )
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
        if me.status_code != 200 or user.get("is_system_admin") is not True:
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
        from .workspace import resolve_workspace

        resolved, resolved_code = resolve_workspace(
            env_file,
            {"email": email},
            run_id,
            approval_file,
            transport=transport,
            simulate=simulate,
            mapping_file=mapping_file or os.environ.get("WKG_MAPPING_FILE"),
        )
        if resolved_code:
            return resolved, resolved_code
        space = str(resolved.get("tenant_id") or "")
        platform = httpx.Client(
            base_url=parsed["normalized_base_url"] + "/",
            timeout=8,
            follow_redirects=False,
            transport=transport,
            trust_env=False,
        )
        try:
            plat = platform.get(
                "auth/me",
                headers={
                    "X-API-Key": parsed["WEKNORA_PLATFORM_API_KEY"],
                    "X-Tenant-ID": space,
                },
            )
            tenant = ((plat.json().get("data") or {}).get("tenant") or {}).get("id")
            if plat.status_code != 200 or str(tenant) != space:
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
