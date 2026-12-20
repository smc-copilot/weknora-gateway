"""Measure A-REL-001/002 using the installed wheel. No registry, DB, live connection or approval."""

import argparse
import json
import os
import secrets
import stat
import subprocess
import sys
import tempfile
import uuid
from datetime import UTC, datetime
from importlib.metadata import distribution
from pathlib import Path

if __package__:
    from . import candidate, config_metrics, gate
else:
    import candidate
    import config_metrics
    import gate

require = candidate.require
PROBE = Path(__file__).with_name("config_probe.py").resolve()
BASE = "https://kb.example.invalid"
TARGETS = {
    "host": (BASE, BASE + "/api/v1"),
    "subpath": (BASE + "/kb", BASE + "/kb/api/v1"),
    "api": (BASE + "/api/v1", BASE + "/api/v1"),
}


def now():
    return datetime.now(UTC).isoformat()


def installed():
    dist = distribution("weknora-gateway")
    require(dist.version == candidate.version(), "WRONG_VERSION")
    for name, digest in candidate.package_files().items():
        path = Path(dist.locate_file(name))
        require(
            not path.is_relative_to(candidate.ROOT / "src") and candidate.file_hash(path) == digest,
            "WRONG_INSTALLED_CODE",
        )
    meta = json.loads(dist.read_text("direct_url.json") or "{}")
    return meta.get("archive_info", {}).get("hashes", {}).get("sha256")


def invoke(folder, path, data, mode, *, target=None, conflict=False):
    # Never pass inherited PG, WKG, MODEL, proxy or WeKnora variables to the probe.
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "LANG") if k in os.environ}
    env.update(HOME=str(folder), TMPDIR=str(folder))
    if conflict:
        env["WEKNORA_ADMIN_PASSWORD"] = secrets.token_hex(24)
    request = dict(
        mode=mode,
        path=str(path),
        target=target,
        password=data["password"],
        markers=data["markers"] + list(env.get("WEKNORA_ADMIN_PASSWORD", "").split()),
    )
    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(PROBE)],
        cwd=folder,
        env=env,
        input=candidate.canonical(request),
        capture_output=True,
        timeout=30,
    )
    require(
        not any(m.encode() in proc.stderr + proc.stdout for m in request["markers"]),
        "PROBE_OUTPUT_UNSAFE",
    )
    item = candidate.parse(proc.stdout)
    require(item["mode"] == mode)
    item["exit"] = proc.returncode
    return item


def snapshot(path):
    return {
        "sha256": candidate.file_hash(path.resolve(strict=True)),
        "mode": stat.S_IMODE(path.lstat().st_mode),
        "symlink": path.is_symlink(),
    }


def fixture(folder, key, url=BASE, quote="bare", fault=""):
    secret = secrets.token_hex(24)
    token = secrets.token_hex(24)
    user = secrets.token_hex(10) + "@example.invalid"
    password = secret if quote == "bare" else secret + "# x$"
    delimiter = {"bare": "", "single": "'", "double": '"'}[quote]
    fields = dict(
        WEKNORA_BASE_URL=url,
        WEKNORA_ADMIN_USERNAME=user,
        WEKNORA_ADMIN_PASSWORD=delimiter + password + delimiter,
        WEKNORA_PLATFORM_API_KEY=token,
    )
    extra = ""
    if fault == "missing":
        del fields["WEKNORA_ADMIN_PASSWORD"]
    elif fault == "empty":
        fields["WEKNORA_ADMIN_PASSWORD"] = ""
    elif fault == "duplicate":
        extra = "WEKNORA_BASE_URL=" + url + "\n"
    elif fault == "unknown":
        fields["WEKNORA_UNKNOWN"] = "unknown"
    elif fault == "http":
        fields["WEKNORA_BASE_URL"] = url.replace("https:", "http:")
    elif fault == "prefix":
        fields["WEKNORA_BASE_URL"] += "/api/v1/api/v1"
    elif fault == "email":
        fields["WEKNORA_ADMIN_USERNAME"] = "invalid"
    elif fault == "quote":
        fields["WEKNORA_ADMIN_PASSWORD"] = "'" + secret
    elif fault == "comment":
        fields["WEKNORA_ADMIN_PASSWORD"] = secret + " #tail"
    elif fault == "substitution":
        fields["WEKNORA_ADMIN_PASSWORD"] = "$(unused)"
    path = folder / (key + ".env")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write("".join(k + "=" + v + "\n" for k, v in fields.items()) + extra)
    path.chmod(0o644 if fault == "permissions" else 0o600)
    if fault == "symlink":
        link = folder / "link.env"
        link.symlink_to(path)
        path = link
    return path, dict(password=password, markers=[secret, token, user])


def measure(case_id):
    before, after, rows = {}, {}, []
    with tempfile.TemporaryDirectory() as raw:
        folder = Path(raw)
        if case_id == "A-REL-001":
            for address, (url, target) in TARGETS.items():
                for quote in config_metrics.QUOTES:
                    key = address + "-" + quote
                    path, data = fixture(folder, key, url, quote)
                    before[key] = snapshot(path)
                    for mode in config_metrics.MODES:
                        for repeat in (1, 2):
                            item = invoke(folder, path, data, mode, target=target)
                            item.update(
                                id=f"{key}-{mode}-{repeat}",
                                address=address,
                                quote=quote,
                                repeat=repeat,
                            )
                            rows.append(item)
                            require(snapshot(path) == before[key], "FIXTURE_MUTATED")
                    after[key] = snapshot(path)
            rows.append(dict(invoke(folder, path, data, "service"), id="business-process"))
        else:
            require(case_id == "A-REL-002")
            for key in (*config_metrics.BAD, "symlink"):
                path, data = fixture(folder, key, fault=key)
                before[key] = snapshot(path)
                rows.append(
                    dict(invoke(folder, path, data, "entrypoint", conflict=key == "conflict"), id=key)
                )
                after[key] = snapshot(path)
    obs = dict(
        case_id=case_id,
        before=before,
        after=after,
        runs=rows,
        refs={},
        environment="isolated-wheel",
        provenance="python scripts/collect_evidence.py",
        captured_at=now(),
    )
    obs["actual"] = config_metrics.summarize(case_id, obs)
    return obs


def write_new(path, data):
    with path.open("xb") as handle:
        handle.write(candidate.canonical(data))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new, private observation directory")
    args = parser.parse_args(argv)
    if os.name != "posix":
        parser.error("A-REL-002 needs POSIX permission checks")
    rules = candidate.rules()
    cases = {c["acceptance_id"]: c for c in rules["cases"]}
    artifact_digest = installed()
    pin = None
    if os.getenv("WKG_CANDIDATE_MANIFEST") or os.getenv("WKG_CANDIDATE_DIGEST"):
        pin = candidate.pinned()
        require(pin["wheel_sha256"] == artifact_digest, "INSTALLED_WHEEL_DRIFT")
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    run_id = str(uuid.uuid4())
    outcomes = {}
    for k in ("A-REL-001", "A-REL-002"):
        folder = args.out / k
        folder.mkdir(mode=0o700)
        obs = measure(k)
        obs.update(
            candidate_digest=pin["candidate_digest"] if pin else None,
            wheel_sha256=artifact_digest,
            run_id=run_id,
        )
        write_new(folder / "observation.json", obs)
        try:
            gate.evaluate(cases[k]["oracle"], obs["actual"], obs["refs"])
            code = 0
        except (KeyError, ValueError, TypeError):
            code = 1
        # An assertion exit is an observation. The independent reviewer owns the formal result.
        outcomes[k] = dict(
            assertion_exit=code,
            actual=obs["actual"],
            observation_sha256=candidate.file_hash(folder / "observation.json"),
        )
    summary = dict(scope="OFFLINE_OBSERVATIONS_ONLY", run_id=run_id, results=outcomes)
    write_new(args.out / "measurements.json", summary)
    print(json.dumps(summary))
    return int(any(x["assertion_exit"] for x in outcomes.values()))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FileExistsError:
        sys.exit("EVIDENCE_EXISTS")
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        sys.exit("COLLECTION_BLOCKED")
