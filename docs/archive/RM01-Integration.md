# RM-01 管理开通与下游接入

适用于 0.3.0rc3 的 RM-01 增量。按[管理及业务 OpenAPI 3.1](../rest-v1.openapi.json)和 [MCP 工具定义](../tools.json)实现。协议协商、分页和输入限制见[接口速查](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/API_CONTRACTS.md)。所有示例均使用虚构标识。

## 1. 谁调用哪个入口

| 调用方 | 入口和凭证 | 允许的工作 |
|---|---|---|
| 受信管理系统 | `POST /api/v1/admin/...`，独立管理 Bearer | 按对象和动作授权办理。RM-03 Fix1 共 37 条管理路径 |
| 业务系统 | `POST /api/v1/knowledge/...` 或 `POST /mcp`，网关业务 Bearer | 按 grant 和业务 Key 访问。同一组 8 项能力 |
| 受限附件适配器和运维 | 受控执行环境内的 `wkg` 命令 | 按非秘密业务 Key **记录号**暂存附件、核对回执，禁止向模型开放命令执行权 |

业务接口仅接收业务凭证。禁止传平台 Key、Admin JWT、空间 API Key、模型 Key、员工身份头、空间头或上游地址。受信系统通过管理接口把独立的供应商 Key 配置到员工的个人空间。

## 2. 管理方准备

管理策略 `WKG_ADMIN_POLICY_FILE` 中每个 actor 唯一，需启用、未过期。`actions` 逐项授予。`emails` 以规范化后完整邮箱匹配，禁止用邮箱前缀生成用户名。

| 操作 | 动作和对象要求 | 当前运行许可 |
|---|---|---|
| 只读定位 | `workspace.resolve`、邮箱范围 | `read`，不开户 |
| 已有员工办理 | `workspace.ensure`、邮箱范围 | `read`，新签另需 `provision` 与明确 `issue_scope`，绑定另需 `bind`。不开户 |
| [RM-02 员工读写开通](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/API_CONTRACTS.md#rm02) | `employee.onboard` 与读写策略 | 独立动作、明确允许 ingest、定向业务授权、接收确认 |
| RM-01 邮箱绑定 | `workspace.onboard` 与 `workspace.ensure`、邮箱及连接范围 | `read`、`provision`、`bind`、明确 `issue_scope`。缺用户时管理方与运行许可都需 `user.create`，另需唯一受信记录 |
| 单独显式开户 | `user.create`、受控邮箱和用户名 | `user.create`，与邮箱开通共用开户锁。无需在自动开通前调用 |
| 原号查询 | `resource.status`、原 actor 和原动作、当前邮箱与受信目标、已关联连接等对象权限 | 仅读本地办理投影。缺少可复核的历史范围或已撤权时拒绝披露 |

`connections` 要覆盖实际连接。已有连接可逐一列出。新连接可预设唯一 `WKG_CONNECTION_ID` 并授权该值。由服务随机生成连接 ID 时，仅可交给获准管理全部连接的 actor，策略须已覆盖 `*`。不要将固定 ID 用于多个员工，不要为消除拒绝而扩大现有权限。

`WKG_ADMIN_ENV_FILE` 对应实例四字段，`WKG_REGISTRY` 指向私有存储。`WKG_APPROVAL_FILE`、`WKG_RUN_ID`、`WKG_CANDIDATE_DIGEST` 与当轮许可一致，核对目标地址、有效期、目标、动作和候选摘要。新候选需对应的新许可。首次开户需在 actor 的 `onboarding_targets` 中配置唯一记录，例如

```json
[{"target_ref":"approved-target","employee_ref":"emp-test-01","email":"new@example.com","username":"newstaff","create_if_missing":true}]
```

实例环境文件用 `WEKNORA_API_KEY_NAME` 指定空间 Key 名称，缺省为 `gateway`。办理时若该名称已存在且唯一、未撤销、范围与批准一致并带回秘密，则查回写入托管；名称不存在则新建。不同名 Key 不接管。同名重复、缺秘密或范围不符仍报 `KEY_RECONCILIATION_REQUIRED`。`target_ref` 匹配批准目标。签发范围与业务授权分开。`{"mode":"selected","kb_ids":["kb-a"]}` 表示经核准的非空集合，`{"mode":"all"}` 才可发空列表表示全库。缺失、禁止、空 selected 或矛盾字段不得开户和签发。默认能力仅 retrieve，ingest 须单独批准。自动开通仅处理具备确证的 tenant 身份模式。

## 3. 调用、查询与续办

```http
POST /api/v1/admin/workspaces/onboard
Content-Type: application/json
Authorization: Bearer <管理令牌>
Idempotency-Key: staff-2026-001

{"email":"new@example.com"}
```

请求只允许 `email`。开通头必须唯一，值匹配 `^[A-Za-z0-9_-][A-Za-z0-9._-]{0,127}$`。不得放入正文，禁止更换邮箱、目标或签发意图重用同一操作号。仅当存储已受理时才会有可查记录。收到冲突或并发提示时保留原始操作号。

| 开通 HTTP | 结果 | 调用方后续动作 |
|---|---|---|
| 200 | `complete=true`、`CONNECTION_BOUND`、`CONFIRMED` | 取 `connection_ref` 和 `connection_version`。`key_status` 为 `ISSUED` 或 `REUSED`，`knowledge_write_authorized=false` |
| 202 | `IN_PROGRESS` 或 `CONFIRM_PENDING` | 查询原号。待提交确认时用原请求同号续办，不再次开户或重发 Key |
| 400 | 输入或操作号无效 | 更正请求，核对是否已受理 |
| 401 / 403 | 凭证、动作或对象范围不符 | 由管理方确认当前权限，业务 Key 无管理权限 |
| 409 | 条件未齐、冲突、已提交结果未知或托管需对账 | 按 `code`、`stage`、`next_action` 处置，禁止盲重发 |
| 502 / 503、断连 | 上游、运行许可、服务或审计异常 | 先查原号，不能仅凭状态码判定远端未受理 |

`POST /api/v1/admin/resources/status` 请求 `{"kind":"operation","id":"staff-2026-001"}`。查询只读，HTTP 200 表示查到记录。检查 `complete`、`status`、`code`、`stage`、`child_stage` 与 `next_action`。已冻结或版本变更的连接不得作为有效结果继续使用。旧记录缺可核范围时，转受控核查。

- `WAIT_TRUSTED_USERNAME` 或许可条件未满足时，补齐受控条件后同号续办。`USER_CREATE_UNKNOWN` 只能按原目标回查，禁止再发开户。`PROVISION_UNKNOWN` 需对账，禁止重新签发。
- `WAIT_SECRET_BINDING` 保留候选，在获准后复核原生 ID、能力、范围、状态、秘密版本以及空间身份，再重试探测。`KEY_RECONCILIATION_REQUIRED` 时保留原件，禁止靠编辑 registry、重算 binding 或重签消除差异。
- 开通后由受信系统另行执行主体同步与启用、模型配置、授权发布、业务 Key 签发与确认。业务 Key 明文只在首次交付时出现，不能靠重放找回。下游不持有管理令牌。

## 4. 业务协议

下表 REST 均相对 `/api/v1/knowledge`，统一 POST。MCP `tools/call` 使用同名输入字段。调用方按当前授权发现工具，直接共享只读，DEF-002 未裁决前保持拒绝。

| REST | MCP | 成功体与判读 |
|---|---|---|
| `/bases` | `list_knowledge_bases` | `bases[]`，检查 `source` 与 `writable` |
| `/search` | `search_knowledge` | `hits[]`，区分 `NO_MATCH` 与 `NO_AVAILABLE_KB` |
| `/documents/list` | `list_documents` | `pages[].code`、`documents[]`、`has_more` 及顶层 `next_cursor` |
| `/documents/read` | `read_document` | `chunks[]`、`truncated`、`next_cursor` |
| `/documents/status` | `get_document_status` | 按 `knowledge_id` 查 `parse_status`、`native_status`、`retrieval_verified` |
| `/documents/text` | `write_knowledge` | 三种新增共用回执，传标题和正文 |
| `/documents/upload` | `upload_document` | 仅交接 `attachment_ref` 及允许的目标字段 |
| `/documents/import-url` | `import_url` | 受当前网页策略及主机白名单控制 |

REST 检查 HTTP、`code`、`complete`、`request_id`。MCP 先处理传输和 JSON-RPC 错误，再读 `result.isError` 和 `structuredContent`。两者共享工具结果结构，`outputSchema` 不适用于外层 JSON-RPC 错误。`SCOPE_INCOMPLETE` 可能伴随 200 或 `isError=false`，应按部分数据处理。`next_cursor` 表示翻页，不代表上游缺失。`401` 检查业务授权，`403` 检查策略和范围，`409` 先查资源冲突、范围不完整或提交状态未知。REST 超限 `413` 无业务 JSON 体。

三种业务新增均可带 `Idempotency-Key`，支持 1～128 个英数字、点、横线、下划线。跨 REST/MCP 重试保持原业务身份、相同意图及操作号。`ACCEPTED` 含 `operation_id`、`knowledge_base_id`、`knowledge_id`、`submission`、`retrieval_verified`，仍需单独确认解析和检索。未知、拒绝与受理分别使用不同的响应结构。

## 5. 附件与未知回执交接

下游可直接使用 [RM-03 业务 REST 文件接口](RM03-Integration.md)。下列步骤保留给已有 CLI 适配器。

1. 已鉴权的附件适配器按调用人的授权关联非秘密业务 Key 记录号，以标准输入把 PDF 或 DOCX（最大 20 MiB）交给 `wkg stage KEY_ID report.pdf`。文件名只用文件名部分。业务客户端和模型不接触本地路径或命令权限。
2. 适配器通过当前受保护会话仅向原调用方返回 `attachment_ref` 和 `ttl_seconds=600`。引用绑定原业务域。客户端在期限内提交引用，提交资格和一次性消费在同一事务中处理。未消费且已过期时重新暂存。已提交但结果未知时先核对原回执。
3. 已知 `knowledge_id` 时用文档状态接口查询。只有 `operation_id` 或遇到 `SUBMISSION_UNKNOWN` 时，将原操作号、请求号和关联记录号交给获授权运维，禁止转发业务 Key 明文。管理 `resources/status` 不查询知识写入回执。
4. 运维将 `{"kid":"KEY_ID","op":"OP_ID","mode":"inspect"}` 经标准输入交给 `wkg receipt`。需要核实受理或检索结果时遵循[运维核对流程](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/OPERATIONS.md)，只向原调用方反馈脱敏状态和获准的文档标识。未获独立依据前不得人工改判或换号重发。

## 6. 只读核查边界

`wkg workspace-audit` 经标准输入接收 `{"business_key_id":"KEY_ID","expected_space_ref":"SPACE_ID"}`，使用非秘密记录号。只读快照前后比较当前库、Schema 006、就绪状态、主体授权、凭证、操作与模型状态。可用 `WKG_AUDIT_DATABASE`、`WKG_AUDIT_SERVER`（数据库报告的地址）、`WKG_AUDIT_CLUSTER` 指明预期值。未提供额外标识时只能核对配置所连对象。需证明两个挂载同源时提供 `WKG_AUDIT_BUSINESS_REGISTRY` 和 `WKG_AUDIT_ADMIN_REGISTRY`，缺证时 `same_store=null`。

退出 0 的上限是 `LOCAL_MATCH`，`remote_checked=false`。退出 3 表示证据不足、冲突或漂移，退出 1 表示输入或执行错误。`history_coverage=false` 不证明历史事务已完成。新库、旧库和历史私有材料需人工按原操作号对账。未配置模型时单列 `UNCONFIGURED`，不影响已有业务连接的本地一致性判断。
