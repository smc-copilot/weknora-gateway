"""Minimal first-time issuer. Generates a pending key and a separate acknowledgement."""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def execute(args, document):
    base = (
        ["docker", "compose", "run", "--rm", "--no-deps", "-T", "gateway", "wkg"]
        if args.compose
        else [sys.executable, "-m", "wkg.cli"]
    )
    r = subprocess.run(
        base + ["apply"], input=json.dumps(document), text=True, stdout=subprocess.PIPE
    )
    if r.returncode:
        raise SystemExit("失败步骤 " + document["action"] + "。已提交的上一步保持有效。")
    return json.loads(r.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compose", action="store_true")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--kind", choices=["person", "application"], default="person")
    parser.add_argument("--app", required=True)
    parser.add_argument("--proof", default="proof1")
    parser.add_argument("--shared", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--kb", action="append")
    parser.add_argument("--default")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--suffix", default="01")
    args = parser.parse_args()
    if (
        not all(
            re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9._-]{0,31}", x)
            for x in (args.subject, args.app, args.proof, args.suffix)
        )
        or not 1 <= args.days <= 365
    ):
        raise SystemExit("标识仅限 1~32 个 ASCII 安全字符，有效期需在 1~365 天")
    if args.default and not args.write:
        raise SystemExit("默认库要求 --write")
    os.umask(0o077)
    prefix = args.subject + "." + args.app
    import hashlib

    tag = hashlib.sha256(json.dumps([args.subject, args.app, args.proof]).encode()).hexdigest()[:16]
    grant = "g-" + tag
    key = "k-" + tag + "-" + args.suffix
    out = Path("private/delivery")
    out.mkdir(exist_ok=True, parents=True)
    dest = out / (key + ".json")
    if dest.exists():
        raise SystemExit("本次凭证交付文件已存在，不会覆盖")
    connection = "space-" + args.proof

    def cmd(action, target, version=0, **kw):
        data = dict(
            action=action, id=target, expected_version=version, op_id=action + "." + target, **kw
        )
        return execute(args, data)

    cmd("subject.sync", args.subject, source="operator", kind=args.kind, external_id=args.subject)
    cmd("subject.enable", args.subject, 1)
    cmd("connection.bind", connection, proof_ref=args.proof)
    params = dict(
        allow_read=True,
        allow_write=args.write,
        allow_shared_read=args.shared,
        kb_scope_mode="selected" if args.kb else "all",
    )
    if args.kb:
        params.update(allowed_kb_ids=sorted(set(args.kb)))
    if args.default:
        params.update(default_write_kb_id=args.default)
    cmd("grant.publish", grant, subject_id=args.subject, connection_id=connection, **params)
    expiry = (
        datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=args.days)
    ).isoformat()
    print("交付对象", prefix, "授权", grant, "凭证 ID", key)
    value = cmd(
        "key.issue",
        key,
        grant_id=grant,
        app_instance=args.app,
        recipient_ref=args.app,
        expires_at=expiry,
    )
    if "business_key" not in value:
        raise SystemExit("该凭证已发放且无法再读取。撤销旧凭证后再指定新 --suffix。")
    with dest.open("x") as f:
        json.dump(dict(key_id=key, business_key=value["business_key"], expires_at=expiry), f)
    confirm = out / (key + ".ack.json")
    with confirm.open("x") as f:
        json.dump(
            dict(
                action="key.acknowledge",
                op_id="ack." + key,
                id=key,
                expected_version=1,
                recipient_ref=args.app,
            ),
            f,
        )
    print("仅一次密钥交付", dest)
    print("确认接收后，将下列文件通过标准输入交给 wkg apply", confirm)


if __name__ == "__main__":
    main()
