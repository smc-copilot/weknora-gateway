"""Instance registration is an operator action. Daily employee requests never grant it."""

import json
import re
from pathlib import Path

import pytest
from test_employee_facade import (
    MODELS,
    STAFF,
    configure,
    ensure,
    register_site,
    request,
    svc,  # noqa: F401
)
from test_employee_facade import fac as _fac
from test_onboard import _post, onboard_client  # noqa: F401

from wkg.domain.common import uid
from wkg.domain.workspace import WorkspaceError
from wkg.infrastructure import approval, control, instances
from wkg.infrastructure.database import db

fac = _fac


def operator(s, action, **fields):
    # Keep the existing employee actor unchanged when the operation finishes.
    original = s.path.read_bytes()
    row = dict(
        s.actor,
        instances=["primary"],
        actions=["instance." + ("set" if action == "set-enabled" else action)],
    )
    try:
        s.path.write_text(json.dumps({"clients": [row]}))
        return _post(s.client, s.admin, "/instances/" + action, fields)
    finally:
        s.path.write_bytes(original)


def no_h1(s, monkeypatch):
    s.permit.unlink(missing_ok=True)
    for var in ("WKG_RUN_ID", "WKG_APPROVAL_FILE", "WKG_CANDIDATE_DIGEST"):
        monkeypatch.delenv(var, raising=False)


def stopped(s, code):
    before = list(s.directory.calls)
    for r in (request(s), request(s, MODELS, token=s.provider)):
        assert r.status_code == {"SCOPE_DENIED": 403, "INSTANCE_DISABLED": 503}.get(code, 409)
        assert r.json()["code"] == code and r.json()["complete"] is False
        assert "business_key" not in r.json()
    assert s.directory.calls == before


@pytest.mark.parametrize("setup", ["empty", "url", "probe"])
def test_only_registration_enables_daily_calls(fac, monkeypatch, setup):
    s = fac
    if setup == "probe":
        assert operator(s, "probe").json()["verified"] is True
    if setup == "url":
        monkeypatch.setenv("WKG_CONFIRMED_BASE_URL", "https://kb.example")
    no_h1(s, monkeypatch)
    assert operator(s, "status").json()["registered"] is False
    stopped(s, "CONFIG_DRIFT")
    assert not (s.directory.user_posts or s.directory.key_posts or s.models or s.bases or s.writes)


@pytest.mark.parametrize(
    ("fault", "code"),
    [
        ("expired", "WAIT_MANUAL_CONFIG"),
        ("candidate", "SCOPE_NOT_APPROVED"),
        ("target", "CONFIG_DRIFT"),
    ],
)
def test_registration_requires_valid_h1(fac, fault, code):
    s = fac
    change = {
        "expired": dict(expires_at="2000-01-01T00:00:00Z"),
        "candidate": dict(candidate_ref="b" * 64),
        "target": dict(base_url="https://different.invalid"),
    }
    s.approval.update(change[fault])
    s.save()
    r = operator(s, "register", op_id=uid(), expected_version=0)
    assert r.json()["code"] == code and not r.json()["complete"]
    assert operator(s, "status").json()["registered"] is False
    stopped(s, "CONFIG_DRIFT")
    assert not s.directory.calls


def test_reenable_does_not_reidentify_the_employee(fac, monkeypatch):
    s = fac
    register_site(s)
    k = ensure(s)["business_key"]
    started = approval.daily_permit(str(s.env), "employee.ensure")
    assert (
        operator(s, "set-enabled", op_id=uid(), expected_version=1, enabled=False).json()["enabled"]
        is False
    )
    stopped(s, "INSTANCE_DISABLED")
    s.approval.update(target_ref="different-operator-run")
    s.save()
    assert (
        operator(s, "set-enabled", op_id=uid(), expected_version=2, enabled=True).json()["version"]
        == 3
    )
    no_h1(s, monkeypatch)
    with pytest.raises(WorkspaceError, match="CONFIG_DRIFT"):
        started.recheck()
    configure(s)
    assert ensure(s)["business_key"] == k
    assert s.directory.user_posts == s.directory.key_posts == 1 and not s.bases


def test_fixed_url_is_an_additional_constraint(fac, monkeypatch):
    s = fac
    register_site(s)
    no_h1(s, monkeypatch)
    monkeypatch.setenv("WKG_CONFIRMED_BASE_URL", "https://other.invalid")
    stopped(s, "CONFIG_DRIFT")
    monkeypatch.setenv("WKG_CONFIRMED_BASE_URL", "https://kb.example/")
    ensure(s)


def test_daily_policy_target_cannot_override_registration(fac):
    s = fac
    register_site(s)
    s.actor["employee_defaults"] = {"target_ref": "other-site"}
    s.save()
    stopped(s, "SCOPE_DENIED")
    s.actor["employee_defaults"]["target_ref"] = s.approval["target_ref"]
    s.save()
    ensure(s)


def test_mapping_must_belong_to_the_registered_target(fac):
    s = fac
    register_site(s)
    s.actor["onboarding_targets"] = [
        dict(
            employee_ref=STAFF["employee_no"],
            username=STAFF["employee_no"],
            email=STAFF["email"],
            create_if_missing=True,
            target_ref="another-site",
        )
    ]
    s.save()
    stopped(s, "IDENTITY_CONFLICT")


def test_guide_works_with_only_the_two_portal_actions(fac, monkeypatch):
    s = fac
    register_site(s)
    no_h1(s, monkeypatch)
    blocks = re.findall(
        r"```json\n(.*?)\n```", Path("docs/RESOURCE_MANAGEMENT.md").read_text(encoding="utf-8"), re.S
    )
    create, result_a, models, result_b, policy = map(json.loads, blocks[:5])
    assert set(policy["actions"]) == {"employee.ensure", "employee.models"}
    assert "target_ref" not in policy["employee_defaults"]
    policy.update({k: s.actor[k] for k in ("sha256", "enabled", "expires_at")})
    s.path.write_text(json.dumps({"clients": [policy]}))
    a = ensure(s, create)
    assert a["code"] == result_a["code"]
    models["model_api_key"] = s.provider
    b = _post(s.client, s.admin, MODELS, models)
    assert b.status_code == 200 and b.json()["code"] == result_b["code"]
    assert (
        b.json()["confirmed_defaults"] == 4
        and b.json()["access_ready"] is True
        and "library_ready" not in b.json()
    )
    assert ensure(s, create)["business_key"] == a["business_key"]
    assert s.directory.user_posts == s.directory.key_posts == 1 and not s.bases


def test_registered_empty_site_with_only_the_verified_pin(fac, monkeypatch):
    s = fac
    register_site(s)
    # Pre-fix registration format. No employee, Key, grant or connection exists.
    with db() as c:
        row = instances.current(c, "primary")
        assert row.pop("target_ref") == s.approval["target_ref"]
        control.put(c, control.ref("instance", "primary"), "registrar", row)
    no_h1(s, monkeypatch)
    k = ensure(s)["business_key"]
    configure(s)
    assert ensure(s)["business_key"] == k
    assert s.directory.user_posts == s.directory.key_posts == 1 and not s.bases


def test_no_generic_h1_bypass(fac):
    s = fac
    register_site(s)
    with pytest.raises(WorkspaceError, match="SCOPE_DENIED"):
        approval.daily_permit(str(s.env), "model.configure")
    permit = approval.daily_permit(str(s.env), "employee.ensure")
    assert not {"approved", "live_read"} & permit.record.keys()
    assert not {"kb.create", "model.configure"} & set(permit.record["actions"])
    s.env.write_text(s.env.read_text().replace("https://kb.example", "https://other.invalid"))
    with pytest.raises(WorkspaceError, match="CONFIG_DRIFT"):
        permit.recheck()
    stopped(s, "CONFIG_DRIFT")
    assert not s.directory.calls


def test_h1_is_rechecked_before_registration_is_saved(fac, monkeypatch):
    s = fac
    begin = control.begin

    def expire_after_lock(*args, **kwargs):
        result = begin(*args, **kwargs)
        s.permit.unlink()
        return result

    monkeypatch.setattr(control, "begin", expire_after_lock)
    r = operator(s, "register", op_id=uid(), expected_version=0)
    assert r.status_code == 503 and r.json()["code"] == "WAIT_MANUAL_CONFIG"
    assert operator(s, "status").json()["registered"] is False
    stopped(s, "CONFIG_DRIFT")
    assert not s.directory.calls


def test_drift_during_discovery_stops_before_creation(fac, monkeypatch):
    s = fac
    register_site(s)
    no_h1(s, monkeypatch)
    original = s.directory.handle_request
    observed = []

    def move(r):
        observed.append(r.url.host)
        response = original(r)
        if r.url.path.endswith("/system/admin/users"):
            s.env.write_text(s.env.read_text().replace("https://kb.example", "https://other.invalid"))
        return response

    s.directory.handle_request = move
    r = request(s)
    assert r.status_code == 409 and r.json()["code"] == "CONFIG_DRIFT"
    assert "business_key" not in r.json() and set(observed) == {"kb.example"}
    assert not (s.directory.user_posts or s.directory.key_posts or s.writes)
