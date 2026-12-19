"""Evaluate the 78 PRD oracles against a restricted evidence bundle, offline.
Never invokes shell commands from the evidence. Returns 1 on missing evidence.
"""

import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
ACCEPTANCE = REPO / "prd" / "WKG-PH01-Acceptance-v2.0.json"


def require(b):
    if not b:
        raise ValueError("invalid or missing evidence")


def check_snapshots():
    data = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    snapshots = data.get("source_snapshots") or {}
    require(len(snapshots) == 4)
    for relative, digest in snapshots.items():
        path = REPO / relative
        require(path.is_file())
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest)


def read_specs():
    check_snapshots()
    data = json.loads(ACCEPTANCE.read_text(encoding="utf-8"))
    specs = {}
    for case in data["cases"]:
        k = case["acceptance_id"]
        if k.startswith("A-REL-"):
            continue
        require(k not in specs)
        specs[k] = {
            "oracle": case["oracle"],
            "req": case["requirement_ids"][0],
            "prd": case["prd_ref"],
            "command": case["command"],
            "file": case["artifact"],
            "protocol_consumer_required": case.get("protocol_consumer_required") is True,
        }
    require(len(specs) == 78)
    return specs


def evaluate(oracle, actual, refs):
    def normalized(x):
        return json.dumps(x, sort_keys=True, allow_nan=False)

    for field, op, value in oracle["all"]:
        x = actual[field]
        if isinstance(value, dict) and "ref" in value:
            value = refs[value["ref"]]
            require(value is not None)
        if op in ("eq", "ne"):
            require((normalized(x) == normalized(value)) == (op == "eq"))
        else:
            require(op in ("set_eq", "subset_or_member") and isinstance(value, list))
            if op == "set_eq":
                require(isinstance(x, list))
            a = set(map(normalized, x if isinstance(x, list) else [x]))
            b = set(map(normalized, value))
            require(a == b if op == "set_eq" else bool(a) and a <= b)


def local(root, relative):
    f = Path(relative)
    require(
        not f.is_absolute()
        and ".." not in f.parts
        and f.as_posix() == relative
        and "\\" not in relative
    )
    p = root
    for step in f.parts:
        p = p / step
        require(not p.is_symlink())
    if not p.exists():
        raise FileNotFoundError()
    require(p.is_file() and p.stat().st_size > 0)
    return p


def check_one(k):
    root = Path(os.getenv("WKG_EVIDENCE_ROOT", ROOT))
    spec = read_specs()[k]
    result = json.loads(local(root, spec["file"]).read_bytes())
    require(
        result["acceptance_id"] == k
        and result["requirement_ids"] == [spec["req"]]
        and result["test_ids"] == ["TEST-" + k]
        and result["evidence_id"] == "EVID-" + k
        and result["prd_ref"] == spec["prd"]
    )
    require(
        result["status"] == "PASS"
        and type(result["exit_code"]) is int
        and result["exit_code"] == 0
        and result["command"] == spec["command"]
    )
    for key in (
        "repo",
        "branch",
        "timestamp",
        "tool_version",
        "run_id",
        "environment",
        "consumer",
        "case_id",
        "reviewer",
        "code_ref",
        "change_ref",
    ):
        require(result[key])
    require(re.fullmatch("[0-9a-f]{40}", result["commit_sha"]))
    for key in ("candidate_digest", "pre_digest", "post_digest"):
        require(re.fullmatch("[0-9a-f]{64}", result[key]))
    oracle = result["oracle"]
    require(oracle["passed"] is True and oracle["expected"] == spec["oracle"])
    evaluate(spec["oracle"], oracle["actual"], oracle.get("refs", {}))
    require(result["evidence_files"])
    for artifact in result["evidence_files"]:
        f = local(root, artifact["relative_path"])
        require(
            f.stat().st_size == artifact["bytes"]
            and artifact["access_class"]
            and artifact["capture_time"]
        )
        require(hashlib.sha256(f.read_bytes()).hexdigest() == artifact["sha256"])
    if spec.get("protocol_consumer_required"):
        consumer = result.get("protocol_consumer")
        if isinstance(consumer, dict):
            name = consumer.get("runner_id") or consumer.get("name")
        else:
            name = consumer
        require(isinstance(name, str) and name and name not in {"octop", "hermes", "dify"})
    return result["candidate_digest"], result["commit_sha"], result["repo"]


def main():
    check_snapshots()
    failed = []
    missing = []
    builds = set()
    for k in read_specs():
        try:
            builds.add(check_one(k))
        except FileNotFoundError:
            missing.append(k)
        except (ValueError, KeyError, TypeError, OSError):
            failed.append(k)
    ok = not failed and not missing and len(builds) == 1
    print(
        json.dumps(
            dict(
                required=78,
                missing=missing,
                invalid=failed,
                candidates=len(builds),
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
