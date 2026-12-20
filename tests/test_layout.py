"""Offline regression tests for the flat layout and local development launcher."""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import pytest

import wkg
from scripts import candidate, local_debug
from wkg.application.ports import KnowledgeClient, ModelClient, Receipts, SessionStore
from wkg.bootstrap import knowledge
from wkg.cli import main as cli
from wkg.infrastructure import receipts, sessions
from wkg.interfaces.cli import main
from wkg.server import app
from wkg.weknora.knowledge import Native
from wkg.weknora.models import Models

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src/wkg"


def test_checkout_and_entry_points():
    assert Path(wkg.__file__).resolve().parent == PACKAGE
    assert not (ROOT / "wkg").exists()
    assert app.version == candidate.version() == wkg.__version__
    assert cli is main and app.state.knowledge is knowledge
    assert all(len(p.relative_to(PACKAGE).parts) <= 2 for p in PACKAGE.rglob("*.py"))
    assert not any("sys.modules[" in p.read_text("utf-8") for p in PACKAGE.rglob("*.py"))
    assert [p.name for p in sorted((PACKAGE / "migrations").glob("*.sql"))] == [
        f"{n:03d}.sql" for n in range(1, 6)
    ]
    assert not (PACKAGE / "testdb.py").exists()


@pytest.mark.parametrize(
    "port,impl",
    [
        (SessionStore, sessions),
        (Receipts, receipts),
        (KnowledgeClient, Native),
        (ModelClient, Models),
    ],
)
def test_concrete_ports_export_all_methods(port, impl):
    methods = [n for n, v in vars(port).items() if not n.startswith("_") and callable(v)]
    assert methods
    for name in methods:
        assert callable(getattr(impl, name, None)), (impl, name)


def test_checkout_launch_paths():
    config = ET.parse(ROOT / ".run/WKG-Local.run.xml")
    opts = {
        x.get("name"): x.get("value").replace("$PROJECT_DIR$", str(ROOT))
        for x in config.findall("configuration/option")
    }
    folder, script = Path(opts["WORKING_DIRECTORY"]), Path(opts["SCRIPT_NAME"])
    assert folder == PACKAGE and script == folder / "main.py"
    assert opts["PARAMETERS"] == ""
    run = subprocess.run(
        [sys.executable, "-I", str(script), "--help"],
        cwd=folder,
        capture_output=True,
        timeout=10,
        check=True,
    )
    assert b"--init-db" in run.stdout


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://demo:example@127.0.0.1/wk_gateway",
        "postgresql://demo:example@127.0.0.1/wk_gateway_ph01_test",
        "postgresql://demo:example@upstream.invalid/wkg_local",
        "postgresql://demo:example@127.0.0.1/wkg_local?hostaddr=192.0.2.1",
        "postgresql://demo:example@127.0.0.1/wkg_local?service=other",
        "postgresql://demo:example@127.0.0.1/wkg_local\nWEKNORA_BASE_URL=https://invalid.test",
        "not-a-dsn",
    ],
)
def test_local_profile_rejects_other_targets(tmp_path, url):
    file = tmp_path / ".env.local"
    file.write_text("WKG_LOCAL_DATABASE_URL=" + url, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        local_debug.local_dsn(file)
    assert "example" not in str(exc.value)


def test_local_profile_isolation(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "environ", os.environ.copy())
    os.environ.update(
        WKG_ADMIN_POLICY_FILE="forbidden",
        WKG_DATABASE_URL_FILE="forbidden",
        MODEL_API_KEY="forbidden",
        PGHOSTADDR="192.0.2.1",
        WEKNORA_BASE_URL="forbidden",
    )
    (tmp_path / ".env").write_text("WKG_LOCAL_DATABASE_URL=forbidden", encoding="utf-8")
    with pytest.raises(SystemExit):
        local_debug.configure(tmp_path)
    (tmp_path / ".env.local").write_text(
        "WKG_LOCAL_DATABASE_URL=postgresql://demo:example@127.0.0.1:5432/wkg_local", encoding="utf-8"
    )
    local_debug.configure(tmp_path)
    assert not any(
        k in os.environ
        for k in (
            "WKG_ADMIN_POLICY_FILE",
            "WKG_DATABASE_URL_FILE",
            "MODEL_API_KEY",
            "WEKNORA_BASE_URL",
            "PGHOSTADDR",
        )
    )
    assert "hostaddr=127.0.0.1" in os.environ["WKG_DATABASE_URL"]
    assert Path(os.environ["WKG_REGISTRY"]).parent == tmp_path / ".local/wkg"
    with httpx.Client(transport=httpx.MockTransport(local_debug.catalog)) as client:
        url = "https://wkg.invalid/api/v1/knowledge-bases"
        assert client.get(url).json()["data"][0]["id"] == "demo"
        assert client.post(url).status_code == 403
        assert client.get("https://another.invalid/api/v1/knowledge-bases").status_code == 403


def test_contracts_for_all_flat_routes():
    from wkg.interfaces.admin import ROUTES as admin
    from wkg.interfaces.rest import ROUTES as business

    spec = json.loads((ROOT / "docs/rest-v1.openapi.json").read_bytes())
    assert spec["info"]["version"] == wkg.__version__
    assert set(spec["paths"]) == (
        {"/api/v1/admin" + path for path in admin} | {"/api/v1/knowledge" + path for path in business}
    )
    assert all("post" in spec["paths"][path] for path in spec["paths"])
