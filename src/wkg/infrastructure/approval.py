import json
import os
from datetime import UTC, datetime
from pathlib import Path

from wkg.domain.workspace import WorkspaceError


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
    if not isinstance(record.get("actions"), list) or "read" not in record["actions"]:
        return None
    expires = record.get("expires_at")
    if expires:
        stamp = datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
        if stamp <= datetime.now(UTC):
            return None
    return record


def _approval_or_wait(approval_file, run_id, simulate):
    approval = load_approval(approval_file or os.environ.get("WKG_APPROVAL_FILE"), run_id)
    if not approval:
        raise WorkspaceError("WAIT_MANUAL_CONFIG")
    if not approval.get("candidate_ref") or not approval.get("environment_ref"):
        raise WorkspaceError("SCOPE_NOT_APPROVED")
    if not simulate and approval.get("live_read") is not True:
        raise WorkspaceError("WAIT_MANUAL_CONFIG")
    return approval


def _result(approval, run_id, code, http, status, **fields):
    body = summary(
        run_id=run_id,
        environment_ref=(approval or {}).get("environment_ref"),
        candidate_ref=(approval or {}).get("candidate_ref"),
        stage=fields.pop("stage", "RESOLVING_USER"),
        status=status,
        code=code,
    )
    body.update(
        dict(
            user_id=fields.get("user_id"),
            tenant_id=fields.get("tenant_id"),
            space_verified=fields.get("space_verified", False),
            key_status=fields.get("key_status", code),
            key_id=fields.get("key_id"),
            connection_ref=fields.get("connection_ref"),
            operation_id=fields.get("operation_id"),
            knowledge_write_authorized=False,
        )
    )
    return body, http
