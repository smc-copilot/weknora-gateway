"""Explicit administrative endpoints, with separate management identity."""

from fastapi import APIRouter, Request

from wkg.domain.common import Error, check, ident, uid
from wkg.interfaces.http import bearer, json_input, response, stream

router = APIRouter(prefix="/api/v1/admin")
ROUTES = {
    "/workspaces/resolve": "workspace.resolve",
    "/workspaces/ensure": "workspace.ensure",
    "/workspaces/onboard": "workspace.onboard",
    "/users/create": "user.create",
    "/spaces/create": "space.create",
    "/members/add": "member.add",
    "/members/role": "member.role",
    "/members/remove": "member.remove",
    "/models/configure": "model.configure",
    "/models/status": "model.status",
    "/billing/confirm": "billing.confirm",
    "/billing/usage": "billing.usage",
    "/grants/preview": "grant.preview",
    "/resources/status": "resource.status",
    "/subjects/sync": "subject.sync",
    "/subjects/enable": "subject.enable",
    "/subjects/disable": "subject.disable",
    "/connections/freeze": "connection.freeze",
    "/connections/resume": "connection.resume",
    "/grants/publish": "grant.publish",
    "/grants/revoke": "grant.revoke",
    "/keys/issue": "key.issue",
    "/keys/rotate": "key.rotate",
    "/keys/acknowledge": "key.acknowledge",
    "/keys/revoke": "key.revoke",
}


def process(req, body, cancel, action):
    rid = uid()
    manager = req.app.state.management
    actor = None
    failed = False
    try:
        actor = manager.authenticate(bearer(req))
        actor.require("actions", action)
        check(not cancel.is_set(), "CANCELLED")
        payload = json_input(req, body)
        if action == "workspace.onboard":
            keys = req.headers.getlist("idempotency-key")
            check(len(keys) == 1, "IDEMPOTENCY_REQUIRED")
            check(set(payload) == {"email"}, "INVALID_INPUT")
            payload = {**payload, "_idempotency_key": ident(keys[0])}
            check(not req.url.query, "INVALID_INPUT")
        manager.record(actor, action, rid, "AUTHORIZED", "begin")
        data = manager.run(actor, action, payload)
        failed = action != "resource.status" and data.get("status") in {"FAIL", "BLOCKED"}
    except Error as exc:
        data = {"code": exc.code}
        failed = True
    except (ValueError, TypeError, KeyError):
        data = {"code": "INVALID_INPUT"}
        failed = True
    except Exception:
        data = {"code": "INTERNAL"}
        failed = True
    try:
        manager.record(actor, action, rid, data.get("code", "OK"), "end", data)
    except Exception:
        return response(rid, {"code": "AUDIT_UNAVAILABLE"}, True)
    return response(rid, data, failed, onboarding=action == "workspace.onboard")


def endpoint_for(action):
    async def endpoint(request: Request):
        return await stream(request, lambda req, body, cancel: process(req, body, cancel, action))

    return endpoint


for path, action in ROUTES.items():
    router.add_api_route(path, endpoint_for(action), name=action, methods=["POST"])
