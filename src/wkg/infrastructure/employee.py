"""Durable employee workflow on the existing account and command journals."""

import hmac
import os
from pathlib import Path

from wkg.application.employees import deliver
from wkg.domain.common import Error, check, now
from wkg.domain.employee import profile
from wkg.domain.grants import expiry
from wkg.domain.models import plan
from wkg.domain.workspace import (
    WorkspaceError,
    _remote_matches,
    api_key_name,
    instance_id,
    named_keys,
)

from . import admin_auth, identity, models
from .database import assert_private, db, live, lock, mac, one
from .enrollment import record
from .instances import same_runtime
from .registry import bound

CONFLICT = "KEY_RECONCILIATION_REQUIRED"


def enroll(manager, actor, email, op, data):
    rt = manager.runtime("employee.onboard")
    check(rt.registry, "REGISTRY_REQUIRED")
    flow = Employee(manager, actor, email, op, rt, data)
    result, rc = manager.onboard(manager.workspace, actor, email, op, rt, employee=flow)
    if rc:
        raise Error(result["code"])
    return result


def provider_key(p, data):
    if "model_key_file" in p:
        check("model_api_key" not in data, "INVALID_INPUT")
        path = Path(p["model_key_file"])
        check(path.is_absolute() and not path.is_symlink() and path.is_file(), "MODEL_KEY_REQUIRED")
        assert_private(path)
        check(path.stat().st_size <= 4098, "INVALID_CREDENTIAL")
        value = path.read_text(encoding="ascii").rstrip("\r\n")
    elif "model_api_key" in data:
        value = data["model_api_key"]
    else:
        return None
    check(
        isinstance(value, str)
        and 0 < len(value) <= 4096
        and value.isascii()
        and all(32 < ord(c) < 127 for c in value),
        "INVALID_CREDENTIAL",
    )
    return value


class Employee:
    facade = False
    expected_username = None

    def __init__(self, manager, actor, email, op, rt, data):
        self.manager, self.actor, self.email, self.op = manager, actor, email, op
        self.rt, self.data = rt, data
        self.ws = manager.workspace
        self.step = "PRECHECK"

    def prepare(self, permit, target, meta):
        self.permit, self.meta = permit, meta
        check(permit.parsed == self.rt.parsed, "CONFIG_DRIFT")
        self.p = profile(self.actor, target, permit.record)
        self.secret = provider_key(self.p, self.data)
        self.template = self.manager.models.store.template(self.rt.path)
        dim = self.template.get("MODEL_EMBEDDING_DIMENSION", "")
        check(dim.isascii() and dim.isdigit() and len(dim) <= 5, "EMBEDDING_DIMENSION_REQUIRED")
        self.specs, _ = plan(self.template, int(dim))
        self.fingerprint = mac(
            "employee-profile",
            [
                self.p,
                target,
                self.template,
                api_key_name(permit.parsed),
                permit.record["issue_scope"],
            ],
        )

    def child(self, action):
        return "emp-" + mac("employee-step", [self.actor.name, self.fingerprint, action])[:40]

    def start(self, c, previous):
        p = self.p
        self.guard()
        tag = mac("provider", self.secret) if self.secret else None
        if previous:
            old = previous.get("provider")
            check(old and (not tag or tag == old), "IDEMPOTENCY_CONFLICT")
            tag = old
        check(tag, "MODEL_KEY_REQUIRED")
        self.meta["provider"] = tag
        self.check_subject(c)
        # Never overwrite a historical grant or change a previously issued token.
        for action, table, obj in (
            ("grant.publish", "grants", p["grant_id"]),
            ("key.issue", "business_keys", p["key_id"]),
        ):
            if one(c, f"SELECT 1 FROM {table} WHERE id=%s", obj):
                check(
                    one(c, "SELECT 1 FROM commands WHERE op=%s", self.child(action)),
                    "RESOURCE_CONFLICT",
                )

    def guard(self):
        self.permit.recheck()
        rt = self.rt
        current = admin_auth.refresh(self.actor)
        check(current.policy == self.actor.policy, "SCOPE_DENIED")
        check(
            same_runtime(rt) and self.manager.models.store.template(rt.path) == self.template,
            "CONFIG_DRIFT",
        )
        if "model_key_file" in self.p:
            check(provider_key(self.p, self.data) == self.secret, "CONFIG_DRIFT")
        expiry(self.p["expires_at"])

    def identify(self, user, tenant):
        self.user, self.tenant = user, tenant
        self.step = "CHECK_KEY"
        self.guard()
        with db() as c:
            live(c)
            check(
                not one(
                    c,
                    """SELECT 1 FROM model_rollouts WHERE credential_tag=%s
                AND (instance_id,space_ref)<>(%s,%s)""",
                    self.meta["provider"],
                    instance_id(),
                    tenant,
                ),
                "CREDENTIAL_REUSED",
            )
            row = models.latest(c, instance_id(), tenant)
            if row:
                check(
                    row["user_id"] == user
                    and row["subject_id"] == self.p["subject_id"]
                    and row["revision"] == self.p["revision"]
                    and row["credential_tag"] == self.meta["provider"],
                    "MODEL_CONFLICT",
                )
            else:
                check(self.p["revision"] == 1, "VERSION_CONFLICT")
                check(self.secret, "MODEL_KEY_REQUIRED")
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

    def checkpoint(self, code):
        record(
            self.actor,
            self.op,
            self.meta,
            "PENDING",
            {
                "operation_id": self.op,
                "user_id": self.user,
                "tenant_id": self.tenant,
                "code": code,
                "complete": False,
                "stage": self.step,
            },
        )

    def before_issue(self):
        check("upgrade_key_id" not in self.p and not self.meta.get("connection"), CONFLICT)
        pinned = os.environ.get("WKG_CONNECTION_ID") if instance_id() == "primary" else None
        if pinned:
            with db() as c:
                check(not one(c, "SELECT 1 FROM connections WHERE id=%s", pinned), "BINDING_CONFLICT")

    def remote_key(self, item):
        rows, mode, cross = self.ws.remote.inspect_keys(
            self.rt.parsed, self.rt.transport, False, self.tenant
        )
        matches = named_keys(rows, item.get("managed_name") or api_key_name(self.rt.parsed))
        check(len(matches) == 1 and mode == item["identity_mode"] == "tenant" and cross, CONFLICT)
        row = matches[0]
        check(row["id"] == item["key_id"] == self.p.get("upgrade_key_id", item["key_id"]), CONFLICT)
        if "api_key" in row:
            check(hmac.compare_digest(row["api_key"].encode(), item["api_key"].encode()), CONFLICT)
        if "upgrade_expiry" in self.meta:
            check(row["expires_at"] == self.meta["upgrade_expiry"], CONFLICT)
        return row

    def inspect(self, ref, item, existing, recheck):
        # Under the workspace target lock. No import, replacement or rename on scope drift.
        row = self.remote_key(item)
        approved = self.permit.record
        if _remote_matches(item, row, approved):
            return
        check(_remote_matches(item, row, {**approved, "allow_ingest": False}), CONFLICT)
        check("upgrade_expiry" not in self.meta, "KEY_UPGRADE_UNKNOWN")
        check(
            self.p.get("upgrade_key_id") == row["id"] and "key.upgrade" in approved["actions"],
            "WAIT_KEY_UPGRADE_APPROVAL",
        )
        self.actor.require("actions", "key.upgrade")
        check(
            not item.get("candidate") and self.ws.storage.verified_connection(ref, item, existing),
            CONFLICT,
        )
        cid = existing["connection_id"]
        with db() as c:
            live(c)
            lock(c, "management")
            check(
                not one(
                    c, "SELECT 1 FROM grants WHERE connection_id=%s AND enabled AND allow_write", cid
                ),
                "GRANT_CONFLICT",
            )

            def journal(expiration):
                self.guard()
                recheck(cid)
                check(
                    self.ws.storage.verified_connection(ref, item, existing)
                    and self.ws.storage._load_registry(self.rt.registry).get(ref) == item,
                    CONFLICT,
                )
                self.meta["upgrade_expiry"] = expiration
                self.checkpoint("IN_PROGRESS")
                self.guard()

            self.ws.remote.upgrade(
                self.rt, self.email, self.user, self.tenant, item, approved, journal
            )
        check(_remote_matches(item, self.remote_key(item), approved), "KEY_UPGRADE_UNKNOWN")

    def check_subject(self, c):
        p = self.p
        rows = c.execute(
            """SELECT * FROM subjects WHERE id=%s OR
               (kind='person' AND source=%s AND external_id=%s)""",
            (p["subject_id"], p["source"], p["employee_ref"]),
        ).fetchall()
        if not rows:
            return None
        row = rows[0]
        check(
            len(rows) == 1
            and row["id"] == p["subject_id"]
            and row["source"] == p["source"]
            and row["kind"] == "person"
            and row["external_id"] == p["employee_ref"],
            "IDENTITY_CONFLICT",
        )
        if not row["enabled"]:
            check(
                row["version"] == 1
                and one(c, "SELECT 1 FROM commands WHERE op=%s", self.child("subject.sync")),
                "ACCESS_DENIED",
            )
        return row

    def command(self, action, obj, ver, **body):
        self.guard()
        return self.manager.run(
            self.actor, action, dict(body, op_id=self.child(action), id=obj, expected_version=ver)
        )

    def subject(self):
        p = self.p
        with db() as c:
            row = self.check_subject(c)
        if not row:
            self.command(
                "subject.sync",
                p["subject_id"],
                0,
                source=p["source"],
                kind="person",
                external_id=p["employee_ref"],
            )
        if not row or not row["enabled"]:
            self.command("subject.enable", p["subject_id"], 1)

    def check_binding(self):
        cid = self.meta["connection"]
        self.actor.require("connections", cid)
        with db() as c:
            conn = one(c, "SELECT * FROM connections WHERE id=%s", cid)
            check(
                conn
                and conn["enabled"]
                and conn["version"] == self.meta["version"]
                and conn["space_ref"] == self.tenant
                and conn["instance_id"] == instance_id(),
                "BINDING_CONFLICT",
            )
            item = bound({**conn, "subject_id": self.p["subject_id"]})
        check(
            item.get("user_id") == self.user
            and _remote_matches(item, self.remote_key(item), self.permit.record),
            CONFLICT,
        )
        return conn

    def validate_access(self, kb, issued=False):
        self.guard()
        conn = self.check_binding()
        p = self.p
        actual = self.manager.commands.probe({**conn, "subject_id": p["subject_id"]}, False, True)
        check(kb in actual and actual[kb]["writable"], "TARGET_INVALID")
        with db() as c:
            live(c)
            lock(c, "management")
            sub = self.check_subject(c)
            check(sub and sub["enabled"], "ACCESS_DENIED")
            grant = one(c, "SELECT * FROM grants WHERE id=%s", p["grant_id"])
            check(
                grant
                and grant["version"] == 1
                and grant["enabled"]
                and grant["allow_write"]
                and not grant["allow_shared_read"]
                and grant["allowed"] == [kb]
                and grant["subject_id"] == sub["id"]
                and grant["connection_id"] == conn["id"]
                and grant["default_kb"] == kb
                and grant["expires"] == expiry(p["expires_at"]),
                "GRANT_CONFLICT",
            )
            if issued:
                key = one(c, "SELECT * FROM business_keys WHERE id=%s", p["key_id"])
                check(
                    key
                    and key["state"] in ("active", "pending")
                    and not key["read_only"]
                    and key["app"] == p["app_instance"]
                    and key["recipient"] == p["recipient_ref"]
                    and key["grant_id"] == grant["id"]
                    and key["limits"] == [kb]
                    and key["expires"] == grant["expires"]
                    and key["expires"] > now(),
                    "DELIVERY_UNKNOWN",
                )
                if key["state"] == "active":
                    check(key["version"] == 2, "DELIVERY_UNKNOWN")
                    identity.resolve(c, kid=key["id"], locked=True)
            model = models.latest(c, instance_id(), self.tenant)
            check(
                model
                and model["state"] == "CONFIGURED"
                and model["subject_id"] == sub["id"]
                and model["user_id"] == self.user
                and model["revision"] == p["revision"]
                and model["credential_tag"] == self.meta["provider"],
                "MODEL_CONFLICT",
            )
            if issued:
                check(key["state"] != "pending" or key["version"] == 1, "DELIVERY_UNKNOWN")
                return key["state"] == "active", key["version"]

    def finish(self):
        try:
            self.guard()
            self.check_binding()
            output, secret = deliver(self)
            complete = output["complete"]
            record(
                self.actor,
                self.op,
                self.meta,
                "DONE" if complete else "PENDING",
                {
                    **output,
                    "stage": "CONFIRMED" if complete else "DELIVERY",
                    "user_id": self.user,
                    "tenant_id": self.tenant,
                },
            )
            if secret and not complete:
                output["business_key"] = secret
            return output
        except (Error, WorkspaceError) as exc:
            self.checkpoint(exc.code)
            raise Error(exc.code) from None
