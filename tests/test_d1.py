"""D1 integration checks with real file modes and a disposable PostgreSQL instance."""

import io
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from wkg.domain.common import Error
from wkg.infrastructure import receipts as write
from wkg.infrastructure.database import db, one
from wkg.infrastructure.files import stage
from wkg.server import app, maintain


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
@pytest.mark.parametrize("which", ["WKG_REGISTRY", "WKG_DATABASE_URL_FILE"])
def test_posix_start_and_reread(database, upstream, monkeypatch, tmp_path, which):
    from conftest import seed

    from wkg.infrastructure.registry import registry

    # The readiness probe now validates the registry against live bindings.
    seed()
    registry_fixture = Path(os.environ["WKG_REGISTRY"]).read_text()
    paths = {"WKG_REGISTRY": tmp_path / "registry.json", "WKG_DATABASE_URL_FILE": tmp_path / "dsn"}
    for var, path in paths.items():
        path.touch(mode=0o600)
        path.write_text(registry_fixture if var == "WKG_REGISTRY" else os.environ["WKG_DATABASE_URL"])
        monkeypatch.setenv(var, str(path))
    for mode in (0o600, 0o400):
        paths[which].chmod(mode)
        with TestClient(app) as client:
            assert client.get("/readyz").status_code == 200
    for mode in (0o644, 0o640, 0o604):
        paths[which].chmod(mode)
        with pytest.raises(Error, match="PRIVATE_FILE"), TestClient(app):
            pass
        with pytest.raises(Error, match="PRIVATE_FILE"):
            if which == "WKG_REGISTRY":
                registry("unused")
            else:
                with db():
                    pytest.fail("read an insecure DSN")


def test_rejected_cleanup_retry(peer, upstream, monkeypatch):
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    data = io.BytesIO()
    writer.write(data)
    ref = stage(peer.account["k"], "blank.pdf", data.getvalue(), "qa")["attachment_ref"]

    def fail_once(c, ref, domain):
        c.execute("SELECT 1/0")  # PostgreSQL must roll back the savepoint.

    with monkeypatch.context() as patch:
        patch.setattr(write, "_clear_rejected", fail_once)
        out = peer.call("upload_document", attachment_ref=ref, knowledge_base_id="s")
        assert out["code"] == "TARGET_INVALID"
    with db() as c:
        row = one(c, "SELECT expires<=now() AS expired, payload FROM attachments WHERE ref=%s", ref)
        assert row["expired"] and row["payload"] is not None
    assert (
        peer.call("upload_document", attachment_ref=ref, knowledge_base_id="a")["code"]
        == "ATTACHMENT_INVALID"
    )
    assert upstream.posts == 0
    maintain()
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None


def test_schema_packaging(database):
    from wkg.infrastructure.database import schema, sha

    info = schema()
    assert info["version"] == 6 and info["digest"] == sha(
        (Path(__file__).resolve().parents[1] / "src/wkg/migrations/006.sql").read_bytes()
    )
