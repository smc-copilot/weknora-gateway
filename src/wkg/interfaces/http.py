import asyncio
import os
import threading

from starlette.concurrency import run_in_threadpool
from starlette.responses import Response

from wkg.domain.common import Error, check, clean_json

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
                "x-billing-ref",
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


async def stream(request, process):
    raw = bytearray()
    async for part in request.stream():
        if len(raw) + len(part) > MAX_BODY:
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
