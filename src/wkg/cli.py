import argparse
import getpass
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
    a = ap.parse_args()
    name = a.command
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
        print(compact({"code": code, "type": type(e).__name__}), file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
