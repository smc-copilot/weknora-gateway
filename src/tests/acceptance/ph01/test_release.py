"""PH-01 local checks and later evidence replay entry."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from test_mcp_protocol import test_standard_mcp_protocol_suite as test_a_rel_015  # noqa: E402,F401
from test_ph01 import (  # noqa: E402,F401
    test_a_rel_001,
    test_a_rel_002,
    test_a_rel_007_dbname_guard,
    test_cancel_before_consume_clears,
    test_gate_checks_frozen_snapshots,
    test_h1_blocks_without_approval as test_a_rel_003,
    test_housekeeping_retries_within_sixty_seconds,
    test_rejected_file_is_cleared as test_a_rel_008,
    test_resource_handoff_simulate_and_wait,
    test_simulated_identity_and_failures,
    test_space_ensure_reuse_and_wait,
    test_verify_install_reads_only_explicit_dsn,
)
from test_testdb import test_five_target_mismatches_are_rejected as test_a_rel_007  # noqa: E402,F401
from test_workspace import (  # noqa: E402,F401
    test_ensure_with_bind_reads_back_connection as test_a_rel_005,
    test_lost_issue_response_is_unknown as test_a_rel_006,
    test_simulate_requires_transport as test_a_rel_004,
)


def _missing_evidence(case_id):
    from scripts.release_gate import main

    code = main(["--stage", "candidate"])
    assert code == 1
    return case_id


def test_a_rel_009(database):
    from wkg.core import schema

    info = schema()
    assert info["version"] >= 1


def test_a_rel_010():
    from pathlib import Path

    assert Path("wkg/001.sql").is_file() and Path("wkg/003.sql").is_file()


def test_a_rel_011(peer):
    listed = peer.call("list_knowledge_bases")
    assert listed.get("items") or listed.get("knowledge_bases") or listed.get("code") in (None, "OK")


def test_a_rel_012(peer):
    denied = peer.call("search_knowledge", query="text", knowledge_base_ids=["missing"])
    assert denied["code"] in ("ACCESS_DENIED", "TARGET_INVALID", "SCOPE_INCOMPLETE")


def test_a_rel_013(peer, upstream):
    out = peer.call("write_knowledge", knowledge_base_id="a", title="t", content="marker-rel-013")
    assert out.get("code") in (None, "OK", "ACCEPTED") or out.get("document_id") or out.get("id")
    assert upstream.posts >= 1


def test_a_rel_014(peer, upstream):
    denied = peer.call("write_knowledge", knowledge_base_id="s", title="t", content="no")
    assert denied["code"] == "TARGET_INVALID"
    assert upstream.posts == 0


def test_a_rel_016(peer):
    denied = peer.call("write_knowledge", knowledge_base_id="no-such", title="t", content="x")
    assert denied["code"] in ("TARGET_INVALID", "ACCESS_DENIED")


def test_a_rel_017():
    from scripts.gate import check_snapshots

    check_snapshots()


def test_a_rel_018():
    assert _missing_evidence("A-REL-018")


def test_a_rel_019():
    from scripts.release_gate import main

    assert main(["--stage", "live"]) == 1


def test_a_rel_020():
    from scripts.release_gate import main

    assert main(["--stage", "handover"]) == 1
