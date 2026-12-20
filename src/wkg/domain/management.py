from dataclasses import dataclass, field

from .common import check, ident


@dataclass(frozen=True)
class Actor:
    name: str
    policy: dict = field(repr=False)

    def require(self, dimension, value):
        allowed = self.policy.get(dimension, [])
        check(
            isinstance(allowed, list)
            and isinstance(value, str)
            and value
            and (
                value in allowed
                or ("*" in allowed and dimension not in ("actions", "independent_spaces"))
            ),
            "SCOPE_DENIED",
        )


def fields(body, required, optional=""):
    r = set(required.split())
    check(isinstance(body, dict) and r <= body.keys() and not body.keys() - r - set(optional.split()))


def binding(body):
    fields(
        body,
        "connection_id connection_version subject_id revision billing_ref allocation_ref evidence_ref",
    )
    for k, v in body.items():
        if k in ("connection_version", "revision"):
            check(type(v) is int and 0 <= v < 2**63)
        else:
            ident(v)
