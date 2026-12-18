"""Request isolation adapted from Dispatch. See third_party/Dispatch-LICENSE."""

import contextvars
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RequestAuthContext:
    principal: dict = field(repr=False)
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
    from .native import Native

    ctx = _REQUEST_AUTH_CONTEXT.get()
    if ctx is None:
        raise PermissionError("No authenticated context")
    with ctx.client_lock:
        if ctx.client is None:
            ctx.client = Native(ctx.principal)
        return ctx.client


@contextmanager
def bind(p):
    ctx = RequestAuthContext(p)
    token = _REQUEST_AUTH_CONTEXT.set(ctx)
    try:
        yield
    finally:
        try:
            if ctx.client is not None:
                ctx.client.close()
        finally:
            _REQUEST_AUTH_CONTEXT.reset(token)
