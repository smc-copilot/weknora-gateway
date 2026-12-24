# 业务应用接入指南

使用 HTTPS 和单个 `Authorization: Bearer <业务 Key>`。新员工 `USER_READY` 且 `access_ready=true` 后即可列库。模型状态独立。业务 Key 不进入 URL、日志或浏览器。

## 1. 先列库，再选择读写目标

POST `/api/v1/knowledge/bases`，JSON `{"scope":"own"}`。动态员工仅列当前个人空间本人创建的库。直接共享使用 `shared`，合并用 `all`。只使用完整结果。`NO_AVAILABLE_KB` 与 `complete=true` 和空数组表示零库，请在 WeKnora 自建。`SCOPE_INCOMPLETE` 不代表空库。仅向明确选择的自有可写文档库提交。缺目标返回 `TARGET_REQUIRED`，目标无效返回 `TARGET_INVALID`，不改投。

以下都是 POST，路径相对 `/api/v1/knowledge`。JSON 上限 2 MiB。表内示例 ID 用真实回包替换。完整请求和响应见 [OpenAPI](rest-v1.openapi.json) 和 [MCP 工具定义](tools.json)。

| REST 路径 | MCP 工具 | JSON 输入示例 | 重点字段 |
|---|---|---|---|
| `/bases` | `list_knowledge_bases` | `{"scope":"own"}` | `bases[].id`、`source`、`writable` |
| `/search` | `search_knowledge` | `{"query":"报销办法","knowledge_base_ids":["kb-1"]}` | `hits[]` 的库、文档 ID、来源和正文片段 |
| `/documents/list` | `list_documents` | `{"knowledge_base_id":"kb-1","page_size":20}` | 按库查看 `pages[].documents`、`code`、`has_more` |
| `/documents/status` | `get_document_status` | `{"knowledge_id":"doc-1"}` | `parse_status`、`retrieval_verified` |
| `/documents/read` | `read_document` | `{"knowledge_id":"doc-1","page_size":20}` | `chunks[]` 的 `chunk_id`、`chunk_index`、`offset`、`text` |
| `/documents/text` | `write_knowledge` | `{"title":"报销办法","content":"附发票","knowledge_base_id":"kb-1"}` | Markdown 新增回执 |
| `/documents/upload` | `upload_document` | `{"attachment_ref":"ref-1","knowledge_base_id":"kb-1"}` | 附件提交回执。REST 还支持直接发送文件 |
| `/documents/import-url` | `import_url` | `{"url":"https://kb.example.org/docs","knowledge_base_id":"kb-1"}` | 已批准抓取范围内的网页回执 |

- `scope` 可取 `own`、`shared`、`all`，省略为 `all`。`shared` 仅含获准的直接共享。共享归属或路径不明继续拒绝，见 [DEF-002 边界](PRODUCT.md)。`SCOPE_INCOMPLETE` 不能报告为已查全。需要时另行发起明确限定自有库的请求。
- 检索 `query` 最长 4096 字符，`match_count` 为 1～50，默认 5。`knowledge_base_ids` 指定 1～200 项，省略则使用有效范围。禁止以空数组或 null 表示全部。区分 `NO_AVAILABLE_KB` 和 `NO_MATCH`。
- 列表和正文分页从 `page=1` 开始，`page_size` 为 1～100，默认 20。续页保持筛选条件和页大小，去掉 `page`，传 `cursor` 等于上次的 `next_cursor`。游标失效须重新读取。正文每次最多 256 KiB UTF-8 文本，检查 `truncated` 和 `next_cursor`。
- 文本标题最多 256 字符，正文最多 200000 字符。网页地址最多 2048 字符，须有 `url_hosts` 和 `fetch_policy_verified=true`，仅限受控 HTTPS，无用户信息、查询串或片段。实际抓取端同样需要出站限制。

## 2. PDF 和 DOCX 上传到读回

向 `/api/v1/knowledge/documents/upload` 发送**原始字节**，只发一份文件。禁止表单包装、Base64 JSON、路径和压缩传输。最大 20 MiB。下游反向代理也需要允许该大小。

| 请求项 | 规则 |
|---|---|
| Authorization | `Bearer <网关业务 Key>`。业务 Key 已激活，授权及 Key 允许写，目标为授权的自有可写库 |
| Content-Type | PDF 用 `application/pdf`，DOCX 用 `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| Idempotency-Key | 二进制必填。建议使用一个随机 UUID。重试保留原号、内容、文件名与目标。不同业务意图使用不同号 |
| X-File-Name | 可选。ASCII 字母、数字、下划线、空格、点和短横线，不能以点开头。主名最长 110 字符，后缀与媒体匹配。省略时为 document.pdf 或 document.docx |
| X-WKG-Upload-Mode | 默认 `submit`。`stage` 只获取私有引用 |
| X-Knowledge-Base-Id | 仅限二进制 submit，动态员工必须传目标 ID。JSON 和 MCP 的写文本、附件提交、网页导入使用 `knowledge_base_id`。旧授权按原规则 |

下例展示直传和读回。调用方提供已有的受保护客户端、业务 Key、已保存的操作号、文件字节及文件中真实存在的唯一检索短语。连接地址指向网关根地址。只有现场授权后才可对真实服务使用。不要记录请求体、响应正文或密钥。

```python
def upload_and_read(client, key, op, content, marker, kb_id, ext="pdf"):
    import time

    media = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }[ext]
    root = "/api/v1/knowledge"
    auth = {"Authorization": "Bearer " + key}

    def check_response(response):
        rid = response.headers.get("X-Request-Id")
        if response.status_code == 413 or not response.content:
            raise RuntimeError(response.status_code, rid, op)
        data = response.json()
        if response.status_code != 200 or not data.get("complete"):
            raise RuntimeError(response.status_code, data.get("code"), rid, op)
        return data

    def read(path, args):
        return check_response(client.post(root + path, headers=auth, json=args))

    receipt = check_response(client.post(
        root + "/documents/upload", content=content,
        headers={**auth, "Content-Type": media, "Idempotency-Key": op, "X-Knowledge-Base-Id": kb_id},
    ))
    if receipt["code"] != "ACCEPTED":
        raise RuntimeError(receipt["code"], op)
    kid = receipt["knowledge_id"]
    for attempt in range(30):
        state = read("/documents/status", {"knowledge_id": kid})
        if state["parse_status"] in ("FAILED", "DELETING", "UNRECOGNIZED"):
            raise RuntimeError(state["parse_status"], op, kid)
        if state["parse_status"] == "PARSED":
            result = read("/search", {
                "query": marker, "knowledge_base_ids": [receipt["knowledge_base_id"]]
            })
            if any(h["knowledge_id"] == kid for h in result["hits"]):
                doc = read("/documents/read", {"knowledge_id": kid})
                if (doc["knowledge_id"] == kid
                    and doc["knowledge_base_id"] == receipt["knowledge_base_id"]
                    and any(marker in c["text"] for c in doc["chunks"])):
                    return kid
        time.sleep(2)
    raise TimeoutError(op, kid)
```

示例使用短测试文档，标记在第一页内。大文档继续传 `cursor=next_cursor` 读取余页。轮询次数仅为示例，耗尽后保留回执续查，不重复上传。长文本、解析失败与未被索引应分别处理。

**需要 MCP 提交时**，同一路径加 `X-WKG-Upload-Mode: stage`，不指定库。成功为 `ATTACHMENT_STAGED`，读取 `attachment_ref` 与 `ttl_seconds`。首次有效期 600 秒，重试不续期。另存一个提交操作号，在 MCP `tools/call` 的 HTTP 头中传 `Idempotency-Key`，工具为 `upload_document`，参数为 `{"attachment_ref":"返回的引用","knowledge_base_id":"kb-1"}`。也可用该参数向原上传地址提交 JSON。动态员工两种提交均须传 `knowledge_base_id`。引用绑定主体、应用、授权和连接，只能消费一次。重查原提交保持同号及同一引用。无需给予下游服务器权限。

## 3. 用同一业务 Key 建立 MCP 会话

采用 Streamable HTTP。`POST /mcp` 使用 `Content-Type: application/json` 和 `Accept: application/json, text/event-stream`，每次一个 JSON-RPC 对象，最多 2 MiB。以下请求分开发送。

首次不带会话 ID。支持 `2025-11-25` 和 `2025-06-18`。

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","clientInfo":{"name":"knowledge-client","version":"1"},"capabilities":{}}}
```

保存响应头 `Mcp-Session-Id`，后续传回该头及 `MCP-Protocol-Version`，后者取协商结果。用同一业务身份发送通知，预期 HTTP 202。

```json
{"jsonrpc":"2.0","method":"notifications/initialized"}
```

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
```

```json
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_knowledge_bases","arguments":{"scope":"own"}}}
```

工具清单根据当前权限返回。先检查 HTTP 和 JSON-RPC `error`，再检查 `result.isError` 及 `result.structuredContent` 内的 `code`、`complete`、`request_id`。空闲 15 分钟后重新握手。主动结束用 `DELETE /mcp`，成功为 204。已认证 GET 返回 405。原会话失效不能据此重发未决写入。

## 4. 失败与重试

写入时优先持久化 `Idempotency-Key`，1～128 个 ASCII 字母、数字、点、下划线或连字符。二进制上传必传。其他写入省略时按相同意图归并 24 小时，未决提交不受该时限约束。同号变更内容会发生 `IDEMPOTENCY_CONFLICT`。查询与提交分别跟踪请求号和业务操作号。

| 结果 | 客户端处理 |
|---|---|
| `ACCEPTED` | 保存 `operation_id`、`knowledge_id`、`knowledge_base_id`，继续核对解析、检索与读回 |
| `SCOPE_INCOMPLETE` 或 `complete=false` | 即使返回 HTTP 200，也不能当作完整结果 |
| 400、401、403 | 查输入、过期引用、身份和授权。禁止更换成平台或空间 Key |
| 409 | 查看业务码，区分资源冲突、范围不完整和提交未知。已发送但结果不明时按原操作号核对，禁止换号补发 |
| 413、415 | 413 为空体，从 `X-Request-Id` 取请求号。415 核对文件媒体类型 |
| 502、503 或断连 | 记录请求号、操作号和时间，先查回执与服务状态。审计失败仍拒绝成功响应 |

遇到 `SUBMISSION_UNKNOWN`，将原始操作号和请求号交给[受控回执核对流程](OPERATIONS.md)。确认解析成功只代表可以读取。写后验证须比对目标库、检索命中的文档 ID 和读回正文。
