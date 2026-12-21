# WeKnora Gateway 接口速查

> 当前代码为 RC3。模块位置见[源码导读](../README.md)，REST 接口见[OpenAPI](rest-v1.openapi.json)。业务 REST 与 MCP 共用授权和审计。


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

- 文本标题最长 256 字符，正文最长 200000 字符。附件由业务 REST 或受控命令 `wkg stage` 暂存 PDF 或 DOCX，最大 20 MiB，有效 10 分钟。MCP 不接收路径或原始文件。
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

## C4 下游文件上传

见 [RM-03 文件请求、回执与读回](RM03-Integration.md)。`POST /api/v1/knowledge/documents/upload` 允许业务 Key 持有者直接提交原始 PDF、DOCX 或用 `X-WKG-Upload-Mode: stage` 获取受控引用。二进制模式必传 `Idempotency-Key`。JSON 和 MCP 的附件调用仍用 `attachment_ref`。直接共享只读。所有 REST 响应均带 `X-Request-Id`，超限返回空体 413。

## C5 管理开通与核查

[开通权限、办理与续办、下游八项结果合同、附件和回执交接](RM01-Integration.md)列出接口双方的处理责任。管理开通须同时授予 `workspace.onboard`、`workspace.ensure`、目标邮箱和连接范围，获准创建缺失用户另需 `user.create` 和可信目标。

管理 REST 仍使用独立管理 Key。`POST /api/v1/admin/workspaces/resolve` 与 `ensure` 正文只收 `email`，不会开户。`POST /api/v1/admin/workspaces/onboard` 正文只收 `email`，必须带单一 `Idempotency-Key`。开户用户名只来自管理策略 `onboarding_targets`。空间 Key 名称来自实例环境文件 `WEKNORA_API_KEY_NAME`：同名时要求唯一、秘密可用、范围和归属匹配。无同名且没有未决或历史冲突才允许创建。`complete` 仅在 `CONNECTION_BOUND` 时为 true。`POST /api/v1/admin/resources/status` 的 `kind=operation` 可按原操作号回读父操作，查询不触发续办。`wkg workspace-audit` 从标准输入读取非秘密 `business_key_id`，只做本地只读核查。

<a id="rm02"></a>

### RM-02 员工自有库读写

管理面使用 `POST /api/v1/admin/employees/onboard`，携带管理 Bearer、`Content-Type: application/json` 和唯一 `Idempotency-Key`。一个操作号只对应一个员工、一份策略与一份供应商凭证。下游业务系统只持网关业务 Key。旧 `workspaces/onboard` 仍只承诺空间连接。

**管理系统的准备工作**

管理方可按 [RM-03](RM03-Integration.md) 用接口同步资料。原有文件方式沿用 [可信邮箱与用户名映射](RM01-Integration.md)。同一个管理方的 `onboarding_targets` 和 `employee_profiles` 按 `employee_ref` 唯一对应。员工标识来自可信人事来源，邮箱仅作精确查询。管理策略提供主体、应用和接收人，禁止从业务请求推断。下例只描述字段，示例值不能作为现场授权。

```json
{
  "onboarding_targets": [
    {"email":"new@example.org","username":"employee01","employee_ref":"staff-01","target_ref":"site-a","create_if_missing":true}
  ],
  "employee_profiles": [
    {
      "employee_ref":"staff-01", "source":"hr", "subject_id":"person-01",
      "app_instance":"app-01", "recipient_ref":"receiver-01",
      "grant_id":"personal-write-01", "key_id":"business-write-01",
      "expires_at":"2027-03-31T00:00:00Z", "kb_name":"个人文档",
      "revision":1
    }
  ]
}
```

- 原有 H1 实例、版本、有效期及候选校验仍适用。标准员工读写许可应包含 `read`、`employee.onboard`、`provision`、`bind`、`model.configure` 和明确的 `allow_ingest=true`。缺人需 `user.create`，按名称新建个人库需 `kb.create` 及 `issue_scope={"mode":"all"}`。写入禁止、范围不明或不允许新建时不能以只读降级交付。
- 管理方动作包括 `employee.onboard`、`workspace.onboard`、`workspace.ensure`、`model.configure`、`subject.sync`、`subject.enable`、`grant.publish`、`key.issue`。按需加 `user.create`、`kb.create`、`resource.status`。授予匹配的 `emails`、`subjects`、`connections`、`apps`。沿用 RM-01 连接授权规则。多员工办理时避免固定同一 `WKG_CONNECTION_ID`。
- 实例环境文件指定 `WEKNORA_API_KEY_NAME`、`MODEL_BASE_URL`、`MODEL_CHAT`、`MODEL_VISION`、`MODEL_EMBEDDING`、`MODEL_RERANK`、`MODEL_EMBEDDING_DIMENSION`，可选 `MODEL_PROVIDER`。维度以实际模型为准。四个默认角色须全部回读，聊天与视觉同名时共用一个多模态模型。
- 请求体为 `{"email":"new@example.org"}`。首次调用时，若上游管理系统已将员工专用供应商 Key 放在独立私有文件，可在该条 profile 配置 `model_key_file` 绝对路径。否则管理方须在同一 JSON 中以只写字段 `model_api_key` 提供该员工专用值。二选一。禁止记录请求和响应体。无全局 `MODEL_API_KEY` 回退。模型配置未完成时重试仍需原凭证，配置完成后可只发邮箱。
- `kb_name` 用于由网关创建且能按归属标记回查的个人文档库。同名无归属证明会阻断。已知目标可改用 `kb_id`，须为自有可写文档库，嵌入和摘要模型须与空间下发一致。`selected` 许可必须含该 ID。用管理 JWT 建库，空间 Key 只含 `retrieve` 和 `ingest`。grant 和业务 Key 均限定该自有库，禁共享写入。其他应用可继续只读，DEF-002 继续拒绝。

**交付与复查**

| 结果 | 后续动作 |
|---|---|
| HTTP 200，`DELIVERY_PENDING`，`complete=false` | 仅首次签发返回 `business_key`。管理系统立即安全交付给指定接收方。重试只返回引用。尚未激活 |
| 独立接收确认 | 接收方实际保存后用具备应用、主体、连接范围与 `key.acknowledge` 的管理身份调用 `POST /api/v1/admin/keys/acknowledge`。请求含新的 `op_id`、`id` 取 `key_id`、`recipient_ref`、`expected_version` 取 `key_version`。无需传输业务密钥原文 |
| 原邮箱、原操作号重查，HTTP 200，`BUSINESS_READY` | 已复查授权、默认库、模型和业务 Key 激活状态。业务侧按八项公开契约调用。业务 REST 可直传文件，MCP 先通过 REST 获取 `attachment_ref`。`ACCEPTED` 后还需确认解析、检索和正文 |
| HTTP 202 或 409 | 用原号查询 `resources/status` 的 `kind=operation` 本地进度，或重入原请求核验。并发不会重复创建。模型、建库、改 Key 等结果未知时先对账。不更换操作号绕过冲突。明文未安全交付时禁止代确认，按已有撤销和人工对账流程处理 |
| HTTP 401、403、502、503 | 按 `code` 核对身份、批准、实例契约和依赖。管理接口错误不表示已经撤销上游副作用 |

**已有只读连接**

异名 Key 原样保留。仅在没有同名 Key 且本地无冲突时新建。导入要求同名唯一、权限与范围完全匹配、能取得秘密并通过探测。已绑定的只读 Key 仅在 profile 明确指定 `upgrade_key_id`、H1 与管理方都允许 `key.upgrade` 时可按原 ID 增加 `ingest`。操作前要求确认原连接和托管凭证一致、原权限仅 `retrieve`、无其他已启用的写授权，范围与到期时间不变。冲突或失联时停止自动处理。

已有主体复用原 `source`、`employee_ref` 和 `subject_id`。为可写用途分配新的 `grant_id` 和 `key_id`，旧 grant 和业务 Key 保持原样。禁止直接修改 registry 或手工把 pending 改为 active。上线前先在授权环境核对模型、存储、密钥更新与空间访问契约。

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
