"""Email, owner, key and binding orchestration. No transport or database code."""

import json
from dataclasses import dataclass

from wkg.domain.common import ident, uid
from wkg.domain.workspace import (
    PURPOSE,
    WorkspaceError,
    _capabilities,
    _issue_scope,
    _managed_entry,
    _remote_matches,
    api_key_name,
    import_secret,
    instance_id,
    named_keys,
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
        expected_username=None,
    ):
        approval = None
        try:
            if _permit is not None and getattr(_permit, "daily", False):
                permit = _permit
                permit.recheck()
            else:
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
                parsed, transport, simulate, email, expected_username=expected_username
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
            # An unscoped legacy entry may belong to this exact target. Never
            # infer an empty space or issue a replacement from incomplete ownership.
            if any(
                isinstance(item, dict)
                and str(item.get("space_ref")) == tenant_id
                and not item.get("instance_id")
                for item in registry.values()
            ):
                raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
            ref, item = _managed_entry(registry, tenant_id, user_id)
            issuer_ok = cross_tenant is True
            managed_ids = {str(item.get("key_id"))} if item else set()
            wanted = api_key_name(parsed)
            named = named_keys(keys, wanted)
            unknown = [row for row in named if row["id"] not in managed_ids]
            consistency = "UNKNOWN"
            reasons = []
            if item:
                key_id = item.get("key_id")
                matched = next((x for x in keys if x["id"] == str(key_id)), None)
                key_status = "KEY_PRESENT"
                if (
                    not matched
                    or not _remote_matches(item, matched, approval)
                    or item.get("instance_id") != instance_id()
                    or item.get("base_url", "").rstrip("/") != parsed["normalized_base_url"]
                ):
                    key_status = "KEY_RECONCILIATION_REQUIRED"
                    reasons = [key_status]
                elif _permit is None and self.storage._db_available():
                    op = self.storage._load_op(registry_file, tenant_id, user_id, simulate)
                    if not self.storage.verified_connection(ref, item, op):
                        key_status = "KEY_RECONCILIATION_REQUIRED"
                        reasons = [key_status]
                    else:
                        permit.recheck()
                        remote, mode, _ = self.remote.inspect_keys(
                            parsed, transport, simulate, tenant_id
                        )
                        row = next((x for x in remote if x["id"] == str(key_id)), None)
                        if (
                            item.get("identity_mode") == mode
                            and _remote_matches(item, row, approval)
                            and self.remote._probe_key(
                                parsed,
                                item["api_key"],
                                transport,
                                simulate,
                                tenant_id,
                                _issue_scope(approval),
                            )
                            and self.storage._load_registry(source.path) == registry
                            and self.storage.verified_connection(ref, item, op)
                        ):
                            consistency = "CONSISTENT"
                        else:
                            key_status = "KEY_RECONCILIATION_REQUIRED"
                            reasons = [key_status]
            elif unknown:
                ready = (
                    len(named) == 1
                    and not named[0].get("revoked")
                    and import_secret(named[0])
                    and _remote_matches({"key_id": named[0]["id"]}, named[0], approval)
                )
                key_status = "WAIT_PROVISION_APPROVAL" if ready else "KEY_RECONCILIATION_REQUIRED"
                key_id = named[0]["id"] if ready else None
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
                consistency=consistency,
                reason_codes=reasons,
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
        *,
        expected_target=None,
        expected_permit=None,
        authorize=None,
        finalize=None,
        employee=None,
    ):
        try:
            if expected_permit is not None and getattr(expected_permit, "daily", False):
                permit = expected_permit
                permit.recheck()
            else:
                permit = self.policy.preflight(env_file, run_id, approval_file, simulate)
        except WorkspaceError as exc:
            return self.policy._result(None, run_id, exc.code, exc.http, exc.status, **exc.fields)
        if expected_permit is not None and expected_permit != permit:
            raise WorkspaceError("CONFIG_DRIFT")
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
            expected_username=employee.expected_username if employee else None,
        )
        if code not in (0, 3) or not body.get("space_verified"):
            return body, code
        tenant_id = body["tenant_id"]
        user_id = body["user_id"]
        if expected_target and (user_id, tenant_id) != expected_target:
            raise WorkspaceError("IDENTITY_CONFLICT")
        registry_file = self.storage.resolve_registry_source(registry_file).path
        if not registry_file:
            raise WorkspaceError("REGISTRY_REQUIRED")

        def recheck(connection_id=None):
            permit.recheck()
            if authorize:
                authorize(connection_id)

        try:
            with self.storage.target_lock(registry_file, tenant_id, user_id):
                recheck()
                return self._ensure_locked(
                    permit,
                    body,
                    tenant_id,
                    user_id,
                    registry_file,
                    transport,
                    simulate,
                    recheck,
                    finalize,
                    parse_email_input(payload),
                    employee,
                )
        except WorkspaceError as exc:
            body.update(code=exc.code, status=exc.status, key_status=exc.code)
            return body, exc.http

    def _ensure_locked(
        self,
        permit,
        body,
        tenant_id,
        user_id,
        registry_file,
        transport,
        simulate,
        recheck,
        finalize,
        email,
        employee,
    ):
        approval, parsed = permit.record, permit.parsed
        actions = approval["actions"]
        store = self.storage
        existing = store._load_op(registry_file, tenant_id, user_id, simulate=simulate)
        if existing:
            body["operation_id"] = existing["operation_id"]
            if existing["stage"] in ("PROVISION_UNKNOWN", "ISSUING"):
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1)
        registry = store._load_registry(registry_file)
        ref, item = _managed_entry(registry, tenant_id, user_id, include_candidate=True)
        entries = [
            v
            for v in registry.values()
            if isinstance(v, dict)
            and str(v.get("space_ref")) == tenant_id
            and not v.get("retired")
            and v.get("instance_id") == instance_id()
        ]
        if item:
            if (
                len(entries) != 1
                or item.get("instance_id") != instance_id()
                or item.get("base_url", "").rstrip("/") != parsed["normalized_base_url"]
                or not store.paired(item, existing)
            ):
                raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
            if employee:
                employee.inspect(ref, item, existing, recheck)
            if item.get("candidate") and not set(actions) & {"bind", "provision"}:
                raise WorkspaceError("WAIT_PROVISION_APPROVAL")
            return self._verify_and_bind(
                permit, body, registry_file, ref, item, transport, simulate, recheck, False, finalize
            )
        if employee:
            employee.before_issue()
        if (
            entries
            or existing
            or body.get("key_status") == "KEY_RECONCILIATION_REQUIRED"
            or store.target_exists(tenant_id)
        ):
            raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
        remote, mode, cross = self.remote.inspect_keys(parsed, transport, simulate, tenant_id)
        named = named_keys(remote, api_key_name(parsed))
        if named:
            if "provision" not in actions:
                raise WorkspaceError("WAIT_PROVISION_APPROVAL")
            if len(named) != 1 or named[0].get("revoked"):
                raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
            secret = import_secret(named[0])
            if not secret or not _remote_matches({"key_id": named[0]["id"]}, named[0], approval):
                raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
            return self._store_candidate(
                permit,
                body,
                registry_file,
                tenant_id,
                user_id,
                mode,
                named[0]["id"],
                secret,
                transport,
                simulate,
                recheck,
                finalize,
                imported=True,
                employee=employee,
            )
        if body.get("key_status") == "WAIT_OWNER" or not cross:
            raise WorkspaceError("WAIT_OWNER")
        if "provision" not in actions:
            raise WorkspaceError("WAIT_PROVISION_APPROVAL")
        kb_ids = _issue_scope(approval)
        recheck()
        op = uid()
        body.update(operation_id=op, stage="ISSUE")
        try:
            store._save_op(
                registry_file,
                tenant_id,
                user_id,
                dict(operation_id=op, stage="ISSUING"),
                simulate=simulate,
            )
        except Exception:
            raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1) from None
        try:
            code, data = self.remote.issue(
                parsed,
                transport,
                simulate,
                tenant_id,
                user_id,
                _capabilities(approval),
                kb_ids,
                before_post=recheck,
                email=email,
            )
        except WorkspaceError:
            # Only a definite error before POST releases the dispatch reservation.
            store._clear_op(registry_file, tenant_id, user_id, simulate=simulate)
            raise
        if code != "ISSUED":
            if code == "ADMIN_KEY_DENIED":
                store._clear_op(registry_file, tenant_id, user_id, simulate=simulate)
            else:
                store._save_op(
                    registry_file,
                    tenant_id,
                    user_id,
                    dict(operation_id=op, stage=code),
                    simulate=simulate,
                )
            raise WorkspaceError(code, status="FAIL", http=1)
        return self._store_candidate(
            permit,
            body,
            registry_file,
            tenant_id,
            user_id,
            mode,
            data["id"],
            data["token"],
            transport,
            simulate,
            recheck,
            finalize,
            operation_id=op,
            employee=employee,
        )

    def _store_candidate(
        self,
        permit,
        body,
        registry_file,
        tenant_id,
        user_id,
        mode,
        key_id,
        secret,
        transport,
        simulate,
        recheck,
        finalize,
        *,
        operation_id=None,
        imported=False,
        employee=None,
    ):
        store = self.storage
        parsed = permit.parsed
        op = operation_id or uid()
        body.update(operation_id=op, stage="IMPORT" if imported else "ISSUE")
        if imported:
            try:
                store._save_op(
                    registry_file,
                    tenant_id,
                    user_id,
                    dict(operation_id=op, stage="ISSUING"),
                    simulate=simulate,
                )
            except Exception:
                raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1) from None
        ref = f"cand-{op}"
        item = dict(
            instance_id=instance_id(),
            space_ref=tenant_id,
            identity_mode=mode,
            base_url=parsed["normalized_base_url"],
            api_key=secret,
            secret_version=1,
            verified_write_ids=[],
            url_hosts=[],
            fetch_policy_verified=False,
            purpose=PURPOSE,
            user_id=user_id,
            key_id=str(key_id),
            candidate=True,
        )
        try:
            store._merge_registry(registry_file, {ref: item})
            store._save_op(
                registry_file,
                tenant_id,
                user_id,
                dict(
                    operation_id=op,
                    stage="KEY_STORED",
                    key_id=item["key_id"],
                    candidate_ref=ref,
                    remote_ref=store.issuance_tag(item) if store._db_available() else None,
                ),
                simulate=simulate,
            )
        except Exception:
            raise WorkspaceError("PROVISION_UNKNOWN", status="FAIL", http=1) from None
        if employee:
            employee.remote_key(item)
        return self._verify_and_bind(
            permit, body, registry_file, ref, item, transport, simulate, recheck, True, finalize
        )

    def _verify_and_bind(
        self, permit, body, path, ref, item, transport, simulate, recheck, fresh, finalize
    ):
        approval, parsed = permit.record, permit.parsed
        tenant = item["space_ref"]
        recheck()
        body.update(stage="CHECK_KEY", key_id=item["key_id"])
        remote, mode, _ = self.remote.inspect_keys(parsed, transport, simulate, tenant)
        row = next((r for r in remote if r["id"] == item["key_id"]), None)
        if mode != item.get("identity_mode") or not _remote_matches(item, row, approval):
            raise WorkspaceError("KEY_RECONCILIATION_REQUIRED")
        recheck()
        body["stage"] = "PROBE"
        if not self.remote._probe_key(
            parsed, item["api_key"], transport, simulate, tenant, _issue_scope(approval)
        ):
            body.update(
                code="WAIT_SECRET_BINDING",
                status="FAIL",
                key_status="KEY_STORED",
                connection_ref=None,
            )
            return body, 1
        recheck()
        state = "KEY_STORED" if fresh else "KEY_REUSED"
        body.update(code=state, status="PASS", key_status=state, connection_ref=None)
        if "bind" not in approval["actions"]:
            return body, 0
        body["stage"] = "BIND"
        if item.get("candidate"):
            if self.storage.has_connection(tenant):
                raise WorkspaceError("BINDING_CONFLICT")
            recheck()
            active = dict(item)
            del active["candidate"]
            proof = (
                f"proof-{tenant}"
                if instance_id() == "primary"
                else "proof-" + self.storage.mac("proof", [instance_id(), tenant])[:40]
            )
            self.storage._merge_registry(
                path, {proof: active}, deletes=(ref,), previous_entry=(ref, item)
            )
            ref, item = proof, active
        return self.bind_connection(
            body,
            approval,
            path,
            ref,
            tenant,
            transport,
            simulate,
            paired_item=item,
            recheck=recheck,
            operation_id=body["operation_id"],
            finalize=finalize,
        )
