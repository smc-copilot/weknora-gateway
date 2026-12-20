"""Stage-aware, strictly read-only PH01 replay."""

import json
import sys

if __package__:
    from . import gate
else:
    import gate


def _invalid(path, case):
    """Compatibility diagnostic. Neither the path nor the caller supplies trusted expectations."""
    try:
        k = case["acceptance_id"]
        expected = next(item for item in gate.contract.rules()["cases"] if item["acceptance_id"] == k)
        if case != expected or path != gate.local(gate.root(), expected["artifact"]):
            return True
        gate.check_one(k)
        return False
    except (StopIteration, AttributeError, *gate.ERRORS):
        return True


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args:
        return gate.run("candidate")
    if len(args) != 2 or args[0] != "--stage" or args[1] not in ("candidate", "live", "handover"):
        print(json.dumps(dict(gate="ERROR", code="INVALID_STAGE", exit_code=2)))
        return 2
    return gate.run(args[1])


if __name__ == "__main__":
    sys.exit(main())
