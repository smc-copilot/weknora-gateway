import argparse
import getpass
import json
import os
import secrets
import sys
import time

from .admin import apply
from .core import Error, audit, clean_json, compact, db, ident, schema
from .files import LIMIT, stage
from .ops import ack, events, gate, metrics
from .write import inspect_receipt


def execute():
    ap = argparse.ArgumentParser(prog="wkg")
    commands = ap.add_subparsers(dest="command", required=True)
    for name in [
        "master",
        "migrate",
        "schema",
        "close",
        "checkpoint",
        "apply",
        "ack",
        "receipt",
        "tools",
        "inventory",
    ]:
        commands.add_parser(name)
    command = commands.add_parser("open")
    command.add_argument("--checkpoint")
    command = commands.add_parser("stage")
    command.add_argument("key_id")
    command.add_argument("filename")
    command = commands.add_parser("events")
    command.add_argument("--after", type=int, default=0)
    command.add_argument("--limit", type=int, default=100)
    command = commands.add_parser("metrics")
    command.add_argument("start")
    command.add_argument("end")
    command = commands.add_parser("config-check")
    command.add_argument("--env-file", required=True)
    command = commands.add_parser("instance-check")
    command.add_argument("--env-file", required=True)
    command.add_argument("--proof")
    command.add_argument("--run-id", required=True)
    command.add_argument("--approval-file")
    command.add_argument("--simulate", action="store_true")
    command.add_argument("--mapping-file")
    command = commands.add_parser("workspace-resolve")
    command.add_argument("--env-file", required=True)
    command.add_argument("--run-id", required=True)
    command.add_argument("--approval-file")
    command.add_argument("--simulate", action="store_true")
    command.add_argument("--mapping-file")
    command.add_argument("--registry-file")
    command = commands.add_parser("workspace-ensure-key")
    command.add_argument("--env-file", required=True)
    command.add_argument("--run-id", required=True)
    command.add_argument("--approval-file")
    command.add_argument("--simulate", action="store_true")
    command.add_argument("--mapping-file")
    command.add_argument("--registry-file", required=True)
    command = commands.add_parser("resource-handoff")
    command.add_argument("--env-file", required=True)
    command.add_argument("--run-id", required=True)
    command.add_argument("--mapping-file", required=True)
    command.add_argument("--user-id", required=True)
    command.add_argument("--space-name", required=True)
    command.add_argument("--approval-file")
    command.add_argument("--simulate", action="store_true")
    command = commands.add_parser("space-ensure")
    command.add_argument("--run-id", required=True)
    command.add_argument("--approval-file")
    command.add_argument("--mapping-file", required=True)
    command.add_argument("--store-file", required=True)
    command.add_argument("--simulate", action="store_true")
    a = ap.parse_args()
    name = a.command
    if name == "config-check":
        from .opsenv import ConfigError, check_config

        try:
            return check_config(a.env_file)
        except ConfigError as exc:
            raise Error(exc.code, exit_code=3) from None
    if name == "instance-check":
        from .instance import check_instance

        email = None
        if not sys.stdin.isatty():
            raw = sys.stdin.buffer.read()
            if raw.strip():
                from .workspace import parse_email_input

                try:
                    email = parse_email_input(raw)
                except (ValueError, json.JSONDecodeError):
                    raise Error("WAIT_USER_EMAIL", exit_code=3) from None
        body, code = check_instance(
            a.env_file,
            a.proof,
            a.run_id,
            a.approval_file,
            simulate=a.simulate,
            mapping_file=a.mapping_file,
            email=email,
        )
        if code:
            raise Error(body["code"], exit_code=code)
        return body
    if name in ("workspace-resolve", "workspace-ensure-key"):
        from .workspace import ensure_workspace_key, parse_email_input, resolve_workspace

        try:
            payload = {"email": parse_email_input(sys.stdin.buffer.read())}
        except (ValueError, json.JSONDecodeError) as exc:
            code = "WAIT_USER_EMAIL" if str(exc) == "WAIT_USER_EMAIL" else "INPUT_INVALID"
            err = Error(code, exit_code=3)
            err.details["body"] = {"code": code, "status": "BLOCKED", "user_id": None, "tenant_id": None}
            raise err from None
        worker = resolve_workspace if name == "workspace-resolve" else ensure_workspace_key
        body, code = worker(
            a.env_file,
            payload,
            a.run_id,
            a.approval_file,
            simulate=a.simulate,
            mapping_file=a.mapping_file,
            registry_file=a.registry_file,
        )
        if code:
            err = Error(body["code"], exit_code=code)
            err.details["body"] = body
            raise err
        return body
    if name == "resource-handoff":
        from pathlib import Path

        from .resource import handoff_mapping

        approval = {}
        if a.approval_file and Path(a.approval_file).is_file():
            approval = json.loads(Path(a.approval_file).read_text(encoding="utf-8"))
        body, code, _mapping = handoff_mapping(
            a.env_file,
            a.mapping_file,
            approval,
            a.user_id,
            a.space_name,
            simulate=a.simulate,
        )
        if code:
            raise Error(body["code"], exit_code=code)
        return body
    if name == "space-ensure":
        from pathlib import Path

        from .instance import load_approval
        from .provision import ensure_space_key

        mapping = json.loads(Path(a.mapping_file).read_text(encoding="utf-8"))
        approval = load_approval(a.approval_file, a.run_id) or {}
        if a.approval_file and Path(a.approval_file).is_file():
            approval = json.loads(Path(a.approval_file).read_text(encoding="utf-8"))
        body, code = ensure_space_key(
            mapping, a.store_file, approval, simulate=a.simulate
        )
        if code:
            raise Error(body["code"], exit_code=code)
        return body
    if name == "master":
        return secrets.token_urlsafe(48)
    if name == "tools":
        from .tools import TOOLS

        return list(TOOLS.values())
    if name in ("migrate", "schema"):
        return schema(name == "migrate")
    actor = ident(os.environ.get("WKG_ACTOR") or getpass.getuser())
    if name in ("checkpoint", "close", "open"):
        from pathlib import Path

        mark = clean_json(Path(a.checkpoint).read_bytes()) if getattr(a, "checkpoint", None) else None
        return gate(name, actor, mark)
    if name == "inventory":
        from .ops import inventory

        return inventory(actor)
    if name == "stage":
        return stage(a.key_id, a.filename, sys.stdin.buffer.read(LIMIT + 1), actor)
    if name == "events":
        return events(a.after, a.limit)
    if name == "metrics":
        return metrics(a.start, a.end)
    d = clean_json(sys.stdin.buffer.read())
    if name == "ack":
        return ack(d["seq"], d["checksum"])
    if name == "apply":
        try:
            return apply(d, actor)
        except Exception as e:
            with db() as c:
                audit(
                    c, "management.denied", e.code if isinstance(e, Error) else "FAILED", actor=actor
                )
            raise
    if name == "receipt":
        until = time.monotonic() + (300 if d.pop("wait", False) is True else 0)
        while True:
            try:
                return inspect_receipt(actor=actor, **d)
            except Error as exc:
                if exc.code not in ("UNVERIFIED", "DOCUMENT_NOT_READY") or time.monotonic() >= until:
                    raise
                time.sleep(5)


def main():
    try:
        value = execute()
        print(value if isinstance(value, str) else compact(value))
    except Exception as e:
        code = e.code if isinstance(e, Error) else "INPUT_OR_STORAGE_ERROR"
        body = e.details.get("body") if isinstance(e, Error) else None
        print(compact(body or {"code": code, "type": type(e).__name__}), file=sys.stderr)
        raise SystemExit(e.details.get("exit_code", 1) if isinstance(e, Error) else 1) from None


if __name__ == "__main__":
    main()
