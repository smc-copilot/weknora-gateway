---
title: WeKnora 网关｜业务主体、凭证与资源授权
subtitle: 工程级需求 PRD · 第一阶段
template_version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
goal: 让受控运维人员在企业主体和既有 WeKnora 空间可核验的条件下，登记资源、分配独立的网关业务 Key，并能单独撤销某端访问，其他获准连接保持可用。
prd_id: PRD-WKG-01
version: '1.0'
product: WKG
---

# PRD-WKG-01　业务主体、凭证与资源授权

消费端冲突条款由 [PRD-WKG-PH01-REL@2.0](PRD-WKG-PH01-Production-Release-v2.0.md) 附录 A 覆盖。验收使用标准 MCP 客户端与独立授权身份，不强制指定下游产品。原验收编号保留。

**WeKnora Gateway　/　PH-01　/　V1.0 计划准入已批准**　　7 条需求 · 21 条必需验收定义

资源管理冲突条款由 [WKG-PH01-Cursor-Correction-v1.2](WKG-PH01-Cursor-Correction-v1.2.md) 覆盖，计划准入已批准。原验收编号保留。

> 让受控运维人员在企业主体和既有 WeKnora 空间可核验的条件下，登记资源、分配独立的网关业务 Key，并能单独撤销某端访问，其他获准连接保持可用。

[产品蓝图](../docs/archive/BP-WKG-v2.1.md)　·　[阶段基线](../docs/archive/SB-WKG-v2.2.md)　·　[交付索引](../docs/archive/DI-WKG-v2.2.md)

# 0. PRD 使用原则

## 0.1 PRD 的职责

本卷独立定义 01 的受控命令与授权决策。第 2～6 章界定目标和职责，第 7～19 章约定状态、输入、输出与失败后的可见结果，第 20～27 章约定证据和门禁，第 28～36 章约定计划准入与评审。业务方向继承 BP、SB 2.1。本文新定的数字、字段、命令、协议选择和操作顺序均为本次评审方案。未获得部署、执行、审批或上线记录。

## 0.2 强制规范关键词

`MUST` 表示实现并以证据验收。`MUST NOT` 表示违反即失败。`SHOULD` 与 `SHOULD NOT` 的偏离须记录。`MAY` 仅为选项。第 10 章给出规范条款的固定编号，其他章节对其定义和检查作补充。每条需求通过第 27 章对应正例、反例和故障验收。

## 0.3 No-Inference Rule

当状态权威、默认值、目标选择、所有权、摘要范围、事务、冲突、错误、恢复或验收判据存在两种解释，输出 `SPEC_SEMANTIC_GAP`，写明 REQ、相互冲突的具体条款、影响与最小补件，阻断该卷的开发计划。不得由执行者自行裁决。

# 1. 文档元数据

```yaml
title: WeKnora 网关｜业务主体、凭证与资源授权
prd_id: PRD-WKG-01
version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
product: WKG
repository: null
branch: null
owner: 网关身份负责人
reviewers:
- 产品负责人
- 安全负责人
- 架构负责人
- 测试负责人
- 身份与资源运维代表
created_at: '2026-12-18'
updated_at: '2026-12-18'
target_release: null
change_type:
- NEW_FEATURE
- INTEGRATION
- MIGRATION
golden_consumer: 受控运维命令
related_docs:
- BP-WKG@2.1#OBJ-001
- BP-WKG@2.1#OBJ-004
- BP-WKG@2.1#OBJ-005
- BP-WKG@2.1#CAP-001
- BP-WKG@2.1#CAP-002
- BP-WKG@2.1#CAP-003
- BP-WKG@2.1#CAP-004
- BP-WKG@2.1#CAP-016
- BP-WKG@2.1#EXCL-001
- BP-WKG@2.1#EXCL-002
- BP-WKG@2.1#EXCL-005
- BP-WKG@2.1#EXCL-006
- BP-WKG@2.1#FLOW-001
- BP-WKG@2.1#FLOW-002
- BP-WKG@2.1#FLOW-003
- BP-WKG@2.1#FLOW-004
- BP-WKG@2.1#FLOW-005
- BP-WKG@2.1#FLOW-009
- BP-WKG@2.1#FLOW-010
- BP-WKG@2.1#QLT-001
- BP-WKG@2.1#QLT-002
- BP-WKG@2.1#QLT-006
- BP-WKG@2.1#QLT-007
- BP-WKG@2.1#QLT-010
- BP-WKG@2.1#RULE-001
- BP-WKG@2.1#RULE-002
- BP-WKG@2.1#RULE-003
- BP-WKG@2.1#RULE-004
- BP-WKG@2.1#RULE-005
- BP-WKG@2.1#RULE-006
- BP-WKG@2.1#RULE-010
- BP-WKG@2.1#RULE-012
- BP-WKG@2.1#RULE-013
- BP-WKG@2.1#RULE-015
- BP-WKG@2.1#ENG-001
- BP-WKG@2.1#ENG-002
- BP-WKG@2.1#ENG-003
- BP-WKG@2.1#ENG-004
- BP-WKG@2.1#ENG-005
- BP-WKG@2.1#ENG-006
- BP-WKG@2.1#ENG-007
- BP-WKG@2.1#ENG-008
- BP-WKG@2.1#ENG-009
- BP-WKG@2.1#ENG-010
- BP-WKG@2.1#ENG-011
- BP-WKG@2.1#ENG-012
- BP-WKG@2.1#ENG-013
- BP-WKG@2.1#ENG-014
- BP-WKG@2.1#ENG-015
- BP-WKG@2.1#ENG-016
- SB-WKG@2.1#PH-01
- SB-WKG@2.1#ITEM-01-001
- SB-WKG@2.1#ITEM-01-002
- SB-WKG@2.1#ITEM-01-003
- SB-WKG@2.1#ITEM-01-004
- SB-WKG@2.1#ITEM-01-005
- SB-WKG@2.1#EXIT-01-001
- SB-WKG@2.1#EXIT-01-002
- SB-WKG@2.1#EXIT-01-003
- SB-WKG@2.1#EXIT-01-004
- SB-WKG@2.1#EXIT-01-007
- SB-WKG@2.1#EXIT-01-008
- SB-WKG@2.1#EXIT-01-011
- SB-WKG@2.1#EXIT-01-012
- SB-WKG@2.1#EXIT-01-013
- SB-WKG@2.1#EXIT-01-015
- SB-WKG@2.1#EXIT-01-016
- SB-WKG@2.1#EXIT-01-017
- DI-WKG@2.1-r02
supersedes: null
```

**版本解释**　仓库、分支及发布版本为 null 表示本次输入未绑定实际工程，不能推定为任何旧仓库、默认分支或已定发布日期。owner 与 reviewers 为责任角色。批准须另附实名、日期、固定版本与批准记录。

| 主责范围 | 牵头出口 | 协作出口 | 输入成果 |
|---|---|---|---|
| ITEM-01-001、ITEM-01-002、ITEM-01-003、ITEM-01-004、ITEM-01-005 | T04、T11、T12、T13 | T01、T02、T03、T07、T08、T15、T16、T17 | 首期无前序 PRD |

T01～T16 为基线既有验收出口。T17、T18 为增列建议。出现这两个编号只表示对应证据可供评审复用。任何现有强制行为仍按第 27 章必测，建议出口不单设已批准门禁。

# 2. 一句话目标

让受控运维人员在企业主体和既有 WeKnora 空间可核验的条件下，登记资源、分配独立的网关业务 Key，并能单独撤销某端访问，其他获准连接保持可用。

# 3. 背景与问题定义

## 3.1 Current State

蓝图第 5、8 章定义了本地主体、资源连接与三类凭证。对照源码的中间件区分空间和平台凭证，原生终端身份有三种模式。可见的管理设置不能证明本地映射已存在。

依据为 BP-WKG@2.1 第 0.3、4、8～10 章和 SB-WKG@2.1 第 2、6.1、7 章。本文仅引用对照源码与基线中的现状证据，未将既有 Portal、嵌入页面或候选工程登记为 WKG 实现。

## 3.2 Problem

同一员工在两款应用中的授权集合不同。若只用空间 Key 识别调用，无法据此证明 U02 不可见 A2，或撤销 U02 后 U01 仍能访问。

## 3.3 Impact

| 维度 | 需要解决的影响 |
|---|---|
| 业务 | 各端独立发放或回收 |
| 工程 | 全入口复用一个判定服务 |
| 安全 | 消除错绑、跨空间与静态兜底 |
| 运维 | 保留撤权、恢复及单次交付依据 |
| AI Coding | 固定归属、版本、默认范围和禁止写入项 |

# 4. Scope

## 4.1 In Scope

| 范围 | 阶段交付项 | 业务结果 | 对应 Requirement | 验收短号 |
|---|---|---|---|---|
| SCOPE-001 | ITEM-01-001 网关数据库与迁移 | 主体、授权、连接、凭证、日志可持久化，重启后映射不变 | REQ-IAM-001 | T11、T16、T17 |
| SCOPE-002 | ITEM-01-002 个人与应用身份 | 稳定外部 ID 关联，重名不误绑。停用主体后拒绝访问 | REQ-IAM-002、REQ-IAM-006 | T11、T12、T15 |
| SCOPE-003 | ITEM-01-003 业务 Key 签发与校验 | 受控初始化、独立轮换与撤销。缺失、错误、过期或错误类型均拒绝 | REQ-IAM-003 | T01、T11、T12 |
| SCOPE-004 | ITEM-01-004 空间凭证托管与映射 | 按请求取得唯一上游凭证。无明文泄露，不回退静态 Key | REQ-IAM-004、REQ-IAM-006 | T02、T11、T13 |
| SCOPE-005 | ITEM-01-005 授权与范围决策 | 校验生效版本、读写、共享、库范围、默认库及撤权 | REQ-IAM-005、REQ-IAM-006、REQ-IAM-007 | T03、T04、T07、T08、T12 |

## 4.2 Out of Scope

- `NON-GOAL-001`　企业 IAM 开户、密码维护、组织审批和模型配置不在本次网关交付内。一期支持已注册用户的邮箱解析、空间核验、受限专用 Key 初始化与连接托管。外部映射、已有 Key 和已生成的 registry 均可为空。主体与授权仍须合法。查无账号不隐式开户。显式开户、改成员和另建空间按 [BP-WKG@2.2](../docs/archive/BP-WKG-v2.2.md) 排入后续，未获准时不得执行。
- `NON-GOAL-002`　不提供 HTTP 管理入口、授权草稿界面、平台资源 Key 发放和多实例运营。分别由 PH-02 的 05～07 负责。
- `NON-GOAL-003`　02 和 03 消费决策，04 汇总事件。本卷不另写 MCP 传输、知识工具或审计报表。

## 4.3 Architecture Boundary

| Domain | Owner | Input | Output | 不负责 |
|---|---|---|---|---|
| 需求 | 网关身份负责人 | BP、SB 和业务场景 | 01 的受控命令与授权决策 | 替其他 PRD 增加功能 |
| Spec | 架构与安全岗 | 领域事实与权限边界 | 状态机、契约与判据 | 越过授权事实 |
| Plan | 开发负责人 | 获批 PRD 和已核仓库 | 引用需求的受控计划 | 补全产品语义 |
| Execution | 网关开发及接入方 | 批准变更、样本 | 实现、测试与真实输出 | 发布审批和自行扩权 |
| Governance | 业务验收与运维 | 候选、运行证据 | 独立门禁及交接 | 以实现代替验收 |

# 5. Terminology / Domain Model

主体=已核来源、类型与外部 ID 对应的本地记录。授权=主体在一条资源连接上的生效策略。连接=绑定单一实例与空间的受管资源。业务 Key=归属一条授权和一个应用实例的网关凭证。空间凭证=由上游签发、网关托管的连接秘密。撤销不可逆，暂停允许恢复尚未失效的关系。

**共用概念**　业务 Key 由网关签发，代表个人或应用的一条授权。网关平台资源 Key 仅用于第二阶段管理入口。WeKnora 空间 Key 仅供受信适配器调用原生 REST。业务参数不含空间 ID。直接共享库从当前连接可见，始终只读。可见、可写、可引用和已实际读回分别核验。

**工程状态**　IMPLEMENTED 需实现和构建证据。VERIFIED 需绑定版本的真实验收。审批、测试、部署、签收分别登记。运行证据是事实记录，不能授予权限。

# 6. System Context

## 6.1 Context Diagram

```mermaid
flowchart TD
 A["获准运维人员"] --> B["受控命令"]
 I["企业身份及签发记录"] --> B
 B --> C{"归属和版本匹配"}
 C -->|否| D["拒绝并记录"]
 C -->|是| E["主体、授权与审计事务"]
 K["密钥服务"] --> F["连接验证"]
 F --> C
 E --> G["运行时授权判断"]
 H["业务请求"] --> G
 G -->|允许| J["请求级上下文"]
 G -->|拒绝| D
```

## 6.2 System Boundary

| 边界类别 | 实际范围 |
|---|---|
| Inside boundary | 受控初始化、签发、授权计算、撤销和受管存储 |
| Outside boundary | IAM 人员主档、客户应用登录和原生空间管理 |
| External dependency | 受信身份源、密钥服务、数据库与原生目录 |
| Trusted input | 受控操作者、签发归属证明、可信应用标识 |
| Untrusted input | 显示名、工具参数中的用户或空间字段、任意地址 |

**复用分工**　01 提供主体、凭证和判权。02 提供传输、双目录、检索和阅读。03 提供新增与状态。04 定义事件、恢复与接收验收。调用方只通过相应契约请求服务，不维护另一套映射或授权实现。

# 7. Authoritative State / Source of Truth

| State | Role | Authoritative? | Writer | Reader | 可否自动覆盖 |
|---|---|---|---|---|---|
| 申请的身份、范围、到期和目标 | DESIRED_STATE | 仅对意图 | 授权管理员 | 命令处理器 | 否，须可追溯 |
| 上游目录、空间证明和企业身份 | OBSERVED_STATE | 仅对当前源事实 | 原生服务及身份源 | 资源验证器 | 新观察覆盖视图，不改源 |
| 当前读集、可写候选与外部主体 | RESOLVED_STATE | 当次决策，不能扩权 | 判权服务 | 02、03 | 逐次重算 |
| users、user_api_keys、resource_connections、resource_credentials、resource_grants、实例和迁移历史 | LAST_APPLIED_STATE | 是，已提交本域事实 | 01 事务 | 所有入口 | 否，按版本更新 |
| 短时明文、外部令牌及请求上下文 | RUNTIME_STATE | 否，短期 | 凭证解析器 | 适配器 | 过期即丢弃 |
| 授权事件与恢复报告 | EVIDENCE_STATE | 仅对已记录结果 | 事务事件及 04 | 安全和验收岗 | 否，追加修订 |

**冲突顺序**　本地已生效撤销、过期、停用与原生当前拒绝优先于允许。来源不可证即收窄或拒绝。已交付内容不能远程追回，历史审计与当前授权各自保留。

# 8. State Machine

| 需求与初态 | 触发及前置 | 成功终态 | 非法转移或失败 | 状态位置与恢复 |
|---|---|---|---|---|
| REQ-IAM-001 空库或已知旧版 | 校验并原子迁移。取得迁移独占锁并校验制品、目标库与恢复点 | 目标版本可重启读取 | MIGRATION_DRIFT。拒绝接管，原表和撤销记录保留 | ROW 受管迁移、受管约束与历史。第一次回滚，第二次隔离并保留快照，不开放旧 Key |
| REQ-IAM-002 不存在或匹配 | 同步身份。操作者具有主体登记权，来源已登记 | 唯一用户或应用记录 | SUBJECT_MISMATCH。拒绝越权关联，原有映射保持 | ROW users 的单一三元组。只采用第一笔，旧请求返回冲突并可重新读取 |
| REQ-IAM-003 未签发或旧版有效 | 签发、验证或换发。授权已生效，归属匹配且有受限发放权限 | 单次交付或拒绝 | UNAUTHENTICATED。全部拒绝，未向上游发业务请求 | ROW 业务凭证与交付回执。只能查到原操作代号，未确认凭证不可继续用，另发需新操作 |
| REQ-IAM-004 待验证 | 验证实例、空间和最小可读性。资源管理权、受信服务地址及可核验签发归属 | 固定连接可用 | CREDENTIAL_SCOPE_INVALID。候选不生效，既有连接未变 | RECORD 连接及空间凭据引用。缺失与解密错误停止出站，原生拒绝和本地配置问题可区分 |
| REQ-IAM-005 未分配或旧版 | 验证并发布配置。外部已批准分配，连接可验证，目录按本次原生身份取得 | 当前授权版本 | ACCESS_DENIED / GRANT_INVALID。请求全拒，无查询外泄或误写，坏配置未发布 | ROW 单条授权版本和范围。旧更新报冲突，旧引用拒绝，不能把收窄改回 |
| REQ-IAM-006 已认证 | 按连接解析受信终端身份。当前主体、Key、授权、连接均有效，外部身份来源可证 | 最小调用上下文 | ACCESS_DENIED。无法切换身份或获得已排除信息 | OBJECT 已核请求上下文，不持有外部身份主档。身份条件失败即停止，不回退仅空间 |
| REQ-IAM-007 可用 | 撤销、过期、停用、冻结或上游收窄。具备相应撤销或暂停权，目标身份可核 | 新请求与在途敏感结果受限 | ACCESS_DENIED。丢弃尚未返回的敏感结果，未发送的写操作不出站 | ROW 启停版本和不可逆撤销流水。停止当前请求，恢复后按实际生效版本重算 |

未经第 10 章前置校验，不发生目标转移。未列出的状态跳转一律 STATE_CONFLICT，受管状态不变。已终态只能追加后续事实，撤销不能逆转。以下是跨请求对象的合法序列。

主体 DISABLED → ACTIVE ↔ DISABLED。授权创建校验后 ACTIVE → REVOKED 或 EXPIRED。连接 UNVERIFIED → ACTIVE ↔ FROZEN。业务 Key PENDING → ACTIVE → REVOKED 或 EXPIRED。PENDING 交付失联 → DELIVERY_UNKNOWN → REVOKED。失败验证不推进，恢复只适用于暂停对象。键状态和撤销分别落在受管行与变更流水。

# 9. Data / Schema Contract

## 9.1 Schema Rule

逻辑契约 `WKG.PH01.IAM.v1`。每种动作使用第 9.2 节适用字段及第 10 章的输入组合，不要求某个动作携带其他动作的字段。请求对象 `additionalProperties=false`，协议自身定义的封装字段独立解析。拒绝重复 JSON 键、错误类型、未定义枚举及未明示允许的 null，不自动强制类型转换。响应对外按白名单投影。

ID 为非空、无控制符的 UTF-8 不透明标识，大小写敏感。禁止当作文件路径或目标主机。原生 ID 按单一路径段编码。时间按 UTC RFC3339，区间左闭右开。无默认的必填项缺失时拒绝，数组缺省不等于 []。v1 允许新增可忽略的响应字段，删除、改类型、改变默认或权限语义进入新主版本，按第 16 章迁移。

## 9.2 Field Semantic Table

| Field | Type | Required | Default | Authority | Meaning |
|---|---|---|---|---|---|
| subject.source / kind / external_id | string / person 或 application / string | 是 | 无 | IAM 或受信应用目录 | 联合唯一，不按姓名匹配 |
| subject.display_name / enabled | string / bool | 否 | 空展示名 / false | 来源 / 网关 | 仅展示。新主体须显式启用 |
| connection.instance_id / space_ref / proof_ref | ID ×3 | 是 | 无 | 登记清单与签发方 | 内部固定归属，禁止来自工具参数 |
| connection.secret_ref / secret_version | URI / int≥1 | 是 | 无 | 密钥服务 | 受信命名空间引用，禁止任意 URL |
| connection.identity_mode | tenant / direct / signed | 是 | 无 | 目标设置快照 | 外部模式要求已验证的映射 |
| connection.external_subject_ref / signer_ref | ID | 条件 | 省略 | 受信身份源 | direct 或 signed 需前者，signed 另需后者 |
| grant.subject_id / connection_id | ID ×2 | 是 | 无 | 网关 | 创建后不得改绑 |
| grant.allow_read / allow_write / allow_shared_read | bool ×3 | 否 | 均 false | 授权方 | 写和共享读都要求读，发布至少开启读 |
| grant.kb_scope_mode | all / selected | 是 | 无 | 授权方 | all 动态跟随上游可见，selected 仅非空集合 |
| grant.allowed_kb_ids | string[] | 条件 | all 时省略 | 授权方 | selected 时去重后 1～200，all 携此字段拒绝 |
| grant.default_write_kb_id | ID 或 null | 否 | null | 授权方 | 合法可写自有目标，关闭写时须为空 |
| grant.expires_at / key.expires_at | UTC RFC3339 | 否 / 是 | 授权无期限，Key 无默认 | 签发岗 | Key 不得超出有期授权，now≥终点即失效 |
| key.grant_id / app_instance / recipient_ref | ID ×3 | 是 | 无 | 签发岗 | 受益主体由授权导出，交付端须同应用 |
| key.limit_ids / read_only | 非空 ID[] / bool | 否 | 继承 / false | 签发岗 | 只能减少权限，不复制授权 |
| op_id / expected_version | ID / 整数≥0 | 变更必需 | 创建版本 0 | 运维入口 | 精确重复先查回执，其他写按版本交换 |
| decision | 对象 | 出参 | 无 | 判权服务 | subject_id、key_id、grant_id、grant_version、connection_id、credential_version、read_ids、write_candidates、decision_code，无明文 |

### 9.3 可操作入口与成功判据

以下命令名是受控入口契约，参数通过受限结构化输入提供。会话认证由运维执行环境提供，示例不含可执行的生产命令或秘密。

| 命令或内部调用 | 前置权 | 允许的结果 | 终止条件 |
|---|---|---|---|
| schema migrate / verify | 迁移岗 | 返回迁移号、摘要和当前版本 | 未知表来源、摘要漂移或无法取得独占锁时停止 |
| subject sync / enable / disable | 身份岗 | 返回稳定 ID 和版本。停用后拒绝所有关联 Key | 来源和类型不可改，非法身份拒绝 |
| connection bind / freeze / resume | 资源岗 | 已有实例受控引用，验证后激活。恢复必须重验归属 | 签发源不能证明同空间，拒绝登记或恢复 |
| grant publish / revoke | 授权岗 | 验证全量策略并一次发布。撤销后需另建授权 | 空 selected、越权库、默认共享库拒绝 |
| key issue / acknowledge / rotate / revoke | 发放岗与受信接收端 | 一次受控交付。确认前不可用，确认换发与失效旧 Key 原子执行 | 发送失败冻结新凭证。未确认换发保留仍合法旧版，紧急回收另走 revoke |
| resolve / recheck | 内部调用方 | 仅返回授权投影，出站适配器凭受限句柄取秘密 | 缺身份、强制材料、权威版本或当前归属则拒绝 |

**判定顺序**　验证入口与 Key → 读取主体、授权、连接和当前凭证版本 → 核对上游身份和目录 → 求交集 → 核验显式请求是子集 → 在写出、续页、状态或敏感返回前再次核验。未提供库 ID 继承范围，显式空数组无效。只读共享来自直接获授的库。已核可写、不可写和未知分别记录，未知不得自动作为默认或唯一可写目标。01 提供判定，03 负责调用顺序和一次提交。

**生效点**　本地以事务提交的版本为准，过期按可信 UTC 时钟，上游以重新取得的事实为准。最终校验和获取发送资格按受影响授权版本串行。已取得发送资格且已经出站的操作进入对账，不承诺远程撤回。旧授权不能靠缓存、旧游标或重新启用恢复。

**原生认证**　适配器只向所登记实例发送 `X-API-Key`。tenant 不加用户头。direct 从可信绑定生成 `X-External-User-ID`。signed 由受信签发服务生成 `X-External-User-Token`，按对照实现校验 HS256、受众 weknora、主体、有效期及空间一致性，建议签发窗口 300 秒。缺受信签发方或目标版本映射即阻断该模式。业务端不得提供这些头。

### 9.4 以同一条连接给 Hermes 单独授权

**合成输入**　仅用于契约评审，代号不对应真实资源。

```json
{
  "op_id": "change-08",
  "expected_version": 0,
  "subject_id": "employee-A",
  "connection_id": "RC-A",
  "allow_read": true,
  "allow_write": true,
  "allow_shared_read": true,
  "kb_scope_mode": "selected",
  "allowed_kb_ids": [
    "A1",
    "B1"
  ],
  "default_write_kb_id": "A1"
}
```

**预期投影**　省略传输封装和现场字段，示例不能作为执行证据。

```json
{
  "grant_id": "G02",
  "grant_version": 1,
  "read_ids": [
    "A1",
    "B1"
  ],
  "write_candidates": [
    "A1"
  ],
  "decision_code": "ALLOW"
}
```

由 01 验证并保存生效版本，随后 key issue 指向 G02 和专用应用实例。若切换成名义同人的 U01，须从 U01 自己的授权重新解析。禁止把 G02 的权限叠加到 U01。上游或下游任一层只允许 A1 时，实际范围只剩 A1。

### 9.5 评审与落地边界

单一受控命令入口通过本机受信执行身份授权，命令行参数不得含完整密钥。成功退出 0，参数无效退出 2，身份或范围拒绝退出 3，版本冲突退出 4，依赖或提交状态无法核验退出 5。只向指定受信接收端交付。数据库交付至少包括 users、user_api_keys、weknora_instances、resource_connections、resource_credentials、resource_grants、access_logs、management_logs 及必要的迁移历史。01 建立共享存储，03 给出回执表与幂等字段，04 定义事件字段。禁止为相同主体按端各建一张独立权限表。

# 10. Requirement Unit

每条需求包含完整的正向、负向和中断验收。只读约束针对业务源，审计、副本和短期状态单列。`T0` 定义见第 14 章。

## REQ-IAM-001 — 可重建的授权存储

SCOPE-001　SB-WKG@2.1#ITEM-01-001。CAP-016。EXCL-006、QLT-007、QLT-010、RULE-010、RULE-015　T11、T16、T17

### Goal

主体、授权、连接、凭证、日志可持久化，重启后映射不变。本单元以“稳定 ID、关系及已生效撤销事实在成功升级后等价”为判据。

### Normative Requirement

- **MUST**　稳定 ID、关系及已生效撤销事实在成功升级后等价。一次形成目标结构，第二次无增量，重启后两把 Key 各守范围。
- **MUST NOT**　删除未知表、重置现行映射、把已撤销关系改回有效。
- **MUST**　出现“迁移中断并保全恢复点”时，第一次回滚，第二次隔离并保留快照，不开放旧 Key。

### Inputs

受管库、迁移清单、当前版本与快照。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　取得迁移独占锁并校验制品、目标库与恢复点。
- PRE-002　识别受管命名空间，保存该库完整 T0 与最新撤销水位。

### Authoritative State

- SOT　迁移历史及受管表。
- Observed　本次输入（受管库、迁移清单、当前版本与快照）与对应权威版本。
- Derived　目标版本可重启读取，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 空库或已知旧版 | 校验并原子迁移 | 目标版本可重启读取 |

### Allowed Side Effects

受管 Schema、版本记录和迁移审计。

### Forbidden Side Effects

删除未知表、重置现行映射、把已撤销关系改回有效。

### Ownership Scope

ROW 受管迁移、受管约束与历史。写范围以第 11、12 章为上限。

### Idempotency

- first run　校验并原子迁移，目标版本可重启读取。
- second run　相同版本同摘要仅复核，不重复 DDL。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别执行升级 | 拒绝接管，原表和撤销记录保留 | MIGRATION_DRIFT | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 在第二张表写完、提交前中断，再让一次恢复校验失败 | 第一次回滚，第二次隔离并保留快照，不开放旧 Key | TX_ABORTED / RECOVERY_REQUIRED | 按第 14 章分提交点恢复。事务日志、恢复点摘要和服务状态可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　一次形成目标结构，第二次无增量，重启后两把 Key 各守范围。
- POST-002　拒绝接管，原表和撤销记录保留。故障结果按 A-IAM-003 独立核对。

### Invariants

`INV-IAM-001`　稳定 ID、关系及已生效撤销事实在成功升级后等价。

### Error Codes

MIGRATION_DRIFT、RECOVERY_REQUIRED、TX_ABORTED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-001　空库初始化与重复运行（T11、T17）
- A-IAM-002　未知所有者与脚本漂移（T11、T17）
- A-IAM-003　迁移中断并保全恢复点（T16、T17）

### Evidence

- required test　TEST-A-IAM-001、TEST-A-IAM-002、TEST-A-IAM-003
- required artifact　EVID-A-IAM-001、EVID-A-IAM-002、EVID-A-IAM-003。迁移号、DDL 统计与关系投影、对象清单和差异、事务日志、恢复点摘要和服务状态。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　version=1 && duplicate_versions=0 && second_ddl=0 && after_restart=before_restart && U01.A2=allow && U02.A2=deny。拒绝及故障断言见对应 A。

## REQ-IAM-002 — 登记和同步个人、应用

SCOPE-002　SB-WKG@2.1#ITEM-01-002。CAP-001、CAP-017。EXCL-001、EXCL-005、QLT-001、RULE-003、RULE-010　T11、T12、T15

冲突条款以 [一期修订 v1.2](WKG-PH01-Cursor-Correction-v1.2.md) 为准。

### Goal

稳定外部 ID 关联，重名不误绑。停用主体后拒绝访问。一期还须能用已注册员工邮箱解析 WeKnora 用户与个人空间。本单元以“一个身份三元组恰有一行，外部账号集合不变”为判据。

### Normative Requirement

- **MUST**　一个身份三元组恰有一行，外部账号集合不变。三个主体可单独查询，幂等重放不产生新用户。
- **MUST**　受控入口只接收注册邮箱时，按完整邮箱分页精确匹配启用账号，保存 WeKnora `user_id` 与已核实 `tenant_id`。邮箱不作授权主键。
- **MUST NOT**　按展示名合并、隐式开通 WeKnora 账号、把应用改为员工、要求调用方填写 `user_id` 或 `tenant_id`。
- **MUST**　出现“并发更新失去版本”时，只采用第一笔，旧请求返回冲突并可重新读取。

### Inputs

来源、主体类型、外部 ID、展示名、预期版本。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　操作者具有主体登记权，来源已登记。
- PRE-002　操作者已绑定身份源，输入含不可变主体三元组。

### Authoritative State

- SOT　users 的身份三元组及权威身份源。
- Observed　本次输入（来源、主体类型、外部 ID、展示名、预期版本）与对应权威版本。
- Derived　唯一用户或应用记录，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 不存在或匹配 | 同步身份 | 唯一用户或应用记录 |

### Allowed Side Effects

本地主体资料、状态版本和审计。

### Forbidden Side Effects

按展示名合并、隐式开通 WeKnora 账号、把应用改为员工。

### Ownership Scope

ROW users 的单一三元组。写范围以第 11、12 章为上限。

### Idempotency

- first run　同步身份，唯一用户或应用记录。
- second run　相同三元组和内容返回原 ID，资料更新需要当前版本。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 拿用户自报字段改应用类型、跨员工绑定甲的授权 | 拒绝越权关联，原有映射保持 | SUBJECT_MISMATCH | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 第一笔停用主体后第二笔以旧版本更名 | 只采用第一笔，旧请求返回冲突并可重新读取 | VERSION_CONFLICT | 按第 14 章分提交点恢复。版本序列和提交顺序可追溯 | 先重新读取版本与差异，经重新授权再提交新意图 |

### Postconditions

- POST-001　三个主体可单独查询，幂等重放不产生新用户。
- POST-002　拒绝越权关联，原有映射保持。故障结果按 A-IAM-006 独立核对。

### Invariants

`INV-IAM-002`　一个身份三元组恰有一行，外部账号集合不变。

### Error Codes

SUBJECT_MISMATCH、VERSION_CONFLICT。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-004　同名与重复同步（T11、T15）
- A-IAM-005　禁止冒名绑定（T11、T15）
- A-IAM-006　并发更新失去版本（T11、T12）

### Evidence

- required test　TEST-A-IAM-004、TEST-A-IAM-005、TEST-A-IAM-006
- required artifact　EVID-A-IAM-004、EVID-A-IAM-005、EVID-A-IAM-006。主体三元组脱敏对照和上游账户摘要、拒绝事件及绑定关系前后摘要、版本序列和提交顺序。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　unique_subjects=3 && count_per_tuple=1 && upstream_account_delta=0 && app.type=application。拒绝及故障断言见对应 A。

## REQ-IAM-003 — 独立签发、校验与换发业务 Key

SCOPE-003　SB-WKG@2.1#ITEM-01-003。CAP-002。EXCL-002、QLT-001、QLT-006、RULE-001、RULE-002、RULE-013　T01、T11、T12

### Goal

受控初始化、独立轮换与撤销。缺失、错误、过期或错误类型均拒绝。本单元以“有效业务 Key 唯一指向原主体的一条授权和应用，单次明文交付”为判据。

### Normative Requirement

- **MUST**　有效业务 Key 唯一指向原主体的一条授权和应用，单次明文交付。只有首次交付见明文，旧 U02 被拒而 U01 继续有效。
- **MUST NOT**　持久化可逆业务 Key、重复返回秘密、接受其他类型 Key。
- **MUST**　出现“签发后交付断线”时，只能查到原操作代号，未确认凭证不可继续用，另发需新操作。

### Inputs

主体、应用实例、授权、到期时间、交付对象和操作号。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　授权已生效，归属匹配且有受限发放权限。
- PRE-002　受信接收端与应用、主体、授权的归属一致。

### Authoritative State

- SOT　user_api_keys 及所属授权。
- Observed　本次输入（主体、应用实例、授权、到期时间、交付对象和操作号）与对应权威版本。
- Derived　单次交付或拒绝，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 未签发或旧版有效 | 签发、验证或换发 | 单次交付或拒绝 |

### Allowed Side Effects

业务 Key 校验摘要、状态和必要交付审计。

### Forbidden Side Effects

持久化可逆业务 Key、重复返回秘密、接受其他类型 Key。

### Ownership Scope

ROW 业务凭证与交付回执。写范围以第 11、12 章为上限。

### Idempotency

- first run　签发、验证或换发，单次交付或拒绝。
- second run　相同操作号不增发不回显，换发使用新的操作号。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 对相同 MCP 请求分别使用五组输入 | 全部拒绝，未向上游发业务请求 | UNAUTHENTICATED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 断开交付并以同号同内容重试，再撤销未确认的凭证 | 只能查到原操作代号，未确认凭证不可继续用，另发需新操作 | DELIVERY_UNKNOWN | 按第 14 章分提交点恢复。回执与密钥状态时间线可追溯 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |

### Postconditions

- POST-001　只有首次交付见明文，旧 U02 被拒而 U01 继续有效。
- POST-002　全部拒绝，未向上游发业务请求。故障结果按 A-IAM-009 独立核对。

### Invariants

`INV-IAM-003`　有效业务 Key 唯一指向原主体的一条授权和应用，单次明文交付。

### Error Codes

DELIVERY_UNKNOWN、UNAUTHENTICATED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-007　一人多端独立换发（T01、T11、T12）
- A-IAM-008　过期、错种类和伪造凭证（T01、T12）
- A-IAM-009　签发后交付断线（T11、T12）

### Evidence

- required test　TEST-A-IAM-007、TEST-A-IAM-008、TEST-A-IAM-009
- required artifact　EVID-A-IAM-007、EVID-A-IAM-008、EVID-A-IAM-009。发放回执、脱敏 Key ID 和认证响应、分类计数和上游访问轨迹、回执与密钥状态时间线。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　issued_rows=3 && active_rows=2 && list_secrets=0 && old_U02_http=401 && U01_http=200 && new_U02_http=200。拒绝及故障断言见对应 A。

## REQ-IAM-004 — 托管既有空间连接

SCOPE-004　SB-WKG@2.1#ITEM-01-004。CAP-003、CAP-017。EXCL-002、QLT-001、QLT-007、RULE-002、RULE-012、RULE-013　T02、T11、T13

冲突条款以 [一期修订 v1.2](WKG-PH01-Cursor-Correction-v1.2.md) 为准。

### Goal

按请求取得唯一上游凭证。无明文泄露，不回退静态 Key。首次开通时从已核实个人空间创建或复用专用 Key。本单元以“一次调用只取单一实例、空间和版本的凭证”为判据。

### Normative Requirement

- **MUST**　一次调用只取单一实例、空间和版本的凭证。每次仅取当前引用，重启后使用同一版本。
- **MUST**　无现存 Key、无 registry 时，在签发资格和资源写许可均满足后创建或复用该空间专用 Key，托管、探测并绑定。`space_ref` 与 `proof_ref` 由网关生成。
- **MUST NOT**　自动选择另一空间、向客户端提供原生凭证、用平台 Key 代办、把 `user_id`、`tenant_id`、空间 Key 或 `proof_ref` 退回给人填写。
- **MUST**　出现“凭据服务失效”时，缺失与解密错误停止出站，原生拒绝和本地配置问题可区分。

### Inputs

已登记实例、已核实空间、归属凭据、空间 Key 引用、原生身份模式。首次开通的外部输入是注册邮箱，不是空间 Key。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　资源管理权、受信服务地址及可核验签发归属。无预建映射时，须先完成邮箱解析与个人空间核验。
- PRE-002　只允许配置清单中的单一实例，引用可由受信服务读取。

### Authoritative State

- SOT　resource_connections、resource_credentials 和上游签发记录。
- Observed　本次输入（已登记实例、已核实空间、归属凭据、空间 Key 引用、原生身份模式）与对应权威版本。
- Derived　固定连接可用，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 待验证 | 验证实例、空间和最小可读性；无 Key 且已获准时签发或复用 | 固定连接可用 |

### Allowed Side Effects

保存密钥引用、版本和连接关系，执行受限元数据探测。获准时创建或复用专用 Key 并托管。

### Forbidden Side Effects

自动选择另一空间、向客户端提供原生凭证、用平台 Key 代办、把空间标识或密钥退回给人填写。

### Ownership Scope

RECORD 连接及空间凭据引用。写范围以第 11、12 章为上限。

### Idempotency

- first run　验证实例、空间和最小可读性，固定连接可用。
- second run　同实例同归属同版本只复核，变更归属拒绝原地覆盖。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别试图登记为 RC-A 的空间凭证 | 候选不生效，既有连接未变 | CREDENTIAL_SCOPE_INVALID | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 分别移除目标引用、令解密失败、令原生服务明确拒绝 | 缺失与解密错误停止出站，原生拒绝和本地配置问题可区分 | CREDENTIAL_MISSING / CREDENTIAL_UNAVAILABLE / UPSTREAM_DENIED | 按第 14 章分提交点恢复。故障点、实际目标、分类错误可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　每次仅取当前引用，重启后使用同一版本。
- POST-002　候选不生效，既有连接未变。故障结果按 A-IAM-012 独立核对。

### Invariants

`INV-IAM-004`　一次调用只取单一实例、空间和版本的凭证。

### Error Codes

CREDENTIAL_MISSING、CREDENTIAL_SCOPE_INVALID、CREDENTIAL_UNAVAILABLE、UPSTREAM_DENIED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-010　两条连接独立解析（T02、T11、T13）
- A-IAM-011　拒绝平台凭证和归属不明（T13）
- A-IAM-012　凭据服务失效（T02、T13）

### Evidence

- required test　TEST-A-IAM-010、TEST-A-IAM-011、TEST-A-IAM-012
- required artifact　EVID-A-IAM-010、EVID-A-IAM-011、EVID-A-IAM-012。引用代号、目的实例和重启摘要、签发归属证明的脱敏摘要与拒绝事件、故障点、实际目标、分类错误。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　requests=20 && wrong_reference=0 && wrong_instance=0 && plain_storage_hits=0 && restored_version=initial_version。拒绝及故障断言见对应 A。

## REQ-IAM-005 — 生效授权与有效范围

SCOPE-005　SB-WKG@2.1#ITEM-01-005。CAP-004。EXCL-002、QLT-002、RULE-004、RULE-005、RULE-006、RULE-010　T03、T04、T07、T08、T12

### Goal

校验生效版本、读写、共享、库范围、默认库及撤权。本单元以“任何有效集合均为已允许各集合的子集，显式目标必须整体获准”为判据。

### Normative Requirement

- **MUST**　任何有效集合均为已允许各集合的子集，显式目标必须整体获准。结果等于各层交集，原生范围收窄优先。
- **MUST NOT**　把空指定集解释为全部、允许共享默认写或越界混选。
- **MUST**　出现“生效前出现竞争”时，旧更新报冲突，旧引用拒绝，不能把收窄改回。

### Inputs

主体、连接、读写开关、共享开关、库模式、默认目标、版本及期限。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　外部已批准分配，连接可验证，目录按本次原生身份取得。
- PRE-002　已取得操作所需来源的可验证事实，显式范围经过校验。

### Authoritative State

- SOT　resource_grants 生效版本及原生授权目录。
- Observed　本次输入（主体、连接、读写开关、共享开关、库模式、默认目标、版本及期限）与对应权威版本。
- Derived　当前授权版本，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 未分配或旧版 | 验证并发布配置 | 当前授权版本 |

### Allowed Side Effects

写入新策略版本、审计并使旧判定过期，读取目录。

### Forbidden Side Effects

把空指定集解释为全部、允许共享默认写或越界混选。

### Ownership Scope

ROW 单条授权版本和范围。写范围以第 11、12 章为上限。

### Idempotency

- first run　验证并发布配置，当前授权版本。
- second run　同号同内容不增版，旧版本拒绝覆盖。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 混选 A1/B1、单选 B1、读取旧引用，提交两个错误配置 | 请求全拒，无查询外泄或误写，坏配置未发布 | ACCESS_DENIED / GRANT_INVALID | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 乙用预期 v8 提交，随后使用旧 B1 句柄 | 旧更新报冲突，旧引用拒绝，不能把收窄改回 | VERSION_CONFLICT / ACCESS_DENIED | 按第 14 章分提交点恢复。策略版本、旧引用与复查时间可追溯 | 先重新读取版本与差异，经重新授权再提交新意图 |

### Postconditions

- POST-001　结果等于各层交集，原生范围收窄优先。
- POST-002　请求全拒，无查询外泄或误写，坏配置未发布。故障结果按 A-IAM-015 独立核对。

### Invariants

`INV-IAM-005`　任何有效集合均为已允许各集合的子集，显式目标必须整体获准。

### Error Codes

ACCESS_DENIED、GRANT_INVALID、VERSION_CONFLICT。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-013　三层范围交集（T03、T04）
- A-IAM-014　混合越界与错误配置（T04、T08）
- A-IAM-015　生效前出现竞争（T04、T07、T12）

### Evidence

- required test　TEST-A-IAM-013、TEST-A-IAM-014、TEST-A-IAM-015
- required artifact　EVID-A-IAM-013、EVID-A-IAM-014、EVID-A-IAM-015。逐层范围、默认库和有效版本对照、策略前后摘要与出站计数、策略版本、旧引用与复查时间。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　U01.all={A1,A2,B1} && U02.own={A1} && U02.shared={B1} && U03.write={} && restricted.all={A1}。拒绝及故障断言见对应 A。

## REQ-IAM-006 — 请求身份与外部主体解析

SCOPE-002、SCOPE-004、SCOPE-005　SB-WKG@2.1#ITEM-01-002、SB-WKG@2.1#ITEM-01-004、SB-WKG@2.1#ITEM-01-005。CAP-001、CAP-003、CAP-004。EXCL-001、EXCL-002、EXCL-005、QLT-001、QLT-002、QLT-007、RULE-002、RULE-003、RULE-004、RULE-005、RULE-006、RULE-010、RULE-012、RULE-013　T04、T07、T13、T15

### Goal

校验生效版本、读写、共享、库范围、默认库及撤权。本单元以“应用的自报用户名不能影响访问范围、上游用户头或审计归属”为判据。

### Normative Requirement

- **MUST**　应用的自报用户名不能影响访问范围、上游用户头或审计归属。仅添加当前身份模式要求的字段，不改变原生目标。
- **MUST NOT**　信任模型提供的员工或空间字段、用共享应用模拟某个员工。
- **MUST**　出现“核验中映射丢失”时，身份条件失败即停止，不回退仅空间。

### Inputs

已核验业务 Key、主体、连接、应用、原生身份策略。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　当前主体、Key、授权、连接均有效，外部身份来源可证。
- PRE-002　业务 Key 已由认证层提取，客户端自报身份已移除。

### Authoritative State

- SOT　本地绑定与上游所要求的身份模式。
- Observed　本次输入（已核验业务 Key、主体、连接、应用、原生身份策略）与对应权威版本。
- Derived　最小调用上下文，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 已认证 | 按连接解析受信终端身份 | 最小调用上下文 |

### Allowed Side Effects

按连接取密钥材料，生成短时身份头，保留不含秘密的审计。

### Forbidden Side Effects

信任模型提供的员工或空间字段、用共享应用模拟某个员工。

### Ownership Scope

OBJECT 已核请求上下文，不持有外部身份主档。写范围以第 11、12 章为上限。

### Idempotency

- first run　按连接解析受信终端身份，最小调用上下文。
- second run　每次重新核验，同一有效绑定指向同一主体，令牌值允许变化。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 经不受信输入尝试指定他人或另一个空间、使用已撤 B1 对象 | 无法切换身份或获得已排除信息 | ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 在授权核查之后构造外部身份头 | 身份条件失败即停止，不回退仅空间 | IDENTITY_REQUIRED | 按第 14 章分提交点恢复。故障点与无出站记录可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　仅添加当前身份模式要求的字段，不改变原生目标。
- POST-002　无法切换身份或获得已排除信息。故障结果按 A-IAM-018 独立核对。

### Invariants

`INV-IAM-006`　应用的自报用户名不能影响访问范围、上游用户头或审计归属。

### Error Codes

ACCESS_DENIED、IDENTITY_REQUIRED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-016　三种原生身份模式（T04、T13）
- A-IAM-017　禁止身份越界（T04、T07、T13、T15）
- A-IAM-018　核验中映射丢失（T04、T13）

### Evidence

- required test　TEST-A-IAM-016、TEST-A-IAM-017、TEST-A-IAM-018
- required artifact　EVID-A-IAM-016、EVID-A-IAM-017、EVID-A-IAM-018。身份绑定及签名验证布尔结果，不保存令牌、上下文来源与授权决策摘要、故障点与无出站记录。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　extra_identity_headers=[0,1,1] && signature_valid=true && wrong_tenant=0 && client_header_forwarded=0。拒绝及故障断言见对应 A。

## REQ-IAM-007 — 撤销、停用和冻结

SCOPE-005　SB-WKG@2.1#ITEM-01-005。CAP-004。EXCL-002、QLT-002、RULE-004、RULE-005、RULE-006、RULE-010　T07、T08、T12

### Goal

校验生效版本、读写、共享、库范围、默认库及撤权。本单元以“在失效生效点之后通过最终校验的旧请求数为零”为判据。

### Normative Requirement

- **MUST**　在失效生效点之后通过最终校验的旧请求数为零。只影响相应关系，已撤销 Key 不复活。
- **MUST NOT**　启用时恢复旧 Key、影响无关主体、回删已提交知识。
- **MUST**　出现“生效记录无法读取”时，停止当前请求，恢复后按实际生效版本重算。

### Inputs

目标类型与 ID、生效版本、操作号及受影响连接。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　具备相应撤销或暂停权，目标身份可核。
- PRE-002　变更持有最新版本，运行请求在关键动作前可读取失效状态。

### Authoritative State

- SOT　用户、Key、连接、授权的生效状态与撤销流水。
- Observed　本次输入（目标类型与 ID、生效版本、操作号及受影响连接）与对应权威版本。
- Derived　新请求与在途敏感结果受限，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 可用 | 撤销、过期、停用、冻结或上游收窄 | 新请求与在途敏感结果受限 |

### Allowed Side Effects

提交失效记录、失效版本和审计，终止未提交动作。

### Forbidden Side Effects

启用时恢复旧 Key、影响无关主体、回删已提交知识。

### Ownership Scope

ROW 启停版本和不可逆撤销流水。写范围以第 11、12 章为上限。

### Idempotency

- first run　撤销、过期、停用、冻结或上游收窄，新请求与在途敏感结果受限。
- second run　同一撤销重复执行无新授权，撤销标记不可逆。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 在敏感返回和提交前先撤销授权，再释放请求 | 丢弃尚未返回的敏感结果，未发送的写操作不出站 | ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 在最终校验时断开状态存储 | 停止当前请求，恢复后按实际生效版本重算 | AUTHORITY_UNAVAILABLE | 按第 14 章分提交点恢复。断连时点、缓存命中否定与恢复复测可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　只影响相应关系，已撤销 Key 不复活。
- POST-002　丢弃尚未返回的敏感结果，未发送的写操作不出站。故障结果按 A-IAM-021 独立核对。

### Invariants

`INV-IAM-007`　在失效生效点之后通过最终校验的旧请求数为零。

### Error Codes

ACCESS_DENIED、AUTHORITY_UNAVAILABLE。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-IAM-019　分层撤销与独立恢复（T07、T12）
- A-IAM-020　旧会话与在途拒绝（T07、T08、T12）
- A-IAM-021　生效记录无法读取（T07、T12）

### Evidence

- required test　TEST-A-IAM-019、TEST-A-IAM-020、TEST-A-IAM-021
- required artifact　EVID-A-IAM-019、EVID-A-IAM-020、EVID-A-IAM-021。生效点与各端正反例、并发时序和最后校验记录、断连时点、缓存命中否定与恢复复测。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　post_cutover_success=0 && other_connection_denials=0 && revived_keys=0 && duplicate_revocations=0。拒绝及故障断言见对应 A。

# 11. Side-Effect Contract

| Operation | DB Write | File Write | Network | Cache | User Data | Business Source |
|---|---|---|---|---|---|---|
| schema verify / migrate | 否 / 受管 DDL | 恢复点 | 数据库 | 无 | 不改用户内容 | 无 |
| subject sync / enable / disable | 主体及审计 | 无 | 身份核验 | 失效 | 仅本地映射 | 无 |
| connection bind / freeze / resume | 连接、引用与审计 | 无 | 密钥及目录 | 失效 | 不改原件 | 只读探测 |
| grant publish / revoke | 授权历史与事件 | 无 | 目录核验 | 失效 | 仅本地策略 | 只读 |
| key issue / acknowledge / rotate / revoke | 摘要和状态 | 无 | 受信交付端 | 撤销失效 | 单次交付 | 无 |
| resolve / recheck | 仅访问事件 | 无 | 密钥及元数据 | 仅请求内 | 无改动 | 只读 |

缓存、遥测、日志、临时文件和网络均计入副作用。表中的“无”表示该维度零变更。“只读”表示知识原件、文档内容与上游账号的业务字段摘要不变，不能用日志的正常增长掩盖业务修改。未列出的外发、DDL、删除、命令执行和跨域写入不获授权。

# 12. Ownership Contract

## 12.1 Ownership Type

| 受管对象 | Ownership | 唯一职责 | 许可副作用 |
|---|---|---|---|
| REQ-IAM-001 | ROW | ROW 受管迁移、受管约束与历史 | 受管 Schema、版本记录和迁移审计 |
| REQ-IAM-002 | ROW | ROW users 的单一三元组 | 本地主体资料、状态版本和审计 |
| REQ-IAM-003 | ROW | ROW 业务凭证与交付回执 | 业务 Key 校验摘要、状态和必要交付审计 |
| REQ-IAM-004 | SHARED | RECORD 连接及空间凭据引用 | 保存密钥引用、版本和连接关系，执行受限元数据探测 |
| REQ-IAM-005 | ROW | ROW 单条授权版本和范围 | 写入新策略版本、审计并使旧判定过期，读取目录 |
| REQ-IAM-006 | SHARED | OBJECT 已核请求上下文，不持有外部身份主档 | 按连接取密钥材料，生成短时身份头，保留不含秘密的审计 |
| REQ-IAM-007 | ROW | ROW 启停版本和不可逆撤销流水 | 提交失效记录、失效版本和审计，终止未提交动作 |

受信系统的配置与业务数据分别属于外部所有者。用户原件为 USER_OWNED。SHARED 仅表示字段职责分离，不能用一份共享资源的访问权取得其他字段修改权。

## 12.2 Ownership Rule

| 时点 | 处理规则 |
|---|---|
| 创建时 | 只有受管命名空间、稳定 ID 和操作凭据一致才创建，记录来源及首个版本 |
| 更新后 | 主体、实例、归属和写范围不能随更新改变，记录前后版本及操作人 |
| 用户修改后 | 用户资料以来源为准，冻结有冲突的写操作，不覆盖用户改动 |
| 升级时 | 逐对象核对原标识、归属、契约与迁移摘要，拒绝同名接管 |
| remove 时 | 只清本次生成的短期对象或按已授权流程撤销关系。无物理删除上游内容的权限 |

## 12.3 Drift

核对当前受管投影与 last_applied。相同时仅继续已授权的动作。不同则 BLOCK 并 PRESERVE，记录差异、不采用最后写入者覆盖。纯读取的上游内容变化取最新已授权视图并废弃不一致的游标。授权收窄立即生效，不等待人工处理。

# 13. Hash / Identity Contract

主体键为 [source,kind,external_id]，ID 大小写敏感，首尾空白拒绝。凭证采用独立随机 32 字节秘密和公开定位 ID。校验值为 HMAC-SHA256(独立校验密钥, UTF8(类型、定位 ID、秘密的规范数组))，恒定时间比较。密钥版本单列，业务与管理域分离。空间秘密仅保留受控引用。授权变更摘要包含完整不可变归属、布尔值、规范库集、默认目标、到期及预期版本，不含交付明文。

**共用规范化**　记录摘要为 SHA-256，输出小写十六进制。字符串按原始 Unicode UTF-8 编码，不折叠大小写或换行。对象键按 Unicode 码点升序，紧凑 JSON、无 BOM、分隔符为逗号与冒号，非 ASCII 保留原文，布尔和 null 用 JSON 字面量。禁止重复键、浮点数和非有限数。计数、版本用十进制整数，时延取非负整数毫秒。集合去重排序，序列保序，区分 null、缺省和空数组。

**快照范围**　只投影本次目标行的稳定键、归属、权限、状态、版本、内容版本与受控内容摘要。排除查询耗时、独立诊断、访问次数和自动更新时间。撤销时点、授权截止、生效版本参与比较。输入文件按原始字节含尾换行和标记计算，不存正文副本。证据树按包根相对路径处理，反斜线转正斜线，拒绝绝对路径、空段、点段、父目录、符号链接和规范化重名。按 UTF-8 路径字节升序，对每项拼接路径、NUL、文件 SHA-256 的小写 ASCII、LF 后再次 SHA-256。清单本身、mtime、权限位和机器绝对路径不计入，文件原字节含全部用户标记。秘密值不作可公开的裸哈希，证据只记代号、版本和受控核验结果。

# 14. Transaction Contract

## 14.1 Transaction Boundary

- TXN includes　一次命令的受管数据、版本、操作回执和必要事件同库提交。迁移独占事务与业务事务分开。
- TXN excludes　目录和身份查询、密钥保管和凭证送达，不能靠回滚数据库撤回已送出的秘密。

## 14.2 Commit Order

验证身份和版本 → 锁目标 → 校验内容与唯一性 → 写记录和审计 → 提交 → 独立交付与确认。确认前新 Key 为 PENDING，不得用于业务。

## 14.3 Failure Atomicity

T0 为首次修改前已冻结的完整受管状态，覆盖第 11 章该操作将要改变的记录、版本、可见性和关联。提交前失败要求 `AfterRollback(managed_scope) == T0`，用第 13 章投影比对。独立失败事件、恢复点与已发送的外部请求按实记录。提交后不伪造回滚。

交付不确定时保留 DELIVERY_UNKNOWN 和原始操作号，禁重复发放。密钥服务中未引用的材料由保管岗核对后回收。

## 14.4 Rollback Failure

回滚本身失败返回 RECOVERY_REQUIRED，隔离受影响对象，禁止继续提交。生成带原操作号、候选摘要、失败点、T0、当前投影、已发生的外部动作和责任人的恢复清单。**回滚失败期间不得删除恢复备份。** 运维依据原始记录恢复并复测撤权、身份及正向路径。事故负责人和数据责任人确认关闭后才按获批保留策略清理，未有策略不得自动清除。只读调用的恢复对象为会话及临时输出，不能通过回写源文档实现恢复。

# 15. Conflict Contract

| Conflict | Detection | Default Behavior | Error | Mutation |
|---|---|---|---|---|
| 可重建的授权存储 | 同名表无 WKG 标记或既有迁移同号不同摘要。分别执行升级 | BLOCK / PRESERVE。拒绝接管，原表和撤销记录保留 | MIGRATION_DRIFT | 冲突目标变更 0，保留原记录与拒绝事件 |
| 登记和同步个人、应用 | 有同名员工甲乙和共享应用，操作方只有应用权限。拿用户自报字段改应用类型、跨员工绑定甲的授权 | BLOCK / PRESERVE。拒绝越权关联，原有映射保持 | SUBJECT_MISMATCH | 冲突目标变更 0，保留原记录与拒绝事件 |
| 独立签发、校验与换发业务 Key | 冻结时钟至到期瞬间，另有缺失、错误、上游空间及平台资源凭证。对相同 MCP 请求分别使用五组输入 | BLOCK / PRESERVE。全部拒绝，未向上游发业务请求 | UNAUTHENTICATED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 托管既有空间连接 | 签发记录为平台级、不同空间或无可核验归属。分别试图登记为 RC-A 的空间凭证 | BLOCK / PRESERVE。候选不生效，既有连接未变 | CREDENTIAL_SCOPE_INVALID | 冲突目标变更 0，保留原记录与拒绝事件 |
| 生效授权与有效范围 | 分别配置原生仅 A1、网关仅 A1，另准备空 selected 和默认 B1。混选 A1/B1、单选 B1、读取旧引用，提交两个错误配置 | BLOCK / PRESERVE。请求全拒，无查询外泄或误写，坏配置未发布 | ACCESS_DENIED / GRANT_INVALID | 冲突目标变更 0，保留原记录与拒绝事件 |
| 请求身份与外部主体解析 | U03 为无员工委托权的应用主体。另用 U02 检查个人隔离。经不受信输入尝试指定他人或另一个空间、使用已撤 B1 对象 | BLOCK / PRESERVE。无法切换身份或获得已排除信息 | ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 撤销、停用和冻结 | U02 的搜索、旧页和写请求已进入处理。在敏感返回和提交前先撤销授权，再释放请求 | BLOCK / PRESERVE。丢弃尚未返回的敏感结果，未发送的写操作不出站 | ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 未知所有者 | 同名异主或无来源标记 | PRESERVE 并报告 | OWNERSHIP_UNKNOWN | 0 次接管或删除 |
| 陈旧版本 | 提交时预期版本不等于现行版本 | 重新加载，禁止覆盖 | VERSION_CONFLICT | 0 次覆盖 |
| 非法转移 | 动作不在当前对象允许转移表 | 拒绝并保留原状态 | STATE_CONFLICT | 0 次状态转移 |

优先检查认证、对象范围、输入合法性和当前版本，再核对内容。协议层无法解析的请求可提前终止。重复操作需先核主体和原操作归属，再核同号同内容。不得因错误细节泄露未授权对象是否存在。

# 16. Compatibility / Migration

## 16.1 Existing State

已知对照为 BP-WKG@2.1、SB-WKG@2.1 与 WeKnora 对照提交。旧网关版本、Schema、目录、凭证配置、实际 API 及部署清单未绑定。不能基于文件名推断是否在线上使用。已有试点凭证须按资产方清单核对，不默认为可以继承。

## 16.2 Migration

受管 v1 迁移先核验迁移号和脚本摘要。首次建空结构，后续只迁移已登记归属的对象。不得导入原生 Key 作为业务凭证。旧授权离线比对三元组、应用及撤销流水，缺映射的记录隔离。回退前先保全撤销流。

按 detect → adopt → migrate → preserve → remove 执行。先只读盘点，对照确权清单以稳定标识接管，隔离演练迁移，保留原件、授权史和恢复点。仅移除本次已核归属且满足保留政策的临时产物。旧消费者退役需兼容核验与批准。

## 16.3 Unknown Ownership

PRESERVE 并 REPORT，禁止删除、夺取或静默改绑。保存资产代号、差异和受影响入口，由资产所有方出具可追溯证明。未决时阻断该对象变更。

# 17. External Dependency Contract

| name | repo / endpoint | version 与 immutable identity | 所需路径或 API | fallback、offline 与 failure |
|---|---|---|---|---|
| WeKnora | [smc-copilot/WeKnora](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，固定实例 /api/v1 | 0.9.1 对照，`1ac70d7ee04e220bb1fd234caf847a00abfb7834` | 空间签发记录、认证中间件、两类目录 | 离线仅运行合成测试，拒绝替换实例或静态 Key。实际版本差异独立核验 |
| 网关构建与验收环境 | 受管仓库和镜像清单 | 仓库未绑定。要求完整提交 SHA、依赖锁 SHA-256、制品不可变摘要及实测工具版本 | 第 20 章验收入口和第 26 章消费者 | 无版本不作真实验收。无运行依赖不回退到生产或模拟 PASS |
| 身份目录与签发证明 | 受控主体、连接登记接口 | 来源版本、签发批次和受信摘要 | 身份、空间、凭证类型核验 | 缺失拒绝启用，不按显示名替代 |
| 密钥保管与交付 | secret_ref、recipient_ref | 后端版本和引用版本 | 受控取值、单次交付确认 | 冻结对应连接或新 Key，不打印秘密 |
| 受管关系库 | 逻辑数据库连接 | Schema 版本、驱动锁及构建摘要 | 唯一约束、事务、版本交换 | 不可读即拒绝，恢复后先查撤销水位 |

其他依赖按实际制品清单锁定。引用 Git 代码时只接受不可变完整提交 SHA。参考源码不等于已部署依赖。既有 Dispatch 与 R3 未指定为本卷的运行依赖。

对照位置　[middleware/auth](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go) · [handler/organization](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go)

设计参照　[MCP 传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) · [工具结果](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [OWASP 密钥管理](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) · [网页抓取边界](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

# 18. Security Contract

| 风险 | 威胁 | 控制与负向输入 | Acceptance | 附加 Oracle |
|---|---|---|---|---|
| path traversal | 输入或证据文件名越界 | 不接收用户本机路径。导出只写受管目录 | A-IAM-002 | outside_changes=0 |
| symlink | 临时目录或附件指向非授权对象 | 逐级拒绝链接与越根，原件保持不变 | A-IAM-002 | links_followed=0 |
| arbitrary execution | 把正文、命令参数或日志当成命令 | 数据不执行，不拼接 shell，不加载外部脚本 | A-IAM-002 | unapproved_processes=0 |
| credential exposure | Key、签名、访问链接进入诊断 | 受信配置注入并按白名单投影，敏感串扫描 | A-IAM-008 | secret_hits=0 |
| write containment | 共享、越界或其他主体写入 | 仅向判定通过的本次目标操作，检查实际出站 | A-IAM-014 | foreign_posts=0 |
| dependency provenance | 构建锁或外部依赖被替换 | 校验来源、固定提交及制品摘要，不执行来源不明资产 | A-IAM-002 | unverified_loaded=0 |
| untrusted input | 伪造身份、未知字段、非法内容类型 | 严格 Schema 和受信绑定，协议字段不透传 | A-IAM-005 | untrusted_overrides=0 |
| data leakage | 旧引用、跨用户内容、日志泄漏 | 最终复核，返回和日志分开投影 | A-IAM-017 | unauthorized_fields=0 |
| permission boundary | 管理凭证冒充业务 Key 或权限变化 | 独立校验器、错误类型拒绝、禁跨域兜底 | A-IAM-020 | cross_plane_success=0 |

表中每一行都是对应负向验收的独立子样本，随同一 TEST 运行并逐行留存实测值。没有路径型业务参数的入口，以非法路径参数和证据目录链接为输入，检查拒绝且目录外无变化。不在真实用户环境注入故障。

# 19. Observability

| 阶段 | 采集点 | 失败后可观察信息 |
|---|---|---|
| ANALYZE | 入口解析、凭证类别、候选与输入形态 | 无明文的拒绝原因 |
| RESOLVE | 生效授权、作用域、资源代号和版本 | 无权或缺失条件 |
| FETCH | 受控依赖、次数和耗时 | 失败来源和是否完整 |
| PROJECT | 过滤和响应投影 | 剔除或拒绝原因 |
| APPLY | 第 11 章允许的提交动作 | 提交点、次数及不确定标识 |
| CHECK | 应用断言与前后对照 | 真实差异和核对结论 |
| REMOVE | 清理本次临时资源或撤销访问 | 未清项、接管人及重验时点 |

每次记录 event_id、operation_id、request_id、stage、status、timestamp、repo 或 resource_id、版本、result、error_code、duration_ms。只读请求不虚构 APPLY 业务写入。无适用阶段不生成假事件。拒绝与取消也有终结记录，未知结果另追踪。禁记明文密钥、完整查询、原件和正文。

# 20. Acceptance Design Standard

**机器读取格式**　Oracle 为 JSON。all 数组的每项依次为实测字段、操作符和期望值。eq、ne 按类型判等或不等，set_eq 为去重后集合相等，subset_or_member 要求非空集合为给定集合的子集或标量为其中一员。ref 取同一用例在预备步骤或首轮保存的受控对照，T0 为动作前摘要。字段缺失或对照不可得不能算通过。操作符不执行任何输入代码。

给定固定样本后，逐断言比较观测值。同一验收含多种输入时每个样本都要执行，第 18、21、23 章的同号子样本也有独立记录。下列命令和路径是验收实现契约，尚无代码执行结论。

**共用样本**　测试空间 A 自有 A1、A2，空间 B 仅将 B1 直接共享给 A，B2 未共享。U01/G01 为员工甲的 Octop 授权，可读 A1/A2/B1、可写 A1/A2，默认 A1。U02/G02 是同人 Hermes 连接，可读 A1/B1、仅写 A1。U03/G03 为 Dify 应用 app-policy，仅可读 B1。三端各另发独立读写和受限只读测试连接，不扩大原有权限。第二员工与甲同名且 ID 不同。独立准备原生仅 A1、网关仅 A1、自有空但共享可见、已撤销、过期与不相关连接。只在隔离库写合成资料。

**断言约定**　交付索引中另保留等价的简写判定式。键名由各 TEST 的脱敏观测投影给出。`=` 为精确相等，`!=` 为不等，`&&` 要求全部成立，链式等号逐对比较。花括号为无序集合，方括号保序。`*_subset`、`*_in`、`all_codes_in` 表示逐个属于允许集合且实际样本不为空。`delta` 为动作后减动作前，T0 为该对象的操作前摘要。0 是实测零次而非缺日志。拒绝测试的预期错误是业务结果，断言命令本身仍应退出 0。

## A-IAM-001 — 空库初始化与重复运行

### Requirement Refs

REQ-IAM-001　·　INV-IAM-001　·　SCOPE-001　·　EXIT-01-011 / T11、EXIT-01-017 / T17

### Given

隔离空库及一份已有 U01、U02 的受管快照。

### When

两套均迁移两次，写入基准授权后重启并读取。

### Then

一次形成目标结构，第二次无增量，重启后两把 Key 各守范围。

### Oracle

```json
{"all":[["version","eq",1],["duplicate_versions","eq",0],["second_ddl","eq",0],["after_restart","eq",{"ref":"before_restart"}],["U01.A2","eq","allow"],["U02.A2","eq","deny"]]}
```

### Evidence

```text
test id: TEST-A-IAM-001
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_001
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 受管迁移、受管约束与历史 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-001/result.json
required output: 迁移号、DDL 统计与关系投影
```

## A-IAM-002 — 未知所有者与脚本漂移

### Requirement Refs

REQ-IAM-001　·　INV-IAM-001　·　SCOPE-001　·　EXIT-01-011 / T11、EXIT-01-017 / T17

### Given

同名表无 WKG 标记或既有迁移同号不同摘要。

### When

分别执行升级。

### Then

拒绝接管，原表和撤销记录保留。

### Oracle

```json
{"all":[["code","eq","MIGRATION_DRIFT"],["ddl_count","eq",0],["managed_after","eq",{"ref":"T0"}],["foreign_after","eq",{"ref":"foreign_before"}]]}
```

### Evidence

```text
test id: TEST-A-IAM-002
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_002
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 受管迁移、受管约束与历史 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-002/result.json
required output: 对象清单和差异
```

## A-IAM-003 — 迁移中断并保全恢复点

### Requirement Refs

REQ-IAM-001　·　INV-IAM-001　·　SCOPE-001　·　EXIT-01-016 / T16、EXIT-01-017 / T17

### Given

已撤销 U02 的旧数据，独立保存恢复点。

### When

在第二张表写完、提交前中断，再让一次恢复校验失败。

### Then

第一次回滚，第二次隔离并保留快照，不开放旧 Key。

### Oracle

```json
{"all":[["first.code","eq","TX_ABORTED"],["first.after","eq",{"ref":"T0"}],["second.code","eq","RECOVERY_REQUIRED"],["backup_exists","eq",true],["serving","eq",false]]}
```

### Evidence

```text
test id: TEST-A-IAM-003
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_003
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 受管迁移、受管约束与历史 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-003/result.json
required output: 事务日志、恢复点摘要和服务状态
```

## A-IAM-004 — 同名与重复同步

### Requirement Refs

REQ-IAM-002　·　INV-IAM-002　·　SCOPE-002　·　EXIT-01-011 / T11、EXIT-01-015 / T15

### Given

员工 e01、e02 与应用 a01 同名，均来自已登记的 IAM。

### When

顺序同步再并发重放每条两次。

### Then

三个主体可单独查询，幂等重放不产生新用户。

### Oracle

```json
{"all":[["unique_subjects","eq",3],["count_per_tuple","eq",1],["upstream_account_delta","eq",0],["app.type","eq","application"]]}
```

### Evidence

```text
test id: TEST-A-IAM-004
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_004
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW users 的单一三元组 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-004/result.json
required output: 主体三元组脱敏对照和上游账户摘要
```

## A-IAM-005 — 禁止冒名绑定

### Requirement Refs

REQ-IAM-002　·　INV-IAM-002　·　SCOPE-002　·　EXIT-01-011 / T11、EXIT-01-015 / T15

### Given

有同名员工甲乙和共享应用，操作方只有应用权限。

### When

拿用户自报字段改应用类型、跨员工绑定甲的授权。

### Then

拒绝越权关联，原有映射保持。

### Oracle

```json
{"all":[["code","eq","SUBJECT_MISMATCH"],["binding_delta","eq",0],["original_type","eq","application"],["exposed_private_fields","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-005
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_005
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW users 的单一三元组 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-005/result.json
required output: 拒绝事件及绑定关系前后摘要
```

## A-IAM-006 — 并发更新失去版本

### Requirement Refs

REQ-IAM-002　·　INV-IAM-002　·　SCOPE-002　·　EXIT-01-011 / T11、EXIT-01-012 / T12

### Given

同一主体 v3，停用与更名均携 v3。

### When

第一笔停用主体后第二笔以旧版本更名。

### Then

只采用第一笔，旧请求返回冲突并可重新读取。

### Oracle

```json
{"all":[["second.code","eq","VERSION_CONFLICT"],["version","eq",4],["winner","eq","first"],["enabled","eq",false],["mutation_events","eq",1]]}
```

### Evidence

```text
test id: TEST-A-IAM-006
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_006
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW users 的单一三元组 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-006/result.json
required output: 版本序列和提交顺序
```

## A-IAM-007 — 一人多端独立换发

### Requirement Refs

REQ-IAM-003　·　INV-IAM-003　·　SCOPE-003　·　EXIT-01-001 / T01、EXIT-01-011 / T11、EXIT-01-012 / T12

### Given

G01、G02 属员工甲，分别绑定 Octop 和 Hermes。

### When

各签发一把，重复查询并换发 U02，带两端凭证验证。

### Then

只有首次交付见明文，旧 U02 被拒而 U01 继续有效。

### Oracle

```json
{"all":[["issued_rows","eq",3],["active_rows","eq",2],["list_secrets","eq",0],["old_U02_http","eq",401],["U01_http","eq",200],["new_U02_http","eq",200]]}
```

### Evidence

```text
test id: TEST-A-IAM-007
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_007
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 业务凭证与交付回执 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-007/result.json
required output: 发放回执、脱敏 Key ID 和认证响应
```

## A-IAM-008 — 过期、错种类和伪造凭证

### Requirement Refs

REQ-IAM-003　·　INV-IAM-003　·　SCOPE-003　·　EXIT-01-001 / T01、EXIT-01-012 / T12

### Given

冻结时钟至到期瞬间，另有缺失、错误、上游空间及平台资源凭证。

### When

对相同 MCP 请求分别使用五组输入。

### Then

全部拒绝，未向上游发业务请求。

### Oracle

```json
{"all":[["all_http","eq",401],["authenticated","eq",0],["outbound_count","eq",0],["secret_echo","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-008
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_008
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 业务凭证与交付回执 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-008/result.json
required output: 分类计数和上游访问轨迹
```

## A-IAM-009 — 签发后交付断线

### Requirement Refs

REQ-IAM-003　·　INV-IAM-003　·　SCOPE-003　·　EXIT-01-011 / T11、EXIT-01-012 / T12

### Given

操作号 issue-7 已提交，受信端未确认接收。

### When

断开交付并以同号同内容重试，再撤销未确认的凭证。

### Then

只能查到原操作代号，未确认凭证不可继续用，另发需新操作。

### Oracle

```json
{"all":[["code","eq","DELIVERY_UNKNOWN"],["issue_rows","eq",1],["replay_plaintext","eq",0],["usable_pending","eq",0],["revoked_usable","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-009
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_009
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 业务凭证与交付回执 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-009/result.json
required output: 回执与密钥状态时间线
```

## A-IAM-010 — 两条连接独立解析

### Requirement Refs

REQ-IAM-004　·　INV-IAM-004　·　SCOPE-004　·　EXIT-01-002 / T02、EXIT-01-011 / T11、EXIT-01-013 / T13

### Given

RC-A 与 RC-C 绑定不同上游测试空间，凭证都来自受控存储。

### When

两端交替解析各十次并重启验证。

### Then

每次仅取当前引用，重启后使用同一版本。

### Oracle

```json
{"all":[["requests","eq",20],["wrong_reference","eq",0],["wrong_instance","eq",0],["plain_storage_hits","eq",0],["restored_version","eq",{"ref":"initial_version"}]]}
```

### Evidence

```text
test id: TEST-A-IAM-010
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_010
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 连接及空间凭据引用 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-010/result.json
required output: 引用代号、目的实例和重启摘要
```

## A-IAM-011 — 拒绝平台凭证和归属不明

### Requirement Refs

REQ-IAM-004　·　INV-IAM-004　·　SCOPE-004　·　EXIT-01-013 / T13

### Given

签发记录为平台级、不同空间或无可核验归属。

### When

分别试图登记为 RC-A 的空间凭证。

### Then

候选不生效，既有连接未变。

### Oracle

```json
{"all":[["code","eq","CREDENTIAL_SCOPE_INVALID"],["activation_count","eq",0],["candidate_business_calls","eq",0],["active_ref_after","eq",{"ref":"active_ref_before"}]]}
```

### Evidence

```text
test id: TEST-A-IAM-011
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_011
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 连接及空间凭据引用 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-011/result.json
required output: 签发归属证明的脱敏摘要与拒绝事件
```

## A-IAM-012 — 凭据服务失效

### Requirement Refs

REQ-IAM-004　·　INV-IAM-004　·　SCOPE-004　·　EXIT-01-002 / T02、EXIT-01-013 / T13

### Given

RC-A 为目标，RC-C 有可用凭证。

### When

分别移除目标引用、令解密失败、令原生服务明确拒绝。

### Then

缺失与解密错误停止出站，原生拒绝和本地配置问题可区分。

### Oracle

```json
{"all":[["codes","eq",["CREDENTIAL_MISSING","CREDENTIAL_UNAVAILABLE","UPSTREAM_DENIED"]],["outbound_by_case","eq",[0,0,1]],["fallback_calls","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-012
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_012
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 连接及空间凭据引用 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-012/result.json
required output: 故障点、实际目标、分类错误
```

## A-IAM-013 — 三层范围交集

### Requirement Refs

REQ-IAM-005　·　INV-IAM-005　·　SCOPE-005　·　EXIT-01-003 / T03、EXIT-01-004 / T04

### Given

U01 全读，U02 可读 A1、B1 仅可向 A1 新增，U03 只读 B1。

### When

分别求 all、own、shared 及可写目标，另用只允许 A1 的空间 Key。

### Then

结果等于各层交集，原生范围收窄优先。

### Oracle

```json
{"all":[["U01.all","set_eq",["A1","A2","B1"]],["U02.own","set_eq",["A1"]],["U02.shared","set_eq",["B1"]],["U03.write","eq",[]],["restricted.all","set_eq",["A1"]]]}
```

### Evidence

```text
test id: TEST-A-IAM-013
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_013
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 单条授权版本和范围 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-013/result.json
required output: 逐层范围、默认库和有效版本对照
```

## A-IAM-014 — 混合越界与错误配置

### Requirement Refs

REQ-IAM-005　·　INV-IAM-005　·　SCOPE-005　·　EXIT-01-004 / T04、EXIT-01-008 / T08

### Given

分别配置原生仅 A1、网关仅 A1，另准备空 selected 和默认 B1。

### When

混选 A1/B1、单选 B1、读取旧引用，提交两个错误配置。

### Then

请求全拒，无查询外泄或误写，坏配置未发布。

### Oracle

```json
{"all":[["denied","eq",{"ref":"all_requests"}],["search_posts","eq",0],["shared_write_posts","eq",0],["leaked_fields","eq",0],["publish_delta","eq",0],["config_code","eq","GRANT_INVALID"]]}
```

### Evidence

```text
test id: TEST-A-IAM-014
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_014
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 单条授权版本和范围 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-014/result.json
required output: 策略前后摘要与出站计数
```

## A-IAM-015 — 生效前出现竞争

### Requirement Refs

REQ-IAM-005　·　INV-IAM-005　·　SCOPE-005　·　EXIT-01-004 / T04、EXIT-01-007 / T07、EXIT-01-012 / T12

### Given

基于 v8 读取授权预览，甲先提交收窄至 A1。

### When

乙用预期 v8 提交，随后使用旧 B1 句柄。

### Then

旧更新报冲突，旧引用拒绝，不能把收窄改回。

### Oracle

```json
{"all":[["update_code","eq","VERSION_CONFLICT"],["active_version","eq",9],["old_ref","eq","ACCESS_DENIED"],["payload_bytes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-015
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_015
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 单条授权版本和范围 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-015/result.json
required output: 策略版本、旧引用与复查时间
```

## A-IAM-016 — 三种原生身份模式

### Requirement Refs

REQ-IAM-006　·　INV-IAM-006　·　SCOPE-004、SCOPE-005　·　EXIT-01-004 / T04、EXIT-01-013 / T13

### Given

为 G02 分别创建空间、直接 ID、签名模式受控样本。

### When

用相同已核身份解析并核对出站头类别。

### Then

仅添加当前身份模式要求的字段，不改变原生目标。

### Oracle

```json
{"all":[["extra_identity_headers","eq",[0,1,1]],["signature_valid","eq",true],["wrong_tenant","eq",0],["client_header_forwarded","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-016
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_016
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 已核请求上下文，不持有外部身份主档 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-016/result.json
required output: 身份绑定及签名验证布尔结果，不保存令牌
```

## A-IAM-017 — 禁止身份越界

### Requirement Refs

REQ-IAM-006　·　INV-IAM-006　·　SCOPE-002、SCOPE-004、SCOPE-005　·　EXIT-01-004 / T04、EXIT-01-007 / T07、EXIT-01-013 / T13、EXIT-01-015 / T15

### Given

U03 为无员工委托权的应用主体。另用 U02 检查个人隔离。

### When

经不受信输入尝试指定他人或另一个空间、使用已撤 B1 对象。

### Then

无法切换身份或获得已排除信息。

### Oracle

```json
{"all":[["foreign_identity_calls","eq",0],["forbidden_metadata","eq",0],["app_scope_subset","subset_or_member",["B1"]],["released_bytes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-017
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_017
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 已核请求上下文，不持有外部身份主档 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-017/result.json
required output: 上下文来源与授权决策摘要
```

## A-IAM-018 — 核验中映射丢失

### Requirement Refs

REQ-IAM-006　·　INV-IAM-006　·　SCOPE-004、SCOPE-005　·　EXIT-01-004 / T04、EXIT-01-013 / T13

### Given

上游强制身份，原绑定刚失效或签名材料离线。

### When

在授权核查之后构造外部身份头。

### Then

身份条件失败即停止，不回退仅空间。

### Oracle

```json
{"all":[["code","eq","IDENTITY_REQUIRED"],["upstream_calls","eq",0],["fallback_count","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-018
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_018
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 已核请求上下文，不持有外部身份主档 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-018/result.json
required output: 故障点与无出站记录
```

## A-IAM-019 — 分层撤销与独立恢复

### Requirement Refs

REQ-IAM-007　·　INV-IAM-007　·　SCOPE-005　·　EXIT-01-007 / T07、EXIT-01-012 / T12

### Given

同人双端、另一主体及另一连接可用。

### When

分组撤 Key、停用户、冻结连接、撤授权和到期，再启用用户。

### Then

只影响相应关系，已撤销 Key 不复活。

### Oracle

```json
{"all":[["post_cutover_success","eq",0],["other_connection_denials","eq",0],["revived_keys","eq",0],["duplicate_revocations","eq",0]]}
```

### Evidence

```text
test id: TEST-A-IAM-019
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_019
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 启停版本和不可逆撤销流水 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-019/result.json
required output: 生效点与各端正反例
```

## A-IAM-020 — 旧会话与在途拒绝

### Requirement Refs

REQ-IAM-007　·　INV-IAM-007　·　SCOPE-005　·　EXIT-01-007 / T07、EXIT-01-008 / T08、EXIT-01-012 / T12

### Given

U02 的搜索、旧页和写请求已进入处理。

### When

在敏感返回和提交前先撤销授权，再释放请求。

### Then

丢弃尚未返回的敏感结果，未发送的写操作不出站。

### Oracle

```json
{"all":[["code","eq","ACCESS_DENIED"],["leaked_bytes","eq",0],["new_write_posts","eq",0],["allowed_U01","eq",true]]}
```

### Evidence

```text
test id: TEST-A-IAM-020
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_020
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 启停版本和不可逆撤销流水 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-020/result.json
required output: 并发时序和最后校验记录
```

## A-IAM-021 — 生效记录无法读取

### Requirement Refs

REQ-IAM-007　·　INV-IAM-007　·　SCOPE-005　·　EXIT-01-007 / T07、EXIT-01-012 / T12

### Given

旧缓存记录为允许，权威版本读取超时。

### When

在最终校验时断开状态存储。

### Then

停止当前请求，恢复后按实际生效版本重算。

### Oracle

```json
{"all":[["code","eq","AUTHORITY_UNAVAILABLE"],["privileged_responses","eq",0],["stale_grants_used","eq",0],["after_restore_revoked_denied","eq",true]]}
```

### Evidence

```text
test id: TEST-A-IAM-021
command: python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_021
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 启停版本和不可逆撤销流水 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-01/EVID-A-IAM-021/result.json
required output: 断连时点、缓存命中否定与恢复复测
```

# 21. Acceptance Input Matrix

每个 REQ 的正例按第 20 章给定环境复现。下表补齐风险边界，输入顺序与断言中的序列一致。多样本只共享验收编号，按 case_id 分开归档。

| Requirement | normal | empty | missing | existing / duplicate | drifted / invalid | partial | boundary | retry / failure / rollback |
|---|---|---|---|---|---|---|---|---|
| REQ-IAM-001 | A-IAM-001 | 空签名清单 | 缺命名空间 | 迁移 v1 再执行 | 未知表、脚本摘要不同 | 仅建立首个表时中断 | 版本 0→1、重复 1→1 | A-IAM-003 |
| REQ-IAM-002 | A-IAM-004 | 空 ID | 缺来源 | 同名异 ID 与同三元组 | 来源不符或过期版本 | 主体已写事件未写 | 同名两人及同名应用 | A-IAM-006 |
| REQ-IAM-003 | A-IAM-007 | 空 Key | 无预期版本 | 同操作号重复交付 | Key 已失效或跨应用 | 提交成功但送达未知 | 到期前 1 毫秒和恰好到期 | A-IAM-009 |
| REQ-IAM-004 | A-IAM-010 | 空凭证引用 | 缺签发归属 | 同引用同版本 | 异空间或冒用平台凭证 | 引用存在但解密失败 | 仅一个生效版本 | A-IAM-012 |
| REQ-IAM-005 | A-IAM-013 | selected=[] | 未指定模式 | 同版本同内容 | 默认库被撤或改为共享 | 共享目录失败 | 库数 1、200、201 | A-IAM-015 |
| REQ-IAM-006 | A-IAM-016 | 空外部 ID | 缺签名材料 | 同身份重算 | 身份与当前绑定不符 | 核验后映射失效 | 身份长度 128 与 129 字节 | A-IAM-018 |
| REQ-IAM-007 | A-IAM-019 | 空操作号 | 缺对象 | 已撤销对象再撤 | 预期版本落后 | 只收到局部失效通知 | 生效点前后各一请求 | A-IAM-021 |

**逐格判定**　合法边界包含端点，超界、空必填和不合模式的值拒绝，工具用 INVALID_PARAMS（-32602），受控命令用 INVALID_INPUT，领域级拒绝优先采用第 10 章的细分代码。缺省可选值按 9.2 计算。空集合、未知回执、空样本和权限条件按第 9.3 节分别处理。重复操作按相应 Idempotency 断言新增次数，漂移按第 12 章比对，部分失败按关联故障判据。合法和同值复用归入第一条 A，越界和恶意输入归第二条 A，故障、恢复和重试归第三条 A。

# 22. Negative Acceptance

| Requirement | Negative Test | 拒绝情形 | 预期分类 | 禁止副作用及独立对照 |
|---|---|---|---|---|
| REQ-IAM-001 | TEST-A-IAM-002 | 未知所有者与脚本漂移 | MIGRATION_DRIFT | 删除未知表、重置现行映射、把已撤销关系改回有效。code=MIGRATION_DRIFT && ddl_count=0 && managed_after=T0 && foreign_after=foreign_before |
| REQ-IAM-002 | TEST-A-IAM-005 | 禁止冒名绑定 | SUBJECT_MISMATCH | 按展示名合并、开通 WeKnora 账号、把应用改为员工。code=SUBJECT_MISMATCH && binding_delta=0 && original_type=application && exposed_private_fields=0 |
| REQ-IAM-003 | TEST-A-IAM-008 | 过期、错种类和伪造凭证 | UNAUTHENTICATED | 持久化可逆业务 Key、重复返回秘密、接受其他类型 Key。all_http=401 && authenticated=0 && outbound_count=0 && secret_echo=0 |
| REQ-IAM-004 | TEST-A-IAM-011 | 拒绝平台凭证和归属不明 | CREDENTIAL_SCOPE_INVALID | 自动选择另一空间、向客户端提供原生凭证、用平台 Key 代办。code=CREDENTIAL_SCOPE_INVALID && activation_count=0 && candidate_business_calls=0 && active_ref_after=active_ref_before |
| REQ-IAM-005 | TEST-A-IAM-014 | 混合越界与错误配置 | ACCESS_DENIED / GRANT_INVALID | 把空指定集解释为全部、允许共享默认写或越界混选。denied=all_requests && search_posts=0 && shared_write_posts=0 && leaked_fields=0 && publish_delta=0 && config_code=GRANT_INVALID |
| REQ-IAM-006 | TEST-A-IAM-017 | 禁止身份越界 | ACCESS_DENIED | 信任模型提供的员工或空间字段、用共享应用模拟某个员工。foreign_identity_calls=0 && forbidden_metadata=0 && app_scope_subset={B1} && released_bytes=0 |
| REQ-IAM-007 | TEST-A-IAM-020 | 旧会话与在途拒绝 | ACCESS_DENIED | 启用时恢复旧 Key、影响无关主体、回删已提交知识。code=ACCESS_DENIED && leaked_bytes=0 && new_write_posts=0 && allowed_U01=true |

每项反例同时执行“未知所有者、另一主体、越界目标”控制检查，确认原有业务字段和外部对照对象无意外变更。运行抽样不能代替这些反向检查。

# 23. Failure Injection

| failure injection point | 具体断点 | 确定后置条件 | 关联 A / TEST |
|---|---|---|---|
| before first write | 迁移与主体同步前断库 | TX_ABORTED，DDL、主体增量和发放数均为 0 | A-IAM-003 / TEST-A-IAM-003 |
| after first write | 插入主体后事件落库失败 | TX_ABORTED，撤回主体及关联行，保留失败诊断 | A-IAM-006 / TEST-A-IAM-006 |
| after Nth write | 更新第 N 条关系后中断迁移 | TX_ABORTED，全体受管业务行和迁移版本回到 T0 | A-IAM-003 / TEST-A-IAM-003 |
| before receipt | 凭证已暂存、提交回执前故障 | TX_ABORTED，新 Key 不可用，未提交引用不得激活 | A-IAM-009 / TEST-A-IAM-009 |
| after receipt | 回执提交后送达断开 | DELIVERY_UNKNOWN，新 Key 保持不可用，同号不得读回明文 | A-IAM-009 / TEST-A-IAM-009 |
| during verify | 凭证核验或最终版本查询失败 | AUTHORITY_UNAVAILABLE，不返回数据，不发送业务写 | A-IAM-021 / TEST-A-IAM-021 |
| during rollback | 回滚或恢复验证本身失败 | RECOVERY_REQUIRED，保留恢复点、关闭目标入口，已撤 Key 不可用 | A-IAM-003 / TEST-A-IAM-003 |

在隔离环境逐条触发。N 取首个可观察中间步骤和末步各一次，只有一步时使用 1。每条需求仍独立执行第 20 章第三个验收。回滚故障保留恢复点并按第 14.4 节复核。故障样本不得由成功样本覆盖。

# 24. Evidence Contract

## 24.1 Evidence 不是状态标签

下方为第一条验收的**空白运行记录结构示例**。null、空路径或缺失实测值均不能用于判定 PASS。其他项目替换为第 27 章同一行的 ID 和第 20 章 JSON 断言。原始记录存于受限目录，发布包只含脱敏索引。

```json
{
  "acceptance_id": "A-IAM-001",
  "requirement_ids": [
    "REQ-IAM-001"
  ],
  "test_ids": [
    "TEST-A-IAM-001"
  ],
  "evidence_id": "EVID-A-IAM-001",
  "prd_ref": "PRD-WKG-01@1.0",
  "status": null,
  "command": "python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_001",
  "exit_code": null,
  "oracle": {
    "type": "all_assertions",
    "expected": {
      "all": [
        [
          "version",
          "eq",
          1
        ],
        [
          "duplicate_versions",
          "eq",
          0
        ],
        [
          "second_ddl",
          "eq",
          0
        ],
        [
          "after_restart",
          "eq",
          {
            "ref": "before_restart"
          }
        ],
        [
          "U01.A2",
          "eq",
          "allow"
        ],
        [
          "U02.A2",
          "eq",
          "deny"
        ]
      ]
    },
    "actual": null,
    "passed": null
  },
  "evidence_files": [],
  "repo": null,
  "commit_sha": null,
  "branch": null,
  "timestamp": null,
  "tool_version": null,
  "run_id": null,
  "environment": null,
  "candidate_digest": null,
  "consumer": null,
  "case_id": null,
  "pre_digest": null,
  "post_digest": null,
  "reviewer": null
}
```

## 24.2 Evidence Integrity

证据根目录按候选摘要、环境、消费者、运行批次及 case_id 隔离，第 20 章 artifact 为根内相对路径。`evidence_files` 各元素包含 relative_path、sha256、bytes、capture_time 和 access_class。实测时加仓库 URL、完整 HEAD SHA、分支、clean/dirty 及差异摘要、UTC 起止时间、命令与退出码、工具版本、输入快照、实际输出、对照摘要及复核人。原始文件非空且摘要重算一致，禁止以指向可变最新版本的链接取代。

一个验收有多个子样本时，保留逐个 actual、expected 与 passed。只有覆盖清单中全部场景、无缺项且逐断言为真才可通过。当次执行不写回旧成功结果。每个验收还记录代码归属 `repo@sha + path + symbol + change_ref`，由 PRD 与实际改动反查 Code，再追到 Test 和 Evidence。

# 25. Release Gate

| 状态 | 单项条件 | 对本卷必要项的影响 |
|---|---|---|
| PASS | 实际与预期逐项相等，子样本齐全，成功退出且证据完整 | 仅该项满足 |
| FAIL | 断言不符、发生禁止动作或证据完整性校验失败 | 阻断 |
| BLOCKED | 前置、环境、真实消费者、数据或必要证据不足 | 阻断 |
| SKIPPED | 执行记录明确跳过并说明理由 | 阻断 |

本卷定义 **21 条 REQUIRED 验收**。清单按第 27 章固定 A 去重，每个 A 仍需完成适用的消费者和子样本。未运行不赋状态。结算时缺项计 BLOCKED。没有候选、空分母、证据缺失、SKIPPED、BLOCKED 或 FAIL 均令 Release Gate FAIL，进程退出 1。只有全部必需 A 为 PASS 且证据一致才退出 0，程序内部错误退出 2。没有真实评审和上线授权时，门禁通过也不等于已发布。

先生成原始运行证据，再独立计算门禁。门禁行为自测在隔离样本运行，断言的是子进程对坏样本返回非零，不以本次正式发布结果作为其自身前提。阶段依次按强制行为失败、前提不足、经批准非关键限制、全部满足映射 FAILED、BLOCKED、PASS_WITH_LIMITATIONS、PASS。阶段结论不覆盖任何非 PASS 的必需项。

# 26. Golden Consumer / Real-world Acceptance

**Synthetic Fixture**　用可重置合成数据固定授权目录、时钟、状态码、并发顺序和故障点，验证拒绝、边界、幂等及恢复。

**Real Consumer**　独立运维执行环境、企业测试身份、两条原生权限范围不同的空间连接和一条无关连接。签发 U01、U02，分别读取和回收。只使用受控身份和假名，不操作正式员工资料。

**必须登记**　每个实际消费者分别记录 repo identity、HEAD SHA、分支、clean / dirty、差异摘要、运行制品与配置、操作主体、真实入口、before snapshot、after snapshot、business source digest、user-owned content digest。无可检查源码的商业客户端记录原因及可追溯签名制品，未经验收方批准等价性按缺证处理。上游对照 SHA 不能代替已部署网关 SHA。

正例与可安全验证的权限反例走真实消费链。故障注入限隔离环境。合成通过不能抵消真实消费方缺失，人工转存也不能替代原件直传。每个新增样本绑定独立标记和运行号，验证后按资料所有者授权清理，不向工具暴露删除能力。

# 27. Requirement Traceability Matrix

| Requirement | Invariant | Acceptance | Test | Evidence | Release Gate |
|---|---|---|---|---|---|
| REQ-IAM-001 | INV-IAM-001 | A-IAM-001 | TEST-A-IAM-001 | EVID-A-IAM-001 | REQUIRED |
| REQ-IAM-001 | INV-IAM-001 | A-IAM-002 | TEST-A-IAM-002 | EVID-A-IAM-002 | REQUIRED |
| REQ-IAM-001 | INV-IAM-001 | A-IAM-003 | TEST-A-IAM-003 | EVID-A-IAM-003 | REQUIRED |
| REQ-IAM-002 | INV-IAM-002 | A-IAM-004 | TEST-A-IAM-004 | EVID-A-IAM-004 | REQUIRED |
| REQ-IAM-002 | INV-IAM-002 | A-IAM-005 | TEST-A-IAM-005 | EVID-A-IAM-005 | REQUIRED |
| REQ-IAM-002 | INV-IAM-002 | A-IAM-006 | TEST-A-IAM-006 | EVID-A-IAM-006 | REQUIRED |
| REQ-IAM-003 | INV-IAM-003 | A-IAM-007 | TEST-A-IAM-007 | EVID-A-IAM-007 | REQUIRED |
| REQ-IAM-003 | INV-IAM-003 | A-IAM-008 | TEST-A-IAM-008 | EVID-A-IAM-008 | REQUIRED |
| REQ-IAM-003 | INV-IAM-003 | A-IAM-009 | TEST-A-IAM-009 | EVID-A-IAM-009 | REQUIRED |
| REQ-IAM-004 | INV-IAM-004 | A-IAM-010 | TEST-A-IAM-010 | EVID-A-IAM-010 | REQUIRED |
| REQ-IAM-004 | INV-IAM-004 | A-IAM-011 | TEST-A-IAM-011 | EVID-A-IAM-011 | REQUIRED |
| REQ-IAM-004 | INV-IAM-004 | A-IAM-012 | TEST-A-IAM-012 | EVID-A-IAM-012 | REQUIRED |
| REQ-IAM-005 | INV-IAM-005 | A-IAM-013 | TEST-A-IAM-013 | EVID-A-IAM-013 | REQUIRED |
| REQ-IAM-005 | INV-IAM-005 | A-IAM-014 | TEST-A-IAM-014 | EVID-A-IAM-014 | REQUIRED |
| REQ-IAM-005 | INV-IAM-005 | A-IAM-015 | TEST-A-IAM-015 | EVID-A-IAM-015 | REQUIRED |
| REQ-IAM-006 | INV-IAM-006 | A-IAM-016 | TEST-A-IAM-016 | EVID-A-IAM-016 | REQUIRED |
| REQ-IAM-006 | INV-IAM-006 | A-IAM-017 | TEST-A-IAM-017 | EVID-A-IAM-017 | REQUIRED |
| REQ-IAM-006 | INV-IAM-006 | A-IAM-018 | TEST-A-IAM-018 | EVID-A-IAM-018 | REQUIRED |
| REQ-IAM-007 | INV-IAM-007 | A-IAM-019 | TEST-A-IAM-019 | EVID-A-IAM-019 | REQUIRED |
| REQ-IAM-007 | INV-IAM-007 | A-IAM-020 | TEST-A-IAM-020 | EVID-A-IAM-020 | REQUIRED |
| REQ-IAM-007 | INV-IAM-007 | A-IAM-021 | TEST-A-IAM-021 | EVID-A-IAM-021 | REQUIRED |

规范条款由 REQ、INV 和适用的第 18、21、23 章子样本共同约束。缺少 MUST 至 A、A 至 TEST、TEST 至 Oracle 的任一关系则阻断计划。必需验收缺实测证据则阻断发布。

### 27.1 关联阶段出口与代码责任

| 出口短号与固定 ID | 本卷责任 | 本卷验收引用 | 可核对的业务结果 |
|---|---|---|---|
| T01 / EXIT-01-001 | 协作 | A-IAM-007、A-IAM-008 | 使用网关业务 Key 即可。无空间、身份、密钥或上游地址参数。错误身份取不到数据 |
| T02 / EXIT-01-002 | 协作 | A-IAM-010、A-IAM-012 | 每次来源、文档、状态与调用主体匹配。无串库、串身份或错误后沿用旧结果 |
| T03 / EXIT-01-003 | 协作 | A-IAM-013 | 得到 A1/A2、B1、A1/A2/B1。B2 不出现。自有为空时仍命中共享标记 |
| T04 / EXIT-01-004 | 牵头 | A-IAM-013、A-IAM-014、A-IAM-015、A-IAM-016、A-IAM-017、A-IAM-018 | 均拒绝，混合目标无检索。正文、状态、续页和引用不泄露被排除库的信息 |
| T07 / EXIT-01-007 | 协作 | A-IAM-015、A-IAM-017、A-IAM-019、A-IAM-020、A-IAM-021 | 所有入口均无 B1 内容。未撤销的自有库仍能正常访问 |
| T08 / EXIT-01-008 | 协作 | A-IAM-014、A-IAM-020 | B1 上游写请求数为零。网关已知拒绝时拦截，其他情形无误写与改投 |
| T11 / EXIT-01-011 | 牵头 | A-IAM-001、A-IAM-002、A-IAM-004、A-IAM-005、A-IAM-006、A-IAM-007、A-IAM-009、A-IAM-010 | 主体不混淆，映射持久化，U01 能查 A2，U02 不能。跨主体绑定授权时被拒 |
| T12 / EXIT-01-012 | 牵头 | A-IAM-006、A-IAM-007、A-IAM-008、A-IAM-009、A-IAM-015、A-IAM-019、A-IAM-020、A-IAM-021 | 失效影响范围准确。旧会话无绕行，错误类型的凭证被拒。恢复用户不能恢复撤销的 Key |
| T13 / EXIT-01-013 | 牵头 | A-IAM-010、A-IAM-011、A-IAM-012、A-IAM-016、A-IAM-017、A-IAM-018 | 无默认 Key 回退，不伪造用户。依据错误能区分配置缺失、上游权限不足或身份条件不满足 |
| T15 / EXIT-01-015 | 协作 | A-IAM-004、A-IAM-005、A-IAM-017 | 共享应用只见共同授权集合。自报身份不能取得私有资料，审计仅归属可验证主体 |
| T16 / EXIT-01-016 | 协作 | A-IAM-003 | 可定位请求、授权版本与结果，未留明文 Key。恢复后不恢复已撤销的访问权 |
| T17 / EXIT-01-017 | 协作，增列建议 | A-IAM-001、A-IAM-002、A-IAM-003 | 授权字段与撤销记录一致。无未解释契约变化，受限入口没有多余工具或可切换空间字段，构建可定位 |

组合出口由牵头 PRD 汇总所有协作断言。协作只验证自己负责的行为。实现路径和提交由实施时登记，现阶段不编造已存在的符号。

# 28. Plan Generation Contract

**当前结论为 APPROVED_FOR_PLAN。** 这是计划准入结论，approval_ref: loudon。计划准入不等于验收或发布。

## 28.1 Semantic Gap Check

IN-001、002、003、004、007、010。仓库方绑定目标实现与现行迁移，身份岗给出稳定来源、应用绑定及签发归属证据，安全岗指定密钥保管和一次交付端。缺少某种身份模式的签发证明时，该模式不得启用。

已给出确定的评审默认值。评审中若存在语义冲突，登记 SPEC_SEMANTIC_GAP、涉及 REQ、未决差异、责任人与最小补件，禁止默认代选。工程输入缺失单列为 INPUT_NOT_BOUND，不能据此声称代码不存在或业务失败。

## 28.2 Requirement Coverage Check

7 个需求，每条含不变量、失败语义、正例、反例、故障与证据。审核第 4、10、20、27 章编号，任一漏链禁止转计划。

## 28.3 Side Effect Check

按动作核对第 11 章七列权限与第 12 章对象所有权。新增外部副作用须先修订本卷后再进入计划。

## 28.4 State Authority Check

对照第 7、8 章核准实际持久化对象、事实来源和写入人，旧缓存不能作为权威数据。

## 28.5 Failure-path Check

逐条确认负向和中断 AC、失败码、恢复前后、续查与禁止重放。无法在隔离数据下复验的故障项按缺口登记。

# 29. `.plan.md` 输出标准

以下片段只展示计划字段如何承接首条需求，不是已生效的实施任务。未绑定仓库之前不伪造物理文件或分支。

```yaml
id: TODO-WKG-01-001
requirement_refs:
- REQ-IAM-001
acceptance_refs:
- A-IAM-001
- A-IAM-002
- A-IAM-003
files_or_symbols: []
implementation_goal: 稳定 ID、关系及已生效撤销事实在成功升级后等价
preconditions:
- 取得迁移独占锁并校验制品、目标库与恢复点
state_transition: 空库或已知旧版 → 校验并原子迁移 → 目标版本可重启读取
side_effect_scope: 受管 Schema、版本记录和迁移审计
failure_cases:
- MIGRATION_DRIFT
- TX_ABORTED / RECOVERY_REQUIRED
verification:
- python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_001
- python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_002
- python -m pytest -q tests/acceptance/wkg01/test_iam.py::test_a_iam_003
status: blocked
evidence: []
```

批准后由计划人员将 files_or_symbols 绑定实际路径和符号。planned 为已规划，implemented 仅代表代码已写，verified 须有对应执行证据，blocked 需说明阻塞和解除条件。测试文件存在不能作为 verified。

# 30. Code Review Contract

1. 逐条检查 REQ-IAM-001、REQ-IAM-002、REQ-IAM-003、REQ-IAM-004、REQ-IAM-005、REQ-IAM-006、REQ-IAM-007 与实际变更。
2. 按第 7 章核对最终判定使用的权威来源。
3. 按第 11 章检查数据库、文件、网络、缓存及业务源的增量。
4. 复查每个失败分支的结果和恢复状态。
5. 核对受管对象边界，禁止跨归属覆盖。
6. 复现漂移与旧版本冲突，确认没有静默放宽。
7. 以第 20～23 章复查正反例、输入和注入点。
8. 复算证据摘要、匹配构建和实际命令输出。
9. 复核遗漏的空、缺、重复、边界、部分失败、撤销和对照样本。
10. 最后检查类型、模块边界、依赖锁、代码质量与 ENG-001～016。审查意见应引用对应 REQ 或 A。

# 31. PRD Quality Gate

以下勾选仅表示本版文档内已定义相应契约。代码运行、业务签收和计划批准不在此替代。未勾选项需由评审角色核实。

## Architecture

- [x] Goal 唯一明确
- [x] Scope / Non-goal 完整
- [x] Owner 不重叠
- [x] System Boundary 明确

## State

- [x] 所有持久状态有 SOT
- [x] Desired / Observed / Resolved / Applied 分离
- [x] State transition 明确

## Semantics

- [x] default 行为明确
- [x] optional / required 语义明确
- [x] conflict 行为明确
- [x] ownership 明确
- [x] hash scope 明确

## Side Effects

- [x] 每个 operation 有 mutation contract
- [x] read-only 真正可证明 read-only

## Failure

- [x] 每个 failure 有 error code
- [x] rollback 有 postcondition
- [x] rollback failure 有恢复方案
- [x] retryable / non-retryable 已区分

## Acceptance

- [x] 每个 MUST 有 AC
- [x] 每个 MUST NOT 有 Negative AC
- [x] 每个事务有 failure injection
- [x] 每个高风险需求有输入矩阵
- [x] Oracle 可机器判断

## Evidence

- [x] 每个 required AC 有 Evidence schema
- [x] Evidence 绑定 repo commit
- [x] BLOCKED/SKIPPED 不算 PASS
- [x] Release Gate 与 process exit code 一致

## Plan Readiness

- [x] 无 SPEC_SEMANTIC_GAP
- [x] 无 TBD
- [x] Traceability 完整
- [x] PRD status = APPROVED_FOR_PLAN

计划准入已开启，approval_ref: loudon。正式计划仍待生成。

# 32. PRD 禁止写法

本卷的评审按“明确输入、权威状态、允许行为、错误码、零变更或恢复边界、可判定断言、原始证据”逐项核查。只给口头成功结论、依赖执行者自行决定默认值、使用 UI 提示代替外部事实，均退回对应 REQ。

| 本卷容易混淆的说法 | 替换为可验收条件 |
|---|---|
| 可重建的授权存储已完成 | A-IAM-001　version=1 && duplicate_versions=0 && second_ddl=0 && after_restart=before_restart && U01.A2=allow && U02.A2=deny |
| 撤销、停用和冻结已完成 | A-IAM-019　post_cutover_success=0 && other_connection_denials=0 && revived_keys=0 && duplicate_revocations=0 |

# 33. 推荐 ID 体系

| 对象 | 本卷编号 | 稳定规则 |
|---|---|---|
| 范围 | SCOPE-001、SCOPE-002、SCOPE-003、SCOPE-004、SCOPE-005 | 同一 ITEM 共享同一 SCOPE 尾号 |
| 需求与不变量 | REQ-IAM-001 / INV-IAM-001 | 以领域区分四卷，调整顺序不改号 |
| 验收 | A-IAM-001 ～ A-IAM-021 | 一条 A 可关联多个阶段出口 |
| 测试及证据 | TEST-A-IAM-001 / EVID-A-IAM-001 | 运行按候选、场景和轮次另存，不覆盖历史 |

PRE、POST、F 与 NON-GOAL 用所属 PRD 和 REQ 限定命名空间。删除的主键保留为历史，不分给其他含义。

# 34. PRD 最小完整结构

模板摘要 0～27 与正文编号分开。下表按摘要定位正文，正文另完整保留第 6、17、26、29、30、32、33、36 章。

| 摘要项 | 正文章节 | 摘要项 | 正文章节 |
|---|---|---|---|
| 0. Document Meta | 1 | 14. Failure | 10、14、23 |
| 1. Goal | 2 | 15. Conflict | 15 |
| 2. Background | 3 | 16. Migration | 16 |
| 3. Scope / Non-goal | 4.1～4.2 | 17. Security | 18 |
| 4. Architecture Boundary | 4.3 | 18. Observability | 19 |
| 5. Terminology | 5 | 19. Acceptance | 20 |
| 6. State / SOT | 7 | 20. Edge-case Matrix | 21 |
| 7. State Machine | 8 | 21. Negative Acceptance | 22 |
| 8. Schema | 9 | 22. Failure Injection | 23 |
| 9. Requirements | 10 | 23. Evidence | 24 |
| 10. Side Effects | 11 | 24. Traceability | 27 |
| 11. Ownership | 12 | 25. Release Gate | 25 |
| 12. Identity / Hash | 13 | 26. Plan Generation Gate | 28、31 |
| 13. Transaction | 14 | 27. DoD | 35 |

# 35. Definition of Done

本清单由产品、架构、安全、开发、业务验收与运行负责人复核。勾选为文档覆盖自查，签署及实际发布另行留档。

- [ ] 所有 MUST 唯一语义
- [x] 所有状态有明确 SOT
- [x] 所有 mutation 有 side-effect contract
- [x] 所有 ownership 有 scope
- [x] 所有 hash / identity 有算法与范围
- [x] 所有 transaction 有 T0 / commit / rollback
- [x] rollback failure 有 retention / recovery contract
- [x] 所有 conflict 有 deterministic behavior
- [x] 所有 Requirement 有 AC
- [x] 所有 MUST NOT 有 Negative AC
- [x] 所有高风险 Requirement 有 edge-case matrix
- [x] 所有 failure semantics 有 failure injection
- [x] 所有 AC 有 machine-readable Oracle
- [x] 所有 Required AC 有 Evidence Contract
- [x] SKIPPED / BLOCKED 不算 PASS
- [x] Release Gate 非 PASS 时 process exit != 0
- [x] Synthetic 与 Golden Consumer 的职责分开
- [x] Requirement Traceability 完整
- [x] 无 SPEC_SEMANTIC_GAP
- [x] PRD 状态 = APPROVED_FOR_PLAN

| 决定对象 | 当前事实 | 解除或生效条件 |
|---|---|---|
| PRD-WKG-01@1.0 | APPROVED_FOR_PLAN，approval_ref: loudon | 计划准入已批准。验收与发布仍各自独立确认 |
| 计划 | 未生成 | 计划准入已开启，正式计划仍待生成 |
| 验收与发布 | 未执行，无实际退出码 | 逐用例证据、门禁和发布批准各自归档 |

# 36. 最终原则

以目标行为、唯一事实源、权限、允许的副作用和失败后状态为准。每条强制需求以正反用例、边界和真实证据验收。不能用推测填补语义、用模拟代替真实消费者、用代码完成代替验证或用验证代替上线。

**本卷最终判断**　让受控运维人员在企业主体和既有 WeKnora 空间可核验的条件下，登记资源、分配独立的网关业务 Key，并能单独撤销某端访问，其他获准连接保持可用。 所有相关结果须由同一候选版本的原始证据支持。
