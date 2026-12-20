"""First-run configuration for Compose. Reads secrets from a private terminal."""

import getpass
import json
import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit


def _existing_env_hint(root):
    env_path = root / ".env"
    if not env_path.is_file():
        return False
    print("已有 .env，不会覆盖。请人工追加缺失字段。")
    return True


def main():
    root = Path.cwd()
    if not (root / "compose.yaml").is_file():
        raise SystemExit("请从工程根目录启动。已有 private 或 .env 不会被覆盖。")
    kept_env = _existing_env_hint(root)
    if (root / "private").exists():
        raise SystemExit("请从工程根目录启动。已有 private 或 .env 不会被覆盖。")
    base = ""
    env_path = root / ".env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("WEKNORA_BASE_URL="):
                base = line.split("=", 1)[1].strip().strip("'")
    if not base:
        base = input("WeKnora API 地址（HTTPS，含 /api/v1） ").strip().rstrip("/")
    url = urlsplit(base)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.query
        or url.fragment
        or not url.path.endswith("/api/v1")
    ):
        raise SystemExit("地址不符合要求")
    space = input("经核对的上游空间 tenant_id（仅运维登记） ").strip()
    if not space.isdigit() or int(space) <= 0:
        raise SystemExit("空间标识应为正整数")
    mode = input("身份模式 tenant / direct / signed [tenant] ").strip() or "tenant"
    if mode not in ("tenant", "direct", "signed"):
        raise SystemExit("未知身份模式")
    token = getpass.getpass("WeKnora 空间 API Key（隐藏输入） ").strip()
    if not token:
        raise SystemExit("缺少空间凭证")
    item = dict(
        instance_id="primary",
        base_url=base,
        space_ref=space,
        api_key=token,
        secret_version=1,
        identity_mode=mode,
        verified_write_ids=[],
        url_hosts=[],
        fetch_policy_verified=False,
    )
    if mode != "tenant":
        item["subject_id"] = input("要绑定的网关主体 ID ").strip()
        item["external_user_id"] = input("已核实的外部身份 ").strip()
    if mode == "signed":
        item["signing_key"] = getpass.getpass("上游 HS256 签名密钥（至少 32 个字符） ")
        if len(item["signing_key"]) < 32:
            raise SystemExit("签名密钥长度不足")
    os.umask(0o077)
    private = root / "private"
    private.mkdir()
    app = private / "app"
    app.mkdir()
    pg = private / "db"
    pg.mkdir()
    password = secrets.token_urlsafe(36)
    for path, value in [
        (app / "master", secrets.token_urlsafe(48)),
        (app / "dsn", f"postgresql://wkg:{password}@db:5432/gateway"),
        (app / "registry.json", json.dumps({"proof1": item}, indent=2)),
        (pg / "admin", secrets.token_urlsafe(48)),
        (pg / "app", password),
    ]:
        path.write_text(value + "\n")
    for path in pg.iterdir():
        path.chmod(0o444)
    uid = getattr(os, "getuid", lambda: 10001)() or 10001
    gid = getattr(os, "getgid", lambda: 10001)() or 10001
    if getattr(os, "getuid", lambda: -1)() == 0:
        for f in [app, *app.iterdir()]:
            os.chown(f, uid, gid)
    if not kept_env:
        (root / ".env").write_text(
            "WKG_UID={uid}\nWKG_GID={gid}\nWKG_PORT=8765\n"
            "WEKNORA_BASE_URL=\nWEKNORA_ADMIN_USERNAME=\n"
            "WEKNORA_ADMIN_PASSWORD=\nWEKNORA_PLATFORM_API_KEY=\n".format(uid=uid, gid=gid)
        )
    print("已创建 private。已有 .env 不会被覆盖。请离线备份，不得提交。")


if __name__ == "__main__":
    main()
