"""D1 integration checks with real file modes and a disposable PostgreSQL instance."""

import io
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from wkg import write
from wkg.core import Error, db, one
from wkg.files import stage
from wkg.server import app, maintain


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
@pytest.mark.parametrize("which", ["WKG_REGISTRY", "WKG_DATABASE_URL_FILE"])
def test_posix_start_and_reread(database, monkeypatch, tmp_path, which):
    from wkg.native import registry

    paths = {"WKG_REGISTRY": tmp_path / "registry.json", "WKG_DATABASE_URL_FILE": tmp_path / "dsn"}
    for var, path in paths.items():
        path.touch(mode=0o600)
        path.write_text("{}" if var == "WKG_REGISTRY" else os.environ["WKG_DATABASE_URL"])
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
        failed = one(
            c, "SELECT count(*) AS n FROM events WHERE data->>'code'='CLEANUP_FAILED'"
        )["n"]
        assert failed == 1
        blob = one(c, "SELECT data::text AS text FROM events WHERE data->>'code'='CLEANUP_FAILED'")[
            "text"
        ]
        assert "native-" not in blob and "%PDF" not in blob
    assert (
        peer.call("upload_document", attachment_ref=ref, knowledge_base_id="a")["code"]
        == "ATTACHMENT_INVALID"
    )
    assert upstream.posts == 0
    maintain()
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None


def test_schema_packaging(database):
    from wkg.core import schema, sha

    info = schema()
    assert info["version"] == 2 and info["digest"] == sha(Path("wkg/002.sql").read_bytes())
