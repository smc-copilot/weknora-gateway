"""Stateful MCP Streamable HTTP, JSON response mode, no server push."""

import asyncio
import logging
import os
import threading
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from mcp.types import CallToolResult, TextContent
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse, Response

from . import __version__
from .auth import recheck, resolve
from .context import backend, bind
from .core import (
    Error,
    assert_private,
    audit,
    check,
    clean_json,
    compact,
    db,
    live,
    mac,
    one,
    schema,
    uid,
)
from .read import read
from .tools import WRITES, validate, visible
from .write import write

VERSIONS = ("2025-11-25", "2025-06-18")
running = {}
mutex = threading.Lock()
log = logging.getLogger("wkg")
MAX_BODY = 2 * 1024**2


def rpc(id, result=None, error=None):
    data = {"jsonrpc": "2.0", "id": id}
    if error:
        data["error"] = {
            "code": error,
            "message": {
                -32700: "Parse error",
                -32600: "Invalid request",
                -32601: "Method not found",
                -32602: "Invalid params",
            }[error],
        }
    else:
        data["result"] = result
    return JSONResponse(data)


def tool_result(id, p, data, failed=False):
    data = {"request_id": p["request_id"], "complete": not failed, "code": "OK", **data}
    output = CallToolResult(
        content=[TextContent(type="text", text=compact(data))], structuredContent=data, isError=failed
    )
    return rpc(id, output.model_dump(mode="json", by_alias=True, exclude_none=True))


def singleton(headers, key, code="INVALID_INPUT"):
    values = headers.getlist(key)
    check(len(values) <= 1, code)
    return values[0] if values else None


def authenticate(req):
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
    with db() as c:
        return resolve(c, token=auth[7:])


def run(p, req, body):
    h = req.headers
    sid = singleton(h, "mcp-session-id")
    protocol = singleton(h, "mcp-protocol-version")
    idem = singleton(h, "idempotency-key")
    if req.method == "GET":
        return Response(status_code=405, headers={"Allow": "POST, DELETE"})
    if req.method == "POST":
        if h.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            return Response(status_code=415)
        accept = h.get("accept", "")
        if not all(t in accept for t in ("application/json", "text/event-stream")):
            return Response(status_code=406)
        try:
            msg = clean_json(body)
        except (ValueError, UnicodeError, Error, RecursionError):
            return rpc(None, error=-32700)
    else:
        msg = dict(method="delete-session", jsonrpc="2.0", id=0)
    if (
        not isinstance(msg, dict)
        or msg.get("jsonrpc") != "2.0"
        or not isinstance(msg.get("method"), str)
    ):
        return rpc(None, error=-32600)
    id = msg.get("id")
    method = msg["method"]
    params = msg.get("params", {})
    notify = "id" not in msg
    if (
        (not notify and type(id) not in (int, str))
        or not isinstance(params, dict)
        or notify != method.startswith("notifications/")
    ):
        return rpc(None, error=-32600)
    if method == "initialize":
        check(not sid)
        if (
            not isinstance(params.get("protocolVersion"), str)
            or not isinstance(params.get("clientInfo"), dict)
            or not isinstance(params.get("capabilities"), dict)
        ):
            return rpc(id, error=-32602)
        protocol = params["protocolVersion"] if params["protocolVersion"] in VERSIONS else VERSIONS[0]
        sid = uid()
        with db() as c:
            recheck(c, p)
            c.execute("DELETE FROM sessions WHERE last_seen < now()-interval '15 minutes'")
            c.execute(
                "INSERT INTO sessions(id,key_id,stamp,protocol) VALUES(%s,%s,%s,%s)",
                (mac("sid", sid), p["key_id"], p["stamp"], protocol),
            )
        r = rpc(
            id,
            dict(
                protocolVersion=protocol,
                capabilities={"tools": {"listChanged": False}},
                serverInfo={"name": "weknora-gateway", "version": __version__},
            ),
        )
        r.headers["Mcp-Session-Id"] = sid
        return r
    check(sid and len(sid) == 32 and protocol in VERSIONS)
    session = mac("sid", sid)
    with db() as c:
        s = one(
            c,
            """UPDATE sessions SET last_seen=now() WHERE id=%s AND stamp=%s
        AND last_seen>now()-interval '15 minutes' RETURNING *""",
            session,
            p["stamp"],
        )
        check(s, "SESSION_INVALID")
        check(s["protocol"] == protocol)
        if req.method == "DELETE":
            c.execute("DELETE FROM sessions WHERE id=%s", (session,))
            return Response(status_code=204)
        if method == "notifications/initialized":
            c.execute("UPDATE sessions SET initialized=true WHERE id=%s", (session,))
            return Response(status_code=202)
        check(s["initialized"])
    if notify:
        if method == "notifications/cancelled" and type(params.get("requestId")) in (str, int):
            with mutex:
                event = running.get((session, params["requestId"]))
                if event:
                    event.set()
        return Response(status_code=202)
    if method == "ping":
        return rpc(id, {})
    if method == "tools/list":
        return rpc(id, {"tools": visible(p)})
    if method != "tools/call":
        return rpc(id, error=-32601)
    name = params.get("name")
    args = params.get("arguments", {})
    try:
        check(not set(params) - {"name", "arguments", "_meta"})
        validate(name, args)
    except Error:
        return rpc(id, error=-32602)
    key = (session, id)
    with mutex:
        if key in running:
            return rpc(id, error=-32600)
        running[key] = p["cancel"]
    try:
        p["action"] = name
        with db() as c:
            recheck(c, p)
            audit(c, name, "AUTHORIZED", p, "begin")
        with bind(p):
            try:
                api = backend()
                data = write(api, p, name, args, idem) if name in WRITES else read(api, p, name, args)
                check(not p["cancel"].is_set(), "CANCELLED")
                with db() as c:
                    recheck(c, p)
                p["code"] = data.get("code", "OK")
                p["target"] = data.get("knowledge_base_id")
                if data.get("operation_id"):
                    p["operation"] = data["operation_id"]
                return tool_result(id, p, data)
            except Error as e:
                p["code"] = e.code
                if e.details.get("operation_id"):
                    p["operation"] = e.details["operation_id"]
                return tool_result(id, p, {"code": e.code, **e.details}, True)
    finally:
        with mutex:
            running.pop(key, None)


def process(req, body, cancel):
    started = time.monotonic()
    p = {"request_id": uid()}
    try:
        p = authenticate(req)
        p["cancel"] = cancel
        r = run(p, req, body)
        code = p.get("code", "HTTP_" + str(r.status_code))
        if r.status_code == 200 and "error" in clean_json(r.body):
            code = "INVALID_RPC"
    except Error as e:
        code = e.code
        status = {
            "UNAUTHORIZED": 401,
            "ORIGIN": 403,
            "SESSION_INVALID": 404,
            "INVALID_INPUT": 400,
        }.get(code, 503)
        r = JSONResponse(
            {"code": code},
            status_code=status,
            headers={"WWW-Authenticate": "Bearer"} if status == 401 else None,
        )
    except Exception as exc:
        code = "INTERNAL"
        log.error("request %s failed (%s)", p["request_id"], type(exc).__name__)
        r = JSONResponse({"code": code}, status_code=503)
    try:
        with db() as c:
            audit(
                c,
                p.get("action", "transport"),
                code,
                p,
                duration_ms=int(1000 * (time.monotonic() - started)),
                calls=p.get("calls", 0),
                target=p.get("target"),
                operation_id=p.get("operation", p["request_id"]),
            )
    except Exception:
        return JSONResponse(
            {"code": "AUDIT_UNAVAILABLE", "request_id": p["request_id"]}, status_code=503
        )
    r.headers["Cache-Control"] = "no-store"
    r.headers["X-Request-Id"] = p["request_id"]
    return r


def maintain():
    with db() as c:
        c.execute("DELETE FROM sessions WHERE last_seen < now()-interval '15 minutes'")
        c.execute("UPDATE attachments SET payload=NULL WHERE expires<=now() AND payload IS NOT NULL")
        for row in c.execute(
            "UPDATE receipts SET state='UNKNOWN',version=version+1,updated=now() WHERE state='SENDING' AND created<now()-interval '4 minutes' RETURNING op,target"
        ).fetchall():
            audit(c, "receipt.timeout", "UNKNOWN", operation_id=row["op"], target=row["target"])


async def housekeeping():
    while True:
        try:
            await run_in_threadpool(maintain)
        except Exception:
            log.error("maintenance failed")
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app):
    if os.getenv("WKG_REGISTRY"):
        await run_in_threadpool(assert_private, os.environ["WKG_REGISTRY"])
    if os.getenv("WKG_DATABASE_URL_FILE"):
        await run_in_threadpool(assert_private, os.environ["WKG_DATABASE_URL_FILE"])
    await run_in_threadpool(schema)
    task = asyncio.create_task(housekeeping())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(
    lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False
)


@app.get("/healthz")
def health():
    return {"ok": True}


@app.get("/readyz")
def ready():
    try:
        with db() as c:
            live(c)
        return {"ready": True}
    except Exception:
        return JSONResponse({"ready": False}, status_code=503)


@app.api_route("/mcp", methods=["POST", "DELETE", "GET"])
async def endpoint(request: Request):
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
