"""Composition root for all HTTP transports."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from wkg import __version__
from wkg.bootstrap import knowledge, management
from wkg.domain.common import check
from wkg.infrastructure.database import assert_private, schema
from wkg.infrastructure.sessions import maintain
from wkg.interfaces import admin, mcp, ops
from wkg.interfaces import rest as business
from wkg.interfaces.telemetry import AccessLog, emit


async def housekeeping():
    while True:
        try:
            await run_in_threadpool(maintain)
        except Exception:
            emit({"code": "MAINTENANCE_FAILED", "protocol": "ops"}, True)
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app):
    # The upstream user directory puts email in its query string.
    for logger_name in ("httpx", "httpcore"):
        logger = logging.getLogger(logger_name)
        if logger.getEffectiveLevel() < logging.WARNING:
            logger.setLevel(logging.WARNING)
    if os.getenv("WKG_REGISTRY"):
        from pathlib import Path

        vault = Path(os.environ["WKG_REGISTRY"])
        check(not vault.is_symlink(), "PRIVATE_FILE")
        # Initial provisioning creates the registry in a private existing directory.
        await run_in_threadpool(assert_private, vault if vault.exists() else vault.parent)
    if os.getenv("WKG_DATABASE_URL_FILE"):
        await run_in_threadpool(assert_private, os.environ["WKG_DATABASE_URL_FILE"])
    info = await run_in_threadpool(schema)
    check(info["version"] == 6, "MIGRATION_REQUIRED")
    task = asyncio.create_task(housekeeping())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def create_app(*, business_service=knowledge, admin_service=management):
    app = FastAPI(
        title="WeKnora Gateway",
        version=__version__,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        redirect_slashes=False,
    )
    app.add_middleware(AccessLog)
    app.state.knowledge = business_service
    app.state.management = admin_service
    for group in (mcp, business, admin, ops):
        app.include_router(group.router)
    return app


app = create_app()
