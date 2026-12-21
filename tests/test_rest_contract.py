"""Offline OpenAPI and transport parity checks."""

import json

from jsonschema import Draft202012Validator as Validator

from scripts.export_openapi import OUT, admin, business, document


def test_openapi_matches_routes():
    doc = json.loads(OUT.read_text(encoding="utf-8"))
    assert doc == document()
    assert len(doc["paths"]) == 45
    operation = doc["paths"]["/api/v1/admin/employees/onboard"]["post"]
    assert operation["parameters"][0]["required"] is True
    request = operation["requestBody"]["content"]["application/json"]["schema"]
    assert request["required"] == ["email"] and request["properties"]["model_api_key"]["writeOnly"]
    assert not Validator(request).is_valid(dict(email="new@example.org", allow_write=True))
    for module, scheme in [(admin, "AdminKey"), (business, "BusinessKey")]:
        for route in module.router.routes:
            assert route.methods == {"POST"}
            op = doc["paths"][route.path]["post"]
            assert op["security"] == [{scheme: []}]
            body = op["requestBody"]["content"]["application/json"]["schema"]
            Validator.check_schema(body)
            assert body["additionalProperties"] is False
            if scheme == "BusinessKey":
                assert not set(body["properties"]) & {
                    "api_key",
                    "tenant_id",
                    "subject_id",
                    "billing_ref",
                }


def test_admin_contract_examples():
    from scripts.export_openapi import admin_schema

    check = Validator(admin_schema("workspace.ensure"))
    assert check.is_valid({"email": "person@example.org"})
    assert not check.is_valid({"email": "person@example.org", "tenant_id": "1"})
    check = Validator(admin_schema("grant.preview"))
    body = dict(subject_id="s", connection_id="c", allow_write=False, allow_shared_read=False)
    assert check.is_valid(dict(body, kb_scope_mode="all"))
    assert not check.is_valid(dict(body, kb_scope_mode="selected", allowed_kb_ids=[]))
    assert not check.is_valid(dict(body, kb_scope_mode="all", allowed_kb_ids=["abc"]))
    assert check.is_valid(dict(body, kb_scope_mode="selected", allowed_kb_ids=["abc"]))
    assert "proof_ref" not in admin_schema("connection.resume")["properties"]
