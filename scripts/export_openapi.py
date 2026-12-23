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
    "employee.ensure": "employee_no email",
    "employee.models": "employee_no email model_api_key",
    "employee.sync": "op_id expected_version target profile",
    "instance.register": "op_id expected_version",
    "instance.probe": "",
    "instance.status": "",
    "instance.set": "op_id expected_version enabled",
    "connection.inspect": "connection_id",
    "grant.draft": "op_id id expected_version subject_id connection_id allow_read allow_write allow_shared_read kb_scope_mode",
    "grant.publish_draft": "op_id draft_id expected_version",
    "space_key.preview": "connection_id email",
    "space_key.rotate": "op_id expected_version connection_id key_id email",
    "space_key.revoke": "op_id expected_version connection_id key_id email",
    "ops.metrics": "",
    "ops.events": "",
    "workspace.resolve": "email",
    "workspace.ensure": "email",
    "workspace.onboard": "email",
    "employee.onboard": "email",
    "user.create": "op_id username email",
    "space.create": "op_id name",
    "member.add": "op_id tenant_id user_id email role",
    "member.role": "op_id tenant_id user_id role expected_role",
    "member.remove": "op_id tenant_id user_id expected_role",
    "model.configure": "op_id email api_key revision subject_id",
    "model.refresh": "email op_id",
    "model.status": "email",
    "grant.preview": "subject_id connection_id allow_write allow_shared_read kb_scope_mode",
    "resource.status": "kind id",
}
OPTIONAL = {
    "ops.metrics": "minutes connection_id",
    "ops.events": "connection_id subject_id app code request_id operation_id after limit since until",
    "grant.draft": "allowed_kb_ids default_write_kb_id expires_at",
    "employee.onboard": "model_api_key",
    "model.configure": "embedding_dimension",
    "grant.preview": "allowed_kb_ids details",
    "subject.sync": "display_name",
    "grant.publish": "allowed_kb_ids default_write_kb_id expires_at allow_write allow_shared_read",
    "key.issue": "limit_ids read_only",
}
TEXT = {"type": "string", "minLength": 1}
NUM = {"type": "integer", "minimum": 0}
ROLES = {"type": "string", "enum": ["viewer", "contributor", "admin", "owner"]}
ARRAY = {"type": "array", "minItems": 1, "maxItems": 200, "items": ID}
TYPES = {
    "employee_no": {**ID, "minLength": 2, "maxLength": 50},
    "enabled": {"type": "boolean"},
    "details": {"type": "boolean"},
    "minutes": {**NUM, "minimum": 1, "maximum": 1440},
    "since": {**TEXT, "format": "date-time"},
    "until": {**TEXT, "format": "date-time"},
    "model_api_key": {**TEXT, "writeOnly": True, "maxLength": 4096, "pattern": "^[!-~]+$"},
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
    if name == "employee.sync":
        from wkg.domain.employee import REQUIRED as PROFILE_FIELDS
        from wkg.domain.results import obj

        props = {k: ID for k in PROFILE_FIELDS.split()}
        properties["target"] = obj(
            dict(
                email=TYPES["email"],
                employee_ref=ID,
                target_ref=ID,
                username={**TEXT, "minLength": 2, "maxLength": 50},
                create_if_missing={"type": "boolean"},
            )
        )
        properties["profile"] = obj(
            dict(**props, revision={**NUM, "minimum": 1}, expires_at=TYPES["expires_at"]),
            dict(kb_id=ID, kb_name={**TEXT, "maxLength": 128}),
        )
        properties["profile"]["oneOf"] = [{"required": ["kb_name"]}, {"required": ["kb_id"]}]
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
            if name in ("employee.ensure", "employee.models"):
                responses["413"] = answer("请求体超过 2 MiB", ref("Error"))
                responses["202"] = answer("同一员工正在办理。用同一组业务字段重查。", ref("Error"))
            if name == "employee.onboard":
                responses["202"] = answer("办理中，请用原幂等号重查", ref("Error"))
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
            if name in WRITES or name in ("workspace.onboard", "employee.onboard"):
                onboarding = name in ("workspace.onboard", "employee.onboard")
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
            for item in responses.values():
                item["headers"] = {
                    "X-Request-Id": {"schema": ID, "description": "服务端生成的请求号"}
                }
            if name == "upload_document":
                from wkg.domain.results import response as schema_response

                schemas["StagedAttachment"] = schema_response(
                    {
                        "attachment_ref": ID,
                        "ttl_seconds": {"type": "integer", "minimum": 1, "maximum": 600},
                    },
                    ["ATTACHMENT_STAGED"],
                )
                responses["200"]["content"]["application/json"]["schema"] = {
                    "oneOf": [ref(result_name), ref("StagedAttachment")]
                }
                responses["415"] = answer("仅支持 PDF、DOCX 二进制或 JSON 引用", ref("Error"))
                responses["415"]["headers"] = responses["400"]["headers"]
                responses["200"]["content"]["application/json"]["examples"] = {
                    "stage": {
                        "value": {
                            "request_id": "r1",
                            "code": "ATTACHMENT_STAGED",
                            "complete": True,
                            "attachment_ref": "ref1",
                            "ttl_seconds": 600,
                        }
                    },
                    "submit": {
                        "value": {
                            "request_id": "r2",
                            "code": "ACCEPTED",
                            "complete": True,
                            "operation_id": "file1",
                            "submission": "ACCEPTED",
                            "retrieval_verified": False,
                            "knowledge_base_id": "kb1",
                            "knowledge_id": "doc1",
                        }
                    },
                }
                responses["413"]["description"] = (
                    "原始文件超过 20 MiB 或 JSON 超过 2 MiB，空响应体，带 X-Request-Id"
                )
                operation["description"] = (
                    "二进制调用必须传 Idempotency-Key。submit 直接写入指定或默认自有库。stage 仅换取 600 秒有效的引用，不能指定库。JSON 引用沿用原参数。"
                )
                operation["parameters"][0]["description"] = (
                    "原始文件必填，格式同操作 ID。JSON 引用可选，跨协议重试保持原意图。"
                )
                operation["parameters"] += [
                    {"name": n, "in": "header", "required": False, "schema": t, "description": desc}
                    for n, t, desc in [
                        (
                            "X-WKG-Upload-Mode",
                            {"enum": ["submit", "stage"], "default": "submit"},
                            "二进制专用",
                        ),
                        ("X-Knowledge-Base-Id", ID, "仅限二进制 submit"),
                        (
                            "X-File-Name",
                            {
                                "type": "string",
                                "maxLength": 115,
                                "pattern": r"^[a-zA-Z0-9_ -][a-zA-Z0-9_ .-]{0,109}\.([Pp][Dd][Ff]|[Dd][Oo][Cc][Xx])$",
                            },
                            "二进制专用，不接受路径",
                        ),
                    ]
                ]
                for mime in business.MEDIA:
                    operation["requestBody"]["content"][mime] = {
                        "schema": {"type": "string", "format": "binary", "contentMediaType": mime}
                    }
                operation["requestBody"]["content"]["application/json"]["example"] = {
                    "attachment_ref": "uploaded-ref"
                }
            if name in ("employee.ensure", "employee.models"):
                purpose = (
                    "用工号和邮箱创建或复用员工，返回同一有效业务 Key。无需模型 Token。"
                    if name == "employee.ensure"
                    else "传工号、邮箱及员工的模型 Token，核实四个默认角色和自有文档库。"
                )
                operation["description"] = purpose + (
                    "由运维先登记实例。日常调用免 H1，无需传目标引用或内部编号。"
                    "主实例未登记或地址不符返回 409 CONFIG_DRIFT，停用返回 503 INSTANCE_DISABLED。"
                )
            if name in ("instance.register", "instance.status", "instance.probe"):
                operation["description"] = {
                    "instance.register": "运维凭有效 H1 登记实例，首次版本为 0。保存地址约束和稳定目标，不开通员工。",
                    "instance.status": "运维核实实例状态。员工办理要求 registered 和 enabled 同时为 true。",
                    "instance.probe": "凭 H1 访问上游验证管理员。探测结果不写入实例登记。",
                }[name]
            examples = {
                "instance.register": {"op_id": "register-primary-01", "expected_version": 0},
                "instance.status": {},
                "instance.probe": {},
                "employee.ensure": {"employee_no": "E1001", "email": "employee@example.org"},
                "employee.models": {
                    "employee_no": "E1001",
                    "email": "employee@example.org",
                    "model_api_key": "<employee-token>",
                },
                "employee.onboard": {
                    "email": "employee@example.org",
                    "model_api_key": "<space-provider-key>",
                },
                "employee.sync": {
                    "op_id": "directory-01",
                    "expected_version": 0,
                    "target": {
                        "email": "employee@example.org",
                        "employee_ref": "e1",
                        "target_ref": "site-a",
                        "username": "employee01",
                        "create_if_missing": True,
                    },
                    "profile": {
                        "employee_ref": "e1",
                        "source": "hr",
                        "subject_id": "person-01",
                        "grant_id": "grant-01",
                        "key_id": "key-01",
                        "app_instance": "app-01",
                        "recipient_ref": "receiver-01",
                        "revision": 1,
                        "expires_at": "2027-03-31T00:00:00Z",
                        "kb_name": "个人文档",
                    },
                },
                "model.configure": {
                    "op_id": "model-01",
                    "email": "employee@example.org",
                    "subject_id": "person-01",
                    "revision": 1,
                    "api_key": "<space-provider-key>",
                    "embedding_dimension": 2560,
                },
                "list_knowledge_bases": {},
                "search_knowledge": {"query": "验收标记"},
                "read_document": {"knowledge_id": "doc-1"},
                "get_document_status": {"knowledge_id": "doc-1"},
                "write_knowledge": {"title": "测试", "content": "验收标记"},
                "list_documents": {"scope": "own"},
                "import_url": {"url": "https://example.invalid/test"},
                "space_key.preview": {"email": "employee@example.org", "connection_id": "conn-01"},
                "ops.metrics": {"minutes": 5},
                "ops.events": {"limit": 50},
            }
            if name in examples:
                operation["requestBody"]["content"]["application/json"]["example"] = examples[name]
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
