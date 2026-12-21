# WeKnora Gateway 接口速查

> 当前代码为 RC3。模块位置见[源码导读](../README.md)，REST 接口见[OpenAPI](rest-v1.openapi.json)。业务 REST 与 MCP 共用授权、计费归属和审计。


涉及协议时核对网关契约和标准客户端用例。

## C1 会话

实现见 [interfaces/mcp.py](../src/wkg/interfaces/mcp.py)。每次请求携带 `Authorization: Bearer <网关业务Key>`。不传查询串、空间 ID、外部用户头、平台 Key 或上游 Key。

1. `POST /mcp`，`Content-Type: application/json`，`Accept: application/json, text/event-stream`。请求体为单个 JSON-RPC 2.0 对象，最多 2 MiB。
2. 首次 `initialize` 不带会话 ID，传 `protocolVersion`、`clientInfo`、`capabilities`。支持 `2025-11-25`、`2025-06-18`。后续携带响应头中的 `Mcp-Session-Id` 和协商得到的 `MCP-Protocol-Version`。
3. 发送无 id 的 `notifications/initialized`，应答 202。再用 `tools/list` 或 `tools/call`。会话空闲 15 分钟失效。合法会话 `DELETE /mcp` 返回 204，已认证 GET 返回 405。

## C2 八个工具

[interfaces/tools.py](../src/wkg/interfaces/tools.py) 定义输入，未知参数拒绝。字段约束查 [tools.json](tools.json)。`wkg tools` 输出全部定义，`tools/list` 按身份过滤。只读可见 5 项，可写增加文本与附件两项，另满足网页策略才显示第 8 项。

| 工具 | 必填 | 可选 | 业务结果 |
|---|---|---|---|
| `list_knowledge_bases` | 无 | scope | bases[] 含 id、source、writable，检查 complete |
| `search_knowledge` | query | scope、knowledge_base_ids、match_count | hits[] 含 knowledge_id、knowledge_base_id、source、text |
| `list_documents` | 无 | scope、knowledge_base_id、分页 | pages[] 按库返回 documents、has_more、code |
| `read_document` | knowledge_id | 分页 | chunks[] 含 chunk_id、chunk_index、offset、text |
| `get_document_status` | knowledge_id | 无 | parse_status、native_status、retrieval_verified |
| `write_knowledge` | title、content | knowledge_base_id | 新增 Markdown，返回回执 |
| `upload_document` | attachment_ref | knowledge_base_id | 使用受控附件，返回回执 |
| `import_url` | url | knowledge_base_id | 交给 WeKnora 抓取，返回回执 |

### 读取条件

- `scope` 为 all、own 或 shared，省略即 all。共享仅限直接共享。检索指定库用复数数组，1～200 项，省略表示有效范围。列表和写入用单个库 ID。省略与传 null、空数组语义不同，后两者输入非法。
- `query` 最长 4096 字符。`match_count` 为 1～50，默认 5。无可用库为 `NO_AVAILABLE_KB`，有库但未命中为 `NO_MATCH`。
- 分页参数为 `page`、`page_size`、`cursor`。页码从 1 开始，页大小 1～100，默认 20。续页保持原筛选条件及显式参数，用 `next_cursor` 替换 page，游标失效时从头读取。
- 列表看各库的 `pages[].code` 和顶层 `next_cursor`。正文按 UTF-8 最多返回 256 KiB 文本，末次 `truncated=false` 且无可用游标。正文没有顶层 has_more。未解析完成返回 `DOCUMENT_NOT_READY`。

### 写入条件

- 文本标题最长 256 字符，正文最长 200000 字符。附件由 `wkg stage` 暂存 PDF 或 DOCX，最大 20 MiB，有效 10 分钟。MCP 不接收路径或原始文件。
- 网页需配置 `url_hosts` 并确认 `fetch_policy_verified=true`，仅允许受控 HTTPS 地址，禁止用户信息、查询串和片段。网关检查解析地址，实际抓取端另须执行出站限制。
- 需要稳定重试标识时，通过 HTTP 头 `Idempotency-Key` 传入 1～128 个 ASCII 字母、数字、点、下划线或连字符。同域同标识改内容报 `IDEMPOTENCY_CONFLICT`。未传时按意图查重 24 小时，SENDING 和 UNKNOWN 不受此窗口限制。
- 受理回执含 `operation_id`、`submission`、`knowledge_base_id`、`knowledge_id`、`retrieval_verified`。结果不明时保留操作标识，走 [回执核对](ARCHITECTURE.md#a4-新增与回执)，禁止换标识重发。

## C3 结果判读

| 顺序 | 检查项 | 示例 |
|---|---|---|
| 1 | HTTP | 401 凭证、404 会话失效、406 Accept、415 媒体类型、503 服务或审计异常 |
| 2 | JSON-RPC error | -32601 未知方法，-32602 工具名或参数不合法 |
| 3 | result.isError | 工具执行失败时读 structuredContent.code 和 request_id |
| 4 | structuredContent.complete 与 code | 列库可在 isError=false 时返回 complete=false、SCOPE_INCOMPLETE。分页未读完与来源不完整分别判断 |

`result.content` 同时提供文本形式。客户端不得把 HTTP 200、空列表或 ACCEPTED 单独当作已查全、写后已可检索的证据。写调用遇到断连或审计异常也要先核对回执。

## C5 管理开通与核查

[开通权限、办理与续办、下游八项结果合同、附件和回执交接](RM01-Integration.md)列出接口双方的处理责任。管理开通须同时授予 `workspace.onboard`、`workspace.ensure`、目标邮箱和连接范围，获准创建缺失用户另需 `user.create` 和可信目标。

管理 REST 仍使用独立管理 Key。`POST /api/v1/admin/workspaces/resolve` 与 `ensure` 正文只收 `email`，不会开户。`POST /api/v1/admin/workspaces/onboard` 正文只收 `email`，必须带单一 `Idempotency-Key`。开户用户名只来自管理策略 `onboarding_targets`。空间 Key 名称来自实例环境文件 `WEKNORA_API_KEY_NAME`：同名查回托管，否则新建。`complete` 仅在 `CONNECTION_BOUND` 时为 true。`POST /api/v1/admin/resources/status` 的 `kind=operation` 可按原操作号回读父操作，查询不触发续办。`wkg workspace-audit` 从标准输入读取非秘密 `business_key_id`，只做本地只读核查。

## C4 上游 REST 对照

[weknora/knowledge.py](../src/wkg/weknora/knowledge.py) 构造目录、文档、分块、文本与网页请求。[weknora/knowledge.py](../src/wkg/weknora/knowledge.py) 补充检索和文件上传并统一出站。以下路径相对配置的 HTTPS 基址 `/api/v1`，不含授权复核引起的额外查询。

| 用途 | 请求 | 关键差异 |
|---|---|---|
| 自有、直接共享 | GET `/knowledge-bases`、GET `/shared-knowledge-bases` | 后者取嵌套 knowledge_base.id |
| 检索 | POST `/knowledge-search` | 只读，发送已过滤的库集合，拒绝 meta.partial=true |
| 列文档 | GET `/knowledge-bases/{kb}/knowledge` | 每库独立 page、page_size |
| 正文、状态 | GET `/knowledge/{doc}` | 先核对父库，状态查询无需分块 |
| 分块 | GET `/chunks/{doc}` | 校验文档及库归属 |
| 新增 | POST `/knowledge-bases/{kb}/knowledge/{kind}` | kind 为 manual、file 或 url，文件走 multipart |

读取要求 HTTP 200，新增接受 2xx。两者均须 JSON 对象、`success=true` 且存在 data，再检查业务字段。改契约时核对 [调用示例](../examples/clients.md)、工具定义和受影响客户端，保留原缺省语义。
