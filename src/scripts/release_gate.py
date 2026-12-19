"""Aggregate original 78 evidence items plus PH-01 incremental checks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PH01 = [f"A-REL-{i:03d}" for i in range(1, 21)]


def _missing(ids):
    root = Path(os_root())
    missing = []
    for item in ids:
        path = root / "evidence" / "PRD-WKG-PH01-REL" / f"EVID-{item}" / "result.json"
        if not path.is_file():
            missing.append(item)
    return missing


def os_root():
    import os

    return os.environ.get("WKG_EVIDENCE_ROOT") or str(ROOT)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    stage = "candidate"
    if argv[:1] == ["--stage"] and len(argv) >= 2:
        stage = argv[1]
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gate import main as gate78

    original = gate78()
    needed = PH01[:18] if stage == "candidate" else PH01
    missing = _missing(needed)
    ok = original == 0 and not missing
    print(
        json.dumps(
            dict(
                stage=stage,
                original_gate=original,
                incremental_required=len(needed),
                missing=missing,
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
