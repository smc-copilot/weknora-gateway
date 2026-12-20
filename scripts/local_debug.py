"""Local checkout only. Exercise the real protocol and database against a synthetic catalog."""

import json
import os
import secrets
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import httpx
import psycopg
from dotenv import dotenv_values
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from wkg.domain.common import now, uid

DB = "wkg_local"
LOCAL = ".local/wkg"
REF = "offline"
HOST = "wkg.invalid"


def local_dsn(path):
    if path.is_symlink() or not path.is_file():
        raise SystemExit("请先将根目录 .env.local.example 复制为 .env.local 并配置专用本地库。")
    fields = dotenv_values(path, encoding="utf-8-sig", interpolate=False)
    try:
        info = conninfo_to_dict(fields.get("WKG_LOCAL_DATABASE_URL") or "")
    except psycopg.Error:
        raise SystemExit("无效的本地 PostgreSQL 连接信息。") from None
    if (
        set(fields) != {"WKG_LOCAL_DATABASE_URL"}
        or set(info) - {"user", "password", "dbname", "host", "port"}
        or info.get("host") != "127.0.0.1"
        or info.get("dbname") != DB
        or not info.get("user")
        or info.get("password") in (None, "", "CHANGE_ME")
        or not info.get("port", "5432").isdecimal()
    ):
        raise SystemExit("本地调试仅接受 127.0.0.1 的 wkg_local 专用库，禁止附加连接选项。")
    info.setdefault("port", "5432")
    return make_conninfo(**info, hostaddr="127.0.0.1")


def configure(root):
    # Never inherit a live admin, model, registry or database profile.
    for key in list(os.environ):
        if key.startswith(("WKG_", "WEKNORA_", "MODEL_", "PG", "UVICORN_")) or key in (
            "DATABASE_URL",
            "WEB_CONCURRENCY",
            "FORWARDED_ALLOW_IPS",
        ):
            del os.environ[key]
    folder = root / LOCAL
    os.environ.update(
        WKG_DATABASE_URL=local_dsn(root / ".env.local"),
        WKG_MASTER_KEY_FILE=str(folder / "master"),
        WKG_REGISTRY=str(folder / "registry.json"),
        WKG_CONFIRMED_BASE_URL=f"https://{HOST}/api/v1",
    )


def catalog(request):
    if (request.method, request.url.host, request.url.path) == (
        "GET",
        HOST,
        "/api/v1/knowledge-bases",
    ):
        data = [dict(id="demo", name="Offline demo", tenant_id="1", type="document")]
        return httpx.Response(200, json=dict(success=True, data=data))
    return httpx.Response(403, json=dict(success=False))


def offline_client(principal):
    from wkg.weknora.knowledge import Native

    principal.update(transport=httpx.MockTransport(catalog), simulate=True)
    return Native(principal)


def local_app(root):
    from wkg.bootstrap import knowledge
    from wkg.server import create_app

    if not all((root / LOCAL / f).is_file() for f in ("master", "registry.json", "business.json")):
        raise SystemExit("请先在空白本地库执行 python src/wkg/main.py --init-db。")
    return create_app(business_service=replace(knowledge, factory=offline_client))


def save(path: Path, data):
    with open(path, "x", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)) as output:
        output.write(data)


def initialize(root):
    from wkg.bootstrap import apply
    from wkg.infrastructure.billing import confirm
    from wkg.infrastructure.database import db, one, schema
    from wkg.infrastructure.ops import gate

    folder = root / LOCAL
    if folder.exists() or folder.is_symlink() or folder.parent.is_symlink():
        raise SystemExit("本地调试目录已存在或为链接，不覆盖。")
    with db() as c:
        if one(c, "select current_database() as name")["name"] != DB or one(
            c, "select 1 from pg_class where relnamespace='public'::regnamespace"
        ):
            raise SystemExit("首次初始化仅允许空白的 wkg_local，不清空已有数据。")
    folder.mkdir(mode=0o700, parents=True)
    save(folder / "master", secrets.token_urlsafe(48))
    save(
        folder / "registry.json",
        json.dumps(
            {
                REF: dict(
                    instance_id="offline",
                    space_ref="1",
                    identity_mode="tenant",
                    secret_version=1,
                    base_url=f"https://{HOST}/api/v1",
                    api_key=secrets.token_urlsafe(40),
                )
            }
        ),
    )
    schema(True)
    gate("open", REF)

    def command(action, target, version=0, **fields):
        return apply(
            dict(action=action, id=target, op_id=uid(), expected_version=version, **fields),
            REF,
            runtime=dict(transport=httpx.MockTransport(catalog), simulate=True),
        )

    command("subject.sync", "local-user", source=REF, kind="person", external_id="local-user")
    command("subject.enable", "local-user", 1)
    command("connection.bind", "local-space", proof_ref=REF)
    confirm(
        REF,
        dict(
            subject_id="local-user",
            connection_id="local-space",
            connection_version=1,
            billing_ref="demo-only",
            allocation_ref="offline",
            revision=0,
            evidence_ref="synthetic-local-only",
        ),
    )
    command(
        "grant.publish",
        "local-read",
        subject_id="local-user",
        connection_id="local-space",
        allow_read=True,
        allow_write=False,
        allow_shared_read=False,
        kb_scope_mode="selected",
        allowed_kb_ids=["demo"],
    )
    receipt = command(
        "key.issue",
        "local-key",
        grant_id="local-read",
        app_instance=REF,
        recipient_ref=REF,
        read_only=True,
        expires_at=(now() + timedelta(days=30)).isoformat(),
    )
    save(folder / "business.json", json.dumps({"business_key": receipt["business_key"]}))
    command("key.acknowledge", "local-key", 1, recipient_ref=REF)
    print("本地调试库已初始化。只读业务凭证保存在 .local/wkg/business.json，有效期 30 天。")
