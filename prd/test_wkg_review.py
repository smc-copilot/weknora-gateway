"""Review probes for WKG master a31d7a3. Use src/tests/ and a disposable WKG_TEST_DATABASE_URL.

The cleanup cases assert the PRD expectation. The other checks document existing
behavior pending product review. Uses the repository's simulated WeKnora fixture.
"""

import io

import httpx
import pytest
from conftest import Peer, cmd
from pypdf import PdfWriter

from wkg.core import db, one
from wkg.files import stage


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
    out = peer.call("upload_document", attachment_ref=ref, **args)
    assert out["code"] == expected
    assert upstream.posts == 0
    assert state(unrelated) == initial
    current = state(ref)
    print(case, out["code"], current, "upstream writes", upstream.posts)
    # No cleanup fault injected. Under normal storage the content should be gone.
    assert current is None or current["cleared"]


def test_page2_observation(peer):
    first = peer.call("read_document", knowledge_id="doc", page_size=1)
    assert first["truncated"] and first["next_cursor"]
    last = peer.call("read_document", knowledge_id="doc", page_size=1, cursor=first["next_cursor"])
    assert last["code"] == "OK"
    print("last page", last["truncated"], last["next_cursor"], last.get("has_more", "missing"))
    assert last["next_cursor"] is None and not last["truncated"]


def test_def002_current_behavior(peer, upstream):
    upstream.fail_shared = True
    cases = [
        ("search_knowledge", {"scope": "own", "query": "text"}, "OK"),
        ("read_document", {"knowledge_id": "doc"}, "SCOPE_INCOMPLETE"),
        ("get_document_status", {"knowledge_id": "doc"}, "SCOPE_INCOMPLETE"),
        (
            "write_knowledge",
            {"knowledge_base_id": "a", "title": "demo", "content": "text"},
            "SCOPE_INCOMPLETE",
        ),
    ]
    for tool, args, expected in cases:
        observed = peer.call(tool, **args)["code"]
        print(tool, observed)
        assert observed == expected
    assert upstream.posts == 0
