"""Transport-independent JSON Schema for the eight knowledge results."""

from .contract import ID, SCOPE, WRITES

STRING = {"type": "string"}
TEXT = {"type": "string", "minLength": 1}
BOOL = {"type": "boolean"}
INTEGER = {"type": "integer"}
NULL = {"type": "null"}
SOURCE = {"enum": ["own", "shared"]}
CURSOR = {
    "type": ["string", "null"],
    "minLength": 1,
    "description": "null 表示末页。续页保留原筛选条件。",
}


def array(items):
    return {"type": "array", "items": items}


def obj(fields, optional=None):
    return {
        "type": "object",
        "properties": {**fields, **(optional or {})},
        "required": list(fields),
        "additionalProperties": False,
    }


def response(fields, codes=None, complete=True, optional=None):
    return obj(
        {
            "request_id": ID,
            "code": {"enum": codes} if codes else TEXT,
            "complete": BOOL if complete is None else {"const": complete},
            **fields,
        },
        optional,
    )


BASE = obj(dict(id=ID, name=STRING, type=STRING, source=SOURCE, writable=BOOL))
BASE["if"] = {"properties": {"source": {"const": "shared"}}}
BASE["then"] = {"properties": {"writable": {"const": False}}}
DOC = dict(knowledge_id=ID, knowledge_base_id=ID, source=SOURCE, title=STRING)
HIT = obj(
    {**DOC, "text": STRING}, dict(chunk_id=ID, chunk_index=INTEGER, start_at=INTEGER, end_at=INTEGER)
)
SUMMARY = obj(dict(knowledge_id=ID, title=STRING, parse_status=STRING))
PAGE = {
    "oneOf": [
        obj(
            dict(
                knowledge_base_id=ID,
                source=SOURCE,
                page={"type": "integer", "minimum": 1},
                documents=array(SUMMARY),
                has_more=BOOL,
                code={"const": "OK"},
            )
        ),
        obj(
            dict(
                knowledge_base_id=ID,
                documents={**array(SUMMARY), "maxItems": 0},
                has_more=NULL,
                code={**TEXT, "not": {"const": "OK"}},
            )
        ),
    ]
}
CHUNK = obj(
    dict(chunk_id=ID, chunk_index=INTEGER, offset={"type": "integer", "minimum": 0}, text=STRING)
)
OP = {"type": "string", "pattern": "^[a-zA-Z0-9._-]{1,128}$"}
RECEIPT = response(
    dict(
        operation_id=OP,
        knowledge_base_id=ID,
        knowledge_id=ID,
        submission={"const": "ACCEPTED"},
        retrieval_verified=BOOL,
    ),
    ["ACCEPTED"],
)
STATUS = response(
    {
        **DOC,
        "parse_status": {"enum": ["PROCESSING", "PARSED", "FAILED", "DELETING", "UNRECOGNIZED"]},
        "native_status": {"type": ["string", "null"]},
        "reason": {"enum": [None, "UPSTREAM_PARSE_FAILED"]},
        "retrieval_verified": BOOL,
    },
    ["OK"],
)
READ = response(
    {**DOC, "chunks": {**array(CHUNK), "minItems": 1}, "truncated": BOOL, "next_cursor": CURSOR},
    ["OK"],
)
READ.update(
    {
        "if": {"properties": {"truncated": {"const": True}}},
        "then": {"properties": {"next_cursor": TEXT}},
        "else": {"properties": {"next_cursor": NULL}},
    }
)


def catalog_result(fields):
    schema = response({**SCOPE, **fields}, ["OK", "NO_AVAILABLE_KB", "SCOPE_INCOMPLETE"], None)
    schema.update(
        {
            "if": {"properties": {"code": {"const": "SCOPE_INCOMPLETE"}}},
            "then": {"properties": {"complete": {"const": False}}},
            "else": {"properties": {"complete": {"const": True}}},
        }
    )
    return schema


SUCCESS = {
    "list_knowledge_bases": catalog_result(dict(bases=array(BASE))),
    "list_documents": catalog_result(dict(pages=array(PAGE), next_cursor=CURSOR)),
    "search_knowledge": response(
        {**SCOPE, "hits": array(HIT)}, ["OK", "NO_MATCH", "NO_AVAILABLE_KB"]
    ),
    "read_document": READ,
    "get_document_status": STATUS,
    **{name: RECEIPT for name in sorted(WRITES)},
}
ERROR = response({}, complete=False, optional={"operation_id": OP})
ERROR["properties"]["code"] = {
    **TEXT,
    "not": {
        "enum": [
            "OK",
            "ACCEPTED",
            "NO_MATCH",
            "NO_AVAILABLE_KB",
            "SUBMISSION_UNKNOWN",
            "SUBMISSION_REJECTED",
        ]
    },
}
SUBMISSION_ERRORS = [
    response(
        {"operation_id": OP, "submission": {"const": state}},
        ["SUBMISSION_" + state],
        False,
        {"knowledge_base_id": ID},
    )
    for state in ("UNKNOWN", "REJECTED")
]
WRITE_ERROR = {"type": "object", "oneOf": [ERROR, *SUBMISSION_ERRORS]}


def output_schema(name):
    # MCP returns application failures in structuredContent as well as normal results.
    return {"type": "object", "oneOf": [SUCCESS[name], WRITE_ERROR if name in WRITES else ERROR]}
