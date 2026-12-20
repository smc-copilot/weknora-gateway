"""Standard MCP client against a running gateway. Simulated upstream only."""

import json
import os
import socket
import ssl
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path

import httpx
import pytest
from conftest import seed
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
UPSTREAM = "native-protocol"


class NativeStub(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, data):
        body = json.dumps({"success": True, "data": data}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("X-API-Key") != UPSTREAM:
            self.send_error(401)
            return
        if self.path == "/api/v1/knowledge-bases":
            self.send_json([dict(id="a", type="document", tenant_id=1, name="own")])
        elif self.path == "/api/v1/shared-knowledge-bases":
            self.send_json([dict(knowledge_base=dict(id="s", name="shared", tenant_id=2))])
        else:
            self.send_error(404)

    def do_POST(self):
        self.send_error(404)


def _cert(folder):
    key_path = folder / "key.pem"
    cert_path = folder / "ca.pem"
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1"))]), False)
        .sign(key, hashes.SHA256())
    )
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key_path, cert_path


def _rpc(client, url, token, method, params, session=None, protocol=None, notify=False):
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    if protocol:
        headers["MCP-Protocol-Version"] = protocol
    payload = {"jsonrpc": "2.0", "method": method, "params": params}
    if not notify:
        payload["id"] = 1
    return client.post(url, json=payload, headers=headers)


@pytest.fixture
def protocol_stack(database, tmp_path):
    key, cert = _cert(tmp_path)
    stub = ThreadingHTTPServer(("127.0.0.1", 0), NativeStub)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    stub.socket = context.wrap_socket(stub.socket, server_side=True)
    threading.Thread(target=stub.serve_forever, daemon=True).start()
    registry = tmp_path / "registry.json"
    registry.touch(mode=0o600, exist_ok=False)
    registry.write_text(
        json.dumps(
            {
                "P": dict(
                    api_key=UPSTREAM,
                    instance_id="dev",
                    space_ref="1",
                    base_url=f"https://127.0.0.1:{stub.server_port}/api/v1",
                    identity_mode="tenant",
                    secret_version=1,
                    verified_write_ids=["a"],
                    fetch_policy_verified=True,
                    url_hosts=["example.com"],
                ),
                "Q": dict(
                    api_key=UPSTREAM,
                    instance_id="dev",
                    space_ref="1",
                    base_url=f"https://127.0.0.1:{stub.server_port}/api/v1",
                    identity_mode="tenant",
                    secret_version=1,
                    verified_write_ids=["a"],
                    fetch_policy_verified=False,
                    url_hosts=[],
                ),
            }
        ),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env.update(
        WKG_REGISTRY=str(registry),
        WKG_CA_FILE=str(cert),
        WKG_DATABASE_URL=os.environ["WKG_DATABASE_URL"],
        WKG_MASTER_KEY=os.environ["WKG_MASTER_KEY"],
    )
    previous = {k: os.environ.get(k) for k in ("WKG_REGISTRY", "WKG_CA_FILE")}
    os.environ.update(WKG_REGISTRY=str(registry), WKG_CA_FILE=str(cert))
    accounts = {
        "read": seed(ref="P", write=False, shared=False),
        "partial": seed(ref="Q", write=True, shared=True),
        "write": seed(ref="P", write=True, shared=True),
    }
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen(
        [
            PY,
            "-m",
            "uvicorn",
            "wkg.server:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--no-access-log",
            "--log-level",
            "error",
        ],
        cwd=ROOT / "src",
        env=env,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        with httpx.Client(trust_env=False) as client:
            for _ in range(80):
                try:
                    if client.get(url + "/readyz").status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("server not ready")
        yield dict(url=url + "/mcp", accounts=accounts)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
        stub.shutdown()
        stub.server_close()
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def test_standard_mcp_protocol_suite(protocol_stack):
    url = protocol_stack["url"]
    tokens = {
        5: protocol_stack["accounts"]["read"]["token"],
        7: protocol_stack["accounts"]["partial"]["token"],
        8: protocol_stack["accounts"]["write"]["token"],
    }
    with httpx.Client(trust_env=False, timeout=10) as client:
        for protocol in ("2025-11-25", "2025-06-18"):
            for visible, token in tokens.items():
                init = _rpc(
                    client,
                    url,
                    token,
                    "initialize",
                    {
                        "protocolVersion": protocol,
                        "capabilities": {},
                        "clientInfo": {"name": "protocol-suite", "version": "1"},
                    },
                )
                assert init.status_code == 200
                session = init.headers["mcp-session-id"]
                negotiated = init.json()["result"]["protocolVersion"]
                assert negotiated == protocol
                note = _rpc(
                    client,
                    url,
                    token,
                    "notifications/initialized",
                    {},
                    session=session,
                    protocol=protocol,
                    notify=True,
                )
                assert note.status_code == 202
                listed = _rpc(
                    client, url, token, "tools/list", {}, session=session, protocol=protocol
                )
                names = [tool["name"] for tool in listed.json()["result"]["tools"]]
                assert len(names) == visible
                blob = json.dumps(listed.json())
                assert "octop" not in blob.lower()
                assert "hermes" not in blob.lower()
                assert "dify" not in blob.lower()
                deleted = client.delete(
                    url,
                    headers={
                        "Authorization": "Bearer " + token,
                        "Mcp-Session-Id": session,
                        "MCP-Protocol-Version": protocol,
                    },
                )
                assert deleted.status_code == 204
        denied = client.post(
            url,
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers={"Accept": "application/json, text/event-stream"},
        )
        assert denied.status_code == 401
