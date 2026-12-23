import json
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure.config import ConfigError, normalize_base_url, parse_env_file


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


ACTIONS = frozenset(
    {
        "read",
        "provision",
        "bind",
        "knowledge_write",
        "release",
        "resource",
        "model.configure",
        "employee.onboard",
        "key.upgrade",
        "space_key.rotate",
        "space_key.revoke",
        "kb.create",
        "user.create",
        "space.create",
        "member.add",
        "member.role",
        "member.remove",
    }
)


def _unique(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate approval field")
    return record


def _text(value):
    return isinstance(value, str) and value.strip() and value.strip() == value and value != "REPLACE"


def load_approval(path, run_id):
    """Missing, unreadable, ambiguous and expired approvals all stop locally."""
    if not path or not _text(run_id):
        return None
    try:
        source = Path(path)
        if source.is_symlink() or not source.is_file():
            return None
        record = json.loads(source.read_bytes(), object_pairs_hook=_unique)
        if not isinstance(record, dict) or record.get("run_id") != run_id:
            return None
        actions = record.get("actions")
        if (
            not isinstance(actions, list)
            or "read" not in actions
            or record.get("approved") is not True
        ):
            return None
        if any(not isinstance(a, str) or a not in ACTIONS for a in actions):
            return None
        if len(set(actions)) != len(actions):
            return None
        expires = record.get("expires_at")
        if not isinstance(expires, str) or not expires.endswith(("Z", "+00:00")):
            return None
        stamp = datetime.fromisoformat(expires)
        if stamp.tzinfo is None or stamp <= datetime.now(UTC):
            return None
        return record
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        return None


def _approval_or_wait(approval_file, run_id, simulate):
    record = load_approval(approval_file or os.environ.get("WKG_APPROVAL_FILE"), run_id)
    if not record or (not simulate and record.get("live_read") is not True):
        raise WorkspaceError("WAIT_MANUAL_CONFIG")
    fields = ("candidate_ref", "environment_ref")
    if not simulate:
        fields += ("actor_ref", "approval_ref", "config_version", "target_ref")
    if not all(_text(record.get(k)) for k in fields):
        raise WorkspaceError("SCOPE_NOT_APPROVED")
    return record


def validate_target(record, parsed, action, simulate=False):
    if action not in record["actions"]:
        raise WorkspaceError("SCOPE_DENIED")
    try:
        base = record.get("base_url")
        if not _text(base) or normalize_base_url(base) != parsed["normalized_base_url"]:
            raise WorkspaceError("CONFIG_DRIFT")
        from wkg.domain.workspace import instance_id

        fixed = os.getenv("WKG_CONFIRMED_BASE_URL")
        if record.get("instance_id", "primary") != instance_id():
            raise WorkspaceError("CONFIG_DRIFT")
        if instance_id() != "primary":
            from .instances import descriptor

            fixed = descriptor(instance_id())["base_url"]
        if not simulate and fixed and normalize_base_url(fixed) != parsed["normalized_base_url"]:
            raise WorkspaceError("CONFIG_DRIFT")
    except (ConfigError, ValueError) as exc:
        raise WorkspaceError("CONFIG_DRIFT") from exc
    if not simulate:
        # Independently pinned by the operator, never copied from the approval or a request.
        digest = os.getenv("WKG_CANDIDATE_DIGEST", "")
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or record["candidate_ref"] != digest:
            raise WorkspaceError("SCOPE_NOT_APPROVED")
        if os.getenv("WKG_RUN_ID", record["run_id"]) != record["run_id"]:
            raise WorkspaceError("WAIT_MANUAL_CONFIG")


DAILY_ACTIONS = frozenset({"employee.ensure", "employee.models"})


@dataclass(frozen=True, repr=False)
class Permit:
    path: str
    run: str
    approval_file: str
    simulate: bool
    action: str
    record: dict
    parsed: dict
    daily: bool = False

    def recheck(self):
        fresh = (
            daily_permit(self.path, self.action)
            if self.daily
            else preflight(self.path, self.run, self.approval_file, self.simulate, self.action)
        )
        if fresh.record != self.record or fresh.parsed != self.parsed:
            raise WorkspaceError("CONFIG_DRIFT")


def daily_permit(path, action):
    """Resolve the operator-registered site without consulting a per-employee H1 file."""
    from wkg.domain.common import Error
    from wkg.domain.workspace import instance_id

    from .instances import descriptor, verify_pin

    if action not in DAILY_ACTIONS:
        raise WorkspaceError("SCOPE_DENIED")
    try:
        parsed = parse_env_file(path)
    except ConfigError as exc:
        raise WorkspaceError(exc.code, status="FAIL", missing_fields=exc.missing) from None
    except (OSError, ValueError, TypeError):
        raise WorkspaceError("CONFIG_INVALID", status="FAIL") from None
    key = instance_id()
    try:
        cfg = descriptor(key)
        if cfg["env_file"] != path or (
            cfg["base_url"] and normalize_base_url(cfg["base_url"]) != parsed["normalized_base_url"]
        ):
            raise WorkspaceError("CONFIG_DRIFT")
        row = verify_pin(parsed, registered=True)
    except Error as exc:
        raise WorkspaceError(exc.code) from None
    except (ConfigError, ValueError):
        raise WorkspaceError("CONFIG_DRIFT") from None
    actions = ["read", "provision", "bind", "user.create"]
    if action == "employee.models":
        actions.extend(("model.configure", "kb.create"))
    record = dict(
        actions=actions,
        allow_ingest=True,
        issue_scope={"mode": "all"},
        instance_id=key,
        instance_version=row["version"],
        # Earlier registrations pinned the URL only. A registered empty site has a stable ID.
        target_ref=row.get("target_ref", key),
    )
    return Permit(path, "", "", False, action, record, parsed, True)


def preflight(path, run_id, approval_file, simulate=False, action="read"):
    source = approval_file or os.getenv("WKG_APPROVAL_FILE")
    record = _approval_or_wait(source, run_id, simulate)
    try:
        parsed = parse_env_file(path)
    except ConfigError as exc:
        raise WorkspaceError(exc.code, status="FAIL", missing_fields=exc.missing) from None
    except (OSError, ValueError, TypeError):
        raise WorkspaceError("CONFIG_INVALID", status="FAIL") from None
    validate_target(record, parsed, action, simulate)
    return Permit(path, run_id, source, simulate, action, record, parsed)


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
    for key in ("consistency", "reason_codes", "next_action"):
        if key in fields:
            body[key] = fields[key]
    return body, http
