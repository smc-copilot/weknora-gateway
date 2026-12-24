"""Build and check the wheel candidate. Never issues approvals or reads a database."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT
ACCEPTANCE = REPO / "prd/WKG-PH01-Acceptance-v2.0.json"
CONTRACT = REPO / "prd/PRD-WKG-PH01-Production-Release-v2.0.md"
RULES_SHA256 = "9ec59d43c5c2205a338efe506ea5f7f072cfe6afc07eb1eac1bf8c2de463e038"
REPOSITORY = "smc-copilot/weknora-gateway"


def require(value, code="INVALID_EVIDENCE"):
    if not value:
        raise ValueError(code)


def canonical(value):
    return json.dumps(
        value, sort_keys=True, allow_nan=False, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")


def _unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "DUPLICATE_FIELD")
    return data


def parse(raw):
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    canonical(data)  # also rejects non-finite floats
    require(type(data) is dict)
    return data


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def file_hash(path):
    require(not path.is_symlink() and path.is_file())
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def rules():
    raw = ACCEPTANCE.read_bytes()
    require(digest(raw) == RULES_SHA256 and not ACCEPTANCE.is_symlink(), "RULES_DRIFT")
    require(
        f"SHA-256 为 `{RULES_SHA256}`" in CONTRACT.read_text("utf-8"),
        "CONTRACT_DRIFT",
    )
    data = parse(raw)
    require(data["schema"] == "WKG-ACCEPTANCE/2" and data["named_downstream_required"] is False)
    require(data["source_repo"] == REPOSITORY and len(data["source_snapshots"]) == 4)
    for name, expected in data["source_snapshots"].items():
        require(file_hash(REPO / name) == expected, "SNAPSHOT_DRIFT")
    seq = data["migration_sequence"]
    # Predeclared, reviewed inputs only. No SQL execution or actual result can supply N.
    n = data["approved_manifest_refs"]["expected_schema_version"]
    require(type(n) is int and n >= 2 and len(seq) == n)
    require(data["approved_manifest_refs"]["expected_schema_versions"] == [n, n])
    names = [f"src/wkg/migrations/{i:03d}.sql" for i in range(1, n + 1)]
    require([x["path"] for x in seq] == names, "SQL_SEQUENCE")
    require(
        sorted("src/wkg/migrations/" + p.name for p in (ROOT / "src/wkg/migrations").glob("*.sql"))
        == names,
        "SQL_SEQUENCE",
    )
    for row in seq:
        require(file_hash(ROOT / row["path"]) == row["sha256"], "SQL_DRIFT")
    expected = {
        f"A-{group}-{i:03d}"
        for group, count in (("IAM", 21), ("READ", 18), ("WRITE", 21), ("OPS", 18), ("REL", 20))
        for i in range(1, count + 1)
    }
    require(len(data["cases"]) == len(expected) == 98)
    require({case["acceptance_id"] for case in data["cases"]} == expected)
    require(len({case["artifact"] for case in data["cases"]}) == 98)
    return data


def version():
    return tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]


def package_files():
    return {
        p.relative_to(ROOT / "src").as_posix(): file_hash(p)
        for p in (ROOT / "src/wkg").rglob("*")
        if p.suffix in (".py", ".sql")
    }


def inputs():
    data = rules()
    paths = [
        ROOT / name
        for name in (
            "requirements.lock",
            "pyproject.toml",
            "docs/tools.json",
            "docs/rest-v1.openapi.json",
        )
    ]
    for folder in ("scripts", "tests"):
        paths.extend((ROOT / folder).rglob("*.py"))
    tracked = {p.relative_to(ROOT).as_posix(): file_hash(p) for p in paths}
    tracked.update(package_files())
    return dict(
        repo=REPOSITORY,
        version=version(),
        deployment="wheel",
        rules_sha256=RULES_SHA256,
        contract_sha256=file_hash(CONTRACT),
        migrations=data["migration_sequence"],
        schema_version=data["approved_manifest_refs"]["expected_schema_version"],
        lock_sha256=tracked["requirements.lock"],
        source_sha256=digest(canonical(tracked)),
    )


def freeze(wheel):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()

    require(not git("status", "--porcelain", "--untracked-files=normal"), "DIRTY_SOURCE")
    expected = package_files()
    require(wheel.name == f"weknora_gateway-{version()}-py3-none-any.whl", "WHEEL_VERSION")
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) and archive.testzip() is None)
        require({p for p in names if p.startswith("wkg/")} == set(expected), "WHEEL_LAYOUT")
        for name, sha in expected.items():
            require(digest(archive.read(name)) == sha, "WHEEL_CONTENT")
    return dict(
        inputs(),
        commit_sha=git("rev-parse", "HEAD"),
        wheel_sha256=file_hash(wheel),
        wheel_name=wheel.name,
    )


def pinned():
    """Trusted path and pin come from the deployment, never from a result.json."""
    src = os.getenv("WKG_CANDIDATE_MANIFEST")
    pin = os.getenv("WKG_CANDIDATE_DIGEST")
    require(src and pin, "CANDIDATE_UNPINNED")
    source = Path(src)
    require(not source.is_symlink() and source.is_file(), "CANDIDATE_MISSING")
    value = parse(source.read_bytes())
    require(digest(canonical(value)) == pin, "CANDIDATE_DRIFT")
    for k, v in inputs().items():
        require(canonical(value[k]) == canonical(v), "CANDIDATE_INPUT_DRIFT")
    require(re.fullmatch("[0-9a-f]{40}", value["commit_sha"]))
    require(re.fullmatch("[0-9a-f]{64}", value["wheel_sha256"]))
    require(value["wheel_name"] == f"weknora_gateway-{version()}-py3-none-any.whl")
    return dict(value, candidate_digest=pin)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wheel", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    candidate = freeze(args.wheel)
    raw = canonical(candidate)
    with args.out.open("xb") as handle:
        handle.write(raw)
    print(
        json.dumps(
            {
                "candidate_digest": digest(raw),
                "wheel_sha256": candidate["wheel_sha256"],
                "rules_sha256": RULES_SHA256,
                "schema_version": candidate["schema_version"],
            }
        )
    )


if __name__ == "__main__":
    main()
