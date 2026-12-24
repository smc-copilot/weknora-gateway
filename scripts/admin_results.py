"""Static administrative response contracts, never generated from captured production data."""

from wkg.domain.contract import ID
from wkg.domain.grants import FIELDS
from wkg.domain.results import BASE, BOOL, INTEGER, TEXT, array, obj, response

NT = {"type": ["string", "null"]}
POS = {"type": "integer", "minimum": 1}
VERSION = {"type": ["integer", "null"], "minimum": 1}
REFS = {"type": ["array", "null"], "items": ID}
NEXT = {
    "enum": [
        "NONE",
        "CHECK_CONFIG",
        "WAIT_APPROVAL",
        "VERIFY_IDENTITY",
        "RECONCILE",
        "RETRY_PROBE",
        "READ_BACK",
    ]
}
CONSISTENCY = {"enum": ["NOT_CHECKED", "LOCAL_MATCH", "CONSISTENT", "INCONSISTENT", "UNKNOWN"]}
STAGE = {
    "enum": [
        "PRECHECK",
        "LOOKUP",
        "CREATE_USER",
        "VERIFY_SPACE",
        "CHECK_KEY",
        "ISSUE",
        "PROBE",
        "BIND",
        "CONFIRM",
        "CONFIRMED",
    ]
}
PARENT = dict(
    operation_id=NT,
    stage=STAGE,
    user_status={"enum": ["UNKNOWN", "EXISTING", "CREATED"]},
    user_id=NT,
    tenant_id=NT,
    space_verified=BOOL,
    key_status={"enum": ["UNKNOWN", "ABSENT", "CANDIDATE", "ISSUED", "REUSED", "CONFLICT"]},
    connection_ref=NT,
    connection_version=VERSION,
    consistency=CONSISTENCY,
    reason_codes=array(TEXT),
    next_action=NEXT,
    knowledge_write_authorized={"const": False},
)
ONBOARD = response(
    {
        **PARENT,
        "status": {"const": "PASS"},
        "stage": {"const": "CONFIRMED"},
        "user_id": ID,
        "tenant_id": ID,
        "space_verified": {"const": True},
        "operation_id": ID,
        "connection_ref": ID,
        "connection_version": POS,
        "consistency": {"const": "CONSISTENT"},
        "user_status": {"enum": ["EXISTING", "CREATED"]},
        "key_status": {"enum": ["ISSUED", "REUSED"]},
        "next_action": {"const": "NONE"},
        "reason_codes": {"type": "array", "maxItems": 0},
    },
    ["CONNECTION_BOUND"],
)
WAIT = response(
    {
        **PARENT,
        "status": {"enum": ["FAIL", "BLOCKED"]},
        "connection_ref": {"type": "null"},
        "connection_version": {"type": "null"},
    },
    complete=False,
)
WAIT["properties"]["code"] = {**TEXT, "not": {"const": "CONNECTION_BOUND"}}
WORKSPACE = response(
    dict(
        schema_version=POS,
        run_id=NT,
        environment_ref=NT,
        candidate_ref=NT,
        stage=TEXT,
        status={"enum": ["PASS", "BLOCKED", "FAIL"]},
        missing_fields=array(TEXT),
        checked_at=TEXT,
        user_id=NT,
        tenant_id=NT,
        space_verified=BOOL,
        key_status=TEXT,
        key_id=NT,
        connection_ref=NT,
        operation_id=NT,
        knowledge_write_authorized={"const": False},
    ),
    complete=None,
    optional=dict(
        connection_version=VERSION,
        consistency=CONSISTENCY,
        reason_codes=array(TEXT),
        next_action=NEXT,
    ),
)
PROJECTION = response(
    dict(
        revision=POS,
        operation_id=ID,
        subject_id=ID,
        model_ids={"type": "object", "additionalProperties": TEXT},
        confirmed_defaults={"enum": [0, 4]},
        pending_create=NT,
    ),
    ["CONFIGURED", "CONFIGURING", "DRIFT"],
    complete=None,
    optional=dict(replayed=BOOL),
)
STATUS = {
    "oneOf": [
        response(
            dict(
                id=ID, kind={"enum": ["person", "application"]}, source=ID, enabled=BOOL, version=POS
            ),
            ["OK"],
        ),
        response(dict(id=ID, instance_id=ID, space_ref=ID, enabled=BOOL, version=POS), ["OK"]),
        response(
            dict(
                id=ID,
                subject_id=ID,
                connection_id=ID,
                enabled=BOOL,
                version=POS,
                allowed=REFS,
                allow_write=BOOL,
                allow_shared_read=BOOL,
                default_kb=NT,
            ),
            ["OK"],
        ),
        response(
            dict(
                id=ID,
                grant_id=ID,
                app=ID,
                state={"enum": ["pending", "active", "revoked"]},
                read_only=BOOL,
                limits=REFS,
                version=POS,
            ),
            ["OK"],
        ),
        response(
            dict(
                op=ID,
                operation_id=ID,
                status=TEXT,
                stage={"enum": STAGE["enum"] + ["SUBJECT", "MODELS", "LIBRARY", "GRANT", "DELIVERY"]},
                next_action=NEXT,
                connection_ref=NT,
                connection_version=VERSION,
                child_stage=NT,
                child_operation_id=NT,
            ),
            complete=None,
        ),
    ]
}
EMPLOYEE = dict(
    operation_id=ID,
    connection_ref=ID,
    connection_version=POS,
    subject_id=ID,
    grant_id=ID,
    key_id=ID,
    app_instance=ID,
    recipient_ref=ID,
    default_write_kb_id=ID,
    model_revision=POS,
)
ADMIN = {
    "employee.ensure": response(
        dict(
            employee_no=ID,
            email=TEXT,
            access_mode={"enum": ["employee_dynamic", "legacy"]},
            access_ready=BOOL,
            created=BOOL,
            business_key={**TEXT, "pattern": "^wkg_[A-Za-z0-9_-]+$", "readOnly": True},
        ),
        ["USER_READY"],
    ),
    "employee.models": response(
        dict(
            employee_no=ID,
            email=TEXT,
            confirmed_defaults={"const": 4},
            access_mode={"enum": ["employee_dynamic", "legacy"]},
            access_ready=BOOL,
        ),
        ["MODELS_READY"],
    ),
    "employee.onboard": {
        "oneOf": [
            response(
                {
                    **EMPLOYEE,
                    "key_version": {"const": 1},
                    "knowledge_write_authorized": {"const": False},
                },
                ["DELIVERY_PENDING"],
                complete=False,
                optional={
                    "business_key": {
                        **TEXT,
                        "pattern": "^wkg_[A-Za-z0-9_-]+$",
                        "description": "仅首次签发返回，请立即交付给指定接收方",
                    }
                },
            ),
            response(
                {
                    **EMPLOYEE,
                    "key_version": {"const": 2},
                    "knowledge_write_authorized": {"const": True},
                },
                ["BUSINESS_READY"],
            ),
        ]
    },
    "workspace.resolve": WORKSPACE,
    "workspace.ensure": WORKSPACE,
    "workspace.onboard": ONBOARD,
    "model.status": PROJECTION,
    "model.configure": PROJECTION,
    "model.refresh": PROJECTION,
    "resource.status": STATUS,
    "grant.preview": response(
        {"bases": array(BASE)},
        ["OK"],
        optional=dict(
            restrictions=array(obj(dict(id=ID, reason={"enum": ["NOT_VISIBLE", "READ_ONLY"]})))
        ),
    ),
    "user.create": response(
        dict(op_id=ID, user_id=ID, tenant_id=ID, stage=STAGE, next_action=NEXT),
        ["USER_CREATED", "USER_EXISTS"],
        optional=dict(replayed=BOOL),
    ),
    "space.create": response(
        dict(op_id=ID, tenant_id=ID, owner_id=ID), ["SPACE_CREATED"], optional=dict(replayed=BOOL)
    ),
}
for name in ("member.add", "member.role", "member.remove"):
    ADMIN[name] = response(
        dict(op_id=ID, tenant_id=ID, user_id=ID, role=NT),
        ["MEMBERSHIP_CONFIRMED"],
        optional=dict(replayed=BOOL),
    )
for name in FIELDS:
    if name == "connection.bind":
        continue
    fields = dict(id=ID, op_id=ID, version=POS)
    if name in ("key.issue", "key.rotate"):
        ADMIN[name] = {
            "oneOf": [
                response({**fields, "business_key": {**TEXT, "readOnly": True}}, ["OK"]),
                response({**fields, "replayed": {"const": True}}, ["OK"]),
            ]
        }
    else:
        ADMIN[name] = response(fields, ["OK"], optional=dict(replayed=BOOL))

IMPACT = dict(grant_ids=array(ID), business_key_ids=array(ID))
INSTANCE_WRITE = response(dict(op_id=ID, instance_id=ID, version=POS, enabled=BOOL), ["OK"])
LOG_ENTRY = obj(
    dict(
        seq=POS,
        ts=TEXT,
        request_id=TEXT,
        operation_id=NT,
        action=TEXT,
        protocol=NT,
        code=TEXT,
        stage=TEXT,
        duration_ms={"type": ["integer", "null"]},
        app=NT,
        subject_id=NT,
        connection_id=NT,
        from_version={"type": ["integer", "null"]},
        to_version=VERSION,
        grant_version=VERSION,
        connection_version=VERSION,
    )
)
ADMIN.update(
    {
        "employee.sync": response(dict(op_id=ID, employee_ref=ID, version=POS), ["OK"]),
        "instance.register": INSTANCE_WRITE,
        "instance.set": INSTANCE_WRITE,
        "instance.status": response(
            dict(instance_id=ID, registered=BOOL, enabled=BOOL, version=INTEGER), ["OK"]
        ),
        "instance.probe": response(dict(instance_id=ID, verified={"const": True}), ["OK"]),
        "grant.draft": response(
            dict(draft_id=ID, id=ID, base_version=INTEGER, effective_ids=array(ID)), ["OK"]
        ),
        "grant.publish_draft": ADMIN["grant.publish"],
        "connection.inspect": response(
            dict(connection_id=ID, version=POS, instance_id=ID, visible_count=INTEGER, **IMPACT),
            ["OK"],
        ),
        "space_key.preview": response(
            dict(
                connection_id=ID,
                version=POS,
                key_id=ID,
                secret_version=POS,
                state={"enum": ["ACTIVE", "ISSUING", "SWITCHED", "RETIRING"]},
                retired_key_id=NT,
                **IMPACT,
            ),
            ["OK"],
        ),
        "space_key.rotate": response(
            dict(op_id=ID, version=POS, key_id=ID, retired_key_id=ID), ["SPACE_KEY_SWITCHED"]
        ),
        "space_key.revoke": response(
            dict(op_id=ID, version=POS, retired_key_id=ID), ["SPACE_KEY_REVOKED"]
        ),
        "ops.metrics": response(
            dict(
                instance_id=ID,
                minutes=POS,
                connections=INTEGER,
                unavailable=INTEGER,
                degraded=BOOL,
                requests=INTEGER,
                incomplete=INTEGER,
                upstream_errors=INTEGER,
                unknown_submissions=INTEGER,
                open_unknown_now=INTEGER,
                max_ms=INTEGER,
            ),
            ["OK"],
        ),
        "ops.events": response(dict(items=array(LOG_ENTRY), after=INTEGER), ["OK"]),
    }
)
