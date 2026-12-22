---
title: "WeKnora Gateway｜资源管理封装优化：NocoBase 两场景对接"
prd_id: PRD-WKG-RM-02
version: "1.0"
status: DRAFT
template_version: "1.2"
product: WeKnora Gateway
repository: https://github.com/smc-copilot/weknora-gateway
branch: master
change_from: "docs/PRODUCT.md 现行蓝图；PRD-WKG-RM-01@1.0；现行 /employees/* 与低层管理接口"
target_release: "0.3.0rc3 后下一轮资源管理增量，软件版本号由发布负责人确定"
change_type: [BROWNFIELD_CHANGE, NEW_FEATURE, CONTRACT_CHANGE]
owner: "资源管理产品负责人"
reviewers: ["网关架构负责人", "NocoBase 对接负责人", "独立测试负责人"]
created_at: "2026-12-22"
updated_at: "2026-12-22"
baseline_refs:
  - "docs/PRODUCT.md"
  - "docs/ARCHITECTURE.md"
  - "docs/RESOURCE_MANAGEMENT.md"
  - "prd/PRD-WKG-RM-01 / PRD-WKG-Workspace-Onboarding-v1.0.md"
  - "本轮明确的两个 NocoBase 场景"
approval_ref: null
supersedes: []
---

# PRD-WKG-RM-02　资源管理封装优化

**增量需求 PRD v1.0　·　草案　·　2026-12-22**

本卷定义 NocoBase 对接 weknora-gateway 资源管理的产品口径。它调整产品蓝图和功能模块分工，不宣告实现完成、现场验收或发布。

阅读顺序：先看第 1～2 章的蓝图与模块调整，再看第 3 章起的场景合同、内部编排和验收。

---

## 1. 产品蓝图调整

### 1.1 调整原因

现行蓝图把管理系统写成需要提交应用、接收方、授权目标和模型供应商 Key 的编排方。现行管理接口又把 `subject_id`、`grant_id`、`key_id`、`connection_id`、`op_id`、`expected_version`、`revision` 暴露给调用方。

本轮确认的产品目标是：

- 资源管理与处理细节由 weknora-gateway 自己封装解决。
- 外部资源管理系统 NocoBase 只有两个资源配置场景。
- 场景一不依赖 NEW-API Token 是否已经创建。
- 场景二只接收该员工已签发的 NEW-API Token，模型名单和默认库规则由网关读取实例配置。

### 1.2 产品目标改写

**现行表述（`docs/PRODUCT.md` 开篇）：**  
管理系统提交可信员工资料和个人空间的模型供应商 Key，网关负责查人、核对空间、办理凭证及授权。

**调整后表述：**  
NocoBase 只提交员工工号、员工邮箱，以及在配置模型时提交该员工的 NEW-API Token。weknora-gateway 负责开户、个人空间、空间 Key 托管、连接、默认模型、默认个人库、授权和用户网关 Key。下游业务系统只接收网关地址和用户网关 Key。

### 1.3 一名员工怎样开始工作

**现行六步**要求管理系统先同步应用、接收方、授权目标和有效期，再把模型配置和发 Key 绑在同一次开通里，业务 Key 明文只出一次，接收方还要单独确认。

**调整后的员工路径：**

1. NocoBase 调用场景一，只传员工工号和员工邮箱。
2. 网关按邮箱查找或创建 WeKnora 用户，核验其个人空间，签发或复用指定名称的空间 Key 并托管，建立用户与空间连接。
3. 网关签发或复用该员工的用户网关 Key，并向 NocoBase 返回该 Key。用户新建或已存在都返回。此步不读取、不等待 NEW-API Token。
4. NocoBase 在已取得该员工 NEW-API Token 后调用场景二，只传定位该员工所需的工号或邮箱，以及 Token。
5. 网关读取实例配置中的 CHAT、VISION、EMBEDDING、RERANK 及地址、维度和兼容参数，写入该员工个人空间并回读四个默认角色。
6. 模型就绪后，网关按默认个人库规则创建或核对该员工自有文档库，发布限定该库的可写授权，并把已返回的用户网关 Key 绑定到该范围。
7. 员工在下游使用网关地址和用户网关 Key 上传、检索、读回。共享库保持只读。

场景一和场景二可以分开办理，也可以在 Token 已经就绪时先后立即调用。场景一成功不表示模型已配置，也不表示已经可以上传。

### 1.4 系统职责调整

| 参与方 | 现行职责 | 调整后职责 |
|---|---|---|
| NocoBase / 企业管理系统 | 提供身份、应用、目标、接收人、模型凭证和获准动作 | 只提供员工工号、员工邮箱；场景二再提供该员工 NEW-API Token。保存并转发网关返回的用户网关 Key。不编排内部编号和版本 |
| 网关管理接口 | 按管理身份的动作和对象授权，执行开户、绑定、模型、授权、发钥 | 对 NocoBase 只暴露两个场景入口。内部编号、版本、空间 Key、默认库、授权和模型模板由网关生成并保存 |
| 网关业务接口 | 只接受已激活业务 Key | 不变。下游仍只拿网关地址和用户网关 Key |
| WeKnora | 维护用户、空间、成员、文档 | 不变。个人空间仍以该员工为 Owner |
| 外部模型服务 | 推理与计费 | 不变。WKG 只写空间模型配置 |
| 运维 | 保管部署材料、处理未知结果 | 维护实例模型模板、空间 Key 名称、管理 Key。不把低层管理参数交给 NocoBase |

### 1.5 二期交付基线调整

下列条目按本卷覆盖理解。未列出的一期知识访问基线不变。

| 交付项 | 现行必须观察到的行为 | 调整后必须观察到的行为 |
|---|---|---|
| ITEM-02-002 用户 | 受信系统可同步员工、启停主体、显式开户和复查 | NocoBase 只传工号和邮箱即可开户或复用。重试不重复开户，不把新邮箱持有人合并到旧身份 |
| ITEM-02-003 业务凭证 | 按应用交付、确认、轮换和撤销。重放不提供已发明文 | 场景一对同一管理身份、同一员工，新建或已存在都返回当前用户网关 Key。该回传只对管理接口开放，不向业务接口回读 |
| ITEM-02-005 空间 | 配置四个模型角色及供应商 Key | 场景二只收 Token。四个角色、地址、维度和兼容参数全部来自实例配置 |
| ITEM-02-010 管理系统对接 | 标准客户端可凭管理契约完成员工交付 | NocoBase 用两个场景即可完成员工资源准备。低层 `/users/create`、`/subjects/*`、`/grants/publish`、`/keys/*` 不再作为 NocoBase 对接面 |

### 1.6 产品约束调整

保留：身份不明则停、异名空间 Key 不接管、共享库写入为零、DEF-002 继续拒绝、失败不换号补发、日志不含秘密。

调整：

| 现行约束 | 调整后 |
|---|---|
| 员工自动开通必须验证四个默认角色后才交付业务 Key | 场景一在模型未配置时仍交付用户网关 Key。上传和依赖模型的个人库放到场景二完成后才可用 |
| 业务 Key 明文只出一次，重放不回传 | 场景一对管理调用方回传当前有效用户网关 Key。业务接口仍然不回读 Key |
| 管理系统必须提交 `kb_name` 或 `kb_id` | 默认个人库名称和归属标记由网关按员工生成。NocoBase 不传库名 |
| 管理系统必须提交主体、授权、应用、接收方编号 | 这些编号由网关按员工工号派生并持久保存 |

### 1.7 蓝图中保持不变的边界

- 下游只用业务 Key，不传空间或上游凭证。
- 授权和选库各保留一处。
- 直接共享只读，向共享库发出的新增请求数必须为零。
- DEF-002 未裁决前保留拒绝行为。
- 管理 Key、业务 Key、空间 Key、模型供应商 Key 分开保管。
- 不引入 Dispatch 整套工具、静态 Key 回退或任意转发。

---

## 2. 功能模块设计调整

对照 `docs/ARCHITECTURE.md`。业务 REST、MCP、目录读取、写入回执模块本轮不改职责。

### 2.1 对外协议层 `interfaces/admin`

**现行：** 38 条管理路由，NocoBase 若按低层接口对接，需要自己串开户、主体、模型、授权、发钥、确认。

**调整后：** 为 NocoBase 增加两个场景入口，名称以实现时 OpenAPI 为准，语义固定为：

| 场景 | 建议路径 | 动作名 |
|---|---|---|
| 场景一 | `POST /api/v1/admin/employees/ensure` | `employee.ensure` |
| 场景二 | `POST /api/v1/admin/employees/models` | `employee.models` |

低层路由保留给运维和排障，不作为 NocoBase 合同。`/employees/sync`、`/employees/onboard` 在本轮之后不再是 NocoBase 的必经步骤。

传输规则不变：管理 Bearer、POST、JSON、禁止多余字段。场景一、场景二以员工工号加邮箱作为幂等身份，NocoBase 不必传 `op_id`。若请求携带 `Idempotency-Key`，网关可记录，但不得要求 NocoBase 保存内部操作号才能重试。

### 2.2 应用编排层 `application`

新增员工资源编排，内部继续调用现有能力，不复制一套开户或发钥实现：

| 内部步骤 | 复用模块 | 场景一 | 场景二 |
|---|---|---|---|
| 解析或创建用户 | workspace / users | 做 | 只核验已有用户 |
| 核验个人空间 | workspace | 做 | 核验 |
| 签发或复用空间 Key 并托管 | credentials / registry | 做 | 核验托管仍有效 |
| 建立连接 | workspace bind | 做 | 核验 |
| 签发或复用用户网关 Key | commands key.issue | 做 | 必要时补齐库范围 |
| 配置四类默认模型 | models | 不做 | 做 |
| 创建或核验默认个人库 | employees.ensure_library | 不做，因建库依赖嵌入模型 | 模型就绪后做 |
| 发布可写授权并限定 Key 范围 | grants / keys | 可先发 Key；完整写范围在库就绪后补齐 | 做 |

场景一不得因为缺少 NEW-API Token 失败。场景二在员工尚未完成场景一时，应先按场景一补齐用户、空间、托管和连接，再配模型；不得要求 NocoBase 改调低层接口。

### 2.3 领域策略 `domain`

- 员工对外身份改为 `employee_no` + `email`。用户名默认取员工工号。
- `subject_id`、`grant_id`、`key_id`、`connection_id`、`app_instance`、`recipient_ref` 由网关按稳定规则派生，例如 `subj-<employee_no>`。派生结果写入本地，重试必须得到同一组编号。
- 默认个人库名称由网关配置决定，建议实例级默认名，不由 NocoBase 传入。
- 模型规格只来自实例文件：`MODEL_BASE_URL`、`MODEL_CHAT`、`MODEL_VISION`、`MODEL_EMBEDDING`、`MODEL_RERANK`、`MODEL_EMBEDDING_DIMENSION`，以及可选的 `MODEL_PROVIDER`、`MODEL_EMBEDDING_CONFIG`。
- 继续拒绝异名空间 Key 接管、跨员工复用供应商 Key、共享库写入。

### 2.4 持久化 `infrastructure`

- 为每个员工保存场景一、场景二进度，重试从已确认步骤继续。
- 用户网关 Key 除现有摘要校验外，须能在管理面按员工回读当前有效 Key。存储必须加密，权限与 registry 同级。业务解析仍只使用摘要，不把明文写入日志。
- 空间 Key 继续只存在受控 registry。
- NEW-API Token 只写入目标 WeKnora 空间模型配置；网关本地最多保存校验标识，不把 Token 写入审计正文。
- 如需新表或新列，只追加迁移编号，不改写已发布 SQL。

### 2.5 模块核对依据调整

| 判断什么 | 调整后依据 |
|---|---|
| 员工是否完成场景一 | 用户、个人空间、托管空间 Key、连接、用户网关 Key 均存在且可回读；不要求模型已配置 |
| 员工是否完成场景二 | 四个默认角色回读一致，默认个人库归属可证，授权和 Key 范围限定该库 |
| NocoBase 是否拿到可用交付 | 场景一响应含用户网关 Key；场景二响应含模型就绪结果。不以内部 `subject_id` 是否出现在响应中作为成功条件 |

---

## 3. 目标、范围与非目标

### 3.1 一句话目标

让 NocoBase 只用员工工号和邮箱完成知识库用户准备，并在取得 NEW-API Token 后完成个人空间模型配置；其余资源处理由网关封装。

### 3.2 本轮范围

- 调整产品蓝图中管理系统对接方式。
- 新增两个 NocoBase 场景入口及其内部编排。
- 场景一与 NEW-API Token 解耦。
- 场景二从实例配置读取模型模板。
- 场景一对管理调用方回传用户网关 Key。
- 同步修订管理契约、OpenAPI 和资源管理说明。实现阶段执行。

### 3.3 非目标

- 不改变下游业务 REST / MCP 合同。
- 不开放共享库写入。
- 不让 NocoBase 传递 WeKnora 管理员密码、平台 Key 或空间 Key。
- 不把低层 38 条管理路由删除；它们退出 NocoBase 主路径。
- 不在本卷规定 NocoBase 页面设计。
- 不把正式 96 项发布门禁作为这两个场景的产品前提。

---

## 4. 场景合同

共同规则：

- 根地址由部署提供。当前现场为管理网可达的网关地址。
- 请求头：`Authorization: Bearer <管理 Key>`，`Content-Type: application/json`。
- 管理 Key 与用户网关 Key 不得交叉使用。
- 响应均含 `request_id`、`code`、`complete`。
- 日志和审计不记录管理 Key、用户网关 Key、NEW-API Token、用户正文。

### 4.1 场景一：创建知识库用户

**请求**

```json
{
  "employee_no": "SMC-SZ-HR26065",
  "email": "luxingchen@smart-core.com.cn"
}
```

| 字段 | 规则 |
|---|---|
| `employee_no` | 必填。员工稳定工号。同时作为 WeKnora 用户名，长度和字符集须满足上游用户名约束 |
| `email` | 必填。员工唯一邮箱。用于查找 WeKnora 用户 |

禁止出现：`subject_id`、`grant_id`、`key_id`、`connection_id`、`op_id`、`revision`、`api_key`、`model_api_key`、`kb_name`、空间 ID、用户 ID。

**网关必须完成**

1. 邮箱无人则按工号开户；邮箱已存在则复用该用户，并核对其用户名与工号一致。不一致则停止，不合并身份。
2. 读取该用户个人空间，确认其为 Owner。找不到个人空间则停止，不改用管理员默认空间。
3. 按实例配置的空间 Key 名称签发或复用空间 Key，托管并探测。异名 Key 保留且不接管。
4. 建立或复用该用户与个人空间的连接。
5. 签发或复用该员工的用户网关 Key。
6. 向本次管理调用返回该用户网关 Key。

**成功响应示例**

```json
{
  "request_id": "req-01",
  "code": "USER_READY",
  "complete": true,
  "employee_no": "SMC-SZ-HR26065",
  "email": "luxingchen@smart-core.com.cn",
  "created": false,
  "business_key": "wkg_..."
}
```

| 字段 | 含义 |
|---|---|
| `code` | 成功为 `USER_READY` |
| `created` | `true` 表示本次新建了 WeKnora 用户，`false` 表示复用已有用户 |
| `business_key` | 当前用户网关 Key 明文。新建和已存在都返回 |

场景一成功后：

- 不要求模型已配置。
- 不要求默认个人库已创建。
- 用户网关 Key 已交给 NocoBase。在场景二完成前，依赖模型的上传可以失败，但不得因此拒绝返回 Key。

**幂等**

同一管理身份、同一工号、同一邮箱的重复调用必须回到同一用户、同一空间、同一空间 Key、同一连接、同一用户网关 Key，并再次返回该 Key。不得因为重试再签一把新的用户网关 Key。

### 4.2 场景二：配置个人空间模型

**请求**

```json
{
  "employee_no": "SMC-SZ-HR26065",
  "email": "luxingchen@smart-core.com.cn",
  "model_api_key": "<NEW-API-Token>"
}
```

| 字段 | 规则 |
|---|---|
| `employee_no` | 必填。必须与场景一为同一员工 |
| `email` | 必填。必须与该工号已绑定邮箱一致 |
| `model_api_key` | 必填。该员工已签发的 NEW-API Token。只写，不回显 |

禁止出现模型名称、模型地址、向量维度、库名、内部编号。

**网关必须完成**

1. 若场景一尚未完成，先按场景一补齐用户、空间、托管和连接。
2. 读取实例配置中的四类默认模型和维度、兼容参数。缺项则失败，不使用全局供应商 Key 回退。
3. 将该员工 Token 写入其个人空间四个默认角色并回读。对话与视觉同名时允许共用一个多模态模型。
4. 按默认个人库规则创建或核对该员工自有文档库。建库所需嵌入模型和摘要模型必须与刚回读的默认角色一致。
5. 发布仅覆盖该自有库的可写授权，共享库只读。
6. 将场景一已交付的用户网关 Key 限定到该库。不另发一把新 Key，除非旧 Key 已撤销。

**成功响应示例**

```json
{
  "request_id": "req-02",
  "code": "MODELS_READY",
  "complete": true,
  "employee_no": "SMC-SZ-HR26065",
  "email": "luxingchen@smart-core.com.cn",
  "confirmed_defaults": 4,
  "library_ready": true
}
```

场景二成功不回显 Token，也不再次要求 NocoBase 更换用户网关 Key。

**幂等**

同一员工、同一 Token、同一实例模板的重复调用，保持同一组模型 ID 和同一默认库。模板未变则回读后返回已就绪。模板已变则按当前实例配置原地更新，不新建一套无关模型。

---

## 5. 内部编号与默认规则

NocoBase 不可见、也不得传入的内部值，由网关生成并保持稳定：

| 内部值 | 生成规则 |
|---|---|
| WeKnora 用户名 | 员工工号 |
| `subject_id` | 由工号派生，同一员工不变 |
| `connection_id` | 首次绑定后保存，重试复用 |
| `grant_id` / `key_id` | 由工号和应用派生，同一员工不变 |
| `app_instance` | 实例级默认应用标识，不由 NocoBase 每次传入 |
| `recipient_ref` | 默认等于该员工接收方，即 NocoBase 所代表的管理系统接收人 |
| 默认个人库名 | 实例配置，缺省可用固定名称如“个人文档” |
| 空间 Key 名称 | 实例配置 `WEKNORA_API_KEY_NAME` |
| 用户网关 Key 有效期 | 实例配置，缺省为固定远期，不由 NocoBase 传入 |

工号与已存在用户名冲突、邮箱与已绑定工号冲突时，返回明确冲突码，停止办理。

---

## 6. 状态、失败与重试

| 状态 | 含义 | NocoBase 动作 |
|---|---|---|
| `USER_READY` | 场景一完成，已返回用户网关 Key | 保存 Key；需要模型时再调场景二 |
| `MODELS_READY` | 场景二完成，默认可写库可用 | 可将网关地址和 Key 交给下游 |
| `IN_PROGRESS` | 办理未结束 | 用同一工号和邮箱重试，不换身份 |
| 冲突类错误 | 身份、空间 Key、库归属或 Token 复用冲突 | 停止自动重试，人工对账 |
| 未知结果 | 上游已可能生效但本地未确认 | 仍用同一工号和邮箱重查，禁止改邮箱或改工号重开 |

失败时不得留下“已向 NocoBase 返回 Key，但本地没有对应员工记录”的状态。若 Key 已生成，重试必须回到同一把 Key。

---

## 7. 安全

- 场景一、场景二仅管理 Key 可调用。
- 用户网关 Key 只在场景一管理响应中返回给 NocoBase。
- NEW-API Token 只在场景二请求中出现，响应和日志不回显。
- 不同员工不得共用同一 NEW-API Token。
- 管理回读用户网关 Key 必须校验仍是同一管理身份、同一员工、Key 未撤销。
- 业务接口继续只接受已交付 Key，不提供按邮箱取回 Key。

---

## 8. 兼容与迁移

- 已通过旧流程开通的员工，场景一按邮箱和工号复用现有用户、空间、连接和未撤销的用户网关 Key，并回传该 Key。若旧库只保存了 Key 摘要、无法回读明文，则对该员工执行一次受控重签，并在响应中返回新 Key；旧 Key 立即失效。此例外只适用于无法回读的历史 Key。
- 已配置模型的员工，场景二在 Token 与模板一致时直接返回 `MODELS_READY`。
- 旧 `/employees/onboard` 可保留一个过渡期，但 NocoBase 新对接只使用本卷两个场景。
- 低层接口行为本轮不作为 NocoBase 验收对象。

---

## 9. 验收

每条都要能观察到结果。只改文档、只返回 HTTP 200、只在日志里看到成功，都不算通过。

| 编号 | 场景 | 通过标准 |
|---|---|---|
| A-RM02-001 | 新员工只传工号和邮箱 | 创建 WeKnora 用户和个人空间，托管空间 Key，返回用户网关 Key。请求和过程都不需要 NEW-API Token |
| A-RM02-002 | 已存在员工再次调用场景一 | 不新建第二个用户，不新签第二把用户网关 Key，响应再次给出同一把 Key |
| A-RM02-003 | 场景一请求夹带模型名或内部编号 | 拒绝，错误为参数无效 |
| A-RM02-004 | 场景一完成但未配模型 | 返回 Key；此时上传失败或明确不可写。不得伪装成模型已就绪 |
| A-RM02-005 | 场景二只传员工定位和 Token | 四个默认角色与实例配置一致，默认个人库可证归属，原用户网关 Key 可对该库上传 |
| A-RM02-006 | 场景二请求夹带模型名或维度 | 拒绝。实际模型以实例配置为准 |
| A-RM02-007 | 两名员工交错调用 | 用户、空间、Token、库、Key 互不混用 |
| A-RM02-008 | 场景一或场景二中断后重试 | 不重复开户，不重复建库，不无故换 Key |
| A-RM02-009 | 邮箱对应另一工号 | 冲突停止，不合并身份 |
| A-RM02-010 | 业务 Key 调用管理场景接口 | 失败。管理 Key 调用业务接口失败 |
| A-RM02-011 | 共享库 | 场景二完成后，向共享库发出的新增请求数仍为零 |
| A-RM02-012 | 日志 | 样本日志不含管理 Key、用户网关 Key、NEW-API Token 和用户正文 |

现场验收使用真实 NocoBase 或等价标准 HTTP 客户端。未连接真实 WeKnora 时，对应现场项记 `BLOCKED`，不得用模拟结果替代。

---

## 10. 文档与实现落点

本卷批准后，实现阶段至少同步：

| 文件 | 调整 |
|---|---|
| `docs/PRODUCT.md` | 按第 1 章改写员工路径、职责和二期基线 |
| `docs/ARCHITECTURE.md` | 按第 2 章改写 A2 / A6 |
| `docs/RESOURCE_MANAGEMENT.md` | NocoBase 主路径改为两个场景 |
| `docs/rest-v1.openapi.json` | 增加两个场景的请求响应 |
| `src/wkg/interfaces/admin.py` 及员工编排 | 实现两个场景，内部复用现有模块 |

本卷当前是草案。`approval_ref` 为空。写入本文件不授权改生产配置、不授权对真实 WeKnora 做写操作。

---

## 11. 本卷已采用的产品决定

下列事项在需求分析中曾经分开，本卷按已陈述需求直接裁定，便于评审时一眼看到：

1. 场景一与 NEW-API Token 解耦。
2. 场景一对新建和已存在员工都返回用户网关 Key。
3. 默认个人库依赖嵌入模型，因此放到场景二、模型回读成功之后创建或核验。
4. NocoBase 不传内部编号、版本号、库名和模型名单。
5. 低层管理接口保留，但不作为 NocoBase 合同。
