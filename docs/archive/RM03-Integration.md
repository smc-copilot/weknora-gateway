# WeKnora Gateway RM-03 Fix1 接入与运维

适用 0.3.0rc3 已合入 RM-02 的项目，schema 006。业务侧只需要网关地址和业务 Bearer。管理系统用单独的管理 Bearer。接口均为 POST，探针与会话控制除外。参见 [45 条 REST 契约](../rest-v1.openapi.json)、[8 个 MCP 工具](../tools.json)及[会话握手](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/API_CONTRACTS.md)。工具按权限可见。管理员、平台、空间和模型凭证不得交给业务客户端。

## 1. 业务端提交一份文件

向 `/api/v1/knowledge/documents/upload` 发送**原始字节**，只发一份文件。禁止表单包装、Base64 JSON、路径和压缩传输。最大 20 MiB。下游反向代理也需要允许该大小。

| 请求项 | 规则 |
|---|---|
| Authorization | `Bearer <网关业务 Key>`。业务 Key 已激活，授权及 Key 允许写，目标为授权的自有可写库 |
| Content-Type | PDF 用 `application/pdf`，DOCX 用 `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| Idempotency-Key | 二进制必填。建议使用一个随机 UUID。重试保留原号、内容、文件名与目标。不同业务意图使用不同号 |
| X-File-Name | 可选。ASCII 字母、数字、下划线、空格、点和短横线，不能以点开头。主名最长 110 字符，后缀与媒体匹配。省略时为 document.pdf 或 document.docx |
| X-WKG-Upload-Mode | 默认 `submit`。`stage` 只获取私有引用 |
| X-Knowledge-Base-Id | 仅限二进制 submit。指定有权写入的自有库，或省略使用默认库。直接共享只读，DEF-002 保持拒绝 |

下例展示直传和读回。调用方提供已有的受保护客户端、业务 Key、已保存的操作号、文件字节及文件中真实存在的唯一检索短语。连接地址指向网关根地址。只有现场授权后才可对真实服务使用。不要记录请求体、响应正文或密钥。

```python
def upload_and_read(client, key, op, content, marker, ext="pdf"):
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
        headers={**auth, "Content-Type": media, "Idempotency-Key": op},
    ))
    if receipt["code"] != "ACCEPTED":
        raise RuntimeError(receipt["code"], op)
    kid = receipt["knowledge_id"]
    for attempt in range(30):
        state = read("/documents/status", {"knowledge_id": kid})
        if state["parse_status"] == "FAILED":
            raise RuntimeError("FAILED", op, kid)
        if state["parse_status"] == "PARSED":
            result = read("/search", {
                "query": marker, "knowledge_base_ids": [receipt["knowledge_base_id"]]
            })
            if any(h["knowledge_id"] == kid for h in result["hits"]):
                doc = read("/documents/read", {"knowledge_id": kid})
                if doc["knowledge_id"] == kid and any(marker in c["text"] for c in doc["chunks"]):
                    return kid
        time.sleep(2)
    raise TimeoutError(op, kid)
```

示例使用短测试文档，标记在第一页内。大文档继续传 `cursor=next_cursor` 读取余页。轮询次数仅为示例，耗尽后保留回执续查，不重复上传。长文本、解析失败与未被索引应分别处理。

**需要 MCP 提交时**，同一路径加 `X-WKG-Upload-Mode: stage`，不指定库。成功为 `ATTACHMENT_STAGED`，读取 `attachment_ref` 与 `ttl_seconds`。首次有效期 600 秒，重试不续期。另存一个提交操作号，在 MCP `tools/call` 的 HTTP 头中传 `Idempotency-Key`，工具为 `upload_document`，参数为 `{"attachment_ref":"返回的引用"}`。也可用该参数向原上传地址提交 JSON。两种提交均可加 `knowledge_base_id`。引用绑定主体、应用、授权和连接，只能消费一次。重查原提交保持同号及同一引用。无需给予下游服务器权限。

| 结果 | 客户端处理 |
|---|---|
| `ACCEPTED` | 保存 `operation_id`、`knowledge_id`、`knowledge_base_id`，继续核对解析、检索与读回 |
| `SCOPE_INCOMPLETE` 或 `complete=false` | 即使返回 HTTP 200，也不能当作完整结果 |
| 400、401、403 | 查输入、过期引用、身份和授权。禁止更换成平台或空间 Key |
| 409 | 查看业务码，区分资源冲突、范围不完整和提交未知。已发送但结果不明时按原操作号核对，禁止换号补发 |
| 413、415 | 413 为空体，从 `X-Request-Id` 取请求号。415 核对文件媒体类型 |
| 502、503 或断连 | 记录请求号、操作号和时间，先查回执与服务状态。审计失败仍拒绝成功响应 |

## 2. 管理端开通

所有下列管理路径均相对 `/api/v1/admin`，使用管理 Bearer 及 JSON。调用方不得传地址、registry、主密钥或空间凭证。管理策略和 H1 均须具备[员工开通原有权限及范围](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/API_CONTRACTS.md#rm02)。每个实例由人工准备配置及本轮许可。日常同步不要求逐个修改策略文件。

1. `employees/sync` 由受信管理系统提交资料。管理身份还需要 `employee.sync` 及匹配的 `sources`、`recipients`、`emails`、`subjects`、`apps` 和连接范围。同步只写加密资料，不向 WeKnora 创建资源。相同请求重试返回同一版本。变更使用新 `op_id` 和现有 `expected_version`。同一员工不可换绑身份、接收方或应用。禁止在同步中嵌入模型 Key、文件路径或升级旧钥指令。与旧文件资料冲突时停止。
2. 同一管理身份调用 `employees/onboard`。请求头单独提供 `Idempotency-Key`。首次正文含 `email` 及上游管理系统下发给该员工的 `model_api_key`。密钥按员工隔离，禁止回退到公共供应商 Key。管理系统以邮箱查可信映射，核验用户、个人空间、成员和托管关系。开户、签发、绑定、创建默认库等须有对应许可，明确 `allow_ingest=true`。不得接管异名 Key，同名缺秘密、范围不匹配或归属未知转对账。
3. 空间 Key 具备 retrieve 和 ingest，核验个人空间的四个默认模型角色。仅为目标自有库发布可写授权及业务 Key。首次 `DELIVERY_PENDING` 时唯一一次返回 `business_key`，安全交给接收方。确认前不能使用，丢失时不可自动代确认或重签。
4. 接收方保存后，用独立管理身份调用 `keys/acknowledge`，正文含 `op_id`、`id`（返回的 key_id）、`expected_version`（返回的 key_version）和 `recipient_ref`。原管理方以原邮箱和原操作号复查开通，得到 `BUSINESS_READY` 后交付使用。`workspaces/onboard` 的 `CONNECTION_BOUND` 只代表连接。`resources/status` 的 `{"kind":"operation","id":"原操作号"}` 做本地检查。远端状态须在授权下重入原流程复核。

同步示例使用虚构非秘密标识。`target_ref` 必须与批准对象一致。`kb_name` 新建自有库要求批准全库签发及建库动作，已有目标可换成 `kb_id`。不得同时传两者。

```json
{
  "op_id": "sync-01", "expected_version": 0,
  "target": {
    "employee_ref": "e1", "target_ref": "site-a", "email": "e1@example.org",
    "username": "employee01", "create_if_missing": true
  },
  "profile": {
    "employee_ref": "e1", "source": "hr", "subject_id": "person-01", "grant_id": "grant-01",
    "key_id": "key-01", "app_instance": "app-01", "recipient_ref": "receiver-01",
    "revision": 1, "expires_at": "2027-03-31T00:00:00Z", "kb_name": "个人文档"
  }
}
```

## 3. 变更和对账

| 接口 | 条件和结果 |
|---|---|
| `instances/register`、`status`、`probe`、`set-enabled` | 分别授权 `instance.register`、`instance.status`、`instance.probe`、`instance.set`。管理身份固定 `instance_id` 及 `instances` 范围。登记使用版本 0，固定地址。探测需 read 许可，只验证管理员。停用阻止后续访问，禁止自动切换 |
| `connections/inspect` | `connection.inspect` 只能查看范围内连接、版本、可见数量及关联授权和业务 Key 编号。探测不返回正文或凭证 |
| `grants/preview`、`draft`、`publish-draft` | `grant.preview` 加 `details=true` 可看请求范围的 NOT_VISIBLE 与 READ_ONLY。草稿另需 `grant.draft`，不改变现行策略。用返回的 draft_id 加新 op_id、期望版本发布，需 `grant.publish_draft` 与 `grant.publish`。旧草稿重用另需 `grant.restore`，重校验范围，不复活已撤销授权 |
| `space-keys/preview`、`rotate`、`revoke` | 分别授予 `space_key.preview`、`space_key.rotate`、`space_key.revoke`。只处理已确认的同一 tenant 空间。换钥与退役分两次授权，详见下文 |

多实例时，`primary` 沿用原配置。其他实例由 `WKG_INSTANCE_CATALOG_FILE` 指向受控私有 JSON，例如 `{"instances":{"east":{"base_url":"https://kb-east.example.org","env_file":"/management/east.env","approval_file":"/management/east.json"}}}`。许可中 `instance_id` 要等于管理策略固定的实例，候选及运行号仍受现有约束。私有文件权限 0600。使用同一服务下的受控 registry。登记和停用均需 `op_id` 与 `expected_version`。实例标签不可用于修改已绑定地址。不同实例使用不同管理身份，不向业务客户端提供选址参数。

空间换钥先用 `email` 与 `connection_id` 预览版本、当前 Key ID 和影响。切换请求另传 `expected_version`、`op_id`、`key_id`。H1 须含 read、provision、bind、space_key.rotate、原范围与能力，以及 `credential_target={"connection_id":"conn-01","key_id":"22"}`。新 Key 用独立版本名。核对用户、空间、能力、期限、回读秘密和探测结果后才切换，业务 Key 保持不变。`SPACE_KEY_SWITCHED` 表示旧钥尚待退出。核对使用结果后以新版本、新操作号、旧 key_id 和独立 space_key.revoke 许可退役旧钥。只接受被本次切换替代的 ID。结果未知先保留现场、核对原号，禁止重签、盲删或手改 registry。

## 4. 监控与排障

- `GET /healthz` 检查进程，`GET /readyz` 检查数据库、开闸及已启用连接的本地托管情况。没有绑定时允许初始开通。全部启用连接均缺有效凭证时返回 503。部分受损时保留其他员工服务，按连接告警。探针不向上游发请求。
- `POST /api/v1/admin/operations/metrics` 需 `ops.metrics` 和实例、连接范围。请求如 `{"minutes":5,"connection_id":"conn-01"}`。省略连接时统计受权范围，时间窗 1～1440 分钟。`unavailable` 和 `open_unknown_now` 分别为当前不可用连接及发送中或未决回执数。窗口内业务请求看 `requests`、`incomplete`、`upstream_errors`、`unknown_submissions`、`max_ms`。监控系统可采集 `degraded`，分别跟踪当前状态和滑动窗口到期。数据库故障另看就绪和进程日志。
- `POST /api/v1/admin/operations/events` 需 `ops.events`。无连接时按自身管理身份查询。指定连接时限制主体、应用及账户范围。可传 `request_id`、`operation_id`、`code`、`subject_id`、`app`、带时区的 `since` 和 `until`，按返回的 `after` 续查，每页最多 200 条。
- 常规启动保留 `--no-access-log`。采集 Uvicorn 进程中的 JSON 事件，用 `X-Request-Id` 对应 `request_id`，关联协议、路由模板、HTTP 状态、业务码、耗时。操作号在进程日志仅留 `operation_tag`，完整号走受控审计。`AUDIT_UNAVAILABLE`、`MAINTENANCE_FAILED` 要立即检查服务依赖。不要采集身份头和正文。Compose 网关日志采用 local 驱动，每段 20 MiB，最多 5 段，部署前核对现场日志采集器。
- 扩展控制记录复用 schema 006 的 `resource_operations` 表。备份需同时保留数据库、主密钥和 registry。启用多实例、换钥或退役后，代码回退前先隔离流量并逐项核对授权、已撤销的权限和远端动作。旧程序不了解新增控制记录。

完整接口见 [OpenAPI](../rest-v1.openapi.json)。离线验证仅使用临时 PostgreSQL、合成密钥及模拟上游。生产迁移、实例连接和密钥下发另行操作。

## 5. 按空间下发模型与供应商 Key

使用管理 Bearer 和获准的目标邮箱。上游管理系统为每个空间准备独立供应商 Key。首次 `employees/onboard` 可通过 `model_api_key` 交付。单独配置或轮换用 `POST /api/v1/admin/models/configure`，字段名为 `api_key`。两种方式按场景择一。密钥只写入目标 WeKnora 空间的模型配置，网关本地仅保存凭证校验标识和必要的配置进度。不得将密钥放入日志、审计、目录同步或业务接口。

```json
{"email":"employee@example.org","subject_id":"person-01","op_id":"model-01","revision":1,"api_key":"<space-provider-key>","embedding_dimension":2560}
```

请求中的维度仅为示例，必须与目标模型及实例模板一致。模板使用 `MODEL_BASE_URL`、`MODEL_CHAT`、`MODEL_VISION`、`MODEL_EMBEDDING`、`MODEL_RERANK`，可指定 `MODEL_PROVIDER`。开通员工还需要 `MODEL_EMBEDDING_DIMENSION`。禁止回退到全局供应商 Key。首次版本为 1，同号重试保持请求一致。轮换使用新 `op_id` 与下一版本。跨空间复用会返回 `CREDENTIAL_REUSED`。

`POST /api/v1/admin/models/status` 仅传 `{"email":"employee@example.org"}`。核实 `CONFIGURED`、`confirmed_defaults=4`、`revision` 和 `model_ids`，不回显供应商 Key。对话与视觉同名时可共用一个模型。配置漂移或未完成时先核对状态，禁止盲目重发。已授权业务请求不依赖本地模型登记，也无需额外确认。上游拒绝或模型调用失败时按真实结果处理。
