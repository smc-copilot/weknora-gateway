"""Typed action dispatch. Callers cannot select a backend, raw token or proof file."""

from dataclasses import dataclass
from functools import partial

from wkg.domain.common import Error, check, ident
from wkg.domain.grants import FIELDS, fields
from wkg.domain.workspace import WorkspaceError, parse_email_input


@dataclass(frozen=True)
class Management:
    authenticate: object
    record: object
    runtime: object
    resources: object
    workspace: object
    models: object
    remote: object
    commands: object
    onboard: object
    employee: object
    operations: object

    def run(self, actor, action, data):
        actor.require("actions", action)
        try:
            from wkg.domain.workspace import selected

            with selected(actor):
                if action.startswith("instance."):
                    return self.operations.instances.operate(self, actor, action, data)
                if action not in (
                    "ops.metrics",
                    "ops.events",
                    "resource.status",
                    "subject.disable",
                    "key.revoke",
                    "connection.freeze",
                    "grant.revoke",
                ):
                    self.operations.instances.ensure()
                return self._run(actor, action, data)
        except WorkspaceError as e:
            raise Error(e.code) from None

    def _run(self, actor, action, data):
        o = self.operations
        if action in ("employee.ensure", "employee.models"):
            return o.facade.run(self, actor, action, data)
        if action == "employee.sync":
            return o.directory.sync(self, actor, data)
        if action == "grant.draft":
            return o.governance.stage(self, actor, data)
        if action == "grant.publish_draft":
            return o.governance.publish(self, actor, data)
        if action == "connection.inspect":
            return o.governance.inspect(self, actor, data)
        if action == "ops.metrics":
            return o.observability.metrics(actor, data)
        if action == "ops.events":
            return o.observability.events(actor, data)
        if action.startswith("space_key."):
            return o.rotation.operate(self, actor, action, data)
        if action == "resource.status":
            fields(data, "kind id")
            return self.resources.status(actor, data)
        if action == "grant.preview":
            self.runtime("read")
            return self.resources.preview(actor, data, self.commands.probe)
        if action in FIELDS:
            check("action" not in data and "proof_ref" not in data)
            if action in ("grant.publish", "connection.resume", "key.issue", "key.rotate"):
                self.runtime("read")
            return self.commands.apply(
                {**data, "action": action}, actor.name, guard=partial(self.resources.guard, actor)
            )
        if action == "employee.onboard":
            op = ident(data.pop("_idempotency_key", None))
            fields(data, "email", "model_api_key")
            email = parse_email_input({"email": data["email"]})
            actor.require("emails", email)
            return self.employee(self, o.directory.trusted(actor, email), email, op, data)
        if action == "workspace.onboard":
            op = data.pop("_idempotency_key", None)
            email = parse_email_input(data)
            actor.require("emails", email)
            actor.require("actions", "workspace.ensure")
            rt = self.runtime("read")
            check(rt.registry, "REGISTRY_REQUIRED")
            result, code = self.onboard(self.workspace, actor, email, op, rt)
            if code and result.get("status") == "PASS":
                result["status"] = "BLOCKED"
            return result
        if action in ("workspace.ensure", "workspace.resolve"):
            email = parse_email_input(data)
            actor.require("emails", email)
            rt = self.runtime("read")
            work = self.workspace.resolve_workspace
            if action == "workspace.ensure":
                check(rt.registry, "REGISTRY_REQUIRED")
                work = partial(
                    self.workspace.ensure_workspace_key,
                    authorize=partial(self.resources.authorize_ensure, actor, email),
                )
            result, code = work(
                rt.path,
                {"email": email},
                rt.run,
                rt.approval_path,
                registry_file=rt.registry,
                transport=rt.transport,
            )
            if result.get("code") == "SCOPE_DENIED":
                raise Error("SCOPE_DENIED")
            if code and result["status"] == "PASS":
                result["status"] = "BLOCKED"
            return result
        if action in ("model.configure", "model.refresh", "model.status"):
            write = action in ("model.configure", "model.refresh")
            if action == "model.configure":
                fields(
                    data,
                    "email api_key op_id revision subject_id",
                    "embedding_dimension",
                )
                for key in ("op_id", "subject_id"):
                    ident(data[key])
                    check(data[key] != data["api_key"])
                check(type(data["revision"]) is int and 0 < data["revision"] < 2**63)
                check(
                    isinstance(data["api_key"], str) and data["api_key"].strip(), "MODEL_KEY_REQUIRED"
                )
                actor.require("subjects", data["subject_id"])
            elif action == "model.refresh":
                fields(data, "email op_id")
                ident(data["op_id"])
            else:
                fields(data, "email")
            email = parse_email_input({"email": data["email"]})
            actor.require("emails", email)
            rt = self.runtime("model.configure" if write else "read")
            with self.remote.models(rt, email) as (target, client):
                if action == "model.status":
                    return self.models.status(actor.name, target, client, authorize=actor.require)
                template = self.models.store.template(rt.path)
                if action == "model.refresh":
                    data = self._refresh_body(actor, email, target, data)

                    def guard_refresh():
                        self.operations.directory.check_refresh(self, actor, rt, data, template)

                    client.before_write = guard_refresh
                return (
                    self.models.configure(actor.name, target, data, template, client)
                    if action == "model.configure"
                    else self.models.refresh(actor.name, target, data, template, client)
                )
        return self.change_resource(actor, action, data)

    def _refresh_body(self, actor, email, target, data):
        current = self.models.store.current(*target[:2])
        check(current and current["user_id"] == target[2], "NOT_FOUND")
        actor.require("subjects", current["subject_id"])
        secret = self.operations.directory.refresh_secret(actor, email, current["subject_id"])
        return dict(
            email=email,
            op_id=data["op_id"],
            subject_id=current["subject_id"],
            api_key=secret,
        )

    def change_resource(self, actor, action, d):
        required = {
            "user.create": "username email",
            "space.create": "name",
            "member.add": "tenant_id user_id email role",
            "member.role": "tenant_id user_id role expected_role",
            "member.remove": "tenant_id user_id expected_role",
        }
        check(action in required, "SCOPE_DENIED")
        fields(d, "op_id " + required[action])
        ident(d["op_id"])
        if "email" in d:
            normalized = parse_email_input({"email": d["email"]})
            actor.require("emails", normalized)
            d = {**d, "email": normalized}
        if "name" in d or "username" in d:
            value = d.get("name", d.get("username"))
            check(
                isinstance(value, str) and value.strip() and value.isprintable() and len(value) <= 128
            )
        if action.startswith("member."):
            tenant = ident(d["tenant_id"])
            check(tenant.isdigit() and 0 < int(tenant) < 2**64 and str(int(tenant)) == tenant)
            actor.require("independent_spaces", tenant)
            actor.require("users", ident(d["user_id"]))
            if "role" in d:
                check(d["role"] in ("viewer", "contributor", "admin", "owner"))
        if action == "user.create":
            return self.resources.create_account(actor, d, self.runtime, self.remote)
        rt = self.runtime(action)
        prior = self.resources.reserve(actor, action, d)
        if prior:
            return prior
        result = self.remote.change(rt, action, d)
        result["op_id"] = d["op_id"]
        self.resources.finish(actor, action, d, result)
        return result
