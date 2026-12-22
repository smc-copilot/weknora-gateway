"""Durable model rollout. Each step is recoverable without persisting a provider key."""

from wkg.application.ports import ModelClient
from wkg.domain.common import Error, check, ident
from wkg.domain.models import SLOTS, allowed_override, configured, matches, owned, plan


def projection(row):
    progress = row["progress"]
    return dict(
        code=row["state"],
        complete=row["state"] == "CONFIGURED",
        revision=row["revision"],
        operation_id=row["operation_id"],
        subject_id=row["subject_id"],
        model_ids=progress["ids"],
        confirmed_defaults=4 if row["state"] == "CONFIGURED" else 0,
        pending_create=progress.get("pending"),
    )


def verify(row, client: ModelClient):
    p = row["progress"]
    check(
        set(p["ids"]) in (set(SLOTS), set(SLOTS) - {"vision"})
        and set(p["specs"]) == set(p["ids"])
        and len(set(p["ids"].values())) == len(p["ids"])
        and p["defaults"]
        == {slot: p["ids"][role if role in p["ids"] else "chat"] for role, slot in SLOTS.items()},
        "MODEL_DRIFT",
    )
    for role, model_id in p["ids"].items():
        actual = client.get(model_id)
        spec = p["specs"][role]
        owned(actual, row["space_ref"], p["markers"][role], model_id, spec["type"])
        check(
            matches(actual, spec)
            and configured(actual)
            and actual.get("updated_at") == p["snapshots"].get(role),
            "MODEL_DRIFT",
        )
    current = client.defaults()
    check(
        len(p["defaults"]) == 4 and all(current.get(k) == v for k, v in p["defaults"].items()),
        "MODEL_DRIFT",
    )


class ModelService:
    def __init__(self, store):
        self.store = store

    def status(self, actor, target, client, *, authorize=None):
        with self.store.exclusive(*target[:2]):
            row = self.store.current(*target[:2])
            check(row and row["user_id"] == target[2], "NOT_FOUND")
            if authorize:
                authorize("subjects", row["subject_id"])
            if row["state"] == "CONFIGURED":
                self._verify(actor, row, client)
            return projection(row)

    def _verify(self, actor, row, client):
        try:
            verify(row, client)
        except Error as exc:
            if exc.code == "MODEL_DRIFT" and row["state"] == "CONFIGURED":
                self.store.save(actor, row, "DRIFT")
            raise

    def configure(self, actor, target, body, template, client: ModelClient):
        secret = body["api_key"]
        check(
            isinstance(secret, str)
            and 1 <= len(secret) <= 4096
            and secret.isascii()
            and all(32 < ord(ch) < 127 for ch in secret),
            "INVALID_CREDENTIAL",
        )
        dimension = body.get("embedding_dimension")
        if "MODEL_EMBEDDING_DIMENSION" in template:
            raw_dim = template["MODEL_EMBEDDING_DIMENSION"]
            check(
                raw_dim.isascii() and raw_dim.isdigit() and len(raw_dim) <= 5, "MODEL_CONFIG_INVALID"
            )
            configured_dim = int(raw_dim)
            check(
                dimension is None or (type(dimension) is int and dimension == configured_dim),
                "MODEL_CONFIG_INVALID",
            )
            dimension = configured_dim
        specs, roles = plan(template, dimension)
        with self.store.exclusive(*target[:2]):
            return self._apply(actor, target, body, specs, roles, client)

    def _apply(self, actor, target, body, specs, roles, client):
        secret = body["api_key"]
        row = self.store.begin(actor, target, body, specs)
        check(row["state"] != "DRIFT", "MODEL_DRIFT")
        if row["state"] == "CONFIGURED":
            self._verify(actor, row, client)
            return {**projection(row), "replayed": True}
        p = row["progress"]
        p["specs"] = specs
        existing = client.models()
        # A later conflicting marker must not be discovered after earlier writes.
        for role, model_id in p["ids"].items():
            candidates = [
                r.get("id")
                for r in existing
                if str(r.get("tenant_id")) == row["space_ref"]
                and r.get("description") == p["markers"][role]
            ]
            check(candidates == [model_id], "MODEL_DRIFT")
        originals = client.defaults()
        if "originals" not in p:
            p["originals"] = {key: originals.get(key) for key in roles}
            self.store.save(actor, row, "CONFIGURING")
        # Resolve any outstanding POST before issuing a different one.
        for role in sorted(specs, key=lambda key: key != p.get("pending")):
            self._slot(actor, row, role, specs[role], existing, secret, client)
        p["defaults"] = {slot: p["ids"][role] for slot, role in roles.items()}
        current = client.defaults()
        check(
            all(current.get(k) in (p["originals"][k], v) for k, v in p["defaults"].items()),
            "DEFAULTS_CONFLICT",
        )
        desired = {**current, **p["defaults"]}
        if desired != current:
            client.save_defaults(desired)
        self._verify(actor, row, client)
        self.store.save(actor, row, "CONFIGURED")
        return {**projection(row), "replayed": False}

    def refresh(self, actor, target, body, template, client: ModelClient):
        # Legacy refresh may reapply the current credential, never rotate it from a file.
        with self.store.exclusive(*target[:2]):
            return self.converge_locked(actor, target, body, template, client, refresh=True)

    def converge_locked(self, actor, target, body, template, client, *, refresh=False):
        """Caller holds the space lock through revision selection, writes and readback."""
        row = self.store.current(*target[:2])
        tag = self.store.provider_tag(body["api_key"])
        if refresh:
            check(row and row["user_id"] == target[2], "NOT_FOUND")
        if row:
            check(
                row["user_id"] == target[2] and row["subject_id"] == body["subject_id"],
                "BINDING_CONFLICT",
            )
            if refresh:
                check(row["credential_tag"] == tag, "MODEL_CREDENTIAL_CONFLICT")
            check(row["state"] != "DRIFT", "MODEL_DRIFT")
        dim = template.get("MODEL_EMBEDDING_DIMENSION", "")
        check(dim.isascii() and dim.isdigit() and len(dim) <= 5, "EMBEDDING_DIMENSION_REQUIRED")
        # Preserve a separate vision model if the space already owns one. A shared
        # chat/vision model can later split by adding only the newly required role.
        dedicated = bool(row and "vision" in row["progress"].get("specs", {}))
        specs, roles = plan(template, int(dim), dedicated_vision=dedicated)
        revision = 1
        if row:
            old = row["progress"].get("specs")
            same = old == specs and row["credential_tag"] == tag
            if row["state"] == "CONFIGURING":
                check(
                    row["operation_id"] == body["op_id"] and (old is None or same),
                    "RECONCILE_REQUIRED",
                )
                revision = row["revision"]
            else:
                check(same or row["operation_id"] != body["op_id"], "IDEMPOTENCY_CONFLICT")
                self._verify(actor, row, client)
                if same:
                    return {**projection(row), "replayed": True}
                check(set(old) <= set(specs), "MODEL_TOPOLOGY_CONFLICT")
                revision = row["revision"] + 1
        return self._apply(actor, target, {**body, "revision": revision}, specs, roles, client)

    def verify_locked(self, actor, target, result, client):
        row = self.store.current(*target[:2])
        check(
            row
            and row["state"] == "CONFIGURED"
            and row["user_id"] == target[2]
            and row["operation_id"] == result["operation_id"],
            "MODEL_CONFLICT",
        )
        self._verify(actor, row, client)

    def _slot(self, actor, row, role, spec, existing, secret, client):
        p = row["progress"]
        marker = p["markers"][role]
        wanted = {**spec, "description": marker}
        tenant = row["space_ref"]
        hits = [
            r
            for r in existing
            if r.get("description") == marker and str(r.get("tenant_id")) == tenant
        ]
        model_id = p["ids"].get(role)
        created = False
        if model_id:
            check(len(hits) == 1 and hits[0].get("id") == model_id, "MODEL_DRIFT")
        elif p.get("pending") == role:
            # A lost response and a crash before sending are indistinguishable.
            check(len(hits) == 1, "RECONCILE_REQUIRED")
            model_id = ident(hits[0]["id"])
        else:
            check(not hits and not p.get("pending"), "RECONCILE_REQUIRED")
            p["pending"] = role
            self.store.save(actor, row, "CONFIGURING")
            try:
                added = client.create(wanted, secret)
            except Error as exc:
                if exc.details.get("not_sent") or exc.code in ("UPSTREAM_DENIED", "MODEL_CONFLICT"):
                    p.pop("pending")
                    self.store.save(actor, row, "CONFIGURING")
                raise
            check(isinstance(added, dict) and str(added.get("tenant_id")) == tenant, "MODEL_DRIFT")
            model_id = ident(added.get("id"))
            created = True
        actual = client.get(model_id)
        owned(actual, tenant, marker, model_id, spec["type"])
        if role in p["done"]:
            check(
                matches(actual, spec)
                and configured(actual)
                and actual.get("updated_at") == p["snapshots"][role],
                "MODEL_DRIFT",
            )
            return
        p["ids"][role] = model_id
        p.pop("pending", None)
        self.store.save(actor, row, "CONFIGURING")
        if not matches(actual, spec):
            # Only replace a known previous template. Never adopt a remote routing override.
            previous = p.get("previous_specs", {}).get(role)
            check(
                not created
                and previous
                and matches(actual, previous)
                and actual.get("updated_at") == p["snapshots"].get(role),
                "MODEL_DRIFT",
            )
            client.update(model_id, wanted)
            actual = client.get(model_id)
            owned(actual, tenant, marker, model_id, spec["type"])
            check(matches(actual, spec), "MODEL_DRIFT")
        if not created and (
            p.get("rotate_secret", True) or p.get("previous_specs", {}).get(role) != spec
        ):
            # Never reuse an unknown routing override when rotating a secret.
            params = actual.get("parameters") or {}
            check(allowed_override(params, spec["parameters"]), "MODEL_DRIFT")
            client.credentials(model_id, secret)
            actual = client.get(model_id)
            owned(actual, tenant, marker, model_id, spec["type"])
        check(matches(actual, spec) and configured(actual), "MODEL_DRIFT")
        p["done"].append(role)
        check(isinstance(actual.get("updated_at"), str) and actual["updated_at"], "MODEL_DRIFT")
        p["snapshots"][role] = actual["updated_at"]
        self.store.save(actor, row, "CONFIGURING")
