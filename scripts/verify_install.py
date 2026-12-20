"""Installed-wheel smoke against the configured PostgreSQL database. Requires openssl."""

import asyncio
import json
import os
import secrets
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = secrets.token_urlsafe(40)
PY = sys.executable


class NativeStub(BaseHTTPRequestHandler):
    created = False

    def log_message(self, *args):
        pass

    def send(self, data):
        assert self.headers["X-API-Key"] == UPSTREAM
        assert not self.headers.get("Authorization")
        body = json.dumps({"success": True, "data": data}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/v1/knowledge-bases":
            self.send([dict(id="a", type="document", tenant_id=12, name="own")])
        elif self.path == "/api/v1/shared-knowledge-bases":
            self.send([dict(knowledge_base=dict(id="s", name="shared", tenant_id=90))])
        elif self.path == "/api/v1/knowledge/d" and NativeStub.created:
            self.send(dict(id="d", knowledge_base_id="a", parse_status="completed"))
        else:
            self.send_error(404)

    def do_POST(self):
        assert self.path == "/api/v1/knowledge-bases/a/knowledge/manual"
        assert not NativeStub.created
        assert json.loads(self.rfile.read(int(self.headers["Content-Length"]))) == {
            "title": "t",
            "content": "marker",
            "status": "publish",
        }
        NativeStub.created = True
        self.send(dict(id="d", knowledge_base_id="a"))


async def manual(url, token):
    async with httpx.AsyncClient(
        headers={"Authorization": "Bearer " + token}, trust_env=False
    ) as client:
        async with streamable_http_client(url, http_client=client) as (r, w, _):
            async with ClientSession(r, w) as s:
                info = await s.initialize()
                assert info.serverInfo.version == "0.3.0rc3"
                data = await s.call_tool("write_knowledge", {"title": "t", "content": "marker"})
                assert data.structuredContent["code"] == "ACCEPTED"
                status = await s.call_tool("get_document_status", {"knowledge_id": "d"})
                assert status.structuredContent["parse_status"] == "PARSED"


def verify(folder, dsn):
    def run(*args, stdin=None):
        subprocess.run([PY, *args], cwd=folder, env=env, input=stdin, check=True)

    key = folder / "key.pem"
    cert = folder / "ca.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-keyout",
            key,
            "-out",
            cert,
            "-subj",
            "/CN=127.0.0.1",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
        ],
        check=True,
        stderr=subprocess.DEVNULL,
    )
    stub = ThreadingHTTPServer(("127.0.0.1", 0), NativeStub)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    stub.socket = context.wrap_socket(stub.socket, server_side=True)
    threading.Thread(target=stub.serve_forever, daemon=True).start()
    api = f"https://127.0.0.1:{stub.server_port}/api/v1"
    config = folder / "registry.json"
    config.write_text(
        json.dumps(
            {
                "proof1": dict(
                    base_url=api,
                    api_key=UPSTREAM,
                    instance_id="unit",
                    space_ref="12",
                    secret_version=1,
                    identity_mode="tenant",
                    url_hosts=[],
                )
            }
        )
    )
    if os.name == "posix":
        os.chmod(config, 0o600)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WKG_") and k != "PYTHONPATH"}
    env.update(
        WKG_DATABASE_URL=dsn,
        WKG_REGISTRY=str(config),
        WKG_MASTER_KEY=secrets.token_urlsafe(48),
        WKG_CA_FILE=str(cert),
        WKG_ACTOR="test",
    )
    run("-m", "wkg.cli", "migrate")
    run("-m", "wkg.cli", "open")
    run(
        ROOT / "scripts/enroll.py",
        "--subject",
        "test",
        "--app",
        "sdk",
        "--write",
        "--shared",
        "--default",
        "a",
    )
    run(
        "-c",
        "from wkg.infrastructure.billing import confirm; confirm('test',dict(connection_id='space-proof1',connection_version=1,subject_id='test',revision=0,billing_ref='local-fixture',allocation_ref='fixture-only',evidence_ref='synthetic-offline'))",
    )
    ack = next(folder.glob("private/delivery/*.ack.json"))
    run("-m", "wkg.cli", "apply", stdin=ack.read_bytes())
    token_file = ack.with_name(ack.name.replace(".ack.json", ".json"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    url = f"http://127.0.0.1:{port}"
    srv = subprocess.Popen(
        [
            PY,
            "-m",
            "uvicorn",
            "wkg.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            port,
            "--no-access-log",
            "--log-level",
            "error",
        ],
        cwd=folder,
        env=env,
    )
    try:
        with httpx.Client(trust_env=False) as client:
            for _ in range(160):
                try:
                    if client.get(url + "/readyz").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)
            else:
                raise RuntimeError("server not ready")
        run(ROOT / "scripts/smoke.py", "--endpoint", url + "/mcp", "--key-file", token_file)
        token = json.loads(token_file.read_text())["business_key"]
        with httpx.Client(trust_env=False, headers={"Authorization": "Bearer " + token}) as client:
            bases = client.post(url + "/api/v1/knowledge/bases", json={})
            assert bases.status_code == 200 and bases.json()["code"] == "OK", bases.status_code
            admin = client.post(url + "/api/v1/admin/resources/status", json={})
            assert admin.status_code == 401, admin.status_code
        asyncio.run(manual(url + "/mcp", token))
        print(
            "PASS installed wheel, TLS upstream fixture, MCP read/write and status, REST read and admin isolation"
        )
    finally:
        srv.terminate()
        srv.wait(timeout=10)
        stub.shutdown()
        stub.server_close()


def load_test_dsn():
    sys.path.insert(0, str(ROOT))
    from scripts.testdb import TestDbUnsafe, isolated_dsn

    try:
        return isolated_dsn()
    except TestDbUnsafe as exc:
        raise SystemExit(str(exc)) from None


def main():
    sys.path.insert(0, str(ROOT))
    from scripts.testdb import isolate_process_env

    isolate_process_env()
    install_db = os.environ.get("WKG_INSTALL_DBNAME")
    if not install_db or install_db == os.environ.get("WKG_RUNTIME_DBNAME"):
        raise SystemExit("INSTALL_DB_REQUIRED")
    if os.environ.get("WKG_TEST_DBNAME") != install_db:
        raise SystemExit("INSTALL_DB_REQUIRED")
    dsn = load_test_dsn()
    from scripts.testdb import reset_public

    reset_public(dsn)
    with tempfile.TemporaryDirectory() as t:
        verify(Path(t), dsn)


if __name__ == "__main__":
    main()
