"""Request metadata only. The fallback sink must work without PostgreSQL."""

import hashlib
import json
import logging
import re
import time
from contextvars import ContextVar
from datetime import UTC, datetime

from wkg.domain.common import uid

_logger = logging.getLogger("uvicorn.error.wkg")
_trace = ContextVar("wkg_trace", default=None)


def request_id():
    return (_trace.get() or {}).get("request_id") or uid()


def outcome(code, operation=None):
    event = _trace.get()
    if event is not None:
        event["code"] = (
            code
            if isinstance(code, str) and re.fullmatch("[A-Z][A-Z0-9_]{0,63}", code)
            else "INVALID_CODE"
        )
        if isinstance(operation, str):
            # Caller-supplied operation identifiers can contain private information.
            event["operation_tag"] = hashlib.sha256(operation.encode("utf-8", "replace")).hexdigest()[
                :20
            ]


def emit(event, failed=False):
    _logger.log(
        logging.ERROR if failed else logging.INFO,
        json.dumps({"ts": datetime.now(UTC).isoformat(), **event}, separators=(",", ":")),
    )


class AccessLog:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        start = time.monotonic()
        record = {"request_id": uid(), "status": 500}
        token = _trace.set(record)

        async def output(message):
            if message["type"] == "http.response.start":
                record["status"] = message["status"]
                headers = [
                    (key, value)
                    for key, value in message["headers"]
                    if key.lower() != b"x-request-id"
                ]
                message = {
                    **message,
                    "headers": [*headers, (b"x-request-id", record["request_id"].encode())],
                }
            await send(message)

        try:
            await self.app(scope, receive, output)
        finally:
            _trace.reset(token)
            route = getattr(scope.get("route"), "path", None) or "unmatched"
            status = record["status"]
            protocol = (
                "mcp"
                if route == "/mcp"
                else (
                    "admin"
                    if route.startswith("/api/v1/admin/")
                    else ("rest" if route.startswith("/api/v1/knowledge/") else "ops")
                )
            )
            record.update(
                route=route, protocol=protocol, duration_ms=int((time.monotonic() - start) * 1000)
            )
            record.setdefault("code", "BODY_TOO_LARGE" if status == 413 else f"HTTP_{status}")
            emit(
                record,
                status >= 500
                or record["code"]
                in {
                    "PROOF_MISSING",
                    "SCOPE_INCOMPLETE",
                    "SUBMISSION_UNKNOWN",
                    "AUDIT_UNAVAILABLE",
                    "CONNECTION_CHANGED",
                },
            )
