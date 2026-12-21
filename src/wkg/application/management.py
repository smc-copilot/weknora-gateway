"""Typed action dispatch. Callers cannot select a backend, raw token or proof file."""

from dataclasses import dataclass
from functools import partial

from wkg.domain.common import Error, check, ident
from wkg.domain.grants import FIELDS, binding, fields
from wkg.domain.workspace import INSTANCE, WorkspaceError, parse_email_input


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
    billing: object
    onboard: object

    def run(self, actor, action, data):
        actor.require("actions", action)
        try:
            return self._run(actor, action, data)
        except WorkspaceError as e:
            raise Error(e.code) from None

    def _run(self, actor, action, data):
        if action == "billing.confirm":
            binding(data)
            actor.require("accounts", data["billing_ref"])
            actor.require("subjects", data["subject_id"])
            actor.require("connections", data["connection_id"])
            return self.billing.confirm(actor.name, data, instance=INSTANCE)
        if action == "billing.usage":
            return self.resources.usage(actor, data)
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
        if action in ("model.configure", "model.status"):
            write = action == "model.configure"
            if write:
                fields(
                    data,
                    "email api_key op_id revision billing_ref allocation_ref subject_id",
                    "embedding_dimension",
                )
                for key in ("op_id", "subject_id", "billing_ref", "allocation_ref"):
                    ident(data[key])
                    check(data[key] != data["api_key"])
                check(type(data["revision"]) is int and 0 < data["revision"] < 2**63)
                check(
                    isinstance(data["api_key"], str) and data["api_key"].strip(), "MODEL_KEY_REQUIRED"
                )
                actor.require("accounts", data["billing_ref"])
                actor.require("subjects", data["subject_id"])
            else:
                fields(data, "email")
            email = parse_email_input({"email": data["email"]})
            actor.require("emails", email)
            rt = self.runtime("model.configure" if write else "read")
            with self.remote.models(rt, email) as (target, client):
                if not write:
                    result = self.models.status(actor.name, target, client)
                    actor.require("accounts", result["billing_ref"])
                    actor.require("subjects", result["subject_id"])
                    return result
                return self.models.configure(
                    actor.name, target, data, self.models.store.template(rt.path), client
                )
        return self.change_resource(actor, action, data)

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
