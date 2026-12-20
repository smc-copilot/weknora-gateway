"""Email, owner, key and binding orchestration. No transport or database code."""

import json
from dataclasses import dataclass

from wkg.domain.common import ident, uid
from wkg.domain.workspace import (
    INSTANCE,
    PURPOSE,
    WorkspaceError,
    _capabilities,
    _issue_scope,
    _managed_entry,
    _remote_matches,
    parse_email_input,
)


@dataclass(frozen=True)
class Workspace:
    remote: object
    storage: object
    policy: object
    bind_connection: object

    def resolve_workspace(
        self,
        env_file,
        payload,
        run_id,
        approval_file=None,
        transport=None,
        simulate=False,
        mapping_file=None,
        registry_file=None,
        *,
        _permit=None,
    ):
        approval = None
        try:
            permit = self.policy.preflight(env_file, run_id, approval_file, simulate)
            if _permit is not None and _permit != permit:
                raise WorkspaceError("CONFIG_DRIFT")
            approval = permit.record
            try:
                email = parse_email_input(payload if payload else {})
            except (ValueError, json.JSONDecodeError):
                raise WorkspaceError("WAIT_USER_EMAIL") from None
            parsed = permit.parsed
            user_id, tenant_id, cross_tenant, keys = self.remote.resolve(
                parsed, transport, simulate, email
            )
            ident(user_id)
            mapped = self.storage.load_mapping(mapping_file) if mapping_file else None
            if mapped and (mapped["user_id"] != user_id or mapped["tenant_id"] != tenant_id):
                raise WorkspaceError("BINDING_CONFLICT", user_id=user_id, tenant_id=tenant_id)
            source = self.storage.resolve_registry_source(registry_file)
            if source.state not in {"LOADED", "EMPTY"}:
                return self.policy._result(
                    approval,
                    run_id,
                    "WORKSPACE_RESOLVED",
                    0,
                    "PASS",
                    user_id=user_id,
                    tenant_id=tenant_id,
                    space_verified=True,
                    key_status="UNKNOWN",
                    key_id=None,
                    connection_ref=None,
                    stage="VERIFY_IDENTITY",
                    consistency="UNKNOWN",
                    reason_codes=[
                        {
                            "UNSET": "REGISTRY_REQUIRED",
                            "NOT_FOUND": "REGISTRY_NOT_FOUND",
                            "UNREADABLE": "REGISTRY_UNREADABLE",
                        }.get(source.state, "REGISTRY_REQUIRED")
                    ],
                )
            registry = source.data
            ref, item = _managed_entry(registry, tenant_id, user_id)
            issuer_ok = cross_tenant is True
            managed_ids = {str(item.get("key_id"))} if item else set()
            unknown = [row for row in keys if row["id"] not in managed_ids]
            if item:
                key_status = "KEY_PRESENT"
                key_id = item.get("key_id")
            elif unknown:
                key_status = "KEY_RECONCILIATION_REQUIRED"
                key_id = None
            elif not issuer_ok:
                key_status = "WAIT_OWNER"
                key_id = None
            else:
                key_status = "WAIT_PROVISION_APPROVAL"
                key_id = None
            return self.policy._result(
                approval,
                run_id,
                "WORKSPACE_RESOLVED" if key_status != "KEY_RECONCILIATION_REQUIRED" else key_status,
                0 if key_status != "KEY_RECONCILIATION_REQUIRED" else 3,
                "PASS" if key_status != "KEY_RECONCILIATION_REQUIRED" else "BLOCKED",
                user_id=user_id,
                tenant_id=tenant_id,
                space_verified=True,
                key_status=key_status,
                key_id=key_id,
                connection_ref=None,
                stage="VERIFY_IDENTITY",
            )
        except WorkspaceError as exc:
            return self.policy._result(
                approval,
                run_id,
                exc.code,
                exc.http,
                exc.status,
                **exc.fields,
            )

    def ensure_workspace_key(
        self,
        env_file,
        payload,
        run_id,
        approval_file=None,
        transport=None,
        simulate=False,
        mapping_file=None,
        registry_file=None,
    ):
        try:
            permit = self.policy.preflight(env_file, run_id, approval_file, simulate)
        except WorkspaceError as exc:
            return self.policy._result(None, run_id, exc.code, exc.http, exc.status, **exc.fields)
        body, code = self.resolve_workspace(
            env_file,
            payload,
            run_id,
            approval_file,
            transport=transport,
            simulate=simulate,
            mapping_file=mapping_file,
            registry_file=registry_file,
            _permit=permit,
        )
        if code not in (0, 3) or not body.get("space_verified"):
            return body, code
        tenant_id = body["tenant_id"]
        user_id = body["user_id"]
        if not registry_file:
            raise WorkspaceError("REGISTRY_REQUIRED")
        try:
            with self.storage.target_lock(registry_file, tenant_id, user_id):
                permit.recheck()
                return self._ensure_locked(
                    permit, body, tenant_id, user_id, registry_file, transport, simulate
                )
        except WorkspaceError as exc:
            body.update(code=exc.code, status=exc.status, key_status=exc.code)
            return body, exc.http

    def _ensure_locked(self, permit, body, tenant_id, user_id, registry_file, transport, simulate):
        approval, parsed = permit.record, permit.parsed
        existing = self.storage._load_op(registry_file, tenant_id, user_id, simulate=simulate)
        if existing and existing.get("stage") in ("PROVISION_UNKNOWN", "ISSUING"):
            body["code"] = "PROVISION_UNKNOWN"
            body["status"] = "FAIL"
            body["key_status"] = "PROVISION_UNKNOWN"
            body["operation_id"] = existing.get("operation_id")
            return body, 1
        registry = self.storage._load_registry(registry_file)
        ref, item = _managed_entry(registry, tenant_id, user_id, include_candidate=True)
        if item:
            if item.get("candidate") and not set(approval.get("actions", [])) & {"provision", "bind"}:
                body.update(code="WAIT_PROVISION_APPROVAL", status="BLOCKED")
                return body, 3
            if (
                not item.get("base_url")
                or item["base_url"].rstrip("/") != parsed["normalized_base_url"]
                or item.get("instance_id") != INSTANCE
            ):
                body.update(
                    code="KEY_RECONCILIATION_REQUIRED",
                    status="BLOCKED",
                    key_status="KEY_RECONCILIATION_REQUIRED",
                )
                return body, 3
            remote, mode, _ = self.remote.inspect_keys(parsed, transport, simulate, tenant_id)
            if item.get("identity_mode") != mode:
                body.update(code="KEY_RECONCILIATION_REQUIRED", status="BLOCKED")
                return body, 3
            remote_row = next((row for row in remote if row["id"] == str(item.get("key_id"))), None)
            if remote_row is None or not _remote_matches(item, remote_row, approval):
                body.update(
                    code="KEY_RECONCILIATION_REQUIRED",
                    status="BLOCKED",
                    key_status="KEY_RECONCILIATION_REQUIRED",
                )
                return body, 3
            if not self.remote._probe_key(
                parsed, item.get("api_key"), transport, simulate, tenant_id
            ):
                body.update(
                    code="WAIT_SECRET_BINDING",
                    status="FAIL",
                    key_status="KEY_STORED",
                    key_id=item.get("key_id"),
                    connection_ref=None,
                )
                return body, 1
            body.update(
                code="KEY_REUSED",
                status="PASS",
                key_status="KEY_REUSED",
                key_id=item.get("key_id"),
                connection_ref=None,
            )
            permit.recheck()
            if "bind" not in (approval.get("actions") or []):
                return body, 0
            if item.get("candidate"):
                active = dict(item)
                active.pop("candidate", None)
                proof_ref = f"proof-{tenant_id}"
                self.storage._merge_registry(registry_file, {proof_ref: active}, deletes=(ref,))
                ref = proof_ref
            return self.bind_connection(
                body, approval, registry_file, ref, tenant_id, transport, simulate
            )
        if body.get("key_status") == "KEY_RECONCILIATION_REQUIRED":
            body["code"] = "KEY_RECONCILIATION_REQUIRED"
            return body, 3
        if any(
            str(record.get("space_ref")) == tenant_id and record.get("instance_id") == INSTANCE
            for record in registry.values()
            if isinstance(record, dict)
        ):
            body.update(
                code="KEY_RECONCILIATION_REQUIRED",
                status="BLOCKED",
                key_status="KEY_RECONCILIATION_REQUIRED",
            )
            return body, 3
        remote, mode, cross = self.remote.inspect_keys(parsed, transport, simulate, tenant_id)
        managed_ids = set()
        unknown = [row for row in remote if row["id"] not in managed_ids]
        if unknown:
            body.update(
                code="KEY_RECONCILIATION_REQUIRED",
                status="BLOCKED",
                key_status="KEY_RECONCILIATION_REQUIRED",
            )
            return body, 3
        if body.get("key_status") == "WAIT_OWNER" or not cross:
            body.update(code="WAIT_OWNER", status="BLOCKED")
            return body, 3
        actions = approval.get("actions") or []
        if "provision" not in actions:
            body["code"] = "WAIT_PROVISION_APPROVAL"
            body["status"] = "BLOCKED"
            body["key_status"] = "WAIT_PROVISION_APPROVAL"
            return body, 3
        try:
            kb_ids = _issue_scope(approval)
        except WorkspaceError as exc:
            body.update(code=exc.code, status="BLOCKED", key_status=exc.code)
            return body, 3
        permit.recheck()
        operation_id = uid()
        body["operation_id"] = operation_id
        try:
            self.storage._save_op(
                registry_file,
                tenant_id,
                user_id,
                {"operation_id": operation_id, "stage": "ISSUING"},
                simulate=simulate,
            )
        except Exception:
            body.update(code="PROVISION_UNKNOWN", status="FAIL", key_status="PROVISION_UNKNOWN")
            return body, 1

        try:
            code, data = self.remote.issue(
                parsed,
                transport,
                simulate,
                tenant_id,
                user_id,
                _capabilities(approval),
                kb_ids,
                before_post=permit.recheck,
            )
        except WorkspaceError as exc:
            # Preflight failed before sending the issuance request.
            self.storage._clear_op(registry_file, tenant_id, user_id, simulate=simulate)
            body.update(code=exc.code, status=exc.status, key_status=exc.code)
            return body, exc.http
        if code != "ISSUED":
            if code == "ADMIN_KEY_DENIED":
                self.storage._clear_op(registry_file, tenant_id, user_id, simulate=simulate)
            else:
                self.storage._save_op(
                    registry_file,
                    tenant_id,
                    user_id,
                    {"operation_id": operation_id, "stage": code},
                    simulate=simulate,
                )
            body.update(code=code, status="FAIL", key_status=code)
            return body, 1
        token_value = data["token"]
        proof_ref = f"proof-{tenant_id}"
        candidate_ref = f"cand-{operation_id}"
        candidate = dict(
            instance_id=INSTANCE,
            space_ref=tenant_id,
            identity_mode=mode,
            base_url=parsed["normalized_base_url"],
            api_key=token_value,
            secret_version=1,
            verified_write_ids=[],
            url_hosts=[],
            fetch_policy_verified=False,
            purpose=PURPOSE,
            user_id=user_id,
            key_id=str(data["id"]),
            candidate=True,
        )
        self.storage._merge_registry(registry_file, {candidate_ref: candidate})
        # A successful POST must not be left ISSUING if authorization changes during delivery.
        self.storage._save_op(
            registry_file,
            tenant_id,
            user_id,
            {
                "operation_id": operation_id,
                "stage": "KEY_STORED",
                "key_id": str(data["id"]),
                "candidate_ref": candidate_ref,
            },
            simulate=simulate,
        )
        permit.recheck()
        if not self.remote._probe_key(parsed, token_value, transport, simulate, tenant_id):
            body.update(
                code="WAIT_SECRET_BINDING",
                status="FAIL",
                key_status="KEY_STORED",
                key_id=str(data["id"]),
                connection_ref=None,
            )
            return body, 1
        permit.recheck()
        body.update(
            code="KEY_STORED",
            status="PASS",
            key_status="KEY_STORED",
            key_id=str(data["id"]),
            connection_ref=None,
            stage="SPACE_INIT",
        )
        if "bind" not in (approval.get("actions") or []):
            return body, 0
        active = dict(candidate)
        active.pop("candidate", None)
        self.storage._merge_registry(registry_file, {proof_ref: active}, deletes=(candidate_ref,))
        self.storage._save_op(
            registry_file,
            tenant_id,
            user_id,
            {
                "operation_id": operation_id,
                "stage": "KEY_STORED",
                "key_id": str(data["id"]),
                "candidate_ref": proof_ref,
            },
            simulate=simulate,
        )
        return self.bind_connection(
            body, approval, registry_file, proof_ref, tenant_id, transport, simulate
        )
