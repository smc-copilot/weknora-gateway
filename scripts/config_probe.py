"""One isolated instrumented invocation of the installed wheel. No raw output escapes."""

import contextlib
import io
import json
import os
import runpy
import sys
from importlib.metadata import distribution
from pathlib import Path


def main():
    request = json.load(sys.stdin)
    mode = request["mode"]
    path = Path(request["path"])
    markers = request["markers"]
    events = []
    parsed = []
    out, err = io.StringIO(), io.StringIO()

    def audit(name, args):
        if name in {
            "socket.getaddrinfo",
            "socket.connect",
            "socket.sendto",
            "socket.gethostbyname",
            "socket.gethostbyaddr",
            "socket.getnameinfo",
            "socket.bind",
        }:
            events.append("network")
            raise PermissionError("offline probe")
        if name in {"subprocess.Popen", "os.system", "os.posix_spawn", "os.exec", "os.fork"}:
            events.append("process")
            raise PermissionError("offline probe")
        if name == "open" and isinstance(args[0], (str, bytes)):
            name = Path(os.fsdecode(args[0])).name
            if name == "registry.json":
                events.append("registry")
                raise PermissionError("no registry")
            if name == ".env" or (name.endswith(".env") and mode == "service"):
                events.append("secret_file")
                raise PermissionError("no real configuration")

    sys.addaudithook(audit)
    rc = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            if mode == "service":
                import wkg.server  # noqa: F401
            else:
                from wkg.infrastructure import config as opsenv

                original = opsenv.parse_env_file

                def observe(*args, **kwargs):
                    result = original(*args, **kwargs)
                    parsed.append(
                        (
                            result["normalized_base_url"] == request["target"],
                            result["WEKNORA_ADMIN_PASSWORD"] == request["password"],
                        )
                    )
                    return result

                opsenv.parse_env_file = observe
                sys.argv = ["wkg", "config-check", "--env-file", str(path)]
                if mode == "entrypoint":
                    (entry,) = (
                        e
                        for e in distribution("weknora-gateway").entry_points
                        if e.group == "console_scripts" and e.name == "wkg"
                    )
                    entry.load()()
                elif mode == "module":
                    runpy.run_module("wkg.cli", run_name="__main__")
                else:
                    raise ValueError
        except SystemExit as exc:
            rc = exc.code if type(exc.code) is int else 1
        except Exception:
            rc = 1
    output = out.getvalue() + err.getvalue()
    try:
        code = json.loads(output)["code"]
    except (ValueError, TypeError, KeyError):
        code = None
    if code not in ("CONFIG_VALID", "CONFIG_INVALID"):
        code = "NO_CONFIG_RESULT"
    env_hits = sum(
        k.startswith("WEKNORA_") or any(m in v for m in markers) for k, v in os.environ.items()
    )
    version = distribution("weknora-gateway").version
    print(
        json.dumps(
            dict(
                mode=mode,
                version=version,
                code=code,
                normalized=bool(parsed) and all(p[0] for p in parsed),
                preserved=bool(parsed) and all(p[1] for p in parsed),
                network=events.count("network"),
                registry=events.count("registry"),
                executions=events.count("process"),
                secret_reads=events.count("secret_file"),
                environment_hits=env_hits,
                leaks=sum(m in output for m in markers),
            )
        )
    )
    return rc


if __name__ == "__main__":
    sys.exit(main())
