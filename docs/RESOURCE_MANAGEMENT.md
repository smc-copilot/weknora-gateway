# 管理系统接入指南

调用前缀为 `/api/v1/admin`，全部使用 POST、JSON 和单独的管理 Bearer。每个操作同时核对管理身份允许的动作和资源范围。管理 Key、业务 Key、空间 Key 和模型供应商 Key 分别保管。请求中不得指定 registry 路径、主密钥、实例地址或代用身份。

## 1. NocoBase 只用两个入口

由运维在[首次启用时登记实例](OPERATIONS.md#员工办理前的实例登记)。登记完成后，NocoBase 只持有本节两个动作的管理 Key，日常办理免 H1。

统一使用 HTTPS。两个入口只接受 `Content-Type: application/json` 和管理身份 `Authorization: Bearer <management-key>`。禁止通过查询串、扩展字段或附加身份头传入上游参数。请求不需要 `Idempotency-Key`、`op_id`、内部 ID 或版本号。重试沿用同一工号和邮箱。接口按管理身份选择实例。

### 1.1 创建或复用知识库用户

`POST /api/v1/admin/employees/ensure`

```json
{"employee_no":"E1001","email":"employee@example.org"}
```

工号同时是 WeKnora 用户名，限 2～50 位英文字母、数字、下划线、连字符和非首位的点。邮箱需精确匹配。网关核对用户名、员工和个人空间 Owner，办理专用空间 Key、连接和个人业务 Key。无需先发 NEW-API Token，无需客户端另行签收。成功示例中的 Key 为占位符。

```json
{"request_id":"example-1","code":"USER_READY","complete":true,"employee_no":"E1001","email":"employee@example.org","created":true,"business_key":"wkg_example_only"}
```

`created` 只表示本次请求新建了上游账号。新员工可先安全保存 Key。此时 grant 关闭，业务请求会返回 401。已有可写员工重查时原范围不变。只有同一获准管理身份、员工与实例可回读当前有效 Key。请在服务端保管，禁止记录请求头、响应正文、模型凭证或用户文件。响应带 `Cache-Control: no-store`。

### 1.2 配置个人空间模型

`POST /api/v1/admin/employees/models`

```json
{"employee_no":"E1001","email":"employee@example.org","model_api_key":"<employee-new-api-token>"}
```

三项均必填。模型模板、默认库和权限由网关提供。可先调用此接口，网关自动补齐开通步骤，取得业务 Key 时调用 1.1。新建个人库前，四个默认角色须全部回读。模型名、地址等由实例文件给定。请求携带新的员工 Token 时按空间更新，不能回退到全局凭证或其他员工的 Token。

```json
{"request_id":"example-2","code":"MODELS_READY","complete":true,"employee_no":"E1001","email":"employee@example.org","confirmed_defaults":4,"library_ready":true}
```

仅在获得该结果后，把网关地址和原业务 Key 交给下游。用[下游指南](API_CONTRACTS.md)的二进制上传、检索和读正文调用核对同一文档。默认只开放该员工的自有文档库。共享仍只读，默认个人授权不包含共享。再次提交相同配置时只复核模型和库，保留已有 ID。

| 响应 | 接入方处理 |
|---|---|
| 200，`complete=true` | 按场景检查成功码与员工。仅 ensure 返回业务 Key |
| 202，`IN_PROGRESS` / `CONFIRM_PENDING` | 对同一员工用原业务字段稍后重查。模型操作需再次传本次 Token |
| 400 / 413 | 检查字段、格式与 2 MiB 上限。禁止透传内部字段 |
| 401 / 403 | 核验管理身份、动作和允许范围。业务 Key 不可调用这两个接口 |
| 409，`CONFIG_DRIFT` | 暂停办理，通知运维核实是否登记、实例地址及本次请求期间配置是否变化。不要换工号或重新签发 |
| 503，`INSTANCE_DISABLED` | 实例已停用或所选非默认实例尚未启用。请运维核对实例标签和状态，禁止改投其他实例 |
| 409，身份、授权、Token 或托管冲突 | 停止自动重试，保留请求号，核实身份、连接和已有凭证。已撤销的 Key 禁止重签恢复 |
| 409，`USER_CREATE_UNKNOWN`、`KB_CREATE_UNKNOWN`、`PROVISION_UNKNOWN`、`RECONCILE_REQUIRED` | 用原参数重查已存在资源，仍未明确则人工对账。禁止换号强发 |
| 502 / 503，超时、实例未配置、审计不可用 | 保留请求号，修复依赖后以原参数复查。响应丢失时也按相同方式找回 Key |

### 1.3 网关侧配置

以下为管理策略中单个 client 的权限片段，由运维维护。已有 `actor`、`sha256`、`enabled`、带时区的管理身份到期时间仍需配置。示例只授权一名员工，生产按受信员工范围配置。通配连接和主体仅为允许网关生成初始编号，勿同时授予此身份其他低层管理动作。

```json
{
  "actor":"portal",
  "actions":["employee.ensure","employee.models"],
  "emails":["employee@example.org"],
  "connections":["*"],"subjects":["*"],"apps":["personal"],
  "sources":["hr"],"recipients":["portal"],
  "employee_defaults":{
    "app_instance":"personal","source":"hr","recipient_ref":"portal",
    "kb_name":"个人文档","expires_at":"2030-12-31T00:00:00Z"
  }
}
```

- `employee_defaults` 可省略。默认应用 `personal`、来源 `hr`、接收方为当前 actor、库名“个人文档”、个人 Key 和授权到期时间 `2099-12-31T00:00:00Z`。建议按实际安全期限设置。身份、应用和授权参数已绑定后禁止通过改默认值强制接管。
- 省略 `employee_defaults.target_ref`。网关从已登记实例取固定目标。显式填写时必须与登记目标完全一致，冲突返回 403 `SCOPE_DENIED`。工号、邮箱、模型 Token 以外的内部参数不由 NocoBase 提交。多员工请勿固定同一 `WKG_CONNECTION_ID`。
- 两个入口都核实管理身份、动作及资源范围、实例登记、启用状态和规范化地址。缺少登记的 `primary` 在访问 WeKnora 前返回 409 `CONFIG_DRIFT`。仅配置固定地址或执行探测均无法启用员工办理。登记后无需员工逐次提交审批文件、运行号或候选摘要。
- 实例文件提供 `WEKNORA_API_KEY_NAME` 及第 4 节的模型模板。NocoBase 无需配置模型名、维度和库名。每次模型调用都传员工自己的 Token，网关只持久化校验标识。

**已有员工的兼容说明**仅供已有绑定的部署参考。尚无已开通员工的环境无需迁移、换钥或补写绑定。

- 旧员工保留原管理身份、可信资料、应用、接收方和原连接。历史绑定、已签收记录、有效 Key、权限及本人归属均能证明时，缺少加密副本的旧版摘要 Key 在首次 ensure 时执行一次受控轮换，原 Key 同一事务失效。先安排下游换钥窗口。模型接口本身不会替换已有员工 Key。撤销、待签收、旧账缺失、密文损坏或冲突时先人工核对。不得删记录、手改 registry 或用旧摘要推算明文。
- 备份数据库时保留 `resource_operations` 的受保护记录，配套保管原主密钥和 registry。只切回旧代码不能恢复已撤销的 Key、还原上游模型或删除远端资源。

## 2. 运维和旧客户端兼容路径

下列接口保留给已有系统和运维工具。NocoBase 新接入按第 1 节即可。

| 目标 | 路径 | 到哪里结束 |
|---|---|---|
| 核实既有用户和空间 | `/workspaces/resolve` | 只读核对，不能凭邮箱补建缺失资源 |
| 已有员工补齐空间凭证和连接 | `/workspaces/ensure` | 受许可约束，不创建新用户 |
| 按可信资料办理用户与空间连接 | `/workspaces/onboard` | 传邮箱与独立 `Idempotency-Key`。`CONNECTION_BOUND` 只证明绑定 |
| 让新员工能通过业务系统上传、检索和读回 | `/employees/sync` → `/employees/onboard` → `/keys/acknowledge` → 原号复查 | 目标是 `BUSINESS_READY`，再用同一业务 Key 验证[知识操作](API_CONTRACTS.md) |

邮箱只用于查询。用户、个人空间和成员资格由 WeKnora 真实记录确定。管理系统的稳定员工号、主体、应用和接收方标识必须与受信资料一致。找不到个人空间时停下核对，不用管理员默认空间代替。

### 2.1 旧流程的员工自动开通

[部署与运维](OPERATIONS.md)说明实例文件和管理策略。管理策略限定调用人。员工两入口免逐次 H1 的规则不适用于旧开通、实例登记与探测、低层模型配置、刷新或空间换钥操作。这些入口各自核对其许可。

- 旧低层开通仍要求 H1 含 `read`、`employee.onboard`、`provision`、`bind`、`model.configure` 和明确的 `allow_ingest=true`。缺人需 `user.create`，按名称新建个人库需 `kb.create` 及 `issue_scope={"mode":"all"}`。写入禁止、范围不明或不允许新建时不能以只读降级交付。
- 管理方动作包括 `employee.onboard`、`workspace.onboard`、`workspace.ensure`、`model.configure`、`model.refresh`、`subject.sync`、`subject.enable`、`grant.publish`、`key.issue`。按需加 `user.create`、`kb.create`、`resource.status`。授予匹配的 `emails`、`subjects`、`connections`、`apps`。多员工办理时避免固定同一 `WKG_CONNECTION_ID`。
- 实例环境文件指定 `WEKNORA_API_KEY_NAME`、`MODEL_BASE_URL`、`MODEL_CHAT`、`MODEL_VISION`、`MODEL_EMBEDDING`、`MODEL_RERANK`、`MODEL_EMBEDDING_DIMENSION`，可选 `MODEL_PROVIDER` 和 `MODEL_EMBEDDING_CONFIG`。维度以实际模型为准。四个默认角色须全部回读，聊天与视觉同名时共用一个多模态模型。
- 使用可信本地资料的开通请求体为 `{"email":"new@example.org"}`。首次调用时，若上游管理系统已将员工专用供应商 Key 放在独立私有文件，可在该条 profile 配置 `model_key_file` 绝对路径。否则管理方须在同一 JSON 中以只写字段 `model_api_key` 提供该员工专用值。二选一。禁止记录请求和响应体。无全局 `MODEL_API_KEY` 回退。模型配置未完成时重试仍需原凭证，配置完成后可只发邮箱。
- `kb_name` 用于由网关创建且能按归属标记回查的个人文档库。同名无归属证明会阻断。已知目标可改用 `kb_id`，须为自有可写文档库，嵌入和摘要模型须与空间下发一致。`selected` 许可必须含该 ID。用管理 JWT 建库，空间 Key 只含 `retrieve` 和 `ingest`。grant 和业务 Key 均限定该自有库，禁共享写入。其他应用可继续只读，DEF-002 继续拒绝。

1. `employees/sync` 由受信管理系统提交资料。管理身份还需要 `employee.sync` 及匹配的 `sources`、`recipients`、`emails`、`subjects`、`apps` 和连接范围。同步只写加密资料，不向 WeKnora 创建资源。相同请求重试返回同一版本。变更使用新 `op_id` 和现有 `expected_version`。同一员工不可换绑身份、接收方或应用。禁止在同步中嵌入模型 Key、文件路径或升级旧钥指令。与旧文件资料冲突时停止。
2. 同一管理身份调用 `employees/onboard`。请求头单独提供 `Idempotency-Key`。首次正文含 `email` 及上游管理系统下发给该员工的 `model_api_key`。密钥按员工隔离，禁止回退到公共供应商 Key。管理系统以邮箱查可信映射，核验用户、个人空间、成员和托管关系。开户、签发、绑定、创建默认库等须有对应许可，明确 `allow_ingest=true`。不得接管异名 Key，同名缺秘密、范围不匹配或归属未知转对账。
3. 空间 Key 具备 retrieve 和 ingest，核验个人空间的四个默认模型角色。仅为目标自有库发布可写授权及业务 Key。首次 `DELIVERY_PENDING` 时唯一一次返回 `business_key`，安全交给接收方。确认前不能使用，丢失时不可自动代确认或重签。

### 可直接对照的请求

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

**操作号按实际业务生成并持久保存。** `sync-01`、`onboard-01`、`ack-01` 只用于串起本例。每名员工的每个新动作都要换成各自唯一的操作号，例如随机 UUID。不同业务复用示例号会产生 409 冲突。超时重查同一意图时才沿用原号。

首次开通加请求头 `Idempotency-Key: onboard-01`，妥善保存原号。以下为占位符。

```json
{"email":"e1@example.org","model_api_key":"<employee-provider-key>"}
```

HTTP 200 和 `DELIVERY_PENDING` 同时出现时，`complete=false`。此时业务 Key 尚未生效。接收方安全落存后，具备 `key.acknowledge` 及相应范围的管理身份使用新操作号提交确认。下例的 `id` 和 `expected_version` 必须取签发响应的 `key_id` 和 `key_version`。

```json
{"op_id":"ack-01","id":"key-01","expected_version":1,"recipient_ref":"receiver-01"}
```

原管理身份仍用 `Idempotency-Key: onboard-01` 重查 `/employees/onboard`，正文 `{"email":"e1@example.org"}`。核对 `BUSINESS_READY`。此流程为目标自有库配置 `retrieve + ingest`、`allow_write=true` 和 `read_only=false`。不会顺便开放共享库。

如果是 202、409、超时或断连，用 `/resources/status` 和 `{"kind":"operation","id":"onboard-01"}` 查本地进度。按原身份、原意图和原号复核远端状态。遇到冲突、密钥明文丢失或创建结果未知，保留记录并人工对账。禁止换号重建、代确认、从运行库删除记录或把旧操作改为成功。

## 3. 空间 Key 一致性与已有员工

在实例环境文件中明确 `WEKNORA_API_KEY_NAME`，例如 `wkgateway`。先核对同一实例、用户、空间、用途以及本地凭证绑定。已存在其他名称的 Key 不构成接管授权。下列规则也适用于恢复后的数据库。

异名 Key 原样保留。仅在没有同名 Key 且本地无冲突时新建。导入要求同名唯一、权限与范围完全匹配、能取得秘密并通过探测。已绑定的只读 Key 仅在 profile 明确指定 `upgrade_key_id`、H1 与管理方都允许 `key.upgrade` 时可按原 ID 增加 `ingest`。操作前要求确认原连接和托管凭证一致、原权限仅 `retrieve`、无其他已启用的写授权，范围与到期时间不变。冲突或失联时停止自动处理。

旧版只读升级流程中，已有主体复用原 `source`、`employee_ref` 和 `subject_id`。为可写用途分配新的 `grant_id` 和 `key_id`，旧 grant 和业务 Key 保持原样。禁止直接修改 registry 或手工把 pending 改为 active。上线前先在授权环境核对模型、存储、密钥更新与空间访问契约。

出现 `KEY_RECONCILIATION_REQUIRED`，先用 [workspace-audit](OPERATIONS.md) 检查 registry 的实际来源和业务连接，再由有权限的人员核对远端。新库没有旧操作记录不能证明旧操作已经完成。

## 4. 空间模型与供应商 Key

NocoBase 使用第 1 节的 models 完成配置、更新和 Token 轮换。以下低层接口使用管理 Bearer 和获准的目标邮箱。上游管理系统为每个空间准备独立供应商 Key。首次 `employees/onboard` 可通过 `model_api_key` 交付。单独配置或轮换用 `POST /api/v1/admin/models/configure`，字段名为 `api_key`。已配置员工按当前模板更新用 `POST /api/v1/admin/models/refresh`，正文只收 `email` 和 `op_id`。刷新从该员工 profile 的 `model_key_file` 读取专用供应商 Key，没有该文件时改走 `models/configure`。两种方式按场景择一。密钥只写入目标 WeKnora 空间的模型配置，网关本地仅保存凭证校验标识和必要的配置进度。不得将密钥放入日志、审计、目录同步或业务接口。

```json
{"email":"employee@example.org","subject_id":"person-01","op_id":"model-01","revision":1,"api_key":"<space-provider-key>","embedding_dimension":2560}
```

请求中的维度仅为示例，必须与目标模型及实例模板一致。模板使用 `MODEL_BASE_URL`、`MODEL_CHAT`、`MODEL_VISION`、`MODEL_EMBEDDING`、`MODEL_RERANK`，可指定 `MODEL_PROVIDER`。开通员工还需要 `MODEL_EMBEDDING_DIMENSION`。禁止回退到全局供应商 Key。首次版本为 1，同号重试保持请求一致。轮换使用新 `op_id` 与下一版本。跨空间复用会返回 `CREDENTIAL_REUSED`。

`POST /api/v1/admin/models/status` 仅传 `{"email":"employee@example.org"}`。核实 `CONFIGURED`、`confirmed_defaults=4`、`revision` 和 `model_ids`，不回显供应商 Key。对话与视觉同名时可共用一个模型。配置漂移或未完成时先核对状态，禁止盲目重发。已授权业务请求不依赖本地模型登记，也无需额外确认。上游拒绝或模型调用失败时按真实结果处理。

`POST /api/v1/admin/models/refresh` 从已确认的配置开始更新。相同操作中断后沿用原 `op_id`、模板和同一员工的凭证继续。模板取当前实例文件的四个模型名、维度和可选 `MODEL_EMBEDDING_CONFIG`。已有模型按原标记原地改名和参数，保留模型 ID。模板未变则回读后返回已是最新。文件凭证标识必须匹配最新配置，员工主体也须一致。旧凭证返回 `MODEL_CREDENTIAL_CONFLICT`，不能覆盖已轮换 Token。变更前检查全部已有模型及默认角色。对话和视觉共用时，拆分只补缺少的视觉模型。已有独立视觉模型时保留独立 ID。未配置、缺文件、发现漂移或无法确认创建结果时停止。

## 5. 变更与停用

| 接口 | 条件和结果 |
|---|---|
| `instances/register`、`status`、`probe`、`set-enabled` | 分别授权 `instance.register`、`instance.status`、`instance.probe`、`instance.set`。管理身份固定 `instance_id` 及 `instances` 范围。登记使用版本 0，凭 H1 的 `read` 许可固定地址与目标。状态查询使用空对象，须同时核对 `registered` 和 `enabled`。探测需 `read` 许可，只验证管理员，结果不落为登记。停用阻止后续访问，禁止自动切换 |
| `connections/inspect` | `connection.inspect` 只能查看范围内连接、版本、可见数量及关联授权和业务 Key 编号。探测不返回正文或凭证 |
| `grants/preview`、`draft`、`publish-draft` | `grant.preview` 加 `details=true` 可看请求范围的 NOT_VISIBLE 与 READ_ONLY。草稿另需 `grant.draft`，不改变现行策略。用返回的 draft_id 加新 op_id、期望版本发布，需 `grant.publish_draft` 与 `grant.publish`。旧草稿重用另需 `grant.restore`，重校验范围，不复活已撤销授权 |
| `space-keys/preview`、`rotate`、`revoke` | 分别授予 `space_key.preview`、`space_key.rotate`、`space_key.revoke`。只处理已确认的同一 tenant 空间。换钥与退役分两次授权，详见下文 |

多实例时，`primary` 沿用原配置。其他实例由 `WKG_INSTANCE_CATALOG_FILE` 指向受控私有 JSON，例如 `{"instances":{"east":{"base_url":"https://kb-east.example.org","env_file":"/management/east.env","approval_file":"/management/east.json"}}}`。执行需要 H1 的运维操作时，许可中的 `instance_id` 要等于管理策略固定的实例，候选及运行号仍受现有约束。私有文件权限 0600。使用同一服务下的受控 registry。登记和停用均需 `op_id` 与 `expected_version`。实例标签不可用于修改已绑定地址。不同实例使用不同管理身份，不向业务客户端提供选址参数。

空间换钥先用 `email` 与 `connection_id` 预览版本、当前 Key ID 和影响。切换请求另传 `expected_version`、`op_id`、`key_id`。H1 须含 read、provision、bind、space_key.rotate、原范围与能力，以及 `credential_target={"connection_id":"conn-01","key_id":"22"}`。新 Key 用独立版本名。核对用户、空间、能力、期限、回读秘密和探测结果后才切换，业务 Key 保持不变。`SPACE_KEY_SWITCHED` 表示旧钥尚待退出。核对使用结果后以新版本、新操作号、旧 key_id 和独立 space_key.revoke 许可退役旧钥。只接受被本次切换替代的 ID。结果未知先保留现场、核对原号，禁止重签、盲删或手改 registry。

## 6. 全部管理路由

按任务分组查找，字段、必填条件、响应和错误以 [OpenAPI](rest-v1.openapi.json) 为准。动作映射见 [admin.ROUTES](../src/wkg/interfaces/admin.py)，附加权限由具体编排校验。普通版本化变更使用独立 `op_id` 和目标当前 `expected_version`。不要将员工开通的请求头规则套用到全部接口。

| 管理对象 | 路径 |
|---|---|
| NocoBase | `/employees/ensure`、`/employees/models` |
| 兼容员工接口 | `/employees/sync`、`/employees/onboard` |
| 实例 | `/instances/register`、`/instances/status`、`/instances/probe`、`/instances/set-enabled` |
| 授权 | `/grants/draft`、`/grants/publish-draft`、`/grants/preview`、`/grants/publish`、`/grants/revoke` |
| 连接 | `/connections/inspect`、`/connections/freeze`、`/connections/resume` |
| 空间凭证 | `/space-keys/preview`、`/space-keys/rotate`、`/space-keys/revoke` |
| 运维 | `/operations/metrics`、`/operations/events` |
| 工作空间 | `/workspaces/resolve`、`/workspaces/ensure`、`/workspaces/onboard` |
| 用户 | `/users/create` |
| 空间 | `/spaces/create` |
| 成员 | `/members/add`、`/members/role`、`/members/remove` |
| 模型 | `/models/configure`、`/models/refresh`、`/models/status` |
| 资源状态 | `/resources/status` |
| 主体 | `/subjects/sync`、`/subjects/enable`、`/subjects/disable` |
| 业务凭证 | `/keys/issue`、`/keys/rotate`、`/keys/acknowledge`、`/keys/revoke` |

冻结连接、停用主体、撤销 grant、撤销业务 Key 和退役上游空间 Key 作用范围不同。先核对关联对象及版本，再选择所需最小操作。运维事件和监控查询见[部署与运维](OPERATIONS.md)。
