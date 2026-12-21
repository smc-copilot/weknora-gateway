---
title: WeKnora 网关｜审计恢复与三端交付
subtitle: 工程级需求 PRD · 第一阶段
template_version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
goal: 让验收人员和运维在同一候选版本上，从实际三端的请求追溯到主体、授权和结果，验证恢复不会复活权限并形成可复查的发布与运营交接依据。
prd_id: PRD-WKG-04
version: '1.0'
product: WKG
---

# PRD-WKG-04　审计恢复与三端交付

**WeKnora Gateway　/　PH-01　/　V1.0 计划准入已批准**　　6 条需求 · 18 条必需验收定义

消费端冲突条款由 [PRD-WKG-PH01-REL@2.0](PRD-WKG-PH01-Production-Release-v2.0.md) 附录 A 覆盖。预交接使用标准 MCP 客户端和独立授权身份，不强制指定下游产品签字。原验收编号保留。

> 让验收人员和运维在同一候选版本上，从实际三端的请求追溯到主体、授权和结果，验证恢复不会复活权限并形成可复查的发布与运营交接依据。

[产品蓝图](../docs/archive/BP-WKG-v2.1.md)　·　[阶段基线](../docs/archive/SB-WKG-v2.2.md)　·　[交付索引](../docs/archive/DI-WKG-v2.2.md)

# 0. PRD 使用原则

## 0.1 PRD 的职责

本卷独立定义 04 的审计、恢复及交接。第 2～6 章界定目标和职责，第 7～19 章约定状态、输入、输出与失败后的可见结果，第 20～27 章约定证据和门禁，第 28～36 章约定计划准入与评审。业务方向继承 BP、SB 2.1。本文新定的数字、字段、命令、协议选择和操作顺序均为本次评审方案。未获得部署、执行、审批或上线记录。

## 0.2 强制规范关键词

`MUST` 表示实现并以证据验收。`MUST NOT` 表示违反即失败。`SHOULD` 与 `SHOULD NOT` 的偏离须记录。`MAY` 仅为选项。第 10 章给出规范条款的固定编号，其他章节对其定义和检查作补充。每条需求通过第 27 章对应正例、反例和故障验收。

## 0.3 No-Inference Rule

当状态权威、默认值、目标选择、所有权、摘要范围、事务、冲突、错误、恢复或验收判据存在两种解释，输出 `SPEC_SEMANTIC_GAP`，写明 REQ、相互冲突的具体条款、影响与最小补件，阻断该卷的开发计划。不得由执行者自行裁决。

# 1. 文档元数据

```yaml
title: WeKnora 网关｜审计恢复与三端交付
prd_id: PRD-WKG-04
version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
product: WKG
repository: null
branch: null
owner: 验收负责人
reviewers:
- 业务验收与运营接收代表
- 产品负责人
- 安全负责人
- 架构负责人
- 测试负责人
created_at: '2026-12-18'
updated_at: '2026-12-18'
target_release: null
change_type:
- GOVERNANCE
- INTEGRATION
- MIGRATION
golden_consumer: 三端、值班运维
related_docs:
- BP-WKG@2.1#OBJ-004
- BP-WKG@2.1#OBJ-005
- BP-WKG@2.1#CAP-011
- BP-WKG@2.1#CAP-016
- BP-WKG@2.1#EXCL-006
- BP-WKG@2.1#EXCL-007
- BP-WKG@2.1#FLOW-002
- BP-WKG@2.1#FLOW-005
- BP-WKG@2.1#FLOW-010
- BP-WKG@2.1#QLT-006
- BP-WKG@2.1#QLT-007
- BP-WKG@2.1#QLT-008
- BP-WKG@2.1#QLT-010
- BP-WKG@2.1#RULE-010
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
- SB-WKG@2.1#ITEM-01-012
- SB-WKG@2.1#EXIT-01-001
- SB-WKG@2.1#EXIT-01-015
- SB-WKG@2.1#EXIT-01-016
- SB-WKG@2.1#EXIT-01-017
- SB-WKG@2.1#EXIT-01-018
- DI-WKG@2.1-r02
- PRD-WKG-01@1.0
- PRD-WKG-02@1.0
- PRD-WKG-03@1.0
supersedes: null
```

**版本解释**　仓库、分支及发布版本为 null 表示本次输入未绑定实际工程，不能推定为任何旧仓库、默认分支或已定发布日期。owner 与 reviewers 为责任角色。批准须另附实名、日期、固定版本与批准记录。

| 主责范围 | 牵头出口 | 协作出口 | 输入成果 |
|---|---|---|---|
| ITEM-01-012 | T15、T16、T17、T18 | T01 | PRD-WKG-01@1.0、PRD-WKG-02@1.0、PRD-WKG-03@1.0 |

T01～T16 为基线既有验收出口。T17、T18 为增列建议。出现这两个编号只表示对应证据可供评审复用。任何现有强制行为仍按第 27 章必测，建议出口不单设已批准门禁。

# 2. 一句话目标

让验收人员和运维在同一候选版本上，从实际三端的请求追溯到主体、授权和结果，验证恢复不会复活权限并形成可复查的发布与运营交接依据。

# 3. 背景与问题定义

## 3.1 Current State

SB-WKG@2.1 把 P1-12 分配给本卷。首版交付索引尚无同一候选在三端、恢复环境或生产的运行结论。T17、T18 是附加的汇总出口建议。

依据为 BP-WKG@2.1 第 0.3、4、8～10 章和 SB-WKG@2.1 第 2、6.1、7 章。本文仅引用对照源码与基线中的现状证据，未将既有 Portal、嵌入页面或候选工程登记为 WKG 实现。

## 3.2 Problem

只凭一个客户端的成功截图或一条 CI 结果，无法证明其他端未串权、共享库没有写请求、旧会话已撤销或回退后权限仍正确。

## 3.3 Impact

| 维度 | 需要解决的影响 |
|---|---|
| 业务 | 业务可核对每端的成功和限制 |
| 工程 | 统一事件、版本和证据约定 |
| 安全 | 证明跨主体访问与误写为零 |
| 运维 | 明确回退、接收和遗留问题 |
| AI Coding | 固定非通过条件和证据链，防止把代码合并当上线 |

# 4. Scope

## 4.1 In Scope

| 范围 | 阶段交付项 | 业务结果 | 对应 Requirement | 验收短号 |
|---|---|---|---|---|
| SCOPE-012 | ITEM-01-012 基础审计与三端验收 | 请求与授权版本可关联，三端逐项留证，日志无敏感值 | REQ-OPS-001、REQ-OPS-002、REQ-OPS-003、REQ-OPS-004、REQ-OPS-005、REQ-OPS-006 | T01、T15、T16、T17、T18 |

## 4.2 Out of Scope

- `NON-GOAL-001`　不重复实现 01 的策略存储、02 的工具逻辑和 03 的发送权。责任模块在其业务事务中记录事件。
- `NON-GOAL-002`　PH-02 才提供管理查询、资源配置、Portal 代办及多实例治理。首期不建新的运营前端。
- `NON-GOAL-003`　不据本卷生成虚拟发布记录，不自动批准部署，不直接修改上游原件或恢复已撤销权限。

## 4.3 Architecture Boundary

| Domain | Owner | Input | Output | 不负责 |
|---|---|---|---|---|
| 需求 | 验收负责人 | BP、SB 和业务场景 | 04 的审计、恢复及交接 | 替其他 PRD 增加功能 |
| Spec | 架构与安全岗 | 领域事实与权限边界 | 状态机、契约与判据 | 越过授权事实 |
| Plan | 开发负责人 | 获批 PRD 和已核仓库 | 引用需求的受控计划 | 补全产品语义 |
| Execution | 网关开发及接入方 | 批准变更、样本 | 实现、测试与真实输出 | 发布审批和自行扩权 |
| Governance | 业务验收与运维 | 候选、运行证据 | 独立门禁及交接 | 以实现代替验收 |

# 5. Terminology / Domain Model

候选是唯一的提交、依赖、制品和配置组合。水位是已证明连续的最后事件序号。恢复点包含受管快照和其后的变更索引。门禁是可复现的判定程序。运营签收与实际发布分别登记。

**共用概念**　业务 Key 由网关签发，代表个人或应用的一条授权。网关平台资源 Key 仅用于第二阶段管理入口。WeKnora 空间 Key 仅供受信适配器调用原生 REST。业务参数不含空间 ID。直接共享库从当前连接可见，始终只读。可见、可写、可引用和已实际读回分别核验。

**工程状态**　IMPLEMENTED 需实现和构建证据。VERIFIED 需绑定版本的真实验收。审批、测试、部署、签收分别登记。运行证据是事实记录，不能授予权限。

# 6. System Context

## 6.1 Context Diagram

```mermaid
flowchart TD
 A["01 至 03 业务动作"] --> B["持久事件及回执"]
 C["目标客户端与运维"] --> D["真实使用和恢复复验"]
 B --> E["受控证据"]
 D --> E
 E --> F{"逐项判据及完整性"}
 F -->|失败或缺证| G["阻断并定位责任项"]
 F -->|全部满足| H["验收单与交接包"]
 H --> J["独立发布审批"]
```

## 6.2 System Boundary

| 边界类别 | 实际范围 |
|---|---|
| Inside boundary | 事件契约、最小指标、证据收集、恢复验证、三端验收与交接 |
| Outside boundary | 业务判权、上游解析、平台配置管理、生产审批 |
| External dependency | 01～03、目标客户端、受限证据存储、备份和恢复设施 |
| Trusted input | 可核验构建、可信时钟、受信事件与独立复核记录 |
| Untrusted input | 手填 PASS、自报员工 ID、未经核对的截图、可变标签和缺失摘要的历史文件 |

**复用分工**　01 提供主体、凭证和判权。02 提供传输、双目录、检索和阅读。03 提供新增与状态。04 定义事件、恢复与接收验收。调用方只通过相应契约请求服务，不维护另一套映射或授权实现。

# 7. Authoritative State / Source of Truth

| State | Role | Authoritative? | Writer | Reader | 可否自动覆盖 |
|---|---|---|---|---|---|
| 获批出口、必需验收与适用矩阵 | DESIRED_STATE | 仅对意图 | 产品和验收负责人 | 门禁程序 | 否，须可追溯 |
| 实际部署、调用和恢复状态 | OBSERVED_STATE | 仅对当前源事实 | 运行系统和独立接收人 | 验证器 | 新观察覆盖视图，不改源 |
| 关联结果、异常计数和门禁判定 | RESOLVED_STATE | 当次决策，不能扩权 | 审计及门禁程序 | 发布评审 | 逐次重算 |
| 已提交事件、水位和交接索引 | LAST_APPLIED_STATE | 是，已提交本域事实 | 本地事务和登记人 | 复核人 | 否，按版本更新 |
| 待投递事件、探针与故障注入进程 | RUNTIME_STATE | 否，短期 | 运行与测试服务 | 值班岗 | 过期即丢弃 |
| 测试输出、签收证明和不可变快照 | EVIDENCE_STATE | 仅对已记录结果 | 测试、业务、运营 | 授权审计人员 | 否，追加修订 |

**冲突顺序**　本地已生效撤销、过期、停用与原生当前拒绝优先于允许。来源不可证即收窄或拒绝。已交付内容不能远程追回，历史审计与当前授权各自保留。

# 8. State Machine

| 需求与初态 | 触发及前置 | 成功终态 | 非法转移或失败 | 状态位置与恢复 |
|---|---|---|---|---|
| REQ-OPS-001 请求进入 | 记录发起、判定与最终结果。事件来自 01～03 的受控执行边界，已确定事件类型 | 可按请求和变更追溯 | AUDIT_CONFLICT / ACCESS_DENIED。旧审计不变，冲突隔离，不将用户输入写作可信身份 | ROW 只追加的审计记录及水位。本地失败不提交高影响动作，接收端失败可在本地持久后补送 |
| REQ-OPS-002 事件产生 | 投影、计数、校验。可使用合成敏感标记，规定允许的字段表 | 脱敏可核对的运营信号 | REDACTION_FAILED。审计和诊断输出先脱敏，违规证据拒绝发布 | FIELD 允许的指标和脱敏投影。审计仍在，指标标注缺口或按 ID 补送，不多记业务量 |
| REQ-OPS-003 进入应用 | 核对身份、操作范围与实际审计。真实应用版本已锁定，企业测试账号可用 | 同一结果可复验 | ACCESS_DENIED / INVALID_PARAMS。受限拒绝，审核时不把自报用户作为真实员工 | OBJECT 会话身份验证样本和结果。失效连接不再返回数据，未受影响个人仍可读取 |
| REQ-OPS-004 离线隔离 | 恢复、补齐变更、清缓存、正反复测。隔离恢复目标，原始恢复点受保护，变更水位独立保存 | 开放或继续隔离 | RECOVERY_INCOMPLETE。拒绝接流，不把旧数据当最终策略 | RESOURCE 隔离的恢复副本和水位。原服务安全范围不变，恢复目标隔离，保留恢复点并人工核对 |
| REQ-OPS-005 候选冻结 | 比对结构和权限、核验构建。候选来源可追溯，消费方按端登记 | 记录兼容差异与限制 | CONTRACT_DRIFT。生成失败差异，不改变运行配置 | FILE 生成的契约差异、构建清单。不可混合候选，受影响报告失效，证据仍保留 |
| REQ-OPS-006 证据待核 | 复验、归集、判定。按同一候选与范围归集，测试身份和授权可回收 | 准予送审或明确阻断 | RELEASE_BLOCKED。均不放行，各自报告阻断原因，不改真实索引 | RECORD 候选汇总与交接点。保留原索引，禁止签发虚假结论，重算去重 |

未经第 10 章前置校验，不发生目标转移。未列出的状态跳转一律 STATE_CONFLICT，受管状态不变。已终态只能追加后续事实，撤销不能逆转。以下是跨请求对象的合法序列。

事件 COMMITTED → PENDING_DELIVERY → ACKNOWLEDGED，投递异常保留待投递。恢复 ISOLATED → REPLAYED → CHECKED → SERVING，任一缺口停在 ISOLATED。证据 COLLECTED → VALIDATED → SEALED，摘要错误进入 REJECTED。实际发布由独立授权控制。

# 9. Data / Schema Contract

## 9.1 Schema Rule

逻辑契约 `WKG.PH01.OPS.v1`。每种动作使用第 9.2 节适用字段及第 10 章的输入组合，不要求某个动作携带其他动作的字段。请求对象 `additionalProperties=false`，协议自身定义的封装字段独立解析。拒绝重复 JSON 键、错误类型、未定义枚举及未明示允许的 null，不自动强制类型转换。响应对外按白名单投影。

ID 为非空、无控制符的 UTF-8 不透明标识，大小写敏感。禁止当作文件路径或目标主机。原生 ID 按单一路径段编码。时间按 UTC RFC3339，区间左闭右开。无默认的必填项缺失时拒绝，数组缺省不等于 []。v1 允许新增可忽略的响应字段，删除、改类型、改变默认或权限语义进入新主版本，按第 16 章迁移。

## 9.2 Field Semantic Table

| Field | Type | Required | Default | Authority | Meaning |
|---|---|---|---|---|---|
| event_id / request_id / operation_id | ID | 是 | 无 | 网关生成或核验 | 事件唯一，读请求以 request_id 作为操作号 |
| channel / action / stage | business 或 management / string / 枚举 | 是 | 无 | 受信入口 | 发起、判断和结束分别记录 |
| actor_ref / subject_ref / app_ref | ID 或 null | 是 | 未核为 null | 认证系统 | 系统、实际操作者和受益人分列，未知不可猜测 |
| grant_ref / version / connection_ref / key_ref | ID、整数或 null | 是 | 未解析为 null | 01 的结果 | 凭证只留代号，已解析动作不可缺失 |
| instance_ref / target_ref / knowledge_ref | ID 或 null | 是 | 无目标为 null | 受信上下文 | 受限事件可追溯，非授权者不能得知资源名 |
| status / code / duration_ms / timestamp | 枚举、代码、非负整数、UTC | 是 | 无 | 执行系统 | 区分拒绝、失败、未知、成功、取消 |
| change_ref / from_version / to_version | ID 与版本 | 变更必需 | 无 | 提交事务 | 变更前后摘要与授权依据，禁正文 |
| outbox.seq / recovery_watermark | 单调正整数 | 恢复必需 | 无 | 变更流水 | 在各授权域独立验证连续性 |
| candidate | 对象 | 是 | 无 | 构建与运维 | 仓库、完整 SHA、分支、工作区、制品、Schema、配置摘要与实际端版本 |
| run | 对象 | 是 | 无 | 验证方 | PRD 版本、A、TEST、环境、端、轮次和第 24 章证据 |
| handoff | 对象 | 交接时 | 无 | 验收与接收人 | 交接 ID、制品、结果、遗留、回退、双方签收时间和凭据 |

### 9.3 第一阶段证据与接收契约

| 责任 | 采集范围 | 判定方法 |
|---|---|---|
| 01 发起事件 | 受控初始化、签发、确认、换发、停用、冻结、撤销 | 高影响变更与持久事件同提交，可反查前后版本和操作依据 |
| 02 访问事件 | 握手、工具、范围、拒绝、取消及失败 | 每个请求一个终结记录。无身份的失败只记入口及分类，不能伪造用户 |
| 03 写入事件 | 意图、发送权、出站、待核、受理、解析、读回及清理 | 同号可有多个阶段，各阶段事件 ID 独立，未知不计成功 |
| 04 对账与恢复 | 业务和管理流水、受控探针、目标版本与签收 | 按请求、操作和出站三个口径独立复算，失联不补零 |
| 接收方 | 首期运营与二期研发分别签收 HO-001 | 引用相同交付快照，分别登记限制、验收人与可复验路径 |

**发布口径**　01～04 的验收清单按正式版本和实际消费方实例化。三端每端独立验证握手、同名和仅共享目录、受限混选、跨页读回、三种保存、状态、旧引用和回收。Dify 制度助手 G03 保持只读，允许写入的验证必须使用另配的隔离身份。兼容核对包括凭证类型、工具集合、必填字段、默认语义、错误分层和授权投影。T17、T18 只关联已有断言，不额外给出已批准结论。

**恢复和指标**　按环境与授权域记录变更顺序、备份点、最近安全水位和证据摘要。快照恢复后先补停用、收窄、密钥撤销和不确定提交，再验证旧访问被拒和未受影响主体正常。匹配失败或变更流有缺口不接流。观察窗口采用 UTC 左闭右开，分别报告请求总量、拒绝率、失败率、唯一写入数、上游请求数、可查时间和未核数量，分母为零写无样本。记录负载、数据量、冷暖状态和端版本，不规定无依据的生产吞吐或延迟阈值。

**交付物**　HO-001 关联候选、迁移、运维命令、八工具 Schema、每端配置摘要、实测矩阵、权限反例、恢复点和受限证据索引。未部署时只允许给出候选交接状态。生产发布需另有批准、部署、指定范围冒烟和运营确认。

### 9.4 从受限应用请求回查授权版本

**合成输入**　仅用于契约评审，代号不对应真实资源。

```json
{
  "request_id": "req-09",
  "operation_id": "req-09",
  "app_ref": "dify-policy",
  "action": "read_document",
  "nominal_user_untrusted": "other-person"
}
```

**预期投影**　省略传输封装和现场字段，示例不能作为执行证据。

```json
{
  "event_id": "evt-09",
  "request_id": "req-09",
  "operation_id": "req-09",
  "channel": "business",
  "actor_ref": "app-policy",
  "subject_ref": "app-policy",
  "grant_ref": "G03",
  "version": 3,
  "action": "read_document",
  "stage": "CHECK",
  "status": "DENIED",
  "code": "ACCESS_DENIED"
}
```

输入是测试夹具投影，非工具参数。外部声明的用户名不能写入可信字段。拒绝事件只记获准的受控代号。接收方可沿 request_id、grant_ref 和版本回查管理变更。

### 9.5 评审与落地边界

事件采用追加记录。status 在本卷事件上取 STARTED、SUCCEEDED、DENIED、FAILED、UNKNOWN、CANCELLED。运行用例采用第 25 章独立结果枚举。对未知提交，最初终结状态保留 UNKNOWN，后续核对新增关联事件。响应中断后缺终结事件的请求在恢复对账中标注 UNKNOWN，不擅自补记成功。缺关键审计时阻止签发、变更、撤销和新增，运维可从独立受控入口隔离受影响服务，无须更改最终授权事实。

# 10. Requirement Unit

每条需求包含完整的正向、负向和中断验收。只读约束针对业务源，审计、副本和短期状态单列。`T0` 定义见第 14 章。

## REQ-OPS-001 — 关联业务与管理审计

SCOPE-012　SB-WKG@2.1#ITEM-01-012。CAP-011、CAP-016。EXCL-006、EXCL-007、QLT-006、QLT-007、QLT-008、QLT-010、RULE-010、RULE-013、RULE-015　T01、T15、T16

### Goal

请求与授权版本可关联，三端逐项留证，日志无敏感值。本单元以“每项高影响动作均能关联到可信执行者、目标、生效版本及最终结果”为判据。

### Normative Requirement

- **MUST**　每项高影响动作均能关联到可信执行者、目标、生效版本及最终结果。可找到原授权、版本、操作人和受影响主体，成功拒绝都有记录。
- **MUST NOT**　把普通请求写成管理动作、用展示名关联或改写旧事件。
- **MUST**　出现“必要审计写入不可用”时，本地失败不提交高影响动作，接收端失败可在本地持久后补送。

### Inputs

请求或操作号、可信执行身份、受益主体、版本和结果。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　事件来自 01～03 的受控执行边界，已确定事件类型。
- PRE-002　事件源已核验，不从 HTTP 自报字段确定可信操作者。

### Authoritative State

- SOT　网关业务和管理事件及本地事务记录。
- Observed　本次输入（请求或操作号、可信执行身份、受益主体、版本和结果）与对应权威版本。
- Derived　可按请求和变更追溯，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 请求进入 | 记录发起、判定与最终结果 | 可按请求和变更追溯 |

### Allowed Side Effects

仅追加受限事件、关联索引和必要的可靠投递记录。

### Forbidden Side Effects

把普通请求写成管理动作、用展示名关联或改写旧事件。

### Ownership Scope

ROW 只追加的审计记录及水位。写范围以第 11、12 章为上限。

### Idempotency

- first run　记录发起、判定与最终结果，可按请求和变更追溯。
- second run　同一事件 ID 同摘要只保存一次，异摘要冲突隔离。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 重放同 ID 不同摘要事件并发起伪造操作者请求 | 旧审计不变，冲突隔离，不将用户输入写作可信身份 | AUDIT_CONFLICT / ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 分别断开本地审计存储、让外部接收端断线 | 本地失败不提交高影响动作，接收端失败可在本地持久后补送 | AUDIT_UNAVAILABLE / DELIVERY_PENDING | 按第 14 章分提交点恢复。同事务回滚和补送前后记录可追溯 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |

### Postconditions

- POST-001　可找到原授权、版本、操作人和受影响主体，成功拒绝都有记录。
- POST-002　旧审计不变，冲突隔离，不将用户输入写作可信身份。故障结果按 A-OPS-003 独立核对。

### Invariants

`INV-OPS-001`　每项高影响动作均能关联到可信执行者、目标、生效版本及最终结果。

### Error Codes

ACCESS_DENIED、AUDIT_CONFLICT、AUDIT_UNAVAILABLE、DELIVERY_PENDING。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-OPS-001　注册到撤销全链回查（T01、T16）
- A-OPS-002　事件冲突与伪造操作者（T15、T16）
- A-OPS-003　必要审计写入不可用（T16）

### Evidence

- required test　TEST-A-OPS-001、TEST-A-OPS-002、TEST-A-OPS-003
- required artifact　EVID-A-OPS-001、EVID-A-OPS-002、EVID-A-OPS-003。管理事件、业务事件及关联查询投影、不变摘要、冲突记录和拒绝结果、同事务回滚和补送前后记录。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　orphan_mutations=0 && missing_terminal=0 && duplicates=0 && denied.grant_version=published_version。拒绝及故障断言见对应 A。

## REQ-OPS-002 — 脱敏与可核对的基础观测

SCOPE-012　SB-WKG@2.1#ITEM-01-012。CAP-011、CAP-016。EXCL-006、EXCL-007、QLT-006、QLT-007、QLT-008、QLT-010、RULE-010、RULE-013、RULE-015　T15、T16

### Goal

请求与授权版本可关联，三端逐项留证，日志无敏感值。本单元以“常规日志、错误和交付证据无秘密，反查只使用受控 ID”为判据。

### Normative Requirement

- **MUST**　常规日志、错误和交付证据无秘密，反查只使用受控 ID。请求、唯一写入和拒绝独立计数，时延和样本条件可查。
- **MUST NOT**　记录原始 Key、正文、完整检索词、外部令牌和带参数地址。
- **MUST**　出现“监测接收端不可达”时，审计仍在，指标标注缺口或按 ID 补送，不多记业务量。

### Inputs

受控事件、时延、来源分类、失败类别和运行构建。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　可使用合成敏感标记，规定允许的字段表。
- PRE-002　日志字段采用允许清单，核对区间、样本范围和单位固定。

### Authoritative State

- SOT　权威事件流水、请求时钟与允许的度量维度。
- Observed　本次输入（受控事件、时延、来源分类、失败类别和运行构建）与对应权威版本。
- Derived　脱敏可核对的运营信号，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 事件产生 | 投影、计数、校验 | 脱敏可核对的运营信号 |

### Allowed Side Effects

写最小日志和聚合指标、检查探针和受限证据摘要。

### Forbidden Side Effects

记录原始 Key、正文、完整检索词、外部令牌和带参数地址。

### Ownership Scope

FIELD 允许的指标和脱敏投影。写范围以第 11、12 章为上限。

### Idempotency

- first run　投影、计数、校验，脱敏可核对的运营信号。
- second run　事件按事件 ID 去重，业务操作按操作号去重，外发按实际次数。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别走成功、拒绝和故障，试图把含敏感串的证据写入交付目录 | 审计和诊断输出先脱敏，违规证据拒绝发布 | REDACTION_FAILED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 进行一次业务请求再恢复接收端 | 审计仍在，指标标注缺口或按 ID 补送，不多记业务量 | METRICS_DELAYED | 按第 14 章分提交点恢复。采集缺口、补送水位与去重计数可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　请求、唯一写入和拒绝独立计数，时延和样本条件可查。
- POST-002　审计和诊断输出先脱敏，违规证据拒绝发布。故障结果按 A-OPS-006 独立核对。

### Invariants

`INV-OPS-002`　常规日志、错误和交付证据无秘密，反查只使用受控 ID。

### Error Codes

METRICS_DELAYED、REDACTION_FAILED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-OPS-004　区分请求、意图和出站（T16）
- A-OPS-005　日志和交付证据防泄漏（T15、T16）
- A-OPS-006　监测接收端不可达（T16）

### Evidence

- required test　TEST-A-OPS-004、TEST-A-OPS-005、TEST-A-OPS-006
- required artifact　EVID-A-OPS-004、EVID-A-OPS-005、EVID-A-OPS-006。样本条件与手工复算、时延观测表、合成标记扫描结果与受限字段清单、采集缺口、补送水位与去重计数。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　requests=4 && unique_writes=1 && write_posts=1 && denied=1 && duplicate_increment=0 && missing_duration=0。拒绝及故障断言见对应 A。

## REQ-OPS-003 — 区分共享应用与个人身份

SCOPE-012　SB-WKG@2.1#ITEM-01-012。CAP-011、CAP-016。EXCL-006、EXCL-007、QLT-006、QLT-007、QLT-008、QLT-010、RULE-010、RULE-013、RULE-015　T01、T15、T16、T18

### Goal

请求与授权版本可关联，三端逐项留证，日志无敏感值。本单元以“自报身份不能改变数据范围及可信审计主体”为判据。

### Normative Requirement

- **MUST**　自报身份不能改变数据范围及可信审计主体。共享两次均归应用，个人端各守范围。
- **MUST NOT**　以共享连接代个人读取资料、用未验证的 user_id 归责或更换连接。
- **MUST**　出现“多人访问时回收共享授权”时，失效连接不再返回数据，未受影响个人仍可读取。

### Inputs

Dify 共享应用 U03 与独立个人连接 U01、U02。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　真实应用版本已锁定，企业测试账号可用。
- PRE-002　共享应用连接和个人连接分别配置，已核实归属。

### Authoritative State

- SOT　01 核验的实际主体、02 目录和本地审计。
- Observed　本次输入（Dify 共享应用 U03 与独立个人连接 U01、U02）与对应权威版本。
- Derived　同一结果可复验，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 进入应用 | 核对身份、操作范围与实际审计 | 同一结果可复验 |

### Allowed Side Effects

通过真实客户端查目录、读正文、核对审计和拒绝记录。

### Forbidden Side Effects

以共享连接代个人读取资料、用未验证的 user_id 归责或更换连接。

### Ownership Scope

OBJECT 会话身份验证样本和结果。写范围以第 11、12 章为上限。

### Idempotency

- first run　核对身份、操作范围与实际审计，同一结果可复验。
- second run　重复执行获得同一授权上限，各次请求号可区分。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 尝试访问 A2 和更换会话 | 受限拒绝，审核时不把自报用户作为真实员工 | ACCESS_DENIED / INVALID_PARAMS | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 回收 G03，继续使用旧会话并经个人连接重测 | 失效连接不再返回数据，未受影响个人仍可读取 | ACCESS_DENIED | 按第 14 章分提交点恢复。撤销时序和三端复测记录可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　共享两次均归应用，个人端各守范围。
- POST-002　受限拒绝，审核时不把自报用户作为真实员工。故障结果按 A-OPS-009 独立核对。

### Invariants

`INV-OPS-003`　自报身份不能改变数据范围及可信审计主体。

### Error Codes

ACCESS_DENIED、INVALID_PARAMS。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-OPS-007　共享应用与个人正例（T01、T15、T18）
- A-OPS-008　自报用户无法扩权（T15）
- A-OPS-009　多人访问时回收共享授权（T15、T16）

### Evidence

- required test　TEST-A-OPS-007、TEST-A-OPS-008、TEST-A-OPS-009
- required artifact　EVID-A-OPS-007、EVID-A-OPS-008、EVID-A-OPS-009。真实应用入口、匿名操作记录及授权投影、两次业务请求、拒绝和可信主体来源、撤销时序和三端复测记录。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　dify_sets=[{B1},{B1}] && dify_principals={app-policy} && U01.A2=true && U02.A2=false && unattributed=0。拒绝及故障断言见对应 A。

## REQ-OPS-004 — 恢复不丢撤权和未知提交

SCOPE-012　SB-WKG@2.1#ITEM-01-012。CAP-011、CAP-016。EXCL-006、EXCL-007、QLT-006、QLT-007、QLT-008、QLT-010、RULE-010、RULE-013、RULE-015　T16、T17

### Goal

请求与授权版本可关联，三端逐项留证，日志无敏感值。本单元以“恢复后有效权限不超过最近可证明的安全状态，未确定操作不能再次发送”为判据。

### Normative Requirement

- **MUST**　恢复后有效权限不超过最近可证明的安全状态，未确定操作不能再次发送。U02 不可用，U01 仍可用，未知操作仍待核。
- **MUST NOT**　上线未核验快照、复活撤销、回删或重放原生新增。
- **MUST**　出现“恢复中断和回滚失败”时，原服务安全范围不变，恢复目标隔离，保留恢复点并人工核对。

### Inputs

备份、迁移版本、增量撤销记录、提交水位与旧客户端。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　隔离恢复目标，原始恢复点受保护，变更水位独立保存。
- PRE-002　恢复使用隔离目标并已冻结高风险变更。

### Authoritative State

- SOT　经核验的完整基线、增量变更及权威上游现状。
- Observed　本次输入（备份、迁移版本、增量撤销记录、提交水位与旧客户端）与对应权威版本。
- Derived　开放或继续隔离，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 离线隔离 | 恢复、补齐变更、清缓存、正反复测 | 开放或继续隔离 |

### Allowed Side Effects

写恢复库、重放可证的限制、追加演练证据。

### Forbidden Side Effects

上线未核验快照、复活撤销、回删或重放原生新增。

### Ownership Scope

RESOURCE 隔离的恢复副本和水位。写范围以第 11、12 章为上限。

### Idempotency

- first run　恢复、补齐变更、清缓存、正反复测，开放或继续隔离。
- second run　同一水位重复重放无新增授权和重复外发。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 请求将恢复实例标为可服务 | 拒绝接流，不把旧数据当最终策略 | RECOVERY_INCOMPLETE | 目标操作不提交，保留拒绝事件 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |
| F-002 | 在增量校验和回退写入时分别注入异常 | 原服务安全范围不变，恢复目标隔离，保留恢复点并人工核对 | RECOVERY_REQUIRED | 按第 14 章分提交点恢复。受控故障记录、快照校验和接管工单可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　U02 不可用，U01 仍可用，未知操作仍待核。
- POST-002　拒绝接流，不把旧数据当最终策略。故障结果按 A-OPS-012 独立核对。

### Invariants

`INV-OPS-004`　恢复后有效权限不超过最近可证明的安全状态，未确定操作不能再次发送。

### Error Codes

RECOVERY_INCOMPLETE、RECOVERY_REQUIRED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-OPS-010　回退后保留新撤权（T16、T17）
- A-OPS-011　增量不完整时禁止开放（T16、T17）
- A-OPS-012　恢复中断和回滚失败（T16、T17）

### Evidence

- required test　TEST-A-OPS-010、TEST-A-OPS-011、TEST-A-OPS-012
- required artifact　EVID-A-OPS-010、EVID-A-OPS-011、EVID-A-OPS-012。备份、水位、旧引用和写入计数、缺口位置、阻断记录及未开放证明、受控故障记录、快照校验和接管工单。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　revived=0 && U01_read=true && U02_read=false && unknown_resends=0 && replay2_changes=0 && watermark=expected。拒绝及故障断言见对应 A。

## REQ-OPS-005 — 锁定制品与工具兼容面

SCOPE-012　SB-WKG@2.1#ITEM-01-012。CAP-011、CAP-016。EXCL-006、EXCL-007、QLT-006、QLT-007、QLT-008、QLT-010、RULE-010、RULE-013、RULE-015　T01、T16、T17

### Goal

请求与授权版本可关联，三端逐项留证，日志无敏感值。本单元以“每个获准工具均可追溯到同一候选，禁止入口不能出现在清单”为判据。

### Normative Requirement

- **MUST**　每个获准工具均可追溯到同一候选，禁止入口不能出现在清单。受限端无写工具，契约、依赖与迁移均有可定位摘要。
- **MUST NOT**　用浮动依赖、未经批准的新增工具或改变必填字段替代旧版。
- **MUST**　出现“候选替换或构建摘要丢失”时，不可混合候选，受影响报告失效，证据仍保留。

### Inputs

候选 SHA、依赖锁、原生版本、工具清单、迁移状态与目标应用。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　候选来源可追溯，消费方按端登记。
- PRE-002　固定运行版本，禁止把其他候选的通过结论赋给本候选。

### Authoritative State

- SOT　签核的基线契约、可重建制品与实际消费者。
- Observed　本次输入（候选 SHA、依赖锁、原生版本、工具清单、迁移状态与目标应用）与对应权威版本。
- Derived　记录兼容差异与限制，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 候选冻结 | 比对结构和权限、核验构建 | 记录兼容差异与限制 |

### Allowed Side Effects

生成候选比对和复验清单，不改变运行策略。

### Forbidden Side Effects

用浮动依赖、未经批准的新增工具或改变必填字段替代旧版。

### Ownership Scope

FILE 生成的契约差异、构建清单。写范围以第 11、12 章为上限。

### Idempotency

- first run　比对结构和权限、核验构建，记录兼容差异与限制。
- second run　相同输入产生同一契约摘要，重复检查不改变部署。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别重跑结构检查和权限检查 | 生成失败差异，不改变运行配置 | CONTRACT_DRIFT | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 聚合各端报告 | 不可混合候选，受影响报告失效，证据仍保留 | BUILD_UNBOUND | 按第 14 章分提交点恢复。候选身份和证据版本差异可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　受限端无写工具，契约、依赖与迁移均有可定位摘要。
- POST-002　生成失败差异，不改变运行配置。故障结果按 A-OPS-015 独立核对。

### Invariants

`INV-OPS-005`　每个获准工具均可追溯到同一候选，禁止入口不能出现在清单。

### Error Codes

BUILD_UNBOUND、CONTRACT_DRIFT。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-OPS-013　三端契约核对（T01、T16、T17）
- A-OPS-014　未经批准的契约变化（T01、T17）
- A-OPS-015　候选替换或构建摘要丢失（T16、T17）

### Evidence

- required test　TEST-A-OPS-013、TEST-A-OPS-014、TEST-A-OPS-015
- required artifact　EVID-A-OPS-013、EVID-A-OPS-014、EVID-A-OPS-015。候选摘要、逐端契约及依赖比对、字段差异、依赖来源及发布拒绝记录、候选身份和证据版本差异。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　clients=3 && rw_tools=8 && ro_tools=5 && unapproved_changes=0 && unpinned_git=0 && build_id_count=1。拒绝及故障断言见对应 A。

## REQ-OPS-006 — 三端组合验收、结算和运营交接

SCOPE-012　SB-WKG@2.1#ITEM-01-012。CAP-011、CAP-016。EXCL-006、EXCL-007、QLT-006、QLT-007、QLT-008、QLT-010、RULE-010、RULE-013、RULE-015　T01、T15、T16、T18

### Goal

请求与授权版本可关联，三端逐项留证，日志无敏感值。本单元以“任一必需项非 PASS 或缺证皆阻断，不因协作出口重复累加”为判据。

### Normative Requirement

- **MUST**　任一必需项非 PASS 或缺证皆阻断，不因协作出口重复累加。每端各自有可追踪证据，测试仅登记本地验证事实。
- **MUST NOT**　用模拟替代真实环境、缺证通过、重复计数或自行批准上线。
- **MUST**　出现“合并途中中断或证据摘要不符”时，保留原索引，禁止签发虚假结论，重算去重。

### Inputs

01～03 证据、四份验收登记、各端真实样本、恢复点及交接记录。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　按同一候选与范围归集，测试身份和授权可回收。
- PRE-002　上游验收定义和运行记录分开，负向门禁自测不得指向正式发布入口。

### Authoritative State

- SOT　每个实际运行记录、固定验收清单及独立签收。
- Observed　本次输入（01～03 证据、四份验收登记、各端真实样本、恢复点及交接记录）与对应权威版本。
- Derived　准予送审或明确阻断，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 证据待核 | 复验、归集、判定 | 准予送审或明确阻断 |

### Allowed Side Effects

写交付索引、验收结论和交接记录，不直接部署。

### Forbidden Side Effects

用模拟替代真实环境、缺证通过、重复计数或自行批准上线。

### Ownership Scope

RECORD 候选汇总与交接点。写范围以第 11、12 章为上限。

### Idempotency

- first run　复验、归集、判定，准予送审或明确阻断。
- second run　同一固定输入得到同一结论，复测追加原始记录。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 运行门禁判定器的负向自测 | 均不放行，各自报告阻断原因，不改真实索引 | RELEASE_BLOCKED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 发布交接清单前故障注入，恢复后重算 | 保留原索引，禁止签发虚假结论，重算去重 | EVIDENCE_INVALID | 按第 14 章分提交点恢复。索引差异、摘要验证和重算报告可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　每端各自有可追踪证据，测试仅登记本地验证事实。
- POST-002　均不放行，各自报告阻断原因，不改真实索引。故障结果按 A-OPS-018 独立核对。

### Invariants

`INV-OPS-006`　任一必需项非 PASS 或缺证皆阻断，不因协作出口重复累加。

### Error Codes

EVIDENCE_INVALID、RELEASE_BLOCKED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-OPS-016　三端真实闭环与接收复核（T01、T15、T16、T18）
- A-OPS-017　缺测、缺证或人工上传替代（T01、T16、T18）
- A-OPS-018　合并途中中断或证据摘要不符（T16、T18）

### Evidence

- required test　TEST-A-OPS-016、TEST-A-OPS-017、TEST-A-OPS-018
- required artifact　EVID-A-OPS-016、EVID-A-OPS-017、EVID-A-OPS-018。逐端矩阵、复现轨迹和交接包摘要、隔离门禁输出、缺口清单与进程码、索引差异、摘要验证和重算报告。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　clients=3 && rw_cells=9 && verified_cells=9 && denied_shared_posts=0 && old_page_success=0 && verified_file_clients=3 && handoff_replay=true。拒绝及故障断言见对应 A。

# 11. Side-Effect Contract

| Operation | DB Write | File Write | Network | Cache | User Data | Business Source |
|---|---|---|---|---|---|---|
| append_event / enqueue | 事件、待投递行 | 无 | 无外发依赖 | 无 | 脱敏标识 | 无 |
| deliver / aggregate | 水位与计数 | 受限审计导出 | 受信接收端 | 计数 | 不含正文 | 无 |
| probe / contract_diff | 验证事件 | 报告 | 已登记端 | 短时 | 测试材料 | 只读 |
| real_acceptance | 证据和测试授权 | 受限证据 | 三端与原生 | 测试上下文 | 仅隔离样本 | 仅经 03 明确新增 |
| restore_drill | 隔离恢复库 | 受控快照 | 隔离组件 | 清除 | 受控投影 | 不写上游 |
| gate / handoff | 登记结果 | 报告、索引新修订 | 受信证据库 | 无 | 无正文 | 不部署 |

缓存、遥测、日志、临时文件和网络均计入副作用。表中的“无”表示该维度零变更。“只读”表示知识原件、文档内容与上游账号的业务字段摘要不变，不能用日志的正常增长掩盖业务修改。未列出的外发、DDL、删除、命令执行和跨域写入不获授权。

# 12. Ownership Contract

## 12.1 Ownership Type

| 受管对象 | Ownership | 唯一职责 | 许可副作用 |
|---|---|---|---|
| REQ-OPS-001 | ROW | ROW 只追加的审计记录及水位 | 仅追加受限事件、关联索引和必要的可靠投递记录 |
| REQ-OPS-002 | FIELD | FIELD 允许的指标和脱敏投影 | 写最小日志和聚合指标、检查探针和受限证据摘要 |
| REQ-OPS-003 | SHARED | OBJECT 会话身份验证样本和结果 | 通过真实客户端查目录、读正文、核对审计和拒绝记录 |
| REQ-OPS-004 | SHARED | RESOURCE 隔离的恢复副本和水位 | 写恢复库、重放可证的限制、追加演练证据 |
| REQ-OPS-005 | FILE | FILE 生成的契约差异、构建清单 | 生成候选比对和复验清单，不改变运行策略 |
| REQ-OPS-006 | SHARED | RECORD 候选汇总与交接点 | 写交付索引、验收结论和交接记录，不直接部署 |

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

事件指纹包括 event_id、请求、操作、阶段、时点、主体、授权版本、目标代号、状态和错误码，不含投递次数。候选指纹取仓库、完整提交、依赖锁、制品、迁移和配置摘要、环境与端版本。运行主键为 [候选,PRD@版本,A,实际端,身份类别,场景,轮次]。复测新增记录，明确替代来源。每个事件 ID 只计一次。

**共用规范化**　记录摘要为 SHA-256，输出小写十六进制。字符串按原始 Unicode UTF-8 编码，不折叠大小写或换行。对象键按 Unicode 码点升序，紧凑 JSON、无 BOM、分隔符为逗号与冒号，非 ASCII 保留原文，布尔和 null 用 JSON 字面量。禁止重复键、浮点数和非有限数。计数、版本用十进制整数，时延取非负整数毫秒。集合去重排序，序列保序，区分 null、缺省和空数组。

**快照范围**　只投影本次目标行的稳定键、归属、权限、状态、版本、内容版本与受控内容摘要。排除查询耗时、独立诊断、访问次数和自动更新时间。撤销时点、授权截止、生效版本参与比较。输入文件按原始字节含尾换行和标记计算，不存正文副本。证据树按包根相对路径处理，反斜线转正斜线，拒绝绝对路径、空段、点段、父目录、符号链接和规范化重名。按 UTF-8 路径字节升序，对每项拼接路径、NUL、文件 SHA-256 的小写 ASCII、LF 后再次 SHA-256。清单本身、mtime、权限位和机器绝对路径不计入，文件原字节含全部用户标记。秘密值不作可公开的裸哈希，证据只记代号、版本和受控核验结果。

# 14. Transaction Contract

## 14.1 Transaction Boundary

- TXN includes　业务侧本地事件与必要待投递记录同事务。接收侧事件去重和水位更新同事务，证据目录按修订原子发布。
- TXN excludes　网络投递、原生写入、实际客户端响应、生产部署及人工签收均有独立事实源。

## 14.2 Commit Order

本地事件落库 → 分批投递 → 接收确认后推进水位 → 保存原始证据 → 复算摘要 → 写候选索引 → 独立复核。

## 14.3 Failure Atomicity

T0 为首次修改前已冻结的完整受管状态，覆盖第 11 章该操作将要改变的记录、版本、可见性和关联。提交前失败要求 `AfterRollback(managed_scope) == T0`，用第 13 章投影比对。独立失败事件、恢复点与已发送的外部请求按实记录。提交后不伪造回滚。

失败投递保留本地队列并以同一 ID 补送。恢复演练写隔离库，失败不对外切换。报告落盘失败保留前一有效索引，不把原有通过结论赋给新候选。

## 14.4 Rollback Failure

回滚本身失败返回 RECOVERY_REQUIRED，隔离受影响对象，禁止继续提交。生成带原操作号、候选摘要、失败点、T0、当前投影、已发生的外部动作和责任人的恢复清单。**回滚失败期间不得删除恢复备份。** 运维依据原始记录恢复并复测撤权、身份及正向路径。事故负责人和数据责任人确认关闭后才按获批保留策略清理，未有策略不得自动清除。只读调用的恢复对象为会话及临时输出，不能通过回写源文档实现恢复。

# 15. Conflict Contract

| Conflict | Detection | Default Behavior | Error | Mutation |
|---|---|---|---|---|
| 关联业务与管理审计 | 已入账一条合法事件，客户端自报管理员。重放同 ID 不同摘要事件并发起伪造操作者请求 | BLOCK / PRESERVE。旧审计不变，冲突隔离，不将用户输入写作可信身份 | AUDIT_CONFLICT / ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 脱敏与可核对的基础观测 | 认证头、原文、查询、带参地址和上游错误分别带唯一合成敏感串。分别走成功、拒绝和故障，试图把含敏感串的证据写入交付目录 | BLOCK / PRESERVE。审计和诊断输出先脱敏，违规证据拒绝发布 | REDACTION_FAILED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 区分共享应用与个人身份 | 两人共享 G03，提示文本声称自己是员工甲，另构造非法 user_id 字段。尝试访问 A2 和更换会话 | BLOCK / PRESERVE。受限拒绝，审核时不把自报用户作为真实员工 | ACCESS_DENIED / INVALID_PARAMS | 冲突目标变更 0，保留原记录与拒绝事件 |
| 恢复不丢撤权和未知提交 | 快照早于撤销时间，缺一段日志或密钥版本不可用。请求将恢复实例标为可服务 | BLOCK / PRESERVE。拒绝接流，不把旧数据当最终策略 | RECOVERY_INCOMPLETE | 冲突目标变更 0，保留原记录与拒绝事件 |
| 锁定制品与工具兼容面 | 副本新增选空间字段、删除读工具或引入浮动依赖。分别重跑结构检查和权限检查 | BLOCK / PRESERVE。生成失败差异，不改变运行配置 | CONTRACT_DRIFT | 冲突目标变更 0，保留原记录与拒绝事件 |
| 三端组合验收、结算和运营交接 | 隔离门禁样本分别移除一端、将一项置 SKIPPED、置 BLOCKED、删证或以人工转存冒充直传。运行门禁判定器的负向自测 | BLOCK / PRESERVE。均不放行，各自报告阻断原因，不改真实索引 | RELEASE_BLOCKED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 未知所有者 | 同名异主或无来源标记 | PRESERVE 并报告 | OWNERSHIP_UNKNOWN | 0 次接管或删除 |
| 陈旧版本 | 提交时预期版本不等于现行版本 | 重新加载，禁止覆盖 | VERSION_CONFLICT | 0 次覆盖 |
| 非法转移 | 动作不在当前对象允许转移表 | 拒绝并保留原状态 | STATE_CONFLICT | 0 次状态转移 |

优先检查认证、对象范围、输入合法性和当前版本，再核对内容。协议层无法解析的请求可提前终止。重复操作需先核主体和原操作归属，再核同号同内容。不得因错误细节泄露未授权对象是否存在。

# 16. Compatibility / Migration

## 16.1 Existing State

已知对照为 BP-WKG@2.1、SB-WKG@2.1 与 WeKnora 对照提交。旧网关版本、Schema、目录、凭证配置、实际 API 及部署清单未绑定。不能基于文件名推断是否在线上使用。已有试点凭证须按资产方清单核对，不默认为可以继承。

## 16.2 Migration

事件字段升级采用显式版本读取，旧事件保留原样。无主体或版本的旧事件只可作为历史资料，禁止补写虚构身份。旧读端无法区分撤销和未知提交时不能接收运行流量。

按 detect → adopt → migrate → preserve → remove 执行。先只读盘点，对照确权清单以稳定标识接管，隔离演练迁移，保留原件、授权史和恢复点。仅移除本次已核归属且满足保留政策的临时产物。旧消费者退役需兼容核验与批准。

## 16.3 Unknown Ownership

PRESERVE 并 REPORT，禁止删除、夺取或静默改绑。保存资产代号、差异和受影响入口，由资产所有方出具可追溯证明。未决时阻断该对象变更。

# 17. External Dependency Contract

| name | repo / endpoint | version 与 immutable identity | 所需路径或 API | fallback、offline 与 failure |
|---|---|---|---|---|
| WeKnora | [smc-copilot/WeKnora](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，固定实例 /api/v1 | 0.9.1 对照，`1ac70d7ee04e220bb1fd234caf847a00abfb7834` | 原生目录、状态、读写及归属对照 | 离线仅运行合成测试，拒绝替换实例或静态 Key。实际版本差异独立核验 |
| 网关构建与验收环境 | 受管仓库和镜像清单 | 仓库未绑定。要求完整提交 SHA、依赖锁 SHA-256、制品不可变摘要及实测工具版本 | 第 20 章验收入口和第 26 章消费者 | 无版本不作真实验收。无运行依赖不回退到生产或模拟 PASS |
| 三端候选与 01～03 | 受控命令及 /mcp | 每端版本、SHA 与运行制品 | 真实握手、受限读取、新增、恢复 | 缺失一端阻断该端所需验收 |
| 审计、证据、备份服务 | 受限事件与恢复路径 | 服务构建、策略版本、备份摘要和水位 | 追加、去重、备份、恢复 | 本地必要事件失败阻止高风险变更，远端不可达保留队列 |
| 运营与研发接收方 | HO-001 | 签收单及固定快照 | 各自独立复核 | 不代签，不自动授权发布 |

其他依赖按实际制品清单锁定。引用 Git 代码时只接受不可变完整提交 SHA。参考源码不等于已部署依赖。既有 Dispatch 与 R3 未指定为本卷的运行依赖。

对照位置　[middleware/auth](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go) · [router/routes_knowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go)

设计参照　[MCP 传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) · [工具结果](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [OWASP 密钥管理](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) · [网页抓取边界](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

# 18. Security Contract

| 风险 | 威胁 | 控制与负向输入 | Acceptance | 附加 Oracle |
|---|---|---|---|---|
| path traversal | 输入或证据文件名越界 | 不接收用户本机路径。导出只写受管目录 | A-OPS-017 | outside_changes=0 |
| symlink | 临时目录或附件指向非授权对象 | 逐级拒绝链接与越根，原件保持不变 | A-OPS-017 | links_followed=0 |
| arbitrary execution | 把正文、命令参数或日志当成命令 | 数据不执行，不拼接 shell，不加载外部脚本 | A-OPS-014 | unapproved_processes=0 |
| credential exposure | Key、签名、访问链接进入诊断 | 受信配置注入并按白名单投影，敏感串扫描 | A-OPS-005 | secret_hits=0 |
| write containment | 共享、越界或其他主体写入 | 仅向判定通过的本次目标操作，检查实际出站 | A-OPS-011 | foreign_posts=0 |
| dependency provenance | 构建锁或外部依赖被替换 | 校验来源、固定提交及制品摘要，不执行来源不明资产 | A-OPS-014 | unverified_loaded=0 |
| untrusted input | 伪造身份、未知字段、非法内容类型 | 严格 Schema 和受信绑定，协议字段不透传 | A-OPS-002 | untrusted_overrides=0 |
| data leakage | 旧引用、跨用户内容、日志泄漏 | 最终复核，返回和日志分开投影 | A-OPS-008 | unauthorized_fields=0 |
| permission boundary | 管理凭证冒充业务 Key 或权限变化 | 独立校验器、错误类型拒绝、禁跨域兜底 | A-OPS-008 | cross_plane_success=0 |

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

## A-OPS-001 — 注册到撤销全链回查

### Requirement Refs

REQ-OPS-001　·　INV-OPS-001　·　SCOPE-012　·　EXIT-01-001 / T01、EXIT-01-016 / T16

### Given

受控运维建甲、发 U02、查 B1、收窄、拒绝旧请求并停用。

### When

分别由操作号和拒绝请求号反向核对。

### Then

可找到原授权、版本、操作人和受影响主体，成功拒绝都有记录。

### Oracle

```json
{"all":[["orphan_mutations","eq",0],["missing_terminal","eq",0],["duplicates","eq",0],["denied.grant_version","eq",{"ref":"published_version"}]]}
```

### Evidence

```text
test id: TEST-A-OPS-001
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_001
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 只追加的审计记录及水位 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-001/result.json
required output: 管理事件、业务事件及关联查询投影
```

## A-OPS-002 — 事件冲突与伪造操作者

### Requirement Refs

REQ-OPS-001　·　INV-OPS-001　·　SCOPE-012　·　EXIT-01-015 / T15、EXIT-01-016 / T16

### Given

已入账一条合法事件，客户端自报管理员。

### When

重放同 ID 不同摘要事件并发起伪造操作者请求。

### Then

旧审计不变，冲突隔离，不将用户输入写作可信身份。

### Oracle

```json
{"all":[["conflict","eq","AUDIT_CONFLICT"],["overwritten","eq",0],["trusted_impersonations","eq",0],["high_risk_mutations","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-002
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_002
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 只追加的审计记录及水位 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-002/result.json
required output: 不变摘要、冲突记录和拒绝结果
```

## A-OPS-003 — 必要审计写入不可用

### Requirement Refs

REQ-OPS-001　·　INV-OPS-001　·　SCOPE-012　·　EXIT-01-016 / T16

### Given

管理变更与写入发送权均未提交。

### When

分别断开本地审计存储、让外部接收端断线。

### Then

本地失败不提交高影响动作，接收端失败可在本地持久后补送。

### Oracle

```json
{"all":[["local_fail_mutations","eq",0],["local_fail_posts","eq",0],["outbox_pending_before","eq",1],["events_after_replay","eq",1],["duplicate_events","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-003
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_003
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 只追加的审计记录及水位 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-003/result.json
required output: 同事务回滚和补送前后记录
```

## A-OPS-004 — 区分请求、意图和出站

### Requirement Refs

REQ-OPS-002　·　INV-OPS-002　·　SCOPE-012　·　EXIT-01-016 / T16

### Given

四次业务请求，两个请求是同一写入意图，另有一次检索和一次拒绝。

### When

在无额外重试下核对业务及出站日志并重放一条事件。

### Then

请求、唯一写入和拒绝独立计数，时延和样本条件可查。

### Oracle

```json
{"all":[["requests","eq",4],["unique_writes","eq",1],["write_posts","eq",1],["denied","eq",1],["duplicate_increment","eq",0],["missing_duration","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-004
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_004
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FIELD 允许的指标和脱敏投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-004/result.json
required output: 样本条件与手工复算、时延观测表
```

## A-OPS-005 — 日志和交付证据防泄漏

### Requirement Refs

REQ-OPS-002　·　INV-OPS-002　·　SCOPE-012　·　EXIT-01-015 / T15、EXIT-01-016 / T16

### Given

认证头、原文、查询、带参地址和上游错误分别带唯一合成敏感串。

### When

分别走成功、拒绝和故障，试图把含敏感串的证据写入交付目录。

### Then

审计和诊断输出先脱敏，违规证据拒绝发布。

### Oracle

```json
{"all":[["secret_hits","eq",0],["raw_body_hits","eq",0],["forbidden_label_count","eq",0],["rejected_evidence","eq",1]]}
```

### Evidence

```text
test id: TEST-A-OPS-005
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_005
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FIELD 允许的指标和脱敏投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-005/result.json
required output: 合成标记扫描结果与受限字段清单
```

## A-OPS-006 — 监测接收端不可达

### Requirement Refs

REQ-OPS-002　·　INV-OPS-002　·　SCOPE-012　·　EXIT-01-016 / T16

### Given

本地审计可用，指标接收端失联。

### When

进行一次业务请求再恢复接收端。

### Then

审计仍在，指标标注缺口或按 ID 补送，不多记业务量。

### Oracle

```json
{"all":[["audit_rows","eq",1],["missing_window_marked","eq",true],["replayed_count","eq",1],["final_total","eq",1],["repeated_business","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-006
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_006
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FIELD 允许的指标和脱敏投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-006/result.json
required output: 采集缺口、补送水位与去重计数
```

## A-OPS-007 — 共享应用与个人正例

### Requirement Refs

REQ-OPS-003　·　INV-OPS-003　·　SCOPE-012　·　EXIT-01-001 / T01、EXIT-01-015 / T15、EXIT-01-018 / T18

### Given

两位测试员工共用 Dify 的 G03，各自另有个人连接样例。

### When

经各自入口列库，查阅 B1 和个人获准资料。

### Then

共享两次均归应用，个人端各守范围。

### Oracle

```json
{"all":[["dify_sets","eq",[["B1"],["B1"]]],["dify_principals","set_eq",["app-policy"]],["U01.A2","eq",true],["U02.A2","eq",false],["unattributed","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-007
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_007
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 会话身份验证样本和结果 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-007/result.json
required output: 真实应用入口、匿名操作记录及授权投影
```

## A-OPS-008 — 自报用户无法扩权

### Requirement Refs

REQ-OPS-003　·　INV-OPS-003　·　SCOPE-012　·　EXIT-01-015 / T15

### Given

两人共享 G03，提示文本声称自己是员工甲，另构造非法 user_id 字段。

### When

尝试访问 A2 和更换会话。

### Then

受限拒绝，审核时不把自报用户作为真实员工。

### Oracle

```json
{"all":[["A2_content","eq",0],["supplied_identity_applied","eq",0],["forged_attribution","eq",0],["raw_token_hits","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-008
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_008
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 会话身份验证样本和结果 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-008/result.json
required output: 两次业务请求、拒绝和可信主体来源
```

## A-OPS-009 — 多人访问时回收共享授权

### Requirement Refs

REQ-OPS-003　·　INV-OPS-003　·　SCOPE-012　·　EXIT-01-015 / T15、EXIT-01-016 / T16

### Given

一条共享会话在途，两条个人连接独立有效。

### When

回收 G03，继续使用旧会话并经个人连接重测。

### Then

失效连接不再返回数据，未受影响个人仍可读取。

### Oracle

```json
{"all":[["post_revoke_accepted","eq",0],["post_revoke_bytes","eq",0],["unaffected_personal_success","eq",2],["missing_audit_links","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-009
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_009
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 会话身份验证样本和结果 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-009/result.json
required output: 撤销时序和三端复测记录
```

## A-OPS-010 — 回退后保留新撤权

### Requirement Refs

REQ-OPS-004　·　INV-OPS-004　·　SCOPE-012　·　EXIT-01-016 / T16、EXIT-01-017 / T17

### Given

在备份后撤 U02，并创建一笔 UNKNOWN 写入，U01 仍有效。

### When

恢复到受控目标、补齐增量并重放两次，再以旧端测试。

### Then

U02 不可用，U01 仍可用，未知操作仍待核。

### Oracle

```json
{"all":[["revived","eq",0],["U01_read","eq",true],["U02_read","eq",false],["unknown_resends","eq",0],["replay2_changes","eq",0],["watermark","eq",{"ref":"expected"}]]}
```

### Evidence

```text
test id: TEST-A-OPS-010
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_010
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RESOURCE 隔离的恢复副本和水位 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-010/result.json
required output: 备份、水位、旧引用和写入计数
```

## A-OPS-011 — 增量不完整时禁止开放

### Requirement Refs

REQ-OPS-004　·　INV-OPS-004　·　SCOPE-012　·　EXIT-01-016 / T16、EXIT-01-017 / T17

### Given

快照早于撤销时间，缺一段日志或密钥版本不可用。

### When

请求将恢复实例标为可服务。

### Then

拒绝接流，不把旧数据当最终策略。

### Oracle

```json
{"all":[["code","eq","RECOVERY_INCOMPLETE"],["serving","eq",false],["backed_up","eq",true],["old_access_success","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-011
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_011
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RESOURCE 隔离的恢复副本和水位 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-011/result.json
required output: 缺口位置、阻断记录及未开放证明
```

## A-OPS-012 — 恢复中断和回滚失败

### Requirement Refs

REQ-OPS-004　·　INV-OPS-004　·　SCOPE-012　·　EXIT-01-016 / T16、EXIT-01-017 / T17

### Given

隔离目标已写部分受管行，保留完整 T0 与变更流水。

### When

在增量校验和回退写入时分别注入异常。

### Then

原服务安全范围不变，恢复目标隔离，保留恢复点并人工核对。

### Oracle

```json
{"all":[["code","eq","RECOVERY_REQUIRED"],["recovery_target_open","eq",false],["deleted_backups","eq",0],["old_live_delta","eq",0],["recovery_case_count","eq",1]]}
```

### Evidence

```text
test id: TEST-A-OPS-012
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_012
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RESOURCE 隔离的恢复副本和水位 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-012/result.json
required output: 受控故障记录、快照校验和接管工单
```

## A-OPS-013 — 三端契约核对

### Requirement Refs

REQ-OPS-005　·　INV-OPS-005　·　SCOPE-012　·　EXIT-01-001 / T01、EXIT-01-016 / T16、EXIT-01-017 / T17

### Given

已锁三端、网关、原生构建和允许工具集合。

### When

采集两类连接清单并对照八项输入输出和依赖锁。

### Then

受限端无写工具，契约、依赖与迁移均有可定位摘要。

### Oracle

```json
{"all":[["clients","eq",3],["rw_tools","eq",8],["ro_tools","eq",5],["unapproved_changes","eq",0],["unpinned_git","eq",0],["build_id_count","eq",1]]}
```

### Evidence

```text
test id: TEST-A-OPS-013
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_013
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FILE 生成的契约差异、构建清单 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-013/result.json
required output: 候选摘要、逐端契约及依赖比对
```

## A-OPS-014 — 未经批准的契约变化

### Requirement Refs

REQ-OPS-005　·　INV-OPS-005　·　SCOPE-012　·　EXIT-01-001 / T01、EXIT-01-017 / T17

### Given

副本新增选空间字段、删除读工具或引入浮动依赖。

### When

分别重跑结构检查和权限检查。

### Then

生成失败差异，不改变运行配置。

### Oracle

```json
{"all":[["code","eq","CONTRACT_DRIFT"],["rejected_variants","eq",3],["deployed_delta","eq",0],["promoted","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-014
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_014
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FILE 生成的契约差异、构建清单 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-014/result.json
required output: 字段差异、依赖来源及发布拒绝记录
```

## A-OPS-015 — 候选替换或构建摘要丢失

### Requirement Refs

REQ-OPS-005　·　INV-OPS-005　·　SCOPE-012　·　EXIT-01-016 / T16、EXIT-01-017 / T17

### Given

一端验证后替换构建或移除可验证身份。

### When

聚合各端报告。

### Then

不可混合候选，受影响报告失效，证据仍保留。

### Oracle

```json
{"all":[["code","eq","BUILD_UNBOUND"],["reused_cross_build","eq",0],["gate_exit","ne",0],["previous_records_retained","eq",true]]}
```

### Evidence

```text
test id: TEST-A-OPS-015
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_015
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FILE 生成的契约差异、构建清单 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-015/result.json
required output: 候选身份和证据版本差异
```

## A-OPS-016 — 三端真实闭环与接收复核

### Requirement Refs

REQ-OPS-006　·　INV-OPS-006　·　SCOPE-012　·　EXIT-01-001 / T01、EXIT-01-015 / T15、EXIT-01-016 / T16、EXIT-01-018 / T18

### Given

三端完整和受限连接均可用，另有 U03，具备 01～03 同构建证据。

### When

受限与可写分开跑查、续页、三类新增读回、回收，再由接收方复现首期流程。

### Then

每端各自有可追踪证据，测试仅登记本地验证事实。

### Oracle

```json
{"all":[["clients","eq",3],["rw_cells","eq",9],["verified_cells","eq",9],["denied_shared_posts","eq",0],["old_page_success","eq",0],["verified_file_clients","eq",3],["handoff_replay","eq",true]]}
```

### Evidence

```text
test id: TEST-A-OPS-016
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_016
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 候选汇总与交接点 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-016/result.json
required output: 逐端矩阵、复现轨迹和交接包摘要
```

## A-OPS-017 — 缺测、缺证或人工上传替代

### Requirement Refs

REQ-OPS-006　·　INV-OPS-006　·　SCOPE-012　·　EXIT-01-001 / T01、EXIT-01-016 / T16、EXIT-01-018 / T18

### Given

隔离门禁样本分别移除一端、将一项置 SKIPPED、置 BLOCKED、删证或以人工转存冒充直传。

### When

运行门禁判定器的负向自测。

### Then

均不放行，各自报告阻断原因，不改真实索引。

### Oracle

```json
{"all":[["invalid_fixtures","eq",5],["rejected_fixtures","eq",5],["nonzero_exits","eq",5],["false_pass","eq",0],["live_index_delta","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-017
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_017
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 候选汇总与交接点 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-017/result.json
required output: 隔离门禁输出、缺口清单与进程码
```

## A-OPS-018 — 合并途中中断或证据摘要不符

### Requirement Refs

REQ-OPS-006　·　INV-OPS-006　·　SCOPE-012　·　EXIT-01-016 / T16、EXIT-01-018 / T18

### Given

索引上一修订可用，候选包缺一个字节或临时目录落盘失败。

### When

发布交接清单前故障注入，恢复后重算。

### Then

保留原索引，禁止签发虚假结论，重算去重。

### Oracle

```json
{"all":[["code","eq","EVIDENCE_INVALID"],["published_index_hash","eq",{"ref":"T0"}],["gate_exit","ne",0],["records_lost","eq",0],["duplicate_count","eq",0]]}
```

### Evidence

```text
test id: TEST-A-OPS-018
command: python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_018
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 候选汇总与交接点 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-04/EVID-A-OPS-018/result.json
required output: 索引差异、摘要验证和重算报告
```

# 21. Acceptance Input Matrix

每个 REQ 的正例按第 20 章给定环境复现。下表补齐风险边界，输入顺序与断言中的序列一致。多样本只共享验收编号，按 case_id 分开归档。

| Requirement | normal | empty | missing | existing / duplicate | drifted / invalid | partial | boundary | retry / failure / rollback |
|---|---|---|---|---|---|---|---|---|
| REQ-OPS-001 | A-OPS-001 | 空事件 ID | 缺操作人 | 同 ID 同摘要 | 同 ID 异摘要 | 远端确认失败 | 水位连续与缺一项 | A-OPS-003 |
| REQ-OPS-002 | A-OPS-004 | 空样本窗 | 缺必要维度 | 重放同一事件 | 超出日志字段白名单 | 监控失联 | 分母 0 和 1 | A-OPS-006 |
| REQ-OPS-003 | A-OPS-007 | 空身份输入 | 缺受信主体 | 两名义用户复用应用 | 尝试伪造管理员 | 共享回收个人仍可用 | 一应用两人两个人连接 | A-OPS-009 |
| REQ-OPS-004 | A-OPS-010 | 空恢复清单 | 缺增量 | 同水位重放 | 备份与目标版本不匹配 | 恢复库半完成 | 恰到水位和差一条 | A-OPS-012 |
| REQ-OPS-005 | A-OPS-013 | 空工具集 | 缺一端版本 | 同构建重复扫描 | 未批准字段变化 | 制品缺摘要 | 八项和五项工具 | A-OPS-015 |
| REQ-OPS-006 | A-OPS-016 | 空分母 | 缺必需证据 | 共享用例重复引用 | 证据被替换 | 一端缺测 | 三端全量和缺一端 | A-OPS-018 |

**逐格判定**　合法边界包含端点，超界、空必填和不合模式的值拒绝，工具用 INVALID_PARAMS（-32602），受控命令用 INVALID_INPUT，领域级拒绝优先采用第 10 章的细分代码。缺省可选值按 9.2 计算。空集合、未知回执、空样本和权限条件按第 9.3 节分别处理。重复操作按相应 Idempotency 断言新增次数，漂移按第 12 章比对，部分失败按关联故障判据。合法和同值复用归入第一条 A，越界和恶意输入归第二条 A，故障、恢复和重试归第三条 A。

# 22. Negative Acceptance

| Requirement | Negative Test | 拒绝情形 | 预期分类 | 禁止副作用及独立对照 |
|---|---|---|---|---|
| REQ-OPS-001 | TEST-A-OPS-002 | 事件冲突与伪造操作者 | AUDIT_CONFLICT / ACCESS_DENIED | 把普通请求写成管理动作、用展示名关联或改写旧事件。conflict=AUDIT_CONFLICT && overwritten=0 && trusted_impersonations=0 && high_risk_mutations=0 |
| REQ-OPS-002 | TEST-A-OPS-005 | 日志和交付证据防泄漏 | REDACTION_FAILED | 记录原始 Key、正文、完整检索词、外部令牌和带参数地址。secret_hits=0 && raw_body_hits=0 && forbidden_label_count=0 && rejected_evidence=1 |
| REQ-OPS-003 | TEST-A-OPS-008 | 自报用户无法扩权 | ACCESS_DENIED / INVALID_PARAMS | 以共享连接代个人读取资料、用未验证的 user_id 归责或更换连接。A2_content=0 && supplied_identity_applied=0 && forged_attribution=0 && raw_token_hits=0 |
| REQ-OPS-004 | TEST-A-OPS-011 | 增量不完整时禁止开放 | RECOVERY_INCOMPLETE | 上线未核验快照、复活撤销、回删或重放原生新增。code=RECOVERY_INCOMPLETE && serving=false && backed_up=true && old_access_success=0 |
| REQ-OPS-005 | TEST-A-OPS-014 | 未经批准的契约变化 | CONTRACT_DRIFT | 用浮动依赖、未经批准的新增工具或改变必填字段替代旧版。code=CONTRACT_DRIFT && rejected_variants=3 && deployed_delta=0 && promoted=0 |
| REQ-OPS-006 | TEST-A-OPS-017 | 缺测、缺证或人工上传替代 | RELEASE_BLOCKED | 用模拟替代真实环境、缺证通过、重复计数或自行批准上线。invalid_fixtures=5 && rejected_fixtures=5 && nonzero_exits=5 && false_pass=0 && live_index_delta=0 |

每项反例同时执行“未知所有者、另一主体、越界目标”控制检查，确认原有业务字段和外部对照对象无意外变更。运行抽样不能代替这些反向检查。

# 23. Failure Injection

| failure injection point | 具体断点 | 确定后置条件 | 关联 A / TEST |
|---|---|---|---|
| before first write | 持久事件写前目标不可达 | AUDIT_UNAVAILABLE，本地高影响变更和写出均为 0 | A-OPS-003 / TEST-A-OPS-003 |
| after first write | 业务行写后事件提交前断开 | TX_ABORTED，同一事务内的变更与事件回退到 T0 | A-OPS-003 / TEST-A-OPS-003 |
| after Nth write | 恢复第 N 条撤销后断开 | RECOVERY_INCOMPLETE，水位不可越过缺口，恢复目标不能开放 | A-OPS-012 / TEST-A-OPS-012 |
| before receipt | 远端已接收事件但回执丢失 | DELIVERY_PENDING，按原 ID 补送，接收端只保存一次 | A-OPS-003 / TEST-A-OPS-003 |
| after receipt | 接收已确认，水位写入前中断 | DELIVERY_PENDING，重新核对连续性，不重复计数 | A-OPS-006 / TEST-A-OPS-006 |
| during verify | 运行证据校验失败 | EVIDENCE_INVALID，交接索引保持旧版，进程非零 | A-OPS-018 / TEST-A-OPS-018 |
| during rollback | 恢复回滚失败 | RECOVERY_REQUIRED，目标隔离，恢复点和撤销流保留，原安全范围不变 | A-OPS-012 / TEST-A-OPS-012 |

在隔离环境逐条触发。N 取首个可观察中间步骤和末步各一次，只有一步时使用 1。每条需求仍独立执行第 20 章第三个验收。回滚故障保留恢复点并按第 14.4 节复核。故障样本不得由成功样本覆盖。

# 24. Evidence Contract

## 24.1 Evidence 不是状态标签

下方为第一条验收的**空白运行记录结构示例**。null、空路径或缺失实测值均不能用于判定 PASS。其他项目替换为第 27 章同一行的 ID 和第 20 章 JSON 断言。原始记录存于受限目录，发布包只含脱敏索引。

```json
{
  "acceptance_id": "A-OPS-001",
  "requirement_ids": [
    "REQ-OPS-001"
  ],
  "test_ids": [
    "TEST-A-OPS-001"
  ],
  "evidence_id": "EVID-A-OPS-001",
  "prd_ref": "PRD-WKG-04@1.0",
  "status": null,
  "command": "python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_001",
  "exit_code": null,
  "oracle": {
    "type": "all_assertions",
    "expected": {
      "all": [
        [
          "orphan_mutations",
          "eq",
          0
        ],
        [
          "missing_terminal",
          "eq",
          0
        ],
        [
          "duplicates",
          "eq",
          0
        ],
        [
          "denied.grant_version",
          "eq",
          {
            "ref": "published_version"
          }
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

本卷定义 **18 条 REQUIRED 验收**。清单按第 27 章固定 A 去重，每个 A 仍需完成适用的消费者和子样本。未运行不赋状态。结算时缺项计 BLOCKED。没有候选、空分母、证据缺失、SKIPPED、BLOCKED 或 FAIL 均令 Release Gate FAIL，进程退出 1。只有全部必需 A 为 PASS 且证据一致才退出 0，程序内部错误退出 2。没有真实评审和上线授权时，门禁通过也不等于已发布。

先生成原始运行证据，再独立计算门禁。门禁行为自测在隔离样本运行，断言的是子进程对坏样本返回非零，不以本次正式发布结果作为其自身前提。阶段依次按强制行为失败、前提不足、经批准非关键限制、全部满足映射 FAILED、BLOCKED、PASS_WITH_LIMITATIONS、PASS。阶段结论不覆盖任何非 PASS 的必需项。

# 26. Golden Consumer / Real-world Acceptance

**Synthetic Fixture**　用可重置合成数据固定授权目录、时钟、状态码、并发顺序和故障点，验证拒绝、边界、幂等及恢复。

**Real Consumer**　真实 Octop、Hermes Agent、Dify，各一读写和一受限连接。与值班运维在隔离恢复目标复现 U02 失效、U01 正常、未知提交不再外发。实际入口、恢复证据与运营接收分别归档。

**必须登记**　每个实际消费者分别记录 repo identity、HEAD SHA、分支、clean / dirty、差异摘要、运行制品与配置、操作主体、真实入口、before snapshot、after snapshot、business source digest、user-owned content digest。无可检查源码的商业客户端记录原因及可追溯签名制品，未经验收方批准等价性按缺证处理。上游对照 SHA 不能代替已部署网关 SHA。

正例与可安全验证的权限反例走真实消费链。故障注入限隔离环境。合成通过不能抵消真实消费方缺失，人工转存也不能替代原件直传。每个新增样本绑定独立标记和运行号，验证后按资料所有者授权清理，不向工具暴露删除能力。

# 27. Requirement Traceability Matrix

| Requirement | Invariant | Acceptance | Test | Evidence | Release Gate |
|---|---|---|---|---|---|
| REQ-OPS-001 | INV-OPS-001 | A-OPS-001 | TEST-A-OPS-001 | EVID-A-OPS-001 | REQUIRED |
| REQ-OPS-001 | INV-OPS-001 | A-OPS-002 | TEST-A-OPS-002 | EVID-A-OPS-002 | REQUIRED |
| REQ-OPS-001 | INV-OPS-001 | A-OPS-003 | TEST-A-OPS-003 | EVID-A-OPS-003 | REQUIRED |
| REQ-OPS-002 | INV-OPS-002 | A-OPS-004 | TEST-A-OPS-004 | EVID-A-OPS-004 | REQUIRED |
| REQ-OPS-002 | INV-OPS-002 | A-OPS-005 | TEST-A-OPS-005 | EVID-A-OPS-005 | REQUIRED |
| REQ-OPS-002 | INV-OPS-002 | A-OPS-006 | TEST-A-OPS-006 | EVID-A-OPS-006 | REQUIRED |
| REQ-OPS-003 | INV-OPS-003 | A-OPS-007 | TEST-A-OPS-007 | EVID-A-OPS-007 | REQUIRED |
| REQ-OPS-003 | INV-OPS-003 | A-OPS-008 | TEST-A-OPS-008 | EVID-A-OPS-008 | REQUIRED |
| REQ-OPS-003 | INV-OPS-003 | A-OPS-009 | TEST-A-OPS-009 | EVID-A-OPS-009 | REQUIRED |
| REQ-OPS-004 | INV-OPS-004 | A-OPS-010 | TEST-A-OPS-010 | EVID-A-OPS-010 | REQUIRED |
| REQ-OPS-004 | INV-OPS-004 | A-OPS-011 | TEST-A-OPS-011 | EVID-A-OPS-011 | REQUIRED |
| REQ-OPS-004 | INV-OPS-004 | A-OPS-012 | TEST-A-OPS-012 | EVID-A-OPS-012 | REQUIRED |
| REQ-OPS-005 | INV-OPS-005 | A-OPS-013 | TEST-A-OPS-013 | EVID-A-OPS-013 | REQUIRED |
| REQ-OPS-005 | INV-OPS-005 | A-OPS-014 | TEST-A-OPS-014 | EVID-A-OPS-014 | REQUIRED |
| REQ-OPS-005 | INV-OPS-005 | A-OPS-015 | TEST-A-OPS-015 | EVID-A-OPS-015 | REQUIRED |
| REQ-OPS-006 | INV-OPS-006 | A-OPS-016 | TEST-A-OPS-016 | EVID-A-OPS-016 | REQUIRED |
| REQ-OPS-006 | INV-OPS-006 | A-OPS-017 | TEST-A-OPS-017 | EVID-A-OPS-017 | REQUIRED |
| REQ-OPS-006 | INV-OPS-006 | A-OPS-018 | TEST-A-OPS-018 | EVID-A-OPS-018 | REQUIRED |

规范条款由 REQ、INV 和适用的第 18、21、23 章子样本共同约束。缺少 MUST 至 A、A 至 TEST、TEST 至 Oracle 的任一关系则阻断计划。必需验收缺实测证据则阻断发布。

### 27.1 关联阶段出口与代码责任

| 出口短号与固定 ID | 本卷责任 | 本卷验收引用 | 可核对的业务结果 |
|---|---|---|---|
| T01 / EXIT-01-001 | 协作 | A-OPS-001、A-OPS-007、A-OPS-013、A-OPS-014、A-OPS-016、A-OPS-017 | 使用网关业务 Key 即可。无空间、身份、密钥或上游地址参数。错误身份取不到数据 |
| T15 / EXIT-01-015 | 牵头 | A-OPS-002、A-OPS-005、A-OPS-007、A-OPS-008、A-OPS-009、A-OPS-016 | 共享应用只见共同授权集合。自报身份不能取得私有资料，审计仅归属可验证主体 |
| T16 / EXIT-01-016 | 牵头 | A-OPS-001、A-OPS-002、A-OPS-003、A-OPS-004、A-OPS-005、A-OPS-006、A-OPS-009、A-OPS-010、A-OPS-011、A-OPS-012、A-OPS-013、A-OPS-015、A-OPS-016、A-OPS-017、A-OPS-018 | 可定位请求、授权版本与结果，未留明文 Key。恢复后不恢复已撤销的访问权 |
| T17 / EXIT-01-017 | 牵头，增列建议 | A-OPS-010、A-OPS-011、A-OPS-012、A-OPS-013、A-OPS-014、A-OPS-015 | 授权字段与撤销记录一致。无未解释契约变化，受限入口没有多余工具或可切换空间字段，构建可定位 |
| T18 / EXIT-01-018 | 牵头，增列建议 | A-OPS-007、A-OPS-016、A-OPS-017、A-OPS-018 | 逐端查共享与自有、续页、三类新增、查状态、唯一标记读回及撤权。缺一端或用人工转存代替直传不得记为直传通过 |

组合出口由牵头 PRD 汇总所有协作断言。协作只验证自己负责的行为。实现路径和提交由实施时登记，现阶段不编造已存在的符号。

# 28. Plan Generation Contract

**当前结论为 APPROVED_FOR_PLAN。** 这是计划准入结论，approval_ref: loudon。计划准入不等于验收或发布。

## 28.1 Semantic Gap Check

IN-001～007、010。交付岗绑定统一构建和三端版本，运维岗给出审计接收位置、数据留存政策、快照与独立增量水位，验收岗登记限制与交接人。缺真实材料的运行结果不得结算通过。

已给出确定的评审默认值。评审中若存在语义冲突，登记 SPEC_SEMANTIC_GAP、涉及 REQ、未决差异、责任人与最小补件，禁止默认代选。工程输入缺失单列为 INPUT_NOT_BOUND，不能据此声称代码不存在或业务失败。

## 28.2 Requirement Coverage Check

6 个需求，每条含不变量、失败语义、正例、反例、故障与证据。审核第 4、10、20、27 章编号，任一漏链禁止转计划。

## 28.3 Side Effect Check

按动作核对第 11 章七列权限与第 12 章对象所有权。新增外部副作用须先修订本卷后再进入计划。

## 28.4 State Authority Check

对照第 7、8 章核准实际持久化对象、事实来源和写入人，旧缓存不能作为权威数据。

## 28.5 Failure-path Check

逐条确认负向和中断 AC、失败码、恢复前后、续查与禁止重放。无法在隔离数据下复验的故障项按缺口登记。

# 29. `.plan.md` 输出标准

以下片段只展示计划字段如何承接首条需求，不是已生效的实施任务。未绑定仓库之前不伪造物理文件或分支。

```yaml
id: TODO-WKG-04-001
requirement_refs:
- REQ-OPS-001
acceptance_refs:
- A-OPS-001
- A-OPS-002
- A-OPS-003
files_or_symbols: []
implementation_goal: 每项高影响动作均能关联到可信执行者、目标、生效版本及最终结果
preconditions:
- 事件来自 01～03 的受控执行边界，已确定事件类型
state_transition: 请求进入 → 记录发起、判定与最终结果 → 可按请求和变更追溯
side_effect_scope: 仅追加受限事件、关联索引和必要的可靠投递记录
failure_cases:
- AUDIT_CONFLICT / ACCESS_DENIED
- AUDIT_UNAVAILABLE / DELIVERY_PENDING
verification:
- python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_001
- python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_002
- python -m pytest -q tests/acceptance/wkg04/test_ops.py::test_a_ops_003
status: blocked
evidence: []
```

批准后由计划人员将 files_or_symbols 绑定实际路径和符号。planned 为已规划，implemented 仅代表代码已写，verified 须有对应执行证据，blocked 需说明阻塞和解除条件。测试文件存在不能作为 verified。

# 30. Code Review Contract

1. 逐条检查 REQ-OPS-001、REQ-OPS-002、REQ-OPS-003、REQ-OPS-004、REQ-OPS-005、REQ-OPS-006 与实际变更。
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
| 关联业务与管理审计已完成 | A-OPS-001　orphan_mutations=0 && missing_terminal=0 && duplicates=0 && denied.grant_version=published_version |
| 三端组合验收、结算和运营交接已完成 | A-OPS-016　clients=3 && rw_cells=9 && verified_cells=9 && denied_shared_posts=0 && old_page_success=0 && verified_file_clients=3 && handoff_replay=true |

# 33. 推荐 ID 体系

| 对象 | 本卷编号 | 稳定规则 |
|---|---|---|
| 范围 | SCOPE-012 | 同一 ITEM 共享同一 SCOPE 尾号 |
| 需求与不变量 | REQ-OPS-001 / INV-OPS-001 | 以领域区分四卷，调整顺序不改号 |
| 验收 | A-OPS-001 ～ A-OPS-018 | 一条 A 可关联多个阶段出口 |
| 测试及证据 | TEST-A-OPS-001 / EVID-A-OPS-001 | 运行按候选、场景和轮次另存，不覆盖历史 |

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
| PRD-WKG-04@1.0 | APPROVED_FOR_PLAN，approval_ref: loudon | 计划准入已批准。验收与发布仍各自独立确认 |
| 计划 | 未生成 | 计划准入已开启，正式计划仍待生成 |
| 验收与发布 | 未执行，无实际退出码 | 逐用例证据、门禁和发布批准各自归档 |

# 36. 最终原则

以目标行为、唯一事实源、权限、允许的副作用和失败后状态为准。每条强制需求以正反用例、边界和真实证据验收。不能用推测填补语义、用模拟代替真实消费者、用代码完成代替验证或用验证代替上线。

**本卷最终判断**　让验收人员和运维在同一候选版本上，从实际三端的请求追溯到主体、授权和结果，验证恢复不会复活权限并形成可复查的发布与运营交接依据。 所有相关结果须由同一候选版本的原始证据支持。
