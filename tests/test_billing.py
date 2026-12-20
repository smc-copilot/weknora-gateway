"""PostgreSQL and synthetic WeKnora only."""

from wkg.infrastructure.database import db, one


def test_unmatched_usage_route_stops_dispatch(peer, upstream):
    with db() as c:
        c.execute("DELETE FROM usage_routes WHERE connection_id=%s", (peer.account["c"],))
    upstream.calls.clear()
    assert peer.call("search_knowledge", query="abc")["code"] == "BILLING_NOT_READY"
    assert peer.call("write_knowledge", title="x", content="x")["code"] == "BILLING_NOT_READY"
    assert upstream.calls == []
    assert peer.call("list_knowledge_bases")["code"] == "OK"


def test_billable_audit_not_a_debit(peer, upstream):
    result = peer.call("search_knowledge", query="text")
    assert result["code"] == "OK"
    with db() as c:
        event = one(
            c,
            "SELECT data FROM events WHERE data->>'request_id'=%s ORDER BY seq DESC LIMIT 1",
            result["request_id"],
        )["data"]
        assert event["billing_ref"] == "fixture-" + peer.account["s"]
        assert "amount" not in event and "price" not in event and "charged" not in event


def test_unmanaged_account_cannot_be_reassigned(peer, upstream):
    import pytest
    from conftest import cmd

    from wkg.domain.common import Error, uid
    from wkg.infrastructure.billing import confirm

    a = peer.account
    other = uid()
    cmd("subject.sync", other, source="iam", kind="person", external_id=uid())
    cmd("subject.enable", other, 1)
    body = dict(
        connection_id=a["c"],
        connection_version=1,
        subject_id=other,
        revision=0,
        evidence_ref="synthetic",
    )
    for account, allocation in (("fixture-" + a["s"], uid()), (uid(), "fixture-" + a["c"])):
        with pytest.raises(Error, match="CREDENTIAL_REUSED"):
            confirm("test", dict(**body, billing_ref=account, allocation_ref=allocation))
    with db() as c:
        assert not one(c, "SELECT 1 FROM usage_routes WHERE subject_id=%s", other)
