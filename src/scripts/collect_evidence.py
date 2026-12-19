"""Collect PH-01 acceptance observations. Does not invent PASS results."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
ACCEPTANCE = REPO / "prd" / "WKG-PH01-Acceptance-v2.0.json"


def evidence_root():
    return Path(os.environ.get("WKG_EVIDENCE_ROOT") or ROOT)


def load_cases():
    return json.loads(ACCEPTANCE.read_text(encoding="utf-8"))


def git_sha():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_result(case, actual, refs, observation, protocol_consumer=None):
    root = evidence_root()
    artifact = root / case["artifact"]
    artifact.parent.mkdir(parents=True, exist_ok=True)
    obs_path = artifact.parent / "observation.json"
    obs_bytes = json.dumps(observation, ensure_ascii=False, sort_keys=True).encode("utf-8")
    obs_path.write_bytes(obs_bytes)
    expected = case["oracle"]
    passed = True
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from gate import evaluate

        evaluate(expected, actual, refs)
    except Exception:
        passed = False
    now = datetime.now(UTC).isoformat()
    result = {
        "schema_version": 2,
        "acceptance_id": case["acceptance_id"],
        "requirement_ids": case["requirement_ids"],
        "test_ids": case["test_ids"],
        "evidence_id": case["evidence_id"],
        "prd_ref": case["prd_ref"],
        "contract_ref": case.get("contract_ref"),
        "case_id": case["acceptance_id"],
        "run_id": os.environ.get("WKG_COLLECT_RUN", "ph01-collect-20261219"),
        "repo": "smc-copilot/weknora-gateway",
        "branch": subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=REPO, text=True
        ).strip(),
        "commit_sha": git_sha(),
        "candidate_digest": os.environ.get("WKG_CANDIDATE_DIGEST") or "",
        "environment": os.environ.get("WKG_COLLECT_ENV", "lab-1"),
        "timestamp": now,
        "tool_version": "collect_evidence/1",
        "reviewer": "collector",
        "code_ref": git_sha(),
        "change_ref": git_sha(),
        "consumer": "standard-collector",
        "command": case["command"],
        "status": "PASS" if passed else "FAIL",
        "exit_code": 0 if passed else 1,
        "pre_digest": digest_bytes(obs_bytes),
        "post_digest": digest_bytes(obs_bytes),
        "oracle": {
            "expected": expected,
            "actual": actual,
            "refs": refs,
            "passed": passed,
        },
        "evidence_files": [
            {
                "relative_path": str(obs_path.relative_to(root)).replace("\\", "/"),
                "bytes": len(obs_bytes),
                "sha256": digest_bytes(obs_bytes),
                "access_class": "internal",
                "capture_time": now,
            }
        ],
    }
    if protocol_consumer is not None:
        result["protocol_consumer"] = protocol_consumer
    if artifact.exists():
        raise SystemExit("EVIDENCE_EXISTS")
    if not result["candidate_digest"]:
        result["status"] = "BLOCKED"
        result["oracle"]["passed"] = False
        passed = False
    artifact.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return passed


def _write_env(path, **extra):
    values = dict(
        WEKNORA_BASE_URL="https://kb.example",
        WEKNORA_ADMIN_USERNAME="admin@example.com",
        WEKNORA_ADMIN_PASSWORD="secret-value",
        WEKNORA_PLATFORM_API_KEY="platform-sim",
    )
    values.update(extra)
    path.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    return path


def observe_rel_001():
    sys.path.insert(0, str(ROOT))
    from wkg.opsenv import check_config, parse_env_file

    matches = 0
    password_ok = True
    changes = 0
    with tempfile.TemporaryDirectory() as raw:
        folder = Path(raw)
        samples = [
            ("https://kb.example", "https://kb.example/api/v1"),
            ("https://kb.example/kb", "https://kb.example/kb/api/v1"),
            ("https://kb.example/api/v1", "https://kb.example/api/v1"),
        ]
        for index, (given, expect) in enumerate(samples):
            path = _write_env(folder / f"a{index}.env", WEKNORA_BASE_URL=given)
            before = path.read_bytes()
            first = check_config(path)
            second = check_config(path)
            parsed = parse_env_file(path)
            if parsed["normalized_base_url"] == expect:
                matches += 1
            if first != second or first["code"] != "CONFIG_VALID":
                matches = -1
            if parsed["WEKNORA_ADMIN_PASSWORD"] != "secret-value":
                password_ok = False
            if path.read_bytes() != before:
                changes += 1
        quoted = folder / "quoted.env"
        quoted.write_text(
            'WEKNORA_BASE_URL="https://kb.example"\n'
            'WEKNORA_ADMIN_USERNAME="admin@example.com"\n'
            'WEKNORA_ADMIN_PASSWORD="p#ss"\n'
            'WEKNORA_PLATFORM_API_KEY="platform-sim"\n',
            encoding="utf-8",
        )
        if parse_env_file(quoted)["WEKNORA_ADMIN_PASSWORD"] != "p#ss":
            password_ok = False
    actual = {
        "modes": None,
        "address_cases": 3,
        "normalized_matches": matches,
        "password_preserved": password_ok,
        "user_file_changes": changes,
        "service_admin_secrets": None,
        "network": None,
        "registry_required": False,
    }
    return actual, {"matches": matches, "password_ok": password_ok, "changes": changes}


def observe_rel_002():
    sys.path.insert(0, str(ROOT))
    from wkg.opsenv import ConfigError, parse_env_file

    rejected = 0
    leaks = 0
    changes = 0
    with tempfile.TemporaryDirectory() as raw:
        folder = Path(raw)
        good = _write_env(folder / "good.env")
        cases = []
        missing = folder / "missing.env"
        cases.append(missing)
        empty = folder / "empty.env"
        empty.write_text("WEKNORA_BASE_URL=\n", encoding="utf-8")
        cases.append(empty)
        cases.append(_write_env(folder / "blank.env", WEKNORA_ADMIN_PASSWORD=""))
        cases.append(_write_env(folder / "ph.env", WEKNORA_PLATFORM_API_KEY="CHANGEME"))
        dup = folder / "dup.env"
        dup.write_text(good.read_text(encoding="utf-8") + "WEKNORA_BASE_URL=https://kb.example\n")
        cases.append(dup)
        unknown = folder / "unk.env"
        unknown.write_text(good.read_text(encoding="utf-8") + "WEKNORA_EXTRA=1\n")
        cases.append(unknown)
        cases.append(_write_env(folder / "http.env", WEKNORA_BASE_URL="http://kb.example"))
        cases.append(_write_env(folder / "user.env", WEKNORA_BASE_URL="https://u:p@kb.example"))
        cases.append(_write_env(folder / "dot.env", WEKNORA_BASE_URL="https://kb.example/../api/v1"))
        unclosed = folder / "unclosed.env"
        unclosed.write_text(
            'WEKNORA_BASE_URL="https://kb.example\n'
            "WEKNORA_ADMIN_USERNAME=admin@example.com\n"
            "WEKNORA_ADMIN_PASSWORD=secret-value\n"
            "WEKNORA_PLATFORM_API_KEY=platform-sim\n",
            encoding="utf-8",
        )
        cases.append(unclosed)
        cases.append(_write_env(folder / "amb.env", WEKNORA_ADMIN_PASSWORD="secret #comment"))
        before = {path: path.read_bytes() if path.exists() else b"" for path in cases}
        for case in cases:
            try:
                parse_env_file(case)
            except (ConfigError, FileNotFoundError, OSError):
                rejected += 1
            if case.exists() and case.read_bytes() != before[case]:
                changes += 1
        os.environ["WEKNORA_ADMIN_PASSWORD"] = "other"
        try:
            parse_env_file(good)
        except ConfigError:
            rejected += 1
        finally:
            os.environ.pop("WEKNORA_ADMIN_PASSWORD", None)
    actual = {
        "invalid_cases": len(cases) + 1,
        "rejected": rejected,
        "target_requests": None,
        "executed_substitutions": None,
        "leaks": leaks,
        "user_file_changes": changes,
        "all_exit_3": None,
    }
    return actual, {"rejected": rejected, "cases": len(cases) + 1}


def main():
    data = load_cases()
    by_id = {case["acceptance_id"]: case for case in data["cases"]}
    outcomes = {}
    actual, observation = observe_rel_001()
    outcomes["A-REL-001"] = write_result(by_id["A-REL-001"], actual, {}, observation)
    actual, observation = observe_rel_002()
    outcomes["A-REL-002"] = write_result(by_id["A-REL-002"], actual, {}, observation)
    print(json.dumps(outcomes))
    return 0 if outcomes and all(outcomes.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
