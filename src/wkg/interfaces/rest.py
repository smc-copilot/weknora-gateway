"""Business REST and the binary transport for the existing upload use case."""

import time

from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from wkg.domain.common import Error, check
from wkg.interfaces.http import bearer, json_input, response, singleton, stream

from .telemetry import request_id

router = APIRouter(prefix="/api/v1/knowledge")
ROUTES = {
    "/bases": "list_knowledge_bases",
    "/search": "search_knowledge",
    "/documents/list": "list_documents",
    "/documents/read": "read_document",
    "/documents/status": "get_document_status",
    "/documents/text": "write_knowledge",
    "/documents/upload": "upload_document",
    "/documents/import-url": "import_url",
}
MEDIA = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}
BINARY_LIMIT = 20 * 1024**2


def handle(req, body, cancel, name, authenticated=None, pre_error=None, started=None):
    start = started or time.monotonic()
    service = req.app.state.knowledge
    p = {"request_id": request_id(), "protocol": "rest"}
    failed = False
    try:
        if pre_error:
            raise pre_error
        principal = authenticated or service.sessions.authenticate(bearer(req))
        p.update(principal, protocol="rest", cancel=cancel, request_id=request_id())
        headers = req.headers
        op = singleton(headers, "idempotency-key")
        mode = singleton(headers, "x-wkg-upload-mode")
        kb = singleton(headers, "x-knowledge-base-id")
        filename = singleton(headers, "x-file-name")
        if authenticated:
            media = singleton(headers, "content-type").split(";")[0].strip().lower()
            check(media in MEDIA and "content-encoding" not in headers, "UNSUPPORTED_MEDIA")
            check(mode in (None, "submit", "stage"))
            check(
                filename is None
                or (filename.isascii() and filename.lower().endswith("." + MEDIA[media])),
                "FILE_TYPE",
            )
            data = service.upload(
                p,
                filename if filename is not None else "document." + MEDIA[media],
                bytes(body),
                op,
                kb,
                mode == "stage",
            )
        else:
            check(mode is kb is filename is None)
            data = service.execute(p, name, json_input(req, body), op)
    except Error as e:
        data = {"code": e.code, **e.details}
        failed = True
    except Exception:
        data = {"code": "INTERNAL"}
        failed = True
    try:
        service.sessions.finish(p, data.get("code", "OK"), start)
    except Exception:
        return response(p["request_id"], {"code": "AUDIT_UNAVAILABLE"}, True)
    return response(p["request_id"], data, failed)


def endpoint_for(name):
    async def endpoint(request: Request):
        media = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if name == "upload_document" and media != "application/json":
            start = time.monotonic()
            try:
                principal = await run_in_threadpool(
                    request.app.state.knowledge.sessions.authenticate, bearer(request)
                )
                check(principal["allow_write"], "ACCESS_DENIED")
                check(media in MEDIA, "UNSUPPORTED_MEDIA")
            except Exception as exc:
                return await run_in_threadpool(handle, request, None, None, name, None, exc, start)
            return await stream(
                request,
                lambda req, body, cancel: handle(req, body, cancel, name, principal, started=start),
                limit=BINARY_LIMIT,
            )
        return await stream(request, lambda req, body, cancel: handle(req, body, cancel, name))

    return endpoint


for path, action in ROUTES.items():
    router.add_api_route(path, endpoint_for(action), name=action, methods=["POST"])
