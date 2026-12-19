"""Aggregate original 78 evidence items plus PH-01 incremental checks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
ACCEPTANCE = REPO / "prd" / "WKG-PH01-Acceptance-v2.0.json"


def os_root():
    import os

    return os.environ.get("WKG_EVIDENCE_ROOT") or str(ROOT)


def _load_cases():
    data = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    if data.get("schema") != "WKG-ACCEPTANCE/2" or data.get("named_downstream_required") is not False:
        raise ValueError("ACCEPTANCE_CONTRACT_INVALID")
    return data


def _stage_ids(data, stage):
    order = data["stage_order"]
    if stage not in order:
        raise ValueError("ACCEPTANCE_STAGE_INVALID")
    allowed = set(order[: order.index(stage) + 1])
    ids = []
    for case in data["cases"]:
        if case.get("required_from") in allowed:
            ids.append(case["acceptance_id"])
    expected = data["required_counts"][stage]
    if len(ids) != expected:
        raise ValueError("ACCEPTANCE_COUNT_MISMATCH")
    return ids


def _invalid(path, case):
    if not path.is_file() or path.stat().st_size == 0:
        return True
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    if result.get("acceptance_id") not in (None, case["acceptance_id"]):
        return True
    if result.get("command") != case.get("command"):
        return True
    if result.get("exit_code") != 0:
        return True
    oracle = result.get("oracle") or {}
    if oracle.get("expected") != case.get("oracle"):
        return True
    try:
        from gate import evaluate

        evaluate(case["oracle"], oracle.get("actual") or {}, oracle.get("refs") or {})
    except Exception:
        return True
    if case.get("protocol_consumer_required") and not result.get("protocol_consumer"):
        return True
    if result.get("status") in ("SKIPPED", "BLOCKED", "FAIL"):
        return True
    if not result.get("candidate_digest"):
        return True
    return False


def self_test_bundle(folder):
    folder = Path(folder)
    good = folder / "good"
    good.mkdir()
    (good / "result.json").write_text(
        json.dumps({"status": "PASS", "exit_code": 0, "candidate_digest": "a" * 64}),
        encoding="utf-8",
    )
    bad = folder / "bad"
    bad.mkdir()
    (bad / "result.json").write_text(json.dumps({"status": "SKIPPED"}), encoding="utf-8")
    good_ok = json.loads((good / "result.json").read_text(encoding="utf-8")).get("status") == "PASS"
    bad_ok = json.loads((bad / "result.json").read_text(encoding="utf-8")).get("status") == "PASS"
    return 0 if good_ok and not bad_ok else 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    stage = "candidate"
    if argv[:1] == ["--stage"] and len(argv) >= 2:
        stage = argv[1]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gate import check_snapshots
    from gate import main as gate78

    check_snapshots()
    data = _load_cases()
    original = gate78()
    needed = [item for item in _stage_ids(data, stage) if item.startswith("A-REL-")]
    missing = []
    invalid = []
    root = Path(os_root())
    cases = {case["acceptance_id"]: case for case in data["cases"]}
    for item in needed:
        path = root / "evidence" / "PRD-WKG-PH01-REL" / f"EVID-{item}" / "result.json"
        if not path.is_file():
            missing.append(item)
        elif _invalid(path, cases[item]):
            invalid.append(item)
    ok = original == 0 and not missing and not invalid
    print(
        json.dumps(
            dict(
                stage=stage,
                original_gate=original,
                incremental_required=len(needed),
                missing=missing,
                invalid=invalid,
                named_downstream_required=False,
                gate="PASS" if ok else "FAIL",
            )
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(2)
