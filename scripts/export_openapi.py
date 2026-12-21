"""Run python -m scripts.export_openapi from the repository root. No network or configuration access."""

import json
from pathlib import Path

from wkg import __version__
from wkg.domain.contract import ID, TOOLS, WRITES
from wkg.domain.grants import FIELDS
from wkg.interfaces import admin
from wkg.interfaces import rest as business

OUT = Path(__file__).resolve().parents[1] / "docs" / "rest-v1.openapi.json"
REQUIRED = {
    "workspace.resolve": "email",
    "workspace.ensure": "email",
    "workspace.onboard": "email",
    "user.create": "op_id username email",
    "space.create": "op_id name",
    "member.add": "op_id tenant_id user_id email role",
    "member.role": "op_id tenant_id user_id role expected_role",
    "member.remove": "op_id tenant_id user_id expected_role",
    "model.configure": "op_id email api_key revision billing_ref allocation_ref subject_id",
    "model.status": "email",
    "billing.confirm": "subject_id connection_id connection_version revision billing_ref allocation_ref evidence_ref",
    "billing.usage": "subject_id connection_id",
    "grant.preview": "subject_id connection_id allow_write allow_shared_read kb_scope_mode",
    "resource.status": "kind id",
}
OPTIONAL = {
    "model.configure": "embedding_dimension",
    "billing.usage": "after limit",
    "grant.preview": "allowed_kb_ids",
    "subject.sync": "display_name",
    "grant.publish": "allowed_kb_ids default_write_kb_id expires_at allow_write allow_shared_read",
    "key.issue": "limit_ids read_only",
}
TEXT = {"type": "string", "minLength": 1}
NUM = {"type": "integer", "minimum": 0}
ROLES = {"type": "string", "enum": ["viewer", "contributor", "admin", "owner"]}
ARRAY = {"type": "array", "minItems": 1, "maxItems": 200, "items": ID}
TYPES = {
    "api_key": {**TEXT, "writeOnly": True, "maxLength": 4096, "pattern": "^[!-~]+$"},
    "name": {**TEXT, "maxLength": 128},
    "username": {**TEXT, "maxLength": 128},
    "email": {**TEXT, "format": "email"},
    "display_name": {"type": "string"},
    "tenant_id": {"type": "string", "pattern": "^[1-9][0-9]*$"},
    "role": ROLES,
    "expected_role": ROLES,
    "limit_ids": ARRAY,
    "allowed_kb_ids": ARRAY,
    "kb_scope_mode": {"type": "string", "enum": ["all", "selected"]},
    "expires_at": {**TEXT, "format": "date-time", "description": "UTC, Z or +00:00"},
    "allow_read": {"type": "boolean", "const": True},
    "allow_write": {"type": "boolean"},
    "allow_shared_read": {"type": "boolean"},
    "read_only": {"type": "boolean"},
    "revision": NUM,
    "expected_version": NUM,
    "connection_version": NUM,
    "embedding_dimension": {**NUM, "minimum": 1, "maximum": 65536},
    "after": NUM,
    "limit": {**NUM, "minimum": 1, "maximum": 200},
}


def admin_schema(name):
    optional = OPTIONAL.get(name, "").split()
    if name in FIELDS:
        keys = ["id", "op_id", "expected_version"] + [
            k for k in FIELDS[name].split() if k != "proof_ref"
        ]
    else:
        keys = REQUIRED[name].split() + optional
    properties = {k: TYPES.get(k, ID) for k in keys}
    schema = dict(
        type="object",
        properties=properties,
        required=[k for k in keys if k not in optional],
        additionalProperties=False,
    )
    if "kb_scope_mode" in keys:
        schema["if"] = {"properties": {"kb_scope_mode": {"const": "selected"}}}
        schema["then"] = {"required": ["allowed_kb_ids"]}
        schema["else"] = {"not": {"required": ["allowed_kb_ids"]}}
    if name == "model.configure":
        properties["revision"] = {**NUM, "minimum": 1}
        properties["embedding_dimension"] = {
            **TYPES["embedding_dimension"],
            "description": "部署端未配置维度时必填",
        }
    if "kind" in keys:
        values = (
            ["person", "application"]
            if name == "subject.sync"
            else ["key", "connection", "grant", "subject", "operation"]
        )
        properties["kind"] = {"type": "string", "enum": values}
    return schema


def document():
    from scripts.admin_results import ADMIN, WAIT, WORKSPACE
    from wkg.domain.results import ERROR, SUCCESS, WRITE_ERROR

    paths = {}
    schemas = {
        "Error": ERROR,
        "WriteError": WRITE_ERROR,
        "OnboardBlocked": WAIT,
        "WorkspaceResult": WORKSPACE,
    }

    def ref(name):
        return {"$ref": "#/components/schemas/" + name}

    def answer(description, schema):
        return {"description": description, "content": {"application/json": {"schema": schema}}}

    errors = {
        "400": "参数或协议字段无效",
        "401": "缺少有效凭证",
        "403": "未获授权或策略拒绝",
        "404": "对象不存在",
        "409": "冲突、未决或条件未满足，先核对原操作",
        "502": "上游响应异常",
        "503": "运行条件、审计或依赖不可用",
        "default": "失败，检查 code 与 complete",
    }
    for mod, scheme in [(business, "BusinessKey"), (admin, "AdminKey")]:
        for path, name in mod.ROUTES.items():
            is_business = mod is business
            request = TOOLS[name]["inputSchema"] if is_business else admin_schema(name)
            key = name.replace(".", "_")
            result_name = key + "Result"
            schemas[result_name] = SUCCESS[name] if is_business else ADMIN[name]
            responses = {
                "200": answer("检查业务结果及完整性", ref(result_name)),
                "413": {"description": "请求体超过 2 MiB，无响应体"},
            }
            if name == "workspace.onboard":
                responses["202"] = answer(
                    "办理中或待回读，查询原操作号",
                    {
                        "allOf": [
                            ref("OnboardBlocked"),
                            {"properties": {"code": {"enum": ["IN_PROGRESS", "CONFIRM_PENDING"]}}},
                        ]
                    },
                )
            for http, description in errors.items():
                failure = ref("WriteError" if name in WRITES else "Error")
                if name == "workspace.onboard" and http not in ("400", "401", "403"):
                    failure = {"oneOf": [failure, ref("OnboardBlocked")]}
                elif name in ("workspace.resolve", "workspace.ensure"):
                    failure = {"oneOf": [failure, ref("WorkspaceResult")]}
                responses[http] = answer(description, failure)
            operation = {
                "operationId": key,
                "summary": TOOLS[name]["description"] if is_business else name,
                "tags": ["knowledge" if is_business else "admin"],
                "security": [{scheme: []}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": request}},
                },
                "responses": responses,
            }
            if name in WRITES or name == "workspace.onboard":
                onboarding = name == "workspace.onboard"
                operation["parameters"] = [
                    {
                        "name": "Idempotency-Key",
                        "in": "header",
                        "required": onboarding,
                        "description": "唯一请求头。同一业务意图沿用原号，受理未知时先查询。",
                        "schema": ID
                        if onboarding
                        else {"type": "string", "pattern": "^[a-zA-Z0-9._-]{1,128}$"},
                    }
                ]
            paths[mod.router.prefix + path] = {"post": operation}
    security = {
        k: {"type": "http", "scheme": "bearer", "bearerFormat": s}
        for k, s in (("BusinessKey", "wkg_"), ("AdminKey", "wkga_"))
    }
    return {
        "openapi": "3.1.0",
        "info": {"title": "WeKnora Gateway REST", "version": __version__},
        "paths": paths,
        "components": {"securitySchemes": security, "schemas": schemas},
    }


if __name__ == "__main__":
    from wkg.interfaces.tools import TOOLS as public_tools

    for path, data in ((OUT, document()), (OUT.with_name("tools.json"), list(public_tools.values()))):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
