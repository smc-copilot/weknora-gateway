"""The two employee actions share one durable account journal, never a cached secret response."""

from wkg.application.employees import configure_personal
from wkg.domain.common import Error, check, ident
from wkg.domain.grants import expiry, fields
from wkg.domain.models import plan
from wkg.domain.workspace import _issue_scope, api_key_name, instance_id, parse_email_input

from . import admin_auth, control, directory, models
from .database import db, live, mac, one
from .employee import Employee, provider_key
from .enrollment import email_tag, record
from .instances import same_runtime
from .personal_keys import custody


def run(manager, actor, action, data):
    configure = action == "employee.models"
    fields(data, "employee_no email" + (" model_api_key" if configure else ""))
    number = ident(data["employee_no"])
    check(2 <= len(number) <= 50)
    email = parse_email_input({"email": data["email"]})
    check(email == data["email"])
    actor.require("emails", email)
    secret = provider_key({}, data) if configure else None
    check(not configure or secret not in (number, email), "INVALID_CREDENTIAL")
    rt = manager.runtime("employee.onboard")
    check(rt.registry, "REGISTRY_REQUIRED")
    op = "personal-" + mac("personal-op", [instance_id(), number, email])[:40]
    flow = Personal(manager, actor, email, op, rt, {})
    flow.expected_username = number
    flow.action, flow.secret = action, secret
    result, rc = manager.onboard(manager.workspace, actor, email, op, rt, employee=flow)
    if rc:
        raise Error(result["code"])
    return result


class Personal(Employee):
    facade = True
    created = False

    def aliases(self):
        return (
            control.ref("employee-email", instance_id(), self.email.casefold()),
            control.ref("employee-number", instance_id(), self.expected_username.casefold()),
        )

    def target(self, ref):
        # A trusted legacy mapping can choose the existing identifiers, never a different user.
        scoped = directory.by_tag(self.actor, email_tag(self.email), facade=True)
        number = self.expected_username
        matches = [
            t
            for t in scoped.policy.get("onboarding_targets", [])
            if isinstance(t, dict)
            and (
                str(t.get("email")).casefold() == self.email.casefold()
                or str(t.get("username")).casefold() == number.casefold()
                or t.get("employee_ref") == number
            )
        ]
        self.p = None
        if matches:
            t = admin_auth.onboarding_target(scoped, self.email, ref)
            check(len(matches) == 1 and t and t["username"] == number, "IDENTITY_CONFLICT")
            profiles = [
                p
                for p in scoped.policy.get("employee_profiles", [])
                if p.get("employee_ref") == t["employee_ref"]
            ]
            check(len(profiles) <= 1, "EMPLOYEE_PROFILE_CONFLICT")
            if profiles:
                self.p = {
                    k: v
                    for k, v in profiles[0].items()
                    if k not in ("model_key_file", "revision", "upgrade_key_id")
                }
            return t
        return dict(
            username=number,
            email=self.email,
            employee_ref=number,
            create_if_missing=True,
            target_ref=ref,
        )

    def prepare(self, permit, target, meta):
        self.permit, self.meta = permit, meta
        check(permit.parsed == self.rt.parsed, "CONFIG_DRIFT")
        actions = set(permit.record["actions"])
        check(
            "employee.onboard" in actions and permit.record.get("allow_ingest") is True,
            "WAIT_WRITE_APPROVAL",
        )
        settings = self.actor.policy.get("employee_defaults", {})
        fields(settings, "", "source app_instance recipient_ref kb_name expires_at target_ref")
        check(
            settings.get("target_ref", target["target_ref"]) == target["target_ref"], "SCOPE_DENIED"
        )
        if self.p is None:
            suffix = mac("personal-id", [instance_id(), self.expected_username])[:32]
            self.p = dict(
                employee_ref=target["employee_ref"],
                source=settings.get("source", "hr"),
                subject_id="person-" + suffix,
                grant_id="grant-" + suffix,
                key_id="key-" + suffix,
                app_instance=settings.get("app_instance", "personal"),
                recipient_ref=settings.get("recipient_ref", self.actor.name),
                expires_at=settings.get("expires_at", "2099-12-31T00:00:00Z"),
                kb_name=settings.get("kb_name", "个人文档"),
            )
        p = self.p
        for key in ("subject_id", "grant_id", "key_id", "employee_ref"):
            ident(p[key])
        for scope, field in (
            ("subjects", "subject_id"),
            ("apps", "app_instance"),
            ("recipients", "recipient_ref"),
            ("sources", "source"),
        ):
            self.actor.require(scope, ident(p[field]))
        check(expiry(p["expires_at"]), "EXPIRED")
        allowed = _issue_scope(permit.record)
        if "kb_id" in p:
            check(not allowed or ident(p["kb_id"]) in allowed, "TARGET_INVALID")
        else:
            name = p.get("kb_name")
            check(
                isinstance(name, str)
                and name.strip() == name
                and name.isprintable()
                and 0 < len(name) <= 128
                and not allowed,
                "TARGET_INVALID",
            )
        self.template = None
        if self.action == "employee.models":
            check("model.configure" in actions, "WAIT_WRITE_APPROVAL")
            self.template = models.template(self.rt.path)
            dim = self.template.get("MODEL_EMBEDDING_DIMENSION", "")
            check(dim.isascii() and dim.isdigit() and len(dim) <= 5, "EMBEDDING_DIMENSION_REQUIRED")
            plan(self.template, int(dim))
        # Tokens and template versions may change independently of the employee identity.
        self.fingerprint = mac(
            "personal-profile", [instance_id(), target, p, api_key_name(permit.parsed)]
        )

    def guard(self):
        self.permit.recheck()
        current = admin_auth.refresh(self.actor)
        check(current.policy == self.actor.policy, "SCOPE_DENIED")
        current.require("actions", self.action)
        check(same_runtime(self.rt), "CONFIG_DRIFT")
        if self.template is not None:
            check(models.template(self.rt.path) == self.template, "CONFIG_DRIFT")
        expiry(self.p["expires_at"])

    def _pair(self, c, save=False):
        refs = self.aliases()
        pair = dict(
            email=self.meta["email"],
            number=mac("number", self.expected_username),
            owner=self.actor.name,
            profile=self.fingerprint,
        )
        existing = [control.read(c, ref) for ref in refs]
        if any(existing):
            for found in filter(None, existing):
                check(
                    found["email"] == pair["email"] and found["number"] == pair["number"],
                    "IDENTITY_CONFLICT",
                )
            check(all(existing) and existing[0] == existing[1], "CONTROL_CONFLICT")
            check(existing[0]["owner"] == self.actor.name, "SCOPE_DENIED")
            check(existing[0] == pair, "IDENTITY_CONFLICT")
        elif save:
            for ref in refs:
                control.put(c, ref, self.actor.name, pair)

    def start(self, c, previous):
        self.guard()
        self._pair(c)
        self.check_subject(c)
        person = control.read(c, control.ref("person", instance_id(), self.meta["employee"]))
        check(
            not person
            or person["key"] == control.ref("directory", instance_id(), self.meta["email"]),
            "IDENTITY_CONFLICT",
        )
        old = c.execute(
            """SELECT actor,result FROM resource_operations
            WHERE result->'_control'->>'instance'=%s AND result->'_control'->>'action'='employee.onboard'
            AND (result->'_control'->>'email'=%s OR result->'_control'->>'employee'=%s)
            AND result->>'user_id' IS NOT NULL""",
            (instance_id(), self.meta["email"], self.meta["employee"]),
        ).fetchall()
        self.legacy_ready = False
        for row in old:
            r = row["result"]
            check(row["actor"] == self.actor.name, "SCOPE_DENIED")
            check(
                all(r["_control"].get(k) == self.meta[k] for k in ("email", "employee")),
                "IDENTITY_CONFLICT",
            )
            if r.get("key_id"):
                check(
                    r["key_id"] == self.p["key_id"] and r["subject_id"] == self.p["subject_id"],
                    "RECONCILE_REQUIRED",
                )
                self.legacy_ready = True
        if self.secret:
            if (
                not self.legacy_ready
                and "kb_id" not in self.p
                and not (previous and previous.get("kb"))
            ):
                check("kb.create" in self.permit.record["actions"], "WAIT_KB_APPROVAL")
            check(
                not one(
                    c,
                    """SELECT 1 FROM model_rollouts WHERE credential_tag=%s
                      AND (instance_id,subject_id)<>(%s,%s)""",
                    models.provider_tag(self.secret),
                    instance_id(),
                    self.p["subject_id"],
                ),
                "CREDENTIAL_REUSED",
            )

    def before_issue(self):
        check(not self.legacy_ready, "RECONCILE_REQUIRED")
        super().before_issue()

    def identify(self, user, tenant):
        self.user, self.tenant = user, tenant
        self.guard()
        with db() as c:
            live(c)
            check(
                not one(
                    c,
                    """SELECT 1 FROM grants g JOIN connections t ON g.connection_id=t.id
                 WHERE t.instance_id=%s AND (t.space_ref=%s)<>(g.subject_id=%s)""",
                    instance_id(),
                    tenant,
                    self.p["subject_id"],
                ),
                "BINDING_CONFLICT",
            )
            current = models.latest(c, instance_id(), tenant)
            check(
                not current
                or (current["user_id"] == user and current["subject_id"] == self.p["subject_id"]),
                "BINDING_CONFLICT",
            )
            self._pair(c, save=True)

    def finish(self):
        self.step = "DELIVERY"
        self.guard()
        self.check_binding()
        value = custody(self)
        self.meta["user_ready"] = True
        result = dict(complete=True, employee_no=self.expected_username, email=self.email)
        if self.action == "employee.ensure":
            result.update(code="USER_READY", created=self.created, business_key=value)
        else:
            self.meta["models_confirmed_revision"] = configure_personal(self, value, custody)
            result.update(code="MODELS_READY", confirmed_defaults=4, library_ready=True)
        self.guard()
        record(
            self.actor,
            self.op,
            self.meta,
            "DONE",
            dict(
                user_id=self.user,
                tenant_id=self.tenant,
                code=result["code"],
                stage="CONFIRMED",
                complete=True,
            ),
        )
        return result
