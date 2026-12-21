from mcp.types import Tool, ToolAnnotations

from wkg.domain.contract import TOOLS as definitions  # noqa: F401
from wkg.domain.contract import WRITES
from wkg.domain.contract import validate as validate
from wkg.domain.results import output_schema

TOOLS = {
    name: Tool(
        **fields,
        outputSchema=output_schema(name),
        annotations=ToolAnnotations(
            readOnlyHint=name not in WRITES, destructiveHint=False, openWorldHint=True
        ),
    ).model_dump(mode="json", exclude_none=True)
    for name, fields in definitions.items()
}


def visible(p):
    return [
        v
        for k, v in TOOLS.items()
        if k not in WRITES or (p["allow_write"] and (k != "import_url" or p["url_enabled"]))
    ]
