import asyncio
import io

import httpx
import pytest
from conftest import Peer, cmd
from pypdf import PdfWriter

from wkg import write
from wkg.core import db, one
from wkg.files import stage
from wkg.server import housekeeping


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("explicit_shared", "TARGET_INVALID"),
        ("default_disappears", "TARGET_INVALID"),
        ("shared_timeout", "SCOPE_INCOMPLETE"),
    ],
)
def test_rejected_file_is_cleared(peer, upstream, monkeypatch, case, expected):
    account = peer.account
    if case == "default_disappears":
        cmd("grant.publish", account["g"], 1, **account["policy"], default_write_kb_id="a")
        peer = Peer(peer.client, account)
    data = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.write(data)

    def upload_ref(name):
        return stage(account["k"], name, data.getvalue(), "qa")["attachment_ref"]

    ref = upload_ref("probe.pdf")
    unrelated = upload_ref("unrelated.pdf")

    def state(key):
        with db() as c:
            return one(
                c,
                "SELECT payload IS NULL AS cleared, expires <= now() AS expired "
                "FROM attachments WHERE ref=%s",
                key,
            )

    initial = {"cleared": False, "expired": False}
    assert state(ref) == initial
    if case == "default_disappears":
        original = upstream.handle

        def no_own_bases(request):
            if request.url.path == "/api/v1/knowledge-bases":
                return httpx.Response(200, json={"success": True, "data": []})
            return original(request)

        monkeypatch.setattr(upstream, "handle", no_own_bases)
        args = {}
    elif case == "shared_timeout":
        upstream.fail_shared = True
        args = {"knowledge_base_id": "a"}
    else:
        args = {"knowledge_base_id": "s"}

    def forbid_consume(*args, **kwargs):
        pytest.fail("a rejected target must not read the file")

    monkeypatch.setattr(write, "consume", forbid_consume)
    out = peer.call("upload_document", attachment_ref=ref, **args)
    assert out["code"] == expected
    assert upstream.posts == 0
    assert state(unrelated) == initial
    current = state(ref)
    assert current is not None and current["cleared"], current


def test_housekeeping_retries_within_sixty_seconds(monkeypatch):
    seen = []

    async def stop_after_delay(delay):
        seen.append(delay)
        raise asyncio.CancelledError

    monkeypatch.setattr("wkg.server.maintain", lambda: None)
    monkeypatch.setattr("wkg.server.asyncio.sleep", stop_after_delay)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(housekeeping())
    assert seen == [30]
