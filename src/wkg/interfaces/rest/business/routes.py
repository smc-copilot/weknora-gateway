"""Individually registered business resources, sharing use cases with MCP."""

import time

from fastapi import APIRouter, Request

from wkg.domain.common import Error, uid
from wkg.interfaces.http import bearer, json_input, singleton, stream
from wkg.interfaces.rest.errors import response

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


def handle(req, body, cancel, name):
    start = time.monotonic()
    service = req.app.state.knowledge
    p = {"request_id": uid(), "protocol": "rest"}
    failed = False
    try:
        p = service.sessions.authenticate(bearer(req))
        p.update(protocol="rest", cancel=cancel)
        data = service.execute(
            p, name, json_input(req, body), singleton(req.headers, "idempotency-key")
        )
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
        return await stream(request, lambda req, body, cancel: handle(req, body, cancel, name))

    return endpoint


for path, name in ROUTES.items():
    router.add_api_route(path, endpoint_for(name), name=name, methods=["POST"])
