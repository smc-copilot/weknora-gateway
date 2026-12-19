"""PH-01 readonly evidence replay entries. Missing originals must fail."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))


def _replay(case_id):
    from release_gate import main

    code = main(["--stage", "candidate"])
    root = Path(__file__).resolve().parents[3]
    evidence = root / "evidence" / "PRD-WKG-PH01-REL" / f"EVID-{case_id}" / "result.json"
    if not evidence.is_file():
        assert code == 1
        return
    result = json.loads(evidence.read_text(encoding="utf-8"))
    assert result.get("acceptance_id") == case_id
    assert result.get("status") == "PASS"
    assert result.get("exit_code") == 0


def test_a_rel_001():
    _replay("A-REL-001")


def test_a_rel_002():
    _replay("A-REL-002")


def test_a_rel_003():
    _replay("A-REL-003")


def test_a_rel_004():
    _replay("A-REL-004")


def test_a_rel_005():
    _replay("A-REL-005")


def test_a_rel_006():
    _replay("A-REL-006")


def test_a_rel_007():
    _replay("A-REL-007")


def test_a_rel_008():
    _replay("A-REL-008")


def test_a_rel_009():
    _replay("A-REL-009")


def test_a_rel_010():
    _replay("A-REL-010")


def test_a_rel_011():
    _replay("A-REL-011")


def test_a_rel_012():
    _replay("A-REL-012")


def test_a_rel_013():
    _replay("A-REL-013")


def test_a_rel_014():
    _replay("A-REL-014")


def test_a_rel_015():
    _replay("A-REL-015")


def test_a_rel_016():
    _replay("A-REL-016")


def test_a_rel_017():
    _replay("A-REL-017")


def test_a_rel_018(tmp_path):
    from release_gate import self_test_bundle

    assert self_test_bundle(tmp_path) == 0
    _replay("A-REL-018")


def test_a_rel_019():
    from release_gate import main

    assert main(["--stage", "live"]) == 1


def test_a_rel_020():
    from release_gate import main

    assert main(["--stage", "handover"]) == 1
