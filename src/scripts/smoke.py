"""Read-only probe using the official Python MCP client."""

import argparse
import asyncio
import getpass
import json
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def probe(args):
    u = urlsplit(args.endpoint)
    if (
        (
            u.scheme != "https"
            and not (u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost"))
        )
        or u.username
        or u.password
        or u.query
        or u.fragment
    ):
        raise SystemExit("请使用可信 HTTPS 入口，本机测试可使用回环地址。")
    token = (
        json.loads(Path(args.key_file).read_text())["business_key"]
        if args.key_file
        else getpass.getpass("网关业务 Key ")
    )
    async with httpx.AsyncClient(
        headers={"Authorization": "Bearer " + token},
        trust_env=False,
        follow_redirects=False,
        timeout=40,
    ) as client:
        async with streamable_http_client(args.endpoint, http_client=client) as (r, w, _):
            async with ClientSession(r, w) as session:
                init = await session.initialize()
                tools = await session.list_tools()
                result = await session.call_tool("list_knowledge_bases", {"scope": args.scope})
                value = result.structuredContent or {}
                print(
                    json.dumps(
                        {
                            "version": init.protocolVersion,
                            "tools": [t.name for t in tools.tools],
                            "code": value.get("code"),
                            "complete": value.get("complete"),
                            "visible_bases": len(value.get("bases", [])),
                        },
                        ensure_ascii=False,
                    )
                )
                return int(result.isError or not value.get("complete"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint", default="http://127.0.0.1:8765/mcp")
    ap.add_argument("--key-file")
    ap.add_argument("--scope", default="all", choices=["all", "own", "shared"])
    try:
        raise SystemExit(asyncio.run(probe(ap.parse_args())))
    except Exception as e:
        raise SystemExit("握手或探测失败 " + type(e).__name__) from None
