"""Read-only verification for both the 78 base cases and PH01. Never runs evidence."""

import json
import os
import re
import stat
import sys
from datetime import datetime
from pathlib import Path, PureWindowsPath

if __package__:
    from . import candidate as contract
else:
    import candidate as contract

require = contract.require
canonical = contract.canonical
ROOT = contract.ROOT
ERRORS = (OSError, TypeError, ValueError, KeyError, IndexError, OverflowError, RecursionError)


def check_snapshots():
    contract.rules()


def read_specs():
    return {
        case["acceptance_id"]: case
        for case in contract.rules()["cases"]
        if not case["acceptance_id"].startswith("A-REL-")
    }


def evaluate(oracle, actual, refs):
    require(type(actual) is dict and type(refs) is dict and oracle["all"])
    for field, op, value in oracle["all"]:
        x = actual[field]
        require(x is not None or (op == "eq" and value is None))
        if isinstance(value, dict) and "ref" in value:
            value = refs[value["ref"]]
            require(value is not None)
        if op in ("eq", "ne"):
            require((canonical(x) == canonical(value)) == (op == "eq"))
        else:
            require(op in ("set_eq", "subset_or_member") and type(value) is list)
            if op == "set_eq":
                require(type(x) is list)
            items = x if isinstance(x, list) else [x]
            a, b = set(map(canonical, items)), set(map(canonical, value))
            require(len(a) == len(items) and len(b) == len(value))
            require(a == b if op == "set_eq" else bool(a) and a <= b)


def root():
    return Path(os.getenv("WKG_EVIDENCE_ROOT") or ROOT)


def local(folder, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative and ":" not in relative)
    f = Path(relative)
    require(
        not f.is_absolute()
        and not PureWindowsPath(relative).drive
        and ".." not in f.parts
        and f.parts
        and f.as_posix() == relative
    )
    require(not folder.is_symlink())
    p = folder
    for step in f.parts:
        p = p / step
        require(not p.is_symlink() and not p.is_junction())
    info = p.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_size > 0 and info.st_nlink == 1)
    return p


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip() == value


def _timestamp(text):
    require(_text(text) and datetime.fromisoformat(text).tzinfo is not None)


def _hash(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value))


def _attachments(folder, case, result):
    items = result["evidence_files"]
    require(type(items) is list and items)
    parent = Path(case["artifact"]).parent
    names = set()
    observation = None
    for meta in items:
        relative = meta["relative_path"]
        path = local(folder, relative)
        name = Path(relative)
        require(name.parent == parent and relative != case["artifact"])
        require(name.name.casefold() not in names)
        names.add(name.name.casefold())
        require(type(meta["bytes"]) is int and path.stat().st_size == meta["bytes"])
        require(_text(meta["access_class"]))
        _timestamp(meta["capture_time"])
        if name.name == "observation.json":
            raw = path.read_bytes()
            require(contract.digest(raw) == meta["sha256"])
            observation = contract.parse(raw)
        else:
            require(contract.file_hash(path) == meta["sha256"])
    require(observation is not None)
    return observation, names


def _special(result, case, manifest, obs, names):
    if case["protocol_consumer_required"]:
        consumer = result["protocol_consumer"]
        require(canonical(consumer) == canonical(obs["protocol_consumer"]))
        for k in ("runner_id", "runner_version", "endpoint_ref", "transport", "run_ref"):
            require(_text(consumer[k]))
        for k in ("runner_digest", "fixture_manifest_digest"):
            _hash(consumer[k])
        for k in ("protocol_versions", "profile_ids"):
            require(type(consumer[k]) is list and consumer[k] and all(map(_text, consumer[k])))
        require(type(consumer["session_count"]) is int and consumer["session_count"] > 0)
        require(consumer["run_ref"] == result["run_id"] and len(names) > 1)
    if case["required_from"] == "live":
        require(
            result["environment"] == "production" and obs["wheel_sha256"] == manifest["wheel_sha256"]
        )
        for field in ("approval_ref", "switch_ref", "readonly_run_id"):
            require(_text(obs[field]))
        require(len(names) > 1)
    if case["required_from"] == "handover":
        records = obs["signoffs"]
        require(type(records) is list and len(records) == 2)
        for key in ("receiver", "role", "receipt_ref", "replay_ref"):
            require(all(_text(r[key]) for r in records) and records[0][key] != records[1][key])
        for row in records:
            require(
                row["candidate_digest"] == manifest["candidate_digest"]
                and row["receiver"] != result["consumer"]
            )
            for field in ("receipt_ref", "replay_ref"):
                require(row[field] != "observation.json" and row[field].casefold() in names)
        require(len({r[k] for r in records for k in ("receipt_ref", "replay_ref")}) == 4)


def verify(folder, case, result, manifest, fixed_refs):
    """Validate one immutable result against trusted inputs, never its self-declared rules."""
    k = case["acceptance_id"]
    require(type(result["schema_version"]) is int and result["schema_version"] == 2)
    for label in (
        "acceptance_id",
        "requirement_ids",
        "test_ids",
        "evidence_id",
        "prd_ref",
        "contract_ref",
        "command",
    ):
        require(canonical(result[label]) == canonical(case[label]))
    require(result["case_id"] == k and result["status"] == "PASS")
    require(type(result["exit_code"]) is int and result["exit_code"] == 0)
    for key in (
        "repo",
        "branch",
        "tool_version",
        "run_id",
        "environment",
        "consumer",
        "reviewer",
        "code_ref",
        "change_ref",
    ):
        require(_text(result[key]))
    require(result["reviewer"].casefold() not in {"collector", result["consumer"].casefold()})
    _timestamp(result["timestamp"])
    require(re.fullmatch("[0-9a-f]{40}", result["commit_sha"]))
    for key in ("candidate_digest", "pre_digest", "post_digest"):
        _hash(result[key])
    for key in ("repo", "commit_sha", "candidate_digest"):
        require(result[key] == manifest[key])
    oracle = result["oracle"]
    require(oracle["passed"] is True and canonical(oracle["expected"]) == canonical(case["oracle"]))
    obs, names = _attachments(folder, case, result)
    for key in ("case_id", "run_id", "environment", "candidate_digest"):
        require(obs[key] == result[key])
    require(_text(obs["provenance"]) and obs["provenance"] != case["command"])
    for key, phase in (("pre_digest", "before"), ("post_digest", "after")):
        require(obs[phase] and contract.digest(canonical(obs[phase])) == result[key])
    require(type(obs["refs"]) is dict and type(obs["actual"]) is dict)
    refs = dict(obs["refs"])
    for key, expected in fixed_refs.items():
        if key in refs:
            require(canonical(refs[key]) == canonical(expected))
        if any(item[2] == {"ref": key} for item in case["oracle"]["all"]):
            refs[key] = expected
    require(canonical(oracle["refs"]) == canonical(refs))
    require(canonical(oracle["actual"]) == canonical(obs["actual"]))
    if k in ("A-REL-001", "A-REL-002"):
        require(obs["wheel_sha256"] == manifest["wheel_sha256"])
        if __package__:
            from .config_metrics import summarize
        else:
            from config_metrics import summarize
        require(canonical(summarize(k, obs)) == canonical(obs["actual"]))
    evaluate(case["oracle"], obs["actual"], refs)
    _special(result, case, manifest, obs, names)
    return result["candidate_digest"], result["commit_sha"], result["repo"]


def reviewed(folder, candidate):
    """Bind the independent review to the rules, candidate and exact result bytes.

    The release owner supplies the index digest separately. Neither collector nor
    replayer signs off, computes an approval pin for itself, or writes the index.
    """
    pin = os.getenv("WKG_REVIEW_INDEX_SHA256")
    require(pin, "REVIEW_MISSING")
    raw = local(folder, "reviewed-index.json").read_bytes()
    require(contract.digest(raw) == pin, "REVIEW_DRIFT")
    index = contract.parse(raw)
    require(index["approved"] is True and _text(index["approval_ref"]))
    require(index["rules_sha256"] == contract.RULES_SHA256, "RULES_NOT_APPROVED")
    require(index["candidate_digest"] == candidate["candidate_digest"])
    require(type(index["results"]) is dict and index["results"])
    for sha in index["results"].values():
        _hash(sha)
    return dict(candidate, reviewed_results=index["results"])


def approved_candidate():
    return reviewed(root(), contract.pinned())


def read_record(folder, case):
    raw = local(folder, case["artifact"]).read_bytes()
    return contract.parse(raw), contract.digest(raw)


def check_one(k):
    data = contract.rules()
    case = {c["acceptance_id"]: c for c in data["cases"]}[k]
    folder = root()
    record, digest = read_record(folder, case)
    approved = approved_candidate()
    require(approved["reviewed_results"].get(k) == digest, "RESULT_NOT_REVIEWED")
    return verify(folder, case, record, approved, data["approved_manifest_refs"])


def select(data, stage):
    require(stage in ("base", "candidate", "live", "handover"), "UNKNOWN_STAGE")
    if stage == "base":
        cases = [c for c in data["cases"] if not c["acceptance_id"].startswith("A-REL-")]
    else:
        stages = data["stage_order"]
        allowed = stages[: stages.index(stage) + 1]
        cases = [c for c in data["cases"] if c["required_from"] in allowed]
    require(len(cases) == len({c["acceptance_id"] for c in cases}) == data["required_counts"][stage])
    return cases


def inspect_bundle(folder, data, stage, manifest):
    cases = select(data, stage)
    passed = 0
    missing, invalid, skipped, blocked = [], [], [], []
    for case in cases:
        k = case["acceptance_id"]
        try:
            result, digest = read_record(folder, case)
        except FileNotFoundError:
            missing.append(k)
            continue
        except ERRORS:
            invalid.append(k)
            continue
        if result.get("status") == "SKIPPED":
            skipped.append(k)
        elif result.get("status") == "BLOCKED":
            blocked.append(k)
        elif manifest is None or manifest["reviewed_results"].get(k) != digest:
            invalid.append(k)
        else:
            try:
                verify(folder, case, result, manifest, data["approved_manifest_refs"])
                passed += 1
            except ERRORS:
                invalid.append(k)
    ok = manifest is not None and passed == len(cases)
    return dict(
        stage=stage,
        required=len(cases),
        passed=passed,
        missing=missing,
        invalid=invalid,
        skipped=skipped,
        blocked=blocked,
        named_downstream_required=False,
        candidate_digest=manifest["candidate_digest"] if manifest else None,
        gate="PASS" if ok else "FAIL",
        exit_code=int(not ok),
    )


def run(stage):
    try:
        data = contract.rules()
        blockers = []
        try:
            pinned = contract.pinned()
        except ERRORS:
            pinned = None
            blockers.append("MISSING_OR_INVALID_CANDIDATE")
        approved = None
        if pinned:
            try:
                approved = reviewed(root(), pinned)
            except ERRORS:
                blockers.append("REVIEW_MISSING_OR_INVALID")
        report = inspect_bundle(root(), data, stage, approved)
        report["blockers"] = blockers
        if pinned:
            report["candidate_digest"] = pinned["candidate_digest"]
    except Exception:
        report = dict(stage=stage, gate="ERROR", exit_code=2, code="CONTRACT_OR_INTERNAL_ERROR")
    print(json.dumps(report, sort_keys=True))
    return report["exit_code"]


def main():
    return run("base")


if __name__ == "__main__":
    sys.exit(main())
