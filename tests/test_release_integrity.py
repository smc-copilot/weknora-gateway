"""Isolated gate unit tests. No official IDs, archive, result files or approvals are issued."""

import copy
import json
import shutil

import pytest

from scripts import candidate, gate, release_gate

STAMP = "2026-01-01T00:00:00Z"


def save(path, value):
    path.write_bytes(candidate.canonical(value))


def checksum(value):
    return candidate.digest(candidate.canonical(value))


def sample(tmp_path):
    folder = tmp_path / "fixture"
    folder.mkdir()
    case = dict(
        acceptance_id="UNIT-ONLY",
        requirement_ids=["unit"],
        evidence_id="test",
        prd_ref="lab",
        contract_ref="lab",
        test_ids=["probe"],
        command="unexecuted",
        required_from="candidate",
        artifact="fixture/sample.json",
        protocol_consumer_required=False,
        oracle={"all": [["version", "eq", {"ref": "expected_schema_version"}]]},
    )
    pin = dict(repo="unit-test", commit_sha="1" * 40, candidate_digest="2" * 64)
    data = dict(
        cases=[case],
        required_counts={"candidate": 1},
        stage_order=["candidate"],
        approved_manifest_refs={"expected_schema_version": 5},
    )
    obs = dict(
        case_id="UNIT-ONLY",
        run_id="fixture-run",
        environment="unit",
        candidate_digest=pin["candidate_digest"],
        provenance="pytest unit",
        before={"version": 4},
        after={"version": 5},
        actual={"version": 5},
        refs={},
    )
    result = dict(
        pin,
        **{
            key: case[key]
            for key in (
                "acceptance_id",
                "requirement_ids",
                "evidence_id",
                "prd_ref",
                "contract_ref",
                "test_ids",
                "command",
            )
        },
        schema_version=2,
        case_id=obs["case_id"],
        run_id=obs["run_id"],
        branch="unit",
        tool_version="unit",
        environment=obs["environment"],
        consumer="test",
        reviewer="test-review",
        timestamp=STAMP,
        code_ref="sample",
        change_ref="sample",
        status="PASS",
        exit_code=0,
        pre_digest=checksum(obs["before"]),
        post_digest=checksum(obs["after"]),
        oracle=dict(
            expected=copy.deepcopy(case["oracle"]),
            actual=dict(obs["actual"]),
            passed=True,
            refs=dict(data["approved_manifest_refs"]),
        ),
    )
    return data, pin, obs, result


def store(tmp_path, obs, result):
    folder = tmp_path / "fixture"
    path = folder / "observation.json"
    save(path, obs)
    result["evidence_files"] = [
        dict(
            relative_path="fixture/observation.json",
            bytes=path.stat().st_size,
            access_class="lab",
            capture_time=STAMP,
            sha256=candidate.file_hash(path),
        )
    ]
    save(folder / "sample.json", result)


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_valid_is_read_only_without_brand(tmp_path):
    data, pin, obs, result = sample(tmp_path)
    store(tmp_path, obs, result)
    pin["reviewed_results"] = {"UNIT-ONLY": candidate.file_hash(tmp_path / "fixture/sample.json")}
    before = snapshot(tmp_path)
    report = gate.inspect_bundle(tmp_path, data, "candidate", pin)
    assert report["passed"] == 1 and report["exit_code"] == 0
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize(
    "corrupt",
    [
        "missing",
        "attachment",
        "other_build",
        "duplicate_id",
        "SKIPPED",
        "BLOCKED",
        "empty",
        "FAIL",
        "DRAFT",
        "blank_id",
        "bool_exit",
        "wrong_commit",
        "wrong_command",
        "missing_review",
        "pre_digest",
        "missing_attachment",
        "wrong_actual",
        "wrong_oracle",
        "fake_refs",
        "protocol",
        "symlink",
        "hardlink",
        "traversal",
        "duplicate_attachment",
        "duplicate_field",
        "wrong_case",
        "own_review",
        "no_digest",
        "null_observation",
        "wrong_candidate_source",
        "no_approval",
        "same_size",
        "unknown_fields_as_pass",
    ],
)
def test_negative_replay_is_read_only(tmp_path, corrupt):
    data, pin, obs, result = sample(tmp_path)
    if corrupt in ("SKIPPED", "BLOCKED", "FAIL", "DRAFT"):
        result["status"] = corrupt
    if corrupt == "other_build":
        result["candidate_digest"] = obs["candidate_digest"] = "3" * 64
    if corrupt == "duplicate_id":
        result["acceptance_id"] = "ANOTHER-CASE"
    if corrupt == "blank_id":
        del result["acceptance_id"]
    if corrupt == "bool_exit":
        result["exit_code"] = False
    if corrupt == "wrong_commit":
        result["commit_sha"] = "3" * 40
    if corrupt == "wrong_command":
        result["command"] = "not the expected command"
    if corrupt == "missing_review":
        del result["reviewer"]
    if corrupt == "own_review":
        result["reviewer"] = result["consumer"]
    if corrupt == "no_digest":
        result["candidate_digest"] = "not-a-valid-digest"
    if corrupt == "wrong_candidate_source":
        obs["candidate_digest"] = "4" * 64
    if corrupt == "pre_digest":
        result["pre_digest"] = "e" * 64
    if corrupt == "wrong_actual":
        obs["actual"]["version"] = 9
    if corrupt == "null_observation":
        obs["actual"] = None
    if corrupt == "wrong_oracle":
        result["oracle"]["expected"]["all"][0][2] = 5
    if corrupt == "fake_refs":
        obs["actual"]["version"] = result["oracle"]["actual"]["version"] = 2
        obs["refs"]["expected_schema_version"] = result["oracle"]["refs"][
            "expected_schema_version"
        ] = 2
    if corrupt == "protocol":
        data["cases"][0]["protocol_consumer_required"] = True
        result["protocol_consumer"] = "unverified"
    if corrupt == "wrong_case":
        result["case_id"] = "wrong"
    if corrupt == "unknown_fields_as_pass":
        result["status"] = "FAIL"
        result["passed"] = True
    store(tmp_path, obs, result)
    p = tmp_path / "fixture/sample.json"
    pin["reviewed_results"] = {"UNIT-ONLY": candidate.file_hash(p)}
    a = p.with_name("observation.json")
    if corrupt == "missing":
        p.unlink()
    if corrupt == "empty":
        p.write_bytes(b"")
    if corrupt == "attachment":
        a.write_bytes(b"changed")
    if corrupt == "same_size":
        a.write_bytes(a.read_bytes().replace(b"fixture-run", b"fixture-sun"))
    if corrupt == "missing_attachment":
        a.unlink()
    if corrupt == "duplicate_field":
        p.write_bytes(b'{"status":"FAIL",' + p.read_bytes()[1:])
    if corrupt == "duplicate_attachment":
        result["evidence_files"] *= 2
        save(p, result)
    if corrupt == "symlink":
        other = a.rename(tmp_path / "other")
        a.symlink_to(other)
    if corrupt == "hardlink":
        (tmp_path / "alias").hardlink_to(a)
    if corrupt == "traversal":
        result["evidence_files"][0]["relative_path"] = "fixture/../fixture/observation.json"
        save(p, result)
    before = snapshot(tmp_path)
    report = gate.inspect_bundle(
        tmp_path, data, "candidate", None if corrupt == "no_approval" else pin
    )
    assert report["exit_code"] == 1 and not report["passed"]
    assert before == snapshot(tmp_path)


def test_release_stage_count_and_no_self_proof(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("WKG_EVIDENCE_ROOT", str(tmp_path))
    monkeypatch.delenv("WKG_CANDIDATE_DIGEST", raising=False)
    assert gate.main() == 1
    assert len(json.loads(capsys.readouterr().out)["missing"]) == 78
    for stage, total in (("candidate", 96), ("live", 97), ("handover", 98)):
        assert release_gate.main(["--stage", stage]) == 1
        report = json.loads(capsys.readouterr().out)
        assert (
            report["required"] == total and len(report["missing"]) == total and report["passed"] == 0
        )
        assert ("A-REL-019" in report["missing"]) == (total >= 97)
        assert ("A-REL-020" in report["missing"]) == (total == 98)
    assert release_gate.main(["--stage", "unknown"]) == 2
    assert release_gate.main(["--stage", "candidate", "--extra"]) == 2
    from tests.acceptance.ph01.test_release import test_a_rel_001, test_a_rel_019, test_a_rel_020

    for replay in (test_a_rel_001, test_a_rel_019, test_a_rel_020):
        with pytest.raises(FileNotFoundError):
            replay()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("drift", ["gap", "byte", "extra", "manifest", "contract", "duplicate"])
def test_trusted_inputs_are_immutable(tmp_path, monkeypatch, drift):
    data = candidate.rules()
    assert data["approved_manifest_refs"] == {
        "expected_schema_version": 6,
        "expected_schema_versions": [6, 6],
    }
    inputs = tmp_path / "src/wkg/migrations"
    inputs.mkdir(parents=True)
    for sql in (candidate.ROOT / "src/wkg/migrations").glob("*.sql"):
        shutil.copyfile(sql, inputs / sql.name)
    monkeypatch.setattr(candidate, "ROOT", tmp_path)
    candidate.rules()
    if drift == "gap":
        (inputs / "003.sql").unlink()
    elif drift == "byte":
        (inputs / "006.sql").write_bytes(b"drift")
    elif drift == "extra":
        (inputs / "007.sql").write_bytes(b"drift")
    elif drift == "manifest":
        data["approved_manifest_refs"]["expected_schema_version"] = 2
        path = tmp_path / "manifest"
        save(path, data)
        monkeypatch.setattr(candidate, "ACCEPTANCE", path)
    elif drift == "contract":
        path = tmp_path / "contract"
        path.write_bytes(b"changed")
        monkeypatch.setattr(candidate, "CONTRACT", path)
    else:
        data["cases"][-1] = data["cases"][0]
        with pytest.raises(ValueError):
            gate.select(data, "handover")
        return
    with pytest.raises(ValueError):
        candidate.rules()


def test_null_is_only_valid_when_explicitly_expected():
    gate.evaluate({"all": [["final_cursor", "eq", None]]}, {"final_cursor": None}, {})
    with pytest.raises(KeyError):
        gate.evaluate({"all": [["final_cursor", "eq", None]]}, {}, {})
    with pytest.raises(ValueError):
        gate.evaluate({"all": [["values", "set_eq", [3]]]}, {"values": [3, 3]}, {})


def test_contract_pin_independent_from_evidence(monkeypatch, tmp_path):
    path = tmp_path / "pin"
    tag = dict(
        candidate.inputs(),
        commit_sha="4" * 40,
        wheel_name=f"weknora_gateway-{candidate.version()}-py3-none-any.whl",
        wheel_sha256="5" * 64,
    )
    save(path, tag)
    monkeypatch.setenv("WKG_CANDIDATE_MANIFEST", str(path))
    monkeypatch.setenv("WKG_CANDIDATE_DIGEST", checksum(tag))
    monkeypatch.setenv("WKG_EVIDENCE_ROOT", str(tmp_path))
    monkeypatch.delenv("WKG_REVIEW_INDEX_SHA256", raising=False)
    with pytest.raises(ValueError, match="REVIEW_MISSING"):
        gate.approved_candidate()
    review = tmp_path / "reviewed-index.json"
    sample_index = dict(
        approved=True,
        approval_ref="test-only",
        rules_sha256=candidate.RULES_SHA256,
        candidate_digest=checksum(tag),
        results={"UNIT-ONLY": "c" * 64},
    )
    save(review, sample_index)
    monkeypatch.setenv("WKG_REVIEW_INDEX_SHA256", checksum(sample_index))
    assert gate.approved_candidate()["candidate_digest"] == checksum(tag)
    save(review, dict(sample_index, approved=False))
    with pytest.raises(ValueError, match="REVIEW_DRIFT"):
        gate.approved_candidate()
    save(review, sample_index)
    tag["commit_sha"] = "8" * 40
    save(path, tag)
    with pytest.raises(ValueError, match="CANDIDATE_DRIFT"):
        gate.approved_candidate()


def test_invalid_input_does_not_become_pass(tmp_path):
    path = tmp_path / "untrusted"
    save(path, dict(status="DRAFT", candidate_digest="bad", exit_code=0))
    assert release_gate._invalid(path, {"acceptance_id": "UNIT-ONLY"})
    with pytest.raises(ValueError):
        candidate.parse(b'{"status":"PASS","status":"FAIL"}')
    with pytest.raises(ValueError):
        candidate.parse(b'{"n":NaN}')


def test_result_replacement_needs_independent_review(tmp_path):
    data, pin, obs, result = sample(tmp_path)
    store(tmp_path, obs, result)
    file = tmp_path / "fixture/sample.json"
    pin["reviewed_results"] = {"UNIT-ONLY": candidate.file_hash(file)}
    assert gate.inspect_bundle(tmp_path, data, "candidate", pin)["exit_code"] == 0
    # Still internally consistent, but the independently reviewed bytes changed.
    result["reviewer"] = "another-reviewer"
    save(file, result)
    assert gate.inspect_bundle(tmp_path, data, "candidate", pin)["exit_code"] == 1
