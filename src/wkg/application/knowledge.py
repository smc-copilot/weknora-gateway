"""Shared knowledge use cases and request isolation. See third_party/Dispatch-LICENSE."""

import contextvars
import threading
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from wkg.application.ports import KnowledgeClient, Receipts, SessionStore
from wkg.domain.common import Error, check
from wkg.domain.contract import WRITES, validate

from .read import read
from .write import inspect_receipt, write


@dataclass(frozen=True)
class Knowledge:
    sessions: SessionStore
    receipts: Receipts
    factory: Callable[[dict], KnowledgeClient]

    def write(self, api, p, name, args, op):
        return write(self.receipts, api, p, name, args, op)

    def inspect(self, *args, **kwargs):
        return inspect_receipt(self.receipts, self.sessions, self.factory, *args, **kwargs)

    def upload(self, p, filename, body, op, kb, stage_only):
        from wkg.domain.common import ident

        check(p["allow_write"], "ACCESS_DENIED")
        ident(op)
        check(not p["cancel"].is_set(), "CANCELLED")
        if kb is not None:
            check(not stage_only)
            ident(kb)
        p.update(action="stage_attachment", operation=op)
        staged = self.receipts.stage_upload(p, filename, body, op, stage_only)
        if stage_only:
            return {"code": "ATTACHMENT_STAGED", **staged}
        args = {"attachment_ref": staged["attachment_ref"]}
        if kb is not None:
            args["knowledge_base_id"] = kb
        return self.execute(p, "upload_document", args, op)

    def execute(self, p, name, args, idem=None):
        validate(name, args)
        p["action"] = name
        try:
            if name in WRITES:
                check(p["allow_write"], "ACCESS_DENIED")
                if name == "import_url":
                    check(p["url_enabled"], "URL_DISABLED")
            self.sessions.begin(p, name)
            with bind(p, self.factory):
                api = backend()
                data = (
                    self.write(api, p, name, args, idem)
                    if name in WRITES
                    else read(self.sessions, api, p, name, args)
                )
                check(not p["cancel"].is_set(), "CANCELLED")
                self.sessions.verify(p)
                p["code"] = data.get("code", "OK")
                p["target"] = data.get("knowledge_base_id")
                if data.get("operation_id"):
                    p["operation"] = data["operation_id"]
                return data
        except Error as exc:
            p["code"] = exc.code
            if exc.details.get("operation_id"):
                p["operation"] = exc.details["operation_id"]
            raise


@dataclass
class RequestAuthContext:
    principal: dict = field(repr=False)
    factory: Any = field(repr=False)
    client: Any | None = None
    client_lock: threading.Lock = field(default_factory=threading.Lock)


_REQUEST_AUTH_CONTEXT: contextvars.ContextVar[RequestAuthContext | None] = contextvars.ContextVar(
    "weknora_request_auth_context", default=None
)


def principal():
    ctx = _REQUEST_AUTH_CONTEXT.get()
    if ctx is None:
        raise PermissionError("No authenticated context")
    return ctx.principal


def backend():

    ctx = _REQUEST_AUTH_CONTEXT.get()
    if ctx is None:
        raise PermissionError("No authenticated context")
    with ctx.client_lock:
        if ctx.client is None:
            ctx.client = ctx.factory(ctx.principal)
        return ctx.client


@contextmanager
def bind(p, factory):
    ctx = RequestAuthContext(p, factory)
    token = _REQUEST_AUTH_CONTEXT.set(ctx)
    try:
        yield
    finally:
        try:
            if ctx.client is not None:
                ctx.client.close()
        finally:
            _REQUEST_AUTH_CONTEXT.reset(token)
