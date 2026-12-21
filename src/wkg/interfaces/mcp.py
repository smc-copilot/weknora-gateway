"""MCP session negotiation and JSON-RPC mapping only."""

import logging
import threading
import time

from fastapi import APIRouter, Request
from mcp.types import CallToolResult, TextContent
from starlette.responses import JSONResponse, Response

from wkg import __version__
from wkg.domain.common import Error, check, clean_json, compact
from wkg.interfaces.http import bearer, singleton, stream

from .telemetry import outcome, request_id
from .tools import validate, visible

router = APIRouter()


@router.api_route("/mcp", methods=["POST", "GET", "DELETE"], include_in_schema=False)
async def endpoint(request: Request):
    return await stream(request, process)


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


def run(p, req, body):
    service = req.app.state.knowledge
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
        sid = service.sessions.open_session(p, protocol)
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
    session, status = service.sessions.use_session(p, sid, protocol, method, req.method == "DELETE")
    if status:
        return Response(status_code=status)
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
        try:
            return tool_result(id, p, service.execute(p, name, args, idem))
        except Error as exc:
            return tool_result(id, p, {"code": exc.code, **exc.details}, True)
    finally:
        with mutex:
            running.pop(key, None)


def process(req, body, cancel):
    started = time.monotonic()
    p = {"request_id": request_id(), "protocol": "mcp"}
    try:
        p = req.app.state.knowledge.sessions.authenticate(bearer(req))
        p["request_id"] = request_id()
        p["protocol"] = "mcp"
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
        outcome(code, p.get("operation"))
        req.app.state.knowledge.sessions.finish(p, code, started)
    except Exception:
        outcome("AUDIT_UNAVAILABLE")
        return JSONResponse(
            {"code": "AUDIT_UNAVAILABLE", "request_id": p["request_id"]}, status_code=503
        )
    r.headers["Cache-Control"] = "no-store"
    r.headers["X-Request-Id"] = p["request_id"]
    return r
