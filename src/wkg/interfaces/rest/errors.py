from starlette.responses import JSONResponse


def response(request_id, data, failed=False):
    code = data.get("code", "OK")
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
        elif code in {"NOT_FOUND", "USER_NOT_FOUND"}:
            status = 404
        elif (
            code.endswith("CONFLICT")
            or code.endswith("_UNKNOWN")
            or code
            in {
                "BILLING_NOT_READY",
                "BILLING_MISMATCH",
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
            "AUDIT_UNAVAILABLE",
            "INTERNAL",
            "UNAVAILABLE",
            "ADMIN_DISABLED",
            "WAIT_MANUAL_CONFIG",
        }:
            status = 503
    headers = {"Cache-Control": "no-store", "X-Request-Id": request_id}
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return JSONResponse(
        {"code": code, "complete": not failed, **data, "request_id": request_id},
        status_code=status,
        headers=headers,
    )
