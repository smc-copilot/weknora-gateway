from fastapi import APIRouter, Request
from starlette.responses import JSONResponse

router = APIRouter()


@router.get("/healthz")
def health():
    return {"ok": True}


@router.get("/readyz")
def ready(request: Request):
    try:
        request.app.state.knowledge.sessions.ready()
        return {"ready": True}
    except Exception:
        return JSONResponse({"ready": False}, status_code=503)
