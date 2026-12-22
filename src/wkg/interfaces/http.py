"""Shared transport validation and HTTP error responses."""

import asyncio
import os
import threading

from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse, Response

from wkg.domain.common import Error, check, clean_json

from .telemetry import outcome

MAX_BODY = 2 * 1024**2


def singleton(headers, key, code="INVALID_INPUT"):
    values = headers.getlist(key)
    check(len(values) <= 1, code)
    return values[0] if values else None


def bearer(req):
    h = req.headers
    origin = singleton(h, "origin", "ORIGIN")
    if origin is not None:
        check(origin in os.getenv("WKG_ORIGINS", "").split(",") and origin, "ORIGIN")
    check(
        not req.url.query
        and not any(
            k in h
            for k in (
                "x-api-key",
                "x-model-api-key",
                "x-weknora-api-key",
                "x-upstream-url",
                "x-tenant-id",
                "x-external-user-id",
                "x-external-user-token",
                "x-space-id",
                "x-user-id",
                "x-platform-key",
            )
        ),
        "UNAUTHORIZED",
    )
    auth = singleton(h, "authorization", "UNAUTHORIZED")
    check(auth and auth.startswith("Bearer "), "UNAUTHORIZED")
    return auth[7:]


async def stream(request, process, *, limit=MAX_BODY):
    raw = bytearray()
    async for part in request.stream():
        if len(raw) + len(part) > limit:
            return Response(status_code=413)
        raw.extend(part)
    cancel = threading.Event()

    async def monitor():
        while not cancel.is_set():
            if await request.is_disconnected():
                cancel.set()
                return
            await asyncio.sleep(0.1)

    watchdog = asyncio.create_task(monitor())
    try:
        return await run_in_threadpool(process, request, raw, cancel)
    finally:
        cancel.set()
        watchdog.cancel()
        await asyncio.gather(watchdog, return_exceptions=True)


def json_input(request, body):
    check(
        singleton(request.headers, "content-type").split(";")[0].lower().strip() == "application/json"
        if "content-type" in request.headers
        else False
    )
    try:
        data = clean_json(body)
        check(isinstance(data, dict))
        return data
    except (ValueError, UnicodeError, RecursionError):
        raise Error("INVALID_INPUT") from None


def response(request_id, data, failed=False, *, onboarding=False):
    code = data.get("code", "OK")
    outcome(code, data.get("operation_id") or data.get("op_id"))
    status = 200
    if failed:
        status = 400
        if code == "UNAUTHORIZED":
            status = 401
        elif code in {
            "ORIGIN",
            "ACCESS_DENIED",
            "SCOPE_DENIED",
            "URL_DISABLED",
            "URL_DENIED",
            "UPSTREAM_DENIED",
            "ADMIN_KEY_DENIED",
            "MISDIRECTED_TARGET",
        }:
            status = 403
        elif code == "PAYLOAD_TOO_LARGE":
            status = 413
        elif code == "UNSUPPORTED_MEDIA":
            status = 415
        elif code in {"NOT_FOUND", "USER_NOT_FOUND"}:
            status = 404
        elif (
            code.endswith("CONFLICT")
            or code.endswith("_UNKNOWN")
            or code
            in {
                "IN_PROGRESS",
                "SCOPE_INCOMPLETE",
                "RECONCILE_REQUIRED",
                "MODEL_DRIFT",
                "CREDENTIAL_REUSED",
            }
        ):
            status = 409
        elif code.startswith("UPSTREAM_"):
            status = 502
        elif code in {
            "GATE_CLOSED",
            "INSTANCE_DISABLED",
            "AUDIT_UNAVAILABLE",
            "INTERNAL",
            "UNAVAILABLE",
            "ADMIN_DISABLED",
            "WAIT_MANUAL_CONFIG",
        }:
            status = 503
    if onboarding and failed:
        if code in {"IN_PROGRESS", "CONFIRM_PENDING"}:
            status = 202
        elif code in {"USER_CREATE_UNKNOWN", "PROVISION_UNKNOWN", "RECONCILE_REQUIRED"}:
            status = 409
        elif status in (400, 404) and code not in {
            "INVALID_INPUT",
            "INPUT_INVALID",
            "IDEMPOTENCY_REQUIRED",
        }:
            status = 409
    headers = {"Cache-Control": "no-store", "X-Request-Id": request_id}
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    complete = data["complete"] if "complete" in data else (not failed)
    return JSONResponse(
        {"code": code, "complete": complete, **data, "request_id": request_id},
        status_code=status,
        headers=headers,
    )
