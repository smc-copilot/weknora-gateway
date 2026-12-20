"""Pure reducers for observed CLI events, shared by collection and read-only replay."""

from itertools import product

if __package__:
    from .candidate import require, version
else:
    from candidate import require, version

MODES = ("entrypoint", "module")
ADDRESSES = ("host", "subpath", "api")
QUOTES = ("bare", "single", "double")
BAD = (
    "missing",
    "empty",
    "duplicate",
    "unknown",
    "http",
    "prefix",
    "email",
    "quote",
    "comment",
    "conflict",
    "substitution",
    "permissions",
)


def summarize(k, obs):
    rows = obs["runs"]
    require(type(rows) is list and rows)
    require(len(rows) == len({r["id"] for r in rows}))
    expected_version = version()
    for row in rows:
        require(row["version"] == expected_version)
        for field in (
            "network",
            "registry",
            "executions",
            "secret_reads",
            "environment_hits",
            "leaks",
            "exit",
        ):
            require(type(row[field]) is int and row[field] >= 0)
        require(row["secret_reads"] == 0)
    before, after = obs["before"], obs["after"]
    require(before.keys() == after.keys())
    changes = sum(before[key] != after[key] for key in before)
    network = sum(r["network"] for r in rows)
    leaks = sum(r["leaks"] for r in rows)
    executions = sum(r["executions"] for r in rows)
    if k == "A-REL-001":
        matrix = set(product(MODES, ADDRESSES, QUOTES, (1, 2)))
        actual = {
            (r["mode"], r["address"], r["quote"], r["repeat"]) for r in rows if r["mode"] != "service"
        }
        require(actual == matrix and len(rows) == len(matrix) + 1)
        require(set(before) == {a + "-" + q for a, q in product(ADDRESSES, QUOTES)})
        services = [r for r in rows if r["mode"] == "service"]
        require(len(services) == 1 and services[0]["exit"] == 0)
        require(leaks == executions == 0)
        checks = [r for r in rows if r["mode"] != "service"]
        groups = {(r["mode"], r["address"]) for r in checks}
        good = {
            key
            for key in groups
            if all(
                r["normalized"] is True and r["exit"] == 0 and r["code"] == "CONFIG_VALID"
                for r in checks
                if (r["mode"], r["address"]) == key
            )
        }
        return dict(
            modes=len({r["mode"] for r in checks}),
            address_cases=len({r["address"] for r in checks}),
            normalized_matches=len(good),
            password_preserved=all(r["preserved"] is True for r in checks),
            user_file_changes=changes,
            service_admin_secrets=services[0]["environment_hits"],
            network=network,
            registry_required=any(r["registry"] for r in rows),
        )
    require(k == "A-REL-002")
    require({r["id"] for r in rows} == set(BAD) | {"symlink"} == set(before))
    require(all(r["mode"] == "entrypoint" and r["registry"] == 0 for r in rows))
    require(
        all(r["code"] == "CONFIG_INVALID" and r["exit"] == 3 for r in rows if r["id"] == "symlink")
    )
    checks = [r for r in rows if r["id"] in BAD]
    return dict(
        invalid_cases=len(checks),
        rejected=sum(r["code"] == "CONFIG_INVALID" for r in checks),
        all_exit_3=all(r["exit"] == 3 for r in checks),
        target_requests=network,
        executed_substitutions=executions,
        leaks=leaks,
        user_file_changes=changes,
    )
