---
title: WeKnora 网关｜三端连接、发现与知识阅读
subtitle: 工程级需求 PRD · 第一阶段
template_version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
goal: 让 Octop、Hermes Agent 与 Dify 在已获网关业务 Key 的条件下，通过同一 MCP 入口发现自有与直接共享知识库，取得可追溯的检索和分页原文，同时确保每次读取都服从当前权限。
prd_id: PRD-WKG-02
version: '1.0'
product: WKG
---

# PRD-WKG-02　三端连接、发现与知识阅读

**WeKnora Gateway　/　PH-01　/　V1.0 计划准入已批准**　　6 条需求 · 18 条必需验收定义

消费端冲突条款由 [PRD-WKG-PH01-REL@2.0](PRD-WKG-PH01-Production-Release-v2.0.md) 附录 A 覆盖：验收使用标准 MCP 客户端，不强制指定下游产品。原验收编号保留。

> 让标准 MCP 客户端在已获网关业务 Key 的条件下，通过同一 MCP 入口发现自有与直接共享知识库，取得可追溯的检索和分页原文，同时确保每次读取都服从当前权限。

[产品蓝图](../docs/archive/BP-WKG-v2.1.md)　·　[阶段基线](../docs/archive/SB-WKG-v2.2.md)　·　[交付索引](../docs/archive/DI-WKG-v2.2.md)

# 0. PRD 使用原则

## 0.1 PRD 的职责

本卷独立定义 02 的认证、检索、分页和正文。第 2～6 章界定目标和职责，第 7～19 章约定状态、输入、输出与失败后的可见结果，第 20～27 章约定证据和门禁，第 28～36 章约定计划准入与评审。业务方向继承 BP、SB 2.1。本文新定的数字、字段、命令、协议选择和操作顺序均为本次评审方案。未获得部署、执行、审批或上线记录。

## 0.2 强制规范关键词

`MUST` 表示实现并以证据验收。`MUST NOT` 表示违反即失败。`SHOULD` 与 `SHOULD NOT` 的偏离须记录。`MAY` 仅为选项。第 10 章给出规范条款的固定编号，其他章节对其定义和检查作补充。每条需求通过第 27 章对应正例、反例和故障验收。

## 0.3 No-Inference Rule

当状态权威、默认值、目标选择、所有权、摘要范围、事务、冲突、错误、恢复或验收判据存在两种解释，输出 `SPEC_SEMANTIC_GAP`，写明 REQ、相互冲突的具体条款、影响与最小补件，阻断该卷的开发计划。不得由执行者自行裁决。

# 1. 文档元数据

```yaml
title: WeKnora 网关｜三端连接、发现与知识阅读
prd_id: PRD-WKG-02
version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
product: WKG
repository: null
branch: null
owner: 检索负责人
reviewers:
- 三端应用代表
- 产品负责人
- 安全负责人
- 架构负责人
- 测试负责人
created_at: '2026-12-18'
updated_at: '2026-12-18'
target_release: null
change_type:
- NEW_FEATURE
- INTEGRATION
golden_consumer: 三端个人与应用连接
related_docs:
- BP-WKG@2.1#OBJ-001
- BP-WKG@2.1#OBJ-002
- BP-WKG@2.1#CAP-005
- BP-WKG@2.1#CAP-006
- BP-WKG@2.1#CAP-007
- BP-WKG@2.1#CAP-008
- BP-WKG@2.1#EXCL-002
- BP-WKG@2.1#EXCL-003
- BP-WKG@2.1#EXCL-004
- BP-WKG@2.1#FLOW-002
- BP-WKG@2.1#FLOW-003
- BP-WKG@2.1#FLOW-004
- BP-WKG@2.1#QLT-001
- BP-WKG@2.1#QLT-002
- BP-WKG@2.1#QLT-005
- BP-WKG@2.1#RULE-001
- BP-WKG@2.1#RULE-004
- BP-WKG@2.1#RULE-005
- BP-WKG@2.1#RULE-006
- BP-WKG@2.1#RULE-010
- BP-WKG@2.1#RULE-014
- BP-WKG@2.1#RULE-016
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
- SB-WKG@2.1#ITEM-01-006
- SB-WKG@2.1#ITEM-01-007
- SB-WKG@2.1#ITEM-01-008
- SB-WKG@2.1#ITEM-01-009
- SB-WKG@2.1#EXIT-01-001
- SB-WKG@2.1#EXIT-01-002
- SB-WKG@2.1#EXIT-01-003
- SB-WKG@2.1#EXIT-01-004
- SB-WKG@2.1#EXIT-01-005
- SB-WKG@2.1#EXIT-01-006
- SB-WKG@2.1#EXIT-01-007
- SB-WKG@2.1#EXIT-01-012
- SB-WKG@2.1#EXIT-01-013
- SB-WKG@2.1#EXIT-01-017
- SB-WKG@2.1#EXIT-01-018
- DI-WKG@2.1-r02
- PRD-WKG-01@1.0
supersedes: null
```

**版本解释**　仓库、分支及发布版本为 null 表示本次输入未绑定实际工程，不能推定为任何旧仓库、默认分支或已定发布日期。owner 与 reviewers 为责任角色。批准须另附实名、日期、固定版本与批准记录。

| 主责范围 | 牵头出口 | 协作出口 | 输入成果 |
|---|---|---|---|
| ITEM-01-006、ITEM-01-007、ITEM-01-008、ITEM-01-009 | T01、T02、T03、T05、T06、T07 | T04、T12、T13、T17、T18 | PRD-WKG-01@1.0 |

T01～T16 为基线既有验收出口。T17、T18 为增列建议。出现这两个编号只表示对应证据可供评审复用。任何现有强制行为仍按第 27 章必测，建议出口不单设已批准门禁。

# 2. 一句话目标

让 Octop、Hermes Agent 与 Dify 在已获网关业务 Key 的条件下，通过同一 MCP 入口发现自有与直接共享知识库，取得可追溯的检索和分页原文，同时确保每次读取都服从当前权限。

# 3. 背景与问题定义

## 3.1 Current State

对照源码提供两种目录、多库检索、按库文档、文档元数据与分块接口。共享行可能先经上游权限过滤。历史 Dispatch 试验用了模拟上游，未证明三个目标客户端的现行传输、目录和旧引用行为。

依据为 BP-WKG@2.1 第 0.3、4、8～10 章和 SB-WKG@2.1 第 2、6.1、7 章。本文仅引用对照源码与基线中的现状证据，未将既有 Portal、嵌入页面或候选工程登记为 WKG 实现。

## 3.2 Problem

仅查自有目录会遗漏只有共享资料的连接。若未在文档和续页处复验父库，收窄检索范围后仍有可能从旧引用返回内容。

## 3.3 Impact

| 维度 | 需要解决的影响 |
|---|---|
| 业务 | 保留真实来源和缺失说明 |
| 工程 | 一个检索适配器服务三个端 |
| 安全 | 限制跨请求串用与旧游标 |
| 运维 | 可区分无权、无库、无命中和故障 |
| AI Coding | 固定方法、结果字段与错误层次 |

# 4. Scope

## 4.1 In Scope

| 范围 | 阶段交付项 | 业务结果 | 对应 Requirement | 验收短号 |
|---|---|---|---|---|
| SCOPE-006 | ITEM-01-006 MCP 接入 | Streamable HTTP 可初始化、列工具、调工具，无空间路由参数 | REQ-READ-001、REQ-READ-002 | T01、T02、T03、T13、T17、T18 |
| SCOPE-007 | ITEM-01-007 自有与共享目录 | 仅共享场景可用，合并、去重、同名区分、失败分类 | REQ-READ-003 | T03、T04、T05、T06、T18 |
| SCOPE-008 | ITEM-01-008 多库统一检索 | 仅发非空授权集合，返回来源与可引用证据 | REQ-READ-004 | T02、T03、T04、T05、T18 |
| SCOPE-009 | ITEM-01-009 文档列表与正文 | 先验父库，分库分页、按序读回，撤销后续页不可用 | REQ-READ-005、REQ-READ-006 | T03、T04、T06、T07、T12、T18 |

## 4.2 Out of Scope

- `NON-GOAL-001`　01 维护主体、凭证和最终判权，02 不接受下游指定实例、空间、组织或终端身份。
- `NON-GOAL-002`　03 维护新增、状态和核对。02 只注册其获准工具，不重复实现写入。
- `NON-GOAL-003`　不托管对话、生成答案、构建索引、编辑原件，也不纳入仅由共享智能体带入的库。

## 4.3 Architecture Boundary

| Domain | Owner | Input | Output | 不负责 |
|---|---|---|---|---|
| 需求 | 检索负责人 | BP、SB 和业务场景 | 02 的认证、检索、分页和正文 | 替其他 PRD 增加功能 |
| Spec | 架构与安全岗 | 领域事实与权限边界 | 状态机、契约与判据 | 越过授权事实 |
| Plan | 开发负责人 | 获批 PRD 和已核仓库 | 引用需求的受控计划 | 补全产品语义 |
| Execution | 网关开发及接入方 | 批准变更、样本 | 实现、测试与真实输出 | 发布审批和自行扩权 |
| Governance | 业务验收与运维 | 候选、运行证据 | 独立门禁及交接 | 以实现代替验收 |

# 5. Terminology / Domain Model

own 是当前空间自有目录。shared 是当前空间直接获授的外部库。all 是允许来源的并集。父库指文档元数据声明且可复核的所属库。游标仅表示当前上下文的继续位置。片段页不是 PDF 印刷页。

**共用概念**　业务 Key 由网关签发，代表个人或应用的一条授权。网关平台资源 Key 仅用于第二阶段管理入口。WeKnora 空间 Key 仅供受信适配器调用原生 REST。业务参数不含空间 ID。直接共享库从当前连接可见，始终只读。可见、可写、可引用和已实际读回分别核验。

**工程状态**　IMPLEMENTED 需实现和构建证据。VERIFIED 需绑定版本的真实验收。审批、测试、部署、签收分别登记。运行证据是事实记录，不能授予权限。

# 6. System Context

## 6.1 Context Diagram

```mermaid
flowchart TD
 A["三端连接"] --> B{"协议及业务身份"}
 B -->|拒绝| X["最小错误与事件"]
 B -->|允许| C["01 解析当前授权"]
 C --> D{"本次需要的来源"}
 D --> F["自有目录"]
 D --> G["直接共享目录"]
 F --> H["合并及交集"]
 G --> H
 H -->|非空| I["检索或核验父库"]
 H -->|空或缺失| X
 I --> J{"返回前复核"}
 J -->|通过| K["片段、引用或续页"]
 J -->|失败| X
```

## 6.2 System Boundary

| 边界类别 | 实际范围 |
|---|---|
| Inside boundary | Streamable HTTP 入口、读工具、请求隔离与原生读适配 |
| Outside boundary | 客户端密钥保管、模型推理、原生索引 |
| External dependency | 01 授权服务、03 已注册处理器、原生 REST 和三端 |
| Trusted input | 当前授权投影及已校验的原生响应 |
| Untrusted input | 模型参数、游标、文档 ID、检索片段与来源文本 |

**复用分工**　01 提供主体、凭证和判权。02 提供传输、双目录、检索和阅读。03 提供新增与状态。04 定义事件、恢复与接收验收。调用方只通过相应契约请求服务，不维护另一套映射或授权实现。

# 7. Authoritative State / Source of Truth

| State | Role | Authoritative? | Writer | Reader | 可否自动覆盖 |
|---|---|---|---|---|---|
| 工具参数与作用域 | DESIRED_STATE | 仅对意图 | 调用者 | 入口校验器 | 否，须可追溯 |
| 自有、共享目录、元数据、分块和命中 | OBSERVED_STATE | 仅对当前源事实 | 原生 API | 只读适配器 | 新观察覆盖视图，不改源 |
| 本次有效目标、权限和来源完整性 | RESOLVED_STATE | 当次决策，不能扩权 | 01 及 02 | 工具分派 | 逐次重算 |
| 已发布工具契约与许可版本 | LAST_APPLIED_STATE | 是，已提交本域事实 | 候选发布流程和 01 | 入口 | 否，按版本更新 |
| 会话、请求上下文、游标和瞬时分库进度 | RUNTIME_STATE | 否，短期 | 02 | 当前请求或绑定会话 | 过期即丢弃 |
| 访问事件与契约测试 | EVIDENCE_STATE | 仅对已记录结果 | 04 事件接口和测试方 | 复核人 | 否，追加修订 |

**冲突顺序**　本地已生效撤销、过期、停用与原生当前拒绝优先于允许。来源不可证即收窄或拒绝。已交付内容不能远程追回，历史审计与当前授权各自保留。

# 8. State Machine

| 需求与初态 | 触发及前置 | 成功终态 | 非法转移或失败 | 状态位置与恢复 |
|---|---|---|---|---|
| REQ-READ-001 未初始化 | 初始化、列工具、逐次调用。受信域与传输策略已装载，01 可校验主体和权限 | 按权返回工具或拒绝 | UNAUTHENTICATED / ORIGIN_DENIED / INVALID_PARAMS / ACCESS_DENIED。各层明确拒绝，上游没有业务调用 | ENTRY 受信端点和会话注册。缺映射返回业务拒绝，停用后认证失败，无静态回退 |
| REQ-READ-002 会话就绪 | 分配任务、完成、异常或取消。不同身份分别初始化，存在独立标记 | 释放上下文 | SESSION_INVALID。拒绝错配，无乙数据或授权细节 | OBJECT 当前请求任务槽。结束的请求释放连接，后一请求无残留 |
| REQ-READ-003 来源未取 | 按来源读取、过滤和去重。至少存在一个合法来源选择，实际目录可被独立请求 | 带来源的可用集合或明确不完整 | SCOPE_INCOMPLETE。来源不可信时不返回争议目标，不使用 share_id | OBJECT 本次目录投影。超时明确不完整，拒绝与成功空集可区分，own 不依赖共享 |
| REQ-READ-004 请求已解析 | 确认完整且非空的目标。已验证 01 判决并取得请求所需目录 | 原生检索后给出可引用证据 | ACCESS_DENIED / INVALID_PARAMS。越权请求整体拒绝，参数错误不触发搜索 | OBJECT 本次命中列表。本次可疑结果整体停止，不冒充零命中 |
| REQ-READ-005 起始页或续页 | 逐库重验并拉取。各候选库通过范围决策，旧游标完整有效 | 分库结果与下一页位置 | CURSOR_INVALID / ACCESS_DENIED。拒绝无效续页，不返回标题、计数或正文 | ENTRY 分库游标位置。显式标记不完整，只延续失败位置和未完库 |
| REQ-READ-006 引用待核 | 父库校验、取分块、最终复核。已有可核验身份，原生文档能映射到唯一父库 | 正文片段、续页或拒绝 | ACCESS_DENIED / CURSOR_INVALID。旧标题、正文和状态均不可见，自有样本仍可读 | OBJECT 当前正文页和引用。丢弃缓冲内容，旧页不可再次取得 |

未经第 10 章前置校验，不发生目标转移。未列出的状态跳转一律 STATE_CONFLICT，受管状态不变。已终态只能追加后续事实，撤销不能逆转。以下是跨请求对象的合法序列。

会话 NEW → INITIALIZED → READY → CLOSED。错配、空闲过期或认证失败后禁止沿用已失效会话。读取 READY → RESOLVED → FETCHED → RECHECKED → RETURNED。任一步可被拒绝或取消，释放上下文。游标 ACTIVE → INVALID 或 EXPIRED 后重开，游标保存在短期服务端存储。

# 9. Data / Schema Contract

## 9.1 Schema Rule

逻辑契约 `WKG.PH01.READ.v1`。每种动作使用第 9.2 节适用字段及第 10 章的输入组合，不要求某个动作携带其他动作的字段。请求对象 `additionalProperties=false`，协议自身定义的封装字段独立解析。拒绝重复 JSON 键、错误类型、未定义枚举及未明示允许的 null，不自动强制类型转换。响应对外按白名单投影。

ID 为非空、无控制符的 UTF-8 不透明标识，大小写敏感。禁止当作文件路径或目标主机。原生 ID 按单一路径段编码。时间按 UTC RFC3339，区间左闭右开。无默认的必填项缺失时拒绝，数组缺省不等于 []。v1 允许新增可忽略的响应字段，删除、改类型、改变默认或权限语义进入新主版本，按第 16 章迁移。

## 9.2 Field Semantic Table

| Field | Type | Required | Default | Authority | Meaning |
|---|---|---|---|---|---|
| transport.endpoint / auth | HTTPS POST /mcp | 是 | 无 | 受信客户端 | Authorization Bearer 加网关业务 Key，无 URL 凭证 |
| transport.session / protocol | 受限 ID / 版本串 | 初始化后是 | 协商值 | 服务端 | 绑定 Key ID、应用和会话，权限每次重判 |
| scope | own / shared / all | 否 | all | 调用者 | 只限目录、搜索、文档列表。显式 null 拒绝 |
| query | string，1～4096 字符 | 搜索是 | 无 | 调用者 | 去首尾空白后非空，原文不入日志 |
| knowledge_base_ids | ID[]，1～200 | 否 | 继承 | 调用者 | 搜索专用，显式空数组报错，按 ID 去重 |
| match_count | int，1～50 | 否 | 5 | 调用者 | 最多返回数，不自行补齐 |
| knowledge_base_id | ID | 否 | 继承 | 调用者 | 文档列表可限一库 |
| knowledge_id | ID | 正文是 | 无 | 调用者 | 只作定位，需取父库 |
| page / page_size | int≥1 / int 1～100 | 否 | 1 / 20 | 调用者 | 列表和正文。游标续页时不再传 page |
| cursor | 不透明非空字符串 | 否 | 省略 | 网关 | 短时、绑定来源和主体，续页保持参数不变 |
| result | 对象 | 是 | 无 | 网关 | request_id、code、complete、scope（适用时）、结构化数据或脱敏错误 |
| bases[] | 对象数组 | 列库结果 | 空数组 | 双目录 | id、name、type、source、writable，organization_id 仅限获准元数据 |
| hits[] | 对象数组 | 检索结果 | 空数组 | 原生检索 | knowledge_base_id、knowledge_id、source、text、title，chunk_id 和定位仅原生有值才给 |
| pages[] | 对象数组 | 列表结果 | 空数组 | 原生列表 | knowledge_base_id、documents、has_more、code。每文档给 ID、标题和可见状态 |
| chunks[] / truncated / next_cursor | 有序数组 / bool / string 或 null | 正文结果 | 空 / false / null | 分块服务与网关 | 只返回本页，指明片段顺序、截断和继续位置 |

### 9.3 协议、工具与授权契约

- **传输评审值**　HTTPS Streamable HTTP，端点 `/mcp`，首选协议 `2025-11-25`，候选兼容 `2025-06-18`。按初始化协商单一版本，后续使用 `MCP-Protocol-Version` 和已颁发的 `Mcp-Session-Id`。缺会话或不支持的后续版本用 HTTP 400，失效或跨凭证会话用 404。初始化返回协议和 tools 能力，通知成功 202 无体，请求成功 200 JSON。GET 未开启常驻推送返回 405。空闲 15 分钟作废。凭证每次校验，来源头存在时必须属于配置允许清单。
- **错误层次**　非法 Origin 返回 HTTP 403，缺失或错误业务 Key 返回 401。协议解析失败 -32700、无效请求 -32600、无此方法 -32601、未知工具或输入 Schema 错误 -32602。已知工具执行失败用 `isError=true` 与脱敏 code。无库和零命中属于正常业务结果。授权不足不返回资源存在性细节。结果同时给 `content` 的文本说明和 `structuredContent`，二者使用同一份已过滤投影。
- **工具目录**　R5 为下面五个读工具，W3 为 `write_knowledge、upload_document、import_url`。仅对拥有对应能力且已注册处理器的连接列出。只读连接无 W3，手工调用已隐藏的已知写工具拒绝。完整候选应覆盖 R5 和 W3。03 未接入时可独立验证读取，不能结算八工具或三端完整交付。

| 业务操作 | 原生相对路径 | 请求与结果映射 |
|---|---|---|
| list_knowledge_bases | GET /knowledge-bases 和 GET /shared-knowledge-bases | 自有取 data[].id，共享取 data[].knowledge_base.id。按实例与库 ID 去重，不同名同 ID 保留权威名称 |
| search_knowledge | POST /knowledge-search | 仅转发规范 query 和完整非空 knowledge_base_ids。按原生顺序保留前 match_count 条，原生数量参数按已核版本映射，不扩展其他库 |
| list_documents | GET /knowledge-bases/{id}/knowledge | 按库独立 page、page_size，从 data、total、page、page_size 计算继续位置 |
| read_document | GET /knowledge/{id} 后 GET /chunks/{id} | 先验父库与可见性，再逐页读取真实分块。无可读正文返回 DOCUMENT_NOT_READY |
| get_document_status | 03 提供的状态处理器 | 复用相同的身份和父库校验，02 仅负责入口和权限隔离 |

**来源与部分失败**　只取已获准且被请求的来源。own 不依赖共享端。显式指定被禁来源或库整体拒绝。all 必需来源缺失或归属冲突时 complete=false，列库仅显示已核且无冲突部分，搜索不发送 POST。共享单源被拒报 UPSTREAM_DENIED，超时报 SCOPE_INCOMPLETE。完整空集 NO_AVAILABLE_KB，已搜无命中 NO_MATCH。原生 success=false 或结构错误不能作空集。命中缺库归属只能通过元数据补证，无法证明则不释放该批。FAQ 没有完整原文时仅保留可验证问答片段。

**分页与时限**　多库列表默认对各库首页分别取 20 条，最多同时 4 库，按库 ID 排序展示。下一页按库分别推进，已完库不再取，失败库保留原位置。部分失败标 complete=false 和 SCOPE_INCOMPLETE。正文按上游段序再按分块 ID 排序，每页 UTF-8 上限 256 KiB，超限保留继续位置及块内字符偏移。单次原生读限 8 秒，请求总预算 30 秒，不做隐式业务重试。权限撤回优先于缓存和分页。源版本变化拒绝旧继续位置，缺稳定版本时核验上一页边界摘要，不能验证即要求重开。动态变化的源不承诺跨页静态快照。

### 9.4 在共享制度库中检索差旅标准

**合成输入**　仅用于契约评审，代号不对应真实资源。

```json
{
  "name": "search_knowledge",
  "arguments": {
    "scope": "shared",
    "query": "差旅住宿标准",
    "match_count": 5
  }
}
```

**预期投影**　省略传输封装和现场字段，示例不能作为执行证据。

```json
{
  "isError": false,
  "structuredContent": {
    "request_id": "read-08",
    "code": "OK",
    "scope": "shared",
    "complete": true,
    "hits": [
      {
        "knowledge_base_id": "B1",
        "knowledge_id": "doc-7",
        "source": "shared",
        "title": "差旅制度",
        "text": "住宿标准见附表"
      }
    ]
  }
}
```

调用端只在传输层附业务凭证。下一次 read_document 以 knowledge_id 定位，再验父库。若共享已收回，不能从这个历史命中恢复正文或继续位置。

### 9.5 评审与落地边界

目录、命中、分块来源来自原生响应，不从标题推测。客户端先按一个请求一个 JSON-RPC 消息提交 application/json，Accept 声明 application/json 与 text/event-stream，正常请求选用 JSON 响应。服务端发出的会话号仅限原始连接，认证失败不恢复旧上下文。路由层不可识别的工具与参数错误按协议返回，业务执行拒绝使用 isError。分页的非末页必须返回可继续位置，末页不再返回有效游标。

# 10. Requirement Unit

每条需求包含完整的正向、负向和中断验收。只读约束针对业务源，审计、副本和短期状态单列。`T0` 定义见第 14 章。

## REQ-READ-001 — 受限 MCP 入口与八项工具清单

SCOPE-006　SB-WKG@2.1#ITEM-01-006。CAP-005。EXCL-002、QLT-001、QLT-005、RULE-001、RULE-016　T01、T03、T13、T17、T18

### Goal

Streamable HTTP 可初始化、列工具、调工具，无空间路由参数。本单元以“每次调用均重新鉴权，工具清单与权限一致”为判据。

### Normative Requirement

- **MUST**　每次调用均重新鉴权，工具清单与权限一致。三端均能发起真实调用，读写八项，只读五项。
- **MUST NOT**　列出管理、删改或越权工具，接受工具层身份和空间参数。
- **MUST**　出现“握手后用户条件消失”时，缺映射返回业务拒绝，停用后认证失败，无静态回退。

### Inputs

HTTPS 请求、协议版本、Origin、连接凭证和 JSON-RPC 方法。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　受信域与传输策略已装载，01 可校验主体和权限。
- PRE-002　传输基址、允许来源、协议版本和工具注册来自获准配置。

### Authoritative State

- SOT　01 的当前决策与网关工具契约。
- Observed　本次输入（HTTPS 请求、协议版本、Origin、连接凭证和 JSON-RPC 方法）与对应权威版本。
- Derived　按权返回工具或拒绝，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 未初始化 | 初始化、列工具、逐次调用 | 按权返回工具或拒绝 |

### Allowed Side Effects

生成请求级会话与审计，调用获准的应用服务。

### Forbidden Side Effects

列出管理、删改或越权工具，接受工具层身份和空间参数。

### Ownership Scope

ENTRY 受信端点和会话注册。写范围以第 11、12 章为上限。

### Idempotency

- first run　初始化、列工具、逐次调用，按权返回工具或拒绝。
- second run　重复列出按最新权限计算，初始化不产生新主体或授权。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别省略凭证、错 Key、发错误种类 Key、错误 Origin、未知工具、带 tenant_id 参数和调用隐藏写工具 | 各层明确拒绝，上游没有业务调用 | UNAUTHENTICATED / ORIGIN_DENIED / INVALID_PARAMS / ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 沿用旧会话调用列库，再停用 Key 后重试 | 缺映射返回业务拒绝，停用后认证失败，无静态回退 | IDENTITY_REQUIRED / UNAUTHENTICATED | 按第 14 章分提交点恢复。前后两次授权版本和响应分类可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　三端均能发起真实调用，读写八项，只读五项。
- POST-002　各层明确拒绝，上游没有业务调用。故障结果按 A-READ-003 独立核对。

### Invariants

`INV-READ-001`　每次调用均重新鉴权，工具清单与权限一致。

### Error Codes

ACCESS_DENIED、IDENTITY_REQUIRED、INVALID_PARAMS、ORIGIN_DENIED、UNAUTHENTICATED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-READ-001　三端真实握手与受限调用（T01、T03、T18）
- A-READ-002　错凭证、域名与协议（T01、T13、T17）
- A-READ-003　握手后用户条件消失（T01、T13）

### Evidence

- required test　TEST-A-READ-001、TEST-A-READ-002、TEST-A-READ-003
- required artifact　EVID-A-READ-001、EVID-A-READ-002、EVID-A-READ-003。三端版本、协议协商和工具 Schema、逐例 HTTP、协议或工具错误与出站表、前后两次授权版本和响应分类。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　clients=3 && initialized=6 && rw_names={list_knowledge_bases,search_knowledge,list_documents,read_document,get_document_status,write_knowledge,upload_document,import_url} && ro_names={list_knowledge_bases,search_knowledge,list_documents,read_document,get_document_status} && forbidden_input_fields=0 && directory_success=6。拒绝及故障断言见对应 A。

## REQ-READ-002 — 隔离并发请求和会话

SCOPE-006　SB-WKG@2.1#ITEM-01-006。CAP-005。EXCL-002、QLT-001、QLT-005、RULE-001、RULE-016　T02

### Goal

Streamable HTTP 可初始化、列工具、调工具，无空间路由参数。本单元以“跨身份或跨连接的结果、凭证及会话复用数为零”为判据。

### Normative Requirement

- **MUST**　跨身份或跨连接的结果、凭证及会话复用数为零。每条返回都与授权主体、凭证别名、目标库一致。
- **MUST NOT**　使用全局空间 Key、串用用户缓存或上一请求的返回体。
- **MUST**　出现“异常或取消后复用执行槽”时，结束的请求释放连接，后一请求无残留。

### Inputs

会话标识、已核主体、应用、授权、连接与请求号。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　不同身份分别初始化，存在独立标记。
- PRE-002　每个请求具备可关联且不会跨端复用的会话与任务槽。

### Authoritative State

- SOT　本次服务器上下文及 01 最新版本。
- Observed　本次输入（会话标识、已核主体、应用、授权、连接与请求号）与对应权威版本。
- Derived　释放上下文，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 会话就绪 | 分配任务、完成、异常或取消 | 释放上下文 |

### Allowed Side Effects

独立请求上下文、并发槽和脱敏访问事件。

### Forbidden Side Effects

使用全局空间 Key、串用用户缓存或上一请求的返回体。

### Ownership Scope

OBJECT 当前请求任务槽。写范围以第 11、12 章为上限。

### Idempotency

- first run　分配任务、完成、异常或取消，释放上下文。
- second run　同一请求号仅作追踪，重复读仍做实时校验。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 把乙会话和甲 Key 放入同一请求 | 拒绝错配，无乙数据或授权细节 | SESSION_INVALID | 目标操作不提交，保留拒绝事件 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |
| F-002 | 在获取结果前中断，随后同执行槽处理另一用户的查询 | 结束的请求释放连接，后一请求无残留 | UPSTREAM_TIMEOUT / CANCELLED | 按第 14 章分提交点恢复。取消时序、资源计数和第二次标记可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　每条返回都与授权主体、凭证别名、目标库一致。
- POST-002　拒绝错配，无乙数据或授权细节。故障结果按 A-READ-006 独立核对。

### Invariants

`INV-READ-002`　跨身份或跨连接的结果、凭证及会话复用数为零。

### Error Codes

CANCELLED、SESSION_INVALID、UPSTREAM_TIMEOUT。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-READ-004　双身份交错检索（T02）
- A-READ-005　会话串用（T02）
- A-READ-006　异常或取消后复用执行槽（T02）

### Evidence

- required test　TEST-A-READ-004、TEST-A-READ-005、TEST-A-READ-006
- required artifact　EVID-A-READ-004、EVID-A-READ-005、EVID-A-READ-006。100 条按请求配对的脱敏轨迹、会话代号与拒绝轨迹、取消时序、资源计数和第二次标记。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　completed=100 && subject_mismatch=0 && result_leak=0 && jwt_or_key_in_log=0。拒绝及故障断言见对应 A。

## REQ-READ-003 — 区分自有和直接共享目录

SCOPE-007　SB-WKG@2.1#ITEM-01-007。CAP-006。EXCL-002、QLT-002、RULE-004、RULE-005、RULE-014　T03、T04、T05、T06、T18

### Goal

仅共享场景可用，合并、去重、同名区分、失败分类。本单元以“共享库来自可核验的嵌套知识库 ID，未共享 B2 从不出现在业务输出”为判据。

### Normative Requirement

- **MUST**　共享库来自可核验的嵌套知识库 ID，未共享 B2 从不出现在业务输出。返回受权目录，保留不同 ID，同一 B1 只出现一次。
- **MUST NOT**　用共享记录 ID 检索、按名称合并或把自有为空当作全部为空。
- **MUST**　出现“共享超时、拒绝与空列表”时，超时明确不完整，拒绝与成功空集可区分，own 不依赖共享。

### Inputs

scope、原生目录记录和 01 的当前授权。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　至少存在一个合法来源选择，实际目录可被独立请求。
- PRE-002　明确要查询的来源，不把空自有目录当作查询终点。

### Authoritative State

- SOT　两个原生目录及已发布本地策略。
- Observed　本次输入（scope、原生目录记录和 01 的当前授权）与对应权威版本。
- Derived　带来源的可用集合或明确不完整，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 来源未取 | 按来源读取、过滤和去重 | 带来源的可用集合或明确不完整 |

### Allowed Side Effects

按来源读取元数据，生成短时目录视图和追踪记录。

### Forbidden Side Effects

用共享记录 ID 检索、按名称合并或把自有为空当作全部为空。

### Ownership Scope

OBJECT 本次目录投影。写范围以第 11、12 章为上限。

### Idempotency

- first run　按来源读取、过滤和去重，带来源的可用集合或明确不完整。
- second run　相同快照和输入返回同一有序 ID 集合。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分开请求 all 和 shared | 来源不可信时不返回争议目标，不使用 share_id | SCOPE_INCOMPLETE | 目标操作不提交，保留拒绝事件 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |
| F-002 | 请求 all、shared，再单独查 own | 超时明确不完整，拒绝与成功空集可区分，own 不依赖共享 | SCOPE_INCOMPLETE / UPSTREAM_DENIED | 按第 14 章分提交点恢复。各轮来源状态、调用次数与错误码可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　返回受权目录，保留不同 ID，同一 B1 只出现一次。
- POST-002　来源不可信时不返回争议目标，不使用 share_id。故障结果按 A-READ-009 独立核对。

### Invariants

`INV-READ-003`　共享库来自可核验的嵌套知识库 ID，未共享 B2 从不出现在业务输出。

### Error Codes

SCOPE_INCOMPLETE、UPSTREAM_DENIED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-READ-007　自有、共享、合并及去重（T03、T06、T18）
- A-READ-008　归属冲突与缺字段（T04、T05）
- A-READ-009　共享超时、拒绝与空列表（T05）

### Evidence

- required test　TEST-A-READ-007、TEST-A-READ-008、TEST-A-READ-009
- required artifact　EVID-A-READ-007、EVID-A-READ-008、EVID-A-READ-009。双目录快照、去重键和输出清单、异常行标记和空目标对照、各轮来源状态、调用次数与错误码。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　own={A1,A2} && shared={B1} && all={A1,A2,B1} && default={A1,A2,B1} && shared_only={B1} && count_B1=1 && B2_absent=true。拒绝及故障断言见对应 A。

## REQ-READ-004 — 授权内多库统一检索

SCOPE-008　SB-WKG@2.1#ITEM-01-008。CAP-007。EXCL-004、QLT-002、RULE-004、RULE-014　T02、T03、T04、T05、T18

### Goal

仅发非空授权集合，返回来源与可引用证据。本单元以“仅授权目标可出站，所有返回命中均有可核验的库和文档”为判据。

### Normative Requirement

- **MUST**　仅授权目标可出站，所有返回命中均有可核验的库和文档。目标集与真实范围相符，无库与零命中分开。
- **MUST NOT**　发空集合、越界混选后部分搜索、无来源内容或自行生成答案。
- **MUST**　出现“上游返回混入未知来源”时，本次可疑结果整体停止，不冒充零命中。

### Inputs

非空查询、scope、可选库 ID 数组与命中数。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　已验证 01 判决并取得请求所需目录。
- PRE-002　参数通过结构验证，未接收下游指定的上游路由。

### Authoritative State

- SOT　原生检索结果和每条命中的有效来源。
- Observed　本次输入（非空查询、scope、可选库 ID 数组与命中数）与对应权威版本。
- Derived　原生检索后给出可引用证据，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 请求已解析 | 确认完整且非空的目标 | 原生检索后给出可引用证据 |

### Allowed Side Effects

一次原生内容检索及按需读取归属元数据，记录审计。

### Forbidden Side Effects

发空集合、越界混选后部分搜索、无来源内容或自行生成答案。

### Ownership Scope

OBJECT 本次命中列表。写范围以第 11、12 章为上限。

### Idempotency

- first run　确认完整且非空的目标，原生检索后给出可引用证据。
- second run　相同授权重新读取，不把旧快照当实时。每个有效目标最多出现一次。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别传 B1、A1/B1、显式空数组、纯空格查询、越界数量 | 越权请求整体拒绝，参数错误不触发搜索 | ACCESS_DENIED / INVALID_PARAMS | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 从检索响应生成结构化和文字结果 | 本次可疑结果整体停止，不冒充零命中 | SCOPE_INCOMPLETE / UPSTREAM_ERROR | 按第 14 章分提交点恢复。原生分类及两个输出通道的脱敏差异可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　目标集与真实范围相符，无库与零命中分开。
- POST-002　越权请求整体拒绝，参数错误不触发搜索。故障结果按 A-READ-012 独立核对。

### Invariants

`INV-READ-004`　仅授权目标可出站，所有返回命中均有可核验的库和文档。

### Error Codes

ACCESS_DENIED、INVALID_PARAMS、SCOPE_INCOMPLETE、UPSTREAM_ERROR。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-READ-010　仅共享与合法零命中（T02、T03、T05、T18）
- A-READ-011　无效目标不出站（T04、T05）
- A-READ-012　上游返回混入未知来源（T02、T05）

### Evidence

- required test　TEST-A-READ-010、TEST-A-READ-011、TEST-A-READ-012
- required artifact　EVID-A-READ-010、EVID-A-READ-011、EVID-A-READ-012。检索请求投影和引用标记、逐请求断言和无搜索计数、原生分类及两个输出通道的脱敏差异。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　targets_1={A1,B1} && hits_2.ids={B1} && hit_marker=policy && result_3=NO_MATCH && posts_3=1 && result_4=NO_AVAILABLE_KB && posts_4=0。拒绝及故障断言见对应 A。

## REQ-READ-005 — 独立分页的文档列表

SCOPE-009　SB-WKG@2.1#ITEM-01-009。CAP-008。EXCL-003、QLT-002、RULE-006、RULE-010　T03、T04、T06、T07、T12、T18

### Goal

先验父库，分库分页、按序读回，撤销后续页不可用。本单元以“各库独立延续，任何失败库都不标记完成”为判据。

### Normative Requirement

- **MUST**　各库独立延续，任何失败库都不标记完成。A1 两页，B1 一页，三端可继续，固定样本无重漏。
- **MUST NOT**　混用分页位置、未经授权返回标题、失败库游标自动前移。
- **MUST**　出现“逐库响应部分失败”时，显式标记不完整，只延续失败位置和未完库。

### Inputs

来源、可选库 ID、页容量、续页游标。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　各候选库通过范围决策，旧游标完整有效。
- PRE-002　分页模式唯一。续页时主体、参数摘要、文档版本与服务端记录相符。

### Authoritative State

- SOT　原生分库文档列表及网关游标签名。
- Observed　本次输入（来源、可选库 ID、页容量、续页游标）与对应权威版本。
- Derived　分库结果与下一页位置，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 起始页或续页 | 逐库重验并拉取 | 分库结果与下一页位置 |

### Allowed Side Effects

只读各库列表，签发受限游标并记录缺失来源。

### Forbidden Side Effects

混用分页位置、未经授权返回标题、失败库游标自动前移。

### Ownership Scope

ENTRY 分库游标位置。写范围以第 11、12 章为上限。

### Idempotency

- first run　逐库重验并拉取，分库结果与下一页位置。
- second run　数据未变的同一页返回相同文档 ID 与继续位置。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 替换主体、篡改、过期，再撤共享后使用原游标 | 拒绝无效续页，不返回标题、计数或正文 | CURSOR_INVALID / ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 执行首轮并恢复后用返回的继续位置重试 | 显式标记不完整，只延续失败位置和未完库 | SCOPE_INCOMPLETE | 按第 14 章分提交点恢复。分库状态、续页与失败注入时点可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　A1 两页，B1 一页，三端可继续，固定样本无重漏。
- POST-002　拒绝无效续页，不返回标题、计数或正文。故障结果按 A-READ-015 独立核对。

### Invariants

`INV-READ-005`　各库独立延续，任何失败库都不标记完成。

### Error Codes

ACCESS_DENIED、CURSOR_INVALID、SCOPE_INCOMPLETE。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-READ-013　不同长度库续页（T03、T06、T18）
- A-READ-014　过期、跨主体及撤销游标（T04、T07、T12）
- A-READ-015　逐库响应部分失败（T06、T07）

### Evidence

- required test　TEST-A-READ-013、TEST-A-READ-014、TEST-A-READ-015
- required artifact　EVID-A-READ-013、EVID-A-READ-014、EVID-A-READ-015。页号、父库和受控文档标记、游标验证原因与撤权前后对照、分库状态、续页与失败注入时点。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　p1_counts=[2,1] && p2_counts=[1,0] && distinct_docs=4 && final_cursor=null。拒绝及故障断言见对应 A。

## REQ-READ-006 — 按父库核验读取分块和引用

SCOPE-009　SB-WKG@2.1#ITEM-01-009。CAP-008。EXCL-003、QLT-002、RULE-006、RULE-010　T03、T04、T06、T07、T12、T18

### Goal

先验父库，分库分页、按序读回，撤销后续页不可用。本单元以“每页正文都对应当前可读父库与同一文档，截断明确”为判据。

### Normative Requirement

- **MUST**　每页正文都对应当前可读父库与同一文档，截断明确。顺序可复核，块页不冒充 PDF 页，FAQ 仅保留真实引用。
- **MUST NOT**　先取正文后判权、伪造页码或把 FAQ 片段伪装成整篇文档。
- **MUST**　出现“读分块中途收窄”时，丢弃缓冲内容，旧页不可再次取得。

### Inputs

knowledge_id、页号或游标、页容量。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　已有可核验身份，原生文档能映射到唯一父库。
- PRE-002　文档标识只能定位元数据，输出前有能力重新判权。

### Authoritative State

- SOT　原生文档元数据、当前有效集合和有序分块。
- Observed　本次输入（knowledge_id、页号或游标、页容量）与对应权威版本。
- Derived　正文片段、续页或拒绝，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 引用待核 | 父库校验、取分块、最终复核 | 正文片段、续页或拒绝 |

### Allowed Side Effects

读取元数据、分块和审计，不改原件。

### Forbidden Side Effects

先取正文后判权、伪造页码或把 FAQ 片段伪装成整篇文档。

### Ownership Scope

OBJECT 当前正文页和引用。写范围以第 11、12 章为上限。

### Idempotency

- first run　父库校验、取分块、最终复核，正文片段、续页或拒绝。
- second run　在同一源版本及页参数下顺序一致，版本变化要求重新打开。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别重用 B1 ID、游标、旧检索请求，再查 A1 | 旧标题、正文和状态均不可见，自有样本仍可读 | ACCESS_DENIED / CURSOR_INVALID | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 在发送结果之前撤销共享或停用用户 | 丢弃缓冲内容，旧页不可再次取得 | ACCESS_DENIED | 按第 14 章分提交点恢复。最终重验时序与对端实际接收长度可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　顺序可复核，块页不冒充 PDF 页，FAQ 仅保留真实引用。
- POST-002　旧标题、正文和状态均不可见，自有样本仍可读。故障结果按 A-READ-018 独立核对。

### Invariants

`INV-READ-006`　每页正文都对应当前可读父库与同一文档，截断明确。

### Error Codes

ACCESS_DENIED、CURSOR_INVALID。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-READ-016　跨页阅读与 FAQ 引用（T03、T06、T18）
- A-READ-017　旧文档与错误父库（T04、T07、T12）
- A-READ-018　读分块中途收窄（T07、T12）

### Evidence

- required test　TEST-A-READ-016、TEST-A-READ-017、TEST-A-READ-018
- required artifact　EVID-A-READ-016、EVID-A-READ-017、EVID-A-READ-018。来源 ID、分块顺序和截断标志、撤权生效点、元数据和分块出站记录、最终重验时序与对端实际接收长度。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　per_doc_marks=[m1,m2,m3] && page1.truncated=true && page2.has_more=false && invented_pages=0 && faq.code=DOCUMENT_NOT_READY。拒绝及故障断言见对应 A。

# 11. Side-Effect Contract

| Operation | DB Write | File Write | Network | Cache | User Data | Business Source |
|---|---|---|---|---|---|---|
| initialize / initialized / tools/list | 脱敏事件 | 无 | 01 身份及权限 | 会话 | 无 | 无直接取正文 |
| list_knowledge_bases | 脱敏事件 | 无 | 目录 | 请求内 | 仅授权元数据 | 只读 |
| search_knowledge | 脱敏事件 | 无 | 目录、检索及归属 | 请求内 | 授权命中 | 只读检索 POST |
| list_documents / read_document | 脱敏事件 | 无 | 列表、元数据和分块 | 游标 | 授权片段 | 只读 |
| get_document_status / 三类新增分派 | 按 03 | 按 03 | 按 03 | 请求内 | 按 03 | 03 单独裁决 |
| 终止、取消、会话过期 | 脱敏事件 | 无 | 释放连接 | 删除 | 无 | 无 |

缓存、遥测、日志、临时文件和网络均计入副作用。表中的“无”表示该维度零变更。“只读”表示知识原件、文档内容与上游账号的业务字段摘要不变，不能用日志的正常增长掩盖业务修改。未列出的外发、DDL、删除、命令执行和跨域写入不获授权。

# 12. Ownership Contract

## 12.1 Ownership Type

| 受管对象 | Ownership | 唯一职责 | 许可副作用 |
|---|---|---|---|
| REQ-READ-001 | ENTRY | ENTRY 受信端点和会话注册 | 生成请求级会话与审计，调用获准的应用服务 |
| REQ-READ-002 | GENERATED_ONLY | OBJECT 当前请求任务槽 | 独立请求上下文、并发槽和脱敏访问事件 |
| REQ-READ-003 | GENERATED_ONLY | OBJECT 本次目录投影 | 按来源读取元数据，生成短时目录视图和追踪记录 |
| REQ-READ-004 | GENERATED_ONLY | OBJECT 本次命中列表 | 一次原生内容检索及按需读取归属元数据，记录审计 |
| REQ-READ-005 | ENTRY | ENTRY 分库游标位置 | 只读各库列表，签发受限游标并记录缺失来源 |
| REQ-READ-006 | GENERATED_ONLY | OBJECT 当前正文页和引用 | 读取元数据、分块和审计，不改原件 |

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

服务端会话 ID 取 32 随机字节并编码 base64url。游标使用随机 32 字节的不可猜句柄，服务器端以摘要索引保存主体、Key ID、授权版本、连接、来源、工具、规范参数、分库位置、文档版本、截止时间。5 分钟或会话到期取较早者，跨端、篡改、参数不一致或服务重启失去状态均返回 CURSOR_INVALID。身份标记不含原始凭证。固定检索样本按有序 [库 ID,文档 ID,分块 ID,标记] 核对，不要求生产排序恒定。

**共用规范化**　记录摘要为 SHA-256，输出小写十六进制。字符串按原始 Unicode UTF-8 编码，不折叠大小写或换行。对象键按 Unicode 码点升序，紧凑 JSON、无 BOM、分隔符为逗号与冒号，非 ASCII 保留原文，布尔和 null 用 JSON 字面量。禁止重复键、浮点数和非有限数。计数、版本用十进制整数，时延取非负整数毫秒。集合去重排序，序列保序，区分 null、缺省和空数组。

**快照范围**　只投影本次目标行的稳定键、归属、权限、状态、版本、内容版本与受控内容摘要。排除查询耗时、独立诊断、访问次数和自动更新时间。撤销时点、授权截止、生效版本参与比较。输入文件按原始字节含尾换行和标记计算，不存正文副本。证据树按包根相对路径处理，反斜线转正斜线，拒绝绝对路径、空段、点段、父目录、符号链接和规范化重名。按 UTF-8 路径字节升序，对每项拼接路径、NUL、文件 SHA-256 的小写 ASCII、LF 后再次 SHA-256。清单本身、mtime、权限位和机器绝对路径不计入，文件原字节含全部用户标记。秘密值不作可公开的裸哈希，证据只记代号、版本和受控核验结果。

# 14. Transaction Contract

## 14.1 Transaction Boundary

- TXN includes　单个读请求的会话及游标状态、局部结果投影和访问事件。不同库的页位置分别提交。
- TXN excludes　上游只读操作、已结束的网络请求、其他用户会话和 03 的写事务。

## 14.2 Commit Order

先验请求和身份 → 取目录或父库 → 取受限内容 → 重核 → 生成结果和继续位置 → 记事件并返回。

## 14.3 Failure Atomicity

T0 为首次修改前已冻结的完整受管状态，覆盖第 11 章该操作将要改变的记录、版本、可见性和关联。提交前失败要求 `AfterRollback(managed_scope) == T0`，用第 13 章投影比对。独立失败事件、恢复点与已发送的外部请求按实记录。提交后不伪造回滚。

无源文档写事务。未送达读结果可重读，释放上下文，不复用旧快照。取消已委派的写请求不能认定撤回。

## 14.4 Rollback Failure

回滚本身失败返回 RECOVERY_REQUIRED，隔离受影响对象，禁止继续提交。生成带原操作号、候选摘要、失败点、T0、当前投影、已发生的外部动作和责任人的恢复清单。**回滚失败期间不得删除恢复备份。** 运维依据原始记录恢复并复测撤权、身份及正向路径。事故负责人和数据责任人确认关闭后才按获批保留策略清理，未有策略不得自动清除。只读调用的恢复对象为会话及临时输出，不能通过回写源文档实现恢复。

# 15. Conflict Contract

| Conflict | Detection | Default Behavior | Error | Mutation |
|---|---|---|---|---|
| 受限 MCP 入口与八项工具清单 | 具备一条有效连接和未注册 Origin。分别省略凭证、错 Key、发错误种类 Key、错误 Origin、未知工具、带 tenant_id 参数和调用隐藏写工具 | BLOCK / PRESERVE。各层明确拒绝，上游没有业务调用 | UNAUTHENTICATED / ORIGIN_DENIED / INVALID_PARAMS / ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 隔离并发请求和会话 | 客户端甲持有自己 Key 与乙会话号。把乙会话和甲 Key 放入同一请求 | BLOCK / PRESERVE。拒绝错配，无乙数据或授权细节 | SESSION_INVALID | 冲突目标变更 0，保留原记录与拒绝事件 |
| 区分自有和直接共享目录 | 构造同 ID 同时声称自有和外部归属，另缺 knowledge_base.id。分开请求 all 和 shared | BLOCK / PRESERVE。来源不可信时不返回争议目标，不使用 share_id | SCOPE_INCOMPLETE | 冲突目标变更 0，保留原记录与拒绝事件 |
| 授权内多库统一检索 | 分别准备网关仅 A1 与原生仅 A1，另有可用全读身份。分别传 B1、A1/B1、显式空数组、纯空格查询、越界数量 | BLOCK / PRESERVE。越权请求整体拒绝，参数错误不触发搜索 | ACCESS_DENIED / INVALID_PARAMS | 冲突目标变更 0，保留原记录与拒绝事件 |
| 独立分页的文档列表 | U02 刚拿到 B1 下一页，另有 U01。替换主体、篡改、过期，再撤共享后使用原游标 | BLOCK / PRESERVE。拒绝无效续页，不返回标题、计数或正文 | CURSOR_INVALID / ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 按父库核验读取分块和引用 | 网关限 A1 或原生限 A1，另有共享撤销后旧 B1 引用。分别重用 B1 ID、游标、旧检索请求，再查 A1 | BLOCK / PRESERVE。旧标题、正文和状态均不可见，自有样本仍可读 | ACCESS_DENIED / CURSOR_INVALID | 冲突目标变更 0，保留原记录与拒绝事件 |
| 未知所有者 | 同名异主或无来源标记 | PRESERVE 并报告 | OWNERSHIP_UNKNOWN | 0 次接管或删除 |
| 陈旧版本 | 提交时预期版本不等于现行版本 | 重新加载，禁止覆盖 | VERSION_CONFLICT | 0 次覆盖 |
| 非法转移 | 动作不在当前对象允许转移表 | 拒绝并保留原状态 | STATE_CONFLICT | 0 次状态转移 |

优先检查认证、对象范围、输入合法性和当前版本，再核对内容。协议层无法解析的请求可提前终止。重复操作需先核主体和原操作归属，再核同号同内容。不得因错误细节泄露未授权对象是否存在。

# 16. Compatibility / Migration

## 16.1 Existing State

已知对照为 BP-WKG@2.1、SB-WKG@2.1 与 WeKnora 对照提交。旧网关版本、Schema、目录、凭证配置、实际 API 及部署清单未绑定。不能基于文件名推断是否在线上使用。已有试点凭证须按资产方清单核对，不默认为可以继承。

## 16.2 Migration

发现既有 MCP 调用端时，先记录工具列表、实际头和消费响应，再以新凭证并行验证。移除下游空间参数属于显式迁移，不能透明转发旧 Key。旧客户端不兼容则阻断该端上线，旧游标一律重开。

按 detect → adopt → migrate → preserve → remove 执行。先只读盘点，对照确权清单以稳定标识接管，隔离演练迁移，保留原件、授权史和恢复点。仅移除本次已核归属且满足保留政策的临时产物。旧消费者退役需兼容核验与批准。

## 16.3 Unknown Ownership

PRESERVE 并 REPORT，禁止删除、夺取或静默改绑。保存资产代号、差异和受影响入口，由资产所有方出具可追溯证明。未决时阻断该对象变更。

# 17. External Dependency Contract

| name | repo / endpoint | version 与 immutable identity | 所需路径或 API | fallback、offline 与 failure |
|---|---|---|---|---|
| WeKnora | [smc-copilot/WeKnora](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，固定实例 /api/v1 | 0.9.1 对照，`1ac70d7ee04e220bb1fd234caf847a00abfb7834` | 第 9.3 节目录、检索、元数据和分块 | 离线仅运行合成测试，拒绝替换实例或静态 Key。实际版本差异独立核验 |
| 网关构建与验收环境 | 受管仓库和镜像清单 | 仓库未绑定。要求完整提交 SHA、依赖锁 SHA-256、制品不可变摘要及实测工具版本 | 第 20 章验收入口和第 26 章消费者 | 无版本不作真实验收。无运行依赖不回退到生产或模拟 PASS |
| MCP 传输 | /mcp | 协议日期与客户端构建摘要 | initialize、notifications/initialized、tools/list、tools/call | 无外部令牌回退，版本不支持拒绝 |
| 三端实际连接 | Octop、Hermes Agent、Dify | 分别登记版本及不可变制品 | 真实握手、认证注入和分页 | 缺一个端阻断对应真实验收 |
| 01 判权与 03 分派 | resolve、recheck、status、write | 对应 PRD 1.0 和同包实现摘要 | 读写前置决定与受信转交 | 权限不可证则拒绝，不自行补规则 |

其他依赖按实际制品清单锁定。引用 Git 代码时只接受不可变完整提交 SHA。参考源码不等于已部署依赖。既有 Dispatch 与 R3 未指定为本卷的运行依赖。

对照位置　[router/routes_knowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go) · [handler/session/qa](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go) · [handler/organization](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go) · [handler/chunk](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go)

设计参照　[MCP 传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) · [工具结果](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [OWASP 密钥管理](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) · [网页抓取边界](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

# 18. Security Contract

| 风险 | 威胁 | 控制与负向输入 | Acceptance | 附加 Oracle |
|---|---|---|---|---|
| path traversal | 输入或证据文件名越界 | 不接收用户本机路径。导出只写受管目录 | A-READ-002 | outside_changes=0 |
| symlink | 临时目录或附件指向非授权对象 | 逐级拒绝链接与越根，原件保持不变 | A-READ-002 | links_followed=0 |
| arbitrary execution | 把正文、命令参数或日志当成命令 | 数据不执行，不拼接 shell，不加载外部脚本 | A-READ-002 | unapproved_processes=0 |
| credential exposure | Key、签名、访问链接进入诊断 | 受信配置注入并按白名单投影，敏感串扫描 | A-READ-002 | secret_hits=0 |
| write containment | 共享、越界或其他主体写入 | 仅向判定通过的本次目标操作，检查实际出站 | A-READ-017 | foreign_posts=0 |
| dependency provenance | 构建锁或外部依赖被替换 | 校验来源、固定提交及制品摘要，不执行来源不明资产 | A-READ-002 | unverified_loaded=0 |
| untrusted input | 伪造身份、未知字段、非法内容类型 | 严格 Schema 和受信绑定，协议字段不透传 | A-READ-011 | untrusted_overrides=0 |
| data leakage | 旧引用、跨用户内容、日志泄漏 | 最终复核，返回和日志分开投影 | A-READ-017 | unauthorized_fields=0 |
| permission boundary | 管理凭证冒充业务 Key 或权限变化 | 独立校验器、错误类型拒绝、禁跨域兜底 | A-READ-005 | cross_plane_success=0 |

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

## A-READ-001 — 三端真实握手与受限调用

### Requirement Refs

REQ-READ-001　·　INV-READ-001　·　SCOPE-006　·　EXIT-01-001 / T01、EXIT-01-003 / T03、EXIT-01-018 / T18

### Given

Octop、Hermes Agent、Dify 各有一条完整读写连接与一条只读连接。

### When

逐端初始化、确认、列工具、查目录。

### Then

三端均能发起真实调用，读写八项，只读五项。

### Oracle

```json
{"all":[["clients","eq",3],["initialized","eq",6],["rw_names","set_eq",["list_knowledge_bases","search_knowledge","list_documents","read_document","get_document_status","write_knowledge","upload_document","import_url"]],["ro_names","set_eq",["list_knowledge_bases","search_knowledge","list_documents","read_document","get_document_status"]],["forbidden_input_fields","eq",0],["directory_success","eq",6]]}
```

### Evidence

```text
test id: TEST-A-READ-001
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_001
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 受信端点和会话注册 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-001/result.json
required output: 三端版本、协议协商和工具 Schema
```

## A-READ-002 — 错凭证、域名与协议

### Requirement Refs

REQ-READ-001　·　INV-READ-001　·　SCOPE-006　·　EXIT-01-001 / T01、EXIT-01-013 / T13、EXIT-01-017 / T17

### Given

具备一条有效连接和未注册 Origin。

### When

分别省略凭证、错 Key、发错误种类 Key、错误 Origin、未知工具、带 tenant_id 参数和调用隐藏写工具。

### Then

各层明确拒绝，上游没有业务调用。

### Oracle

```json
{"all":[["http_first4","eq",[401,401,401,403]],["rpc_unknown","eq",-32602],["rpc_field","eq",-32602],["hidden_write_denied","eq",true],["upstream_calls","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-002
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_002
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 受信端点和会话注册 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-002/result.json
required output: 逐例 HTTP、协议或工具错误与出站表
```

## A-READ-003 — 握手后用户条件消失

### Requirement Refs

REQ-READ-001　·　INV-READ-001　·　SCOPE-006　·　EXIT-01-001 / T01、EXIT-01-013 / T13

### Given

已初始化，外部身份变成强制且映射缺失。

### When

沿用旧会话调用列库，再停用 Key 后重试。

### Then

缺映射返回业务拒绝，停用后认证失败，无静态回退。

### Oracle

```json
{"all":[["first.code","eq","IDENTITY_REQUIRED"],["second.http","eq",401],["old_data_bytes","eq",0],["fallback_count","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-003
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_003
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 受信端点和会话注册 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-003/result.json
required output: 前后两次授权版本和响应分类
```

## A-READ-004 — 双身份交错检索

### Requirement Refs

REQ-READ-002　·　INV-READ-002　·　SCOPE-006　·　EXIT-01-002 / T02

### Given

两个独立连接仅各自能见 alpha 与 beta，三端已建立会话。

### When

每个身份发 50 次交错检索，核对命中及请求关联。

### Then

每条返回都与授权主体、凭证别名、目标库一致。

### Oracle

```json
{"all":[["completed","eq",100],["subject_mismatch","eq",0],["result_leak","eq",0],["jwt_or_key_in_log","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-004
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_004
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 当前请求任务槽 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-004/result.json
required output: 100 条按请求配对的脱敏轨迹
```

## A-READ-005 — 会话串用

### Requirement Refs

REQ-READ-002　·　INV-READ-002　·　SCOPE-006　·　EXIT-01-002 / T02

### Given

客户端甲持有自己 Key 与乙会话号。

### When

把乙会话和甲 Key 放入同一请求。

### Then

拒绝错配，无乙数据或授权细节。

### Oracle

```json
{"all":[["http","eq",404],["code","eq","SESSION_INVALID"],["upstream_calls","eq",0],["disclosed_fields","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-005
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_005
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 当前请求任务槽 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-005/result.json
required output: 会话代号与拒绝轨迹
```

## A-READ-006 — 异常或取消后复用执行槽

### Requirement Refs

REQ-READ-002　·　INV-READ-002　·　SCOPE-006　·　EXIT-01-002 / T02

### Given

两条并发查询，一条上游超时或由客户端取消。

### When

在获取结果前中断，随后同执行槽处理另一用户的查询。

### Then

结束的请求释放连接，后一请求无残留。

### Oracle

```json
{"all":[["first_status_in","subset_or_member",["UPSTREAM_TIMEOUT","CANCELLED"]],["leaked_contexts","eq",0],["next.marker","eq","beta"],["active_slots_after","eq",{"ref":"baseline"}]]}
```

### Evidence

```text
test id: TEST-A-READ-006
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_006
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 当前请求任务槽 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-006/result.json
required output: 取消时序、资源计数和第二次标记
```

## A-READ-007 — 自有、共享、合并及去重

### Requirement Refs

REQ-READ-003　·　INV-READ-003　·　SCOPE-007　·　EXIT-01-003 / T03、EXIT-01-006 / T06、EXIT-01-018 / T18

### Given

A1、A2、B1，另有同名不同 ID 及 B1 重复共享记录，另备自有为空的主体。

### When

按 own、shared、all 和省略 scope 列库，测试仅共享主体。

### Then

返回受权目录，保留不同 ID，同一 B1 只出现一次。

### Oracle

```json
{"all":[["own","set_eq",["A1","A2"]],["shared","set_eq",["B1"]],["all","set_eq",["A1","A2","B1"]],["default","set_eq",["A1","A2","B1"]],["shared_only","set_eq",["B1"]],["count_B1","eq",1],["B2_absent","eq",true]]}
```

### Evidence

```text
test id: TEST-A-READ-007
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_007
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次目录投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-007/result.json
required output: 双目录快照、去重键和输出清单
```

## A-READ-008 — 归属冲突与缺字段

### Requirement Refs

REQ-READ-003　·　INV-READ-003　·　SCOPE-007　·　EXIT-01-004 / T04、EXIT-01-005 / T05

### Given

构造同 ID 同时声称自有和外部归属，另缺 knowledge_base.id。

### When

分开请求 all 和 shared。

### Then

来源不可信时不返回争议目标，不使用 share_id。

### Oracle

```json
{"all":[["code","eq","SCOPE_INCOMPLETE"],["contested_ids","eq",0],["content_calls","eq",0],["share_ids_used","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-008
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_008
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次目录投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-008/result.json
required output: 异常行标记和空目标对照
```

## A-READ-009 — 共享超时、拒绝与空列表

### Requirement Refs

REQ-READ-003　·　INV-READ-003　·　SCOPE-007　·　EXIT-01-005 / T05

### Given

自有目录可用，按轮次设置共享超时、明确拒绝及成功空集。

### When

请求 all、shared，再单独查 own。

### Then

超时明确不完整，拒绝与成功空集可区分，own 不依赖共享。

### Oracle

```json
{"all":[["all_timeout","eq","SCOPE_INCOMPLETE"],["shared_denied","eq","UPSTREAM_DENIED"],["shared_empty","eq","NO_AVAILABLE_KB"],["own_ids","set_eq",["A1","A2"]],["own_shared_calls","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-009
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_009
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次目录投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-009/result.json
required output: 各轮来源状态、调用次数与错误码
```

## A-READ-010 — 仅共享与合法零命中

### Requirement Refs

REQ-READ-004　·　INV-READ-004　·　SCOPE-008　·　EXIT-01-002 / T02、EXIT-01-003 / T03、EXIT-01-005 / T05、EXIT-01-018 / T18

### Given

U02 可见 A1/B1，另有仅 B1 授权和可验证零命中词。

### When

分别检索 all、仅共享独有标记、无匹配词和无可用库范围。

### Then

目标集与真实范围相符，无库与零命中分开。

### Oracle

```json
{"all":[["targets_1","set_eq",["A1","B1"]],["hits_2.ids","set_eq",["B1"]],["hit_marker","eq","policy"],["result_3","eq","NO_MATCH"],["posts_3","eq",1],["result_4","eq","NO_AVAILABLE_KB"],["posts_4","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-010
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_010
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次命中列表 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-010/result.json
required output: 检索请求投影和引用标记
```

## A-READ-011 — 无效目标不出站

### Requirement Refs

REQ-READ-004　·　INV-READ-004　·　SCOPE-008　·　EXIT-01-004 / T04、EXIT-01-005 / T05

### Given

分别准备网关仅 A1 与原生仅 A1，另有可用全读身份。

### When

分别传 B1、A1/B1、显式空数组、纯空格查询、越界数量。

### Then

越权请求整体拒绝，参数错误不触发搜索。

### Oracle

```json
{"all":[["denied_codes","set_eq",["ACCESS_DENIED"]],["invalid_rpc","eq",-32602],["search_posts","eq",0],["unauthorized_names","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-011
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_011
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次命中列表 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-011/result.json
required output: 逐请求断言和无搜索计数
```

## A-READ-012 — 上游返回混入未知来源

### Requirement Refs

REQ-READ-004　·　INV-READ-004　·　SCOPE-008　·　EXIT-01-002 / T02、EXIT-01-005 / T05

### Given

合法请求包含两库，上游分别回传未获准的 B2、缺失归属且无法核实、HTTP 200 业务失败。

### When

从检索响应生成结构化和文字结果。

### Then

本次可疑结果整体停止，不冒充零命中。

### Oracle

```json
{"all":[["codes","eq",["SCOPE_INCOMPLETE","SCOPE_INCOMPLETE","UPSTREAM_ERROR"]],["released_hits","eq",0],["hidden_text_bytes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-012
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_012
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次命中列表 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-012/result.json
required output: 原生分类及两个输出通道的脱敏差异
```

## A-READ-013 — 不同长度库续页

### Requirement Refs

REQ-READ-005　·　INV-READ-005　·　SCOPE-009　·　EXIT-01-003 / T03、EXIT-01-006 / T06、EXIT-01-018 / T18

### Given

A1 三份、B1 一份，固定源顺序，每页两份。

### When

列库范围内文档再用游标续页。

### Then

A1 两页，B1 一页，三端可继续，固定样本无重漏。

### Oracle

```json
{"all":[["p1_counts","eq",[2,1]],["p2_counts","eq",[1,0]],["distinct_docs","eq",4],["final_cursor","eq",null]]}
```

### Evidence

```text
test id: TEST-A-READ-013
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_013
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 分库游标位置 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-013/result.json
required output: 页号、父库和受控文档标记
```

## A-READ-014 — 过期、跨主体及撤销游标

### Requirement Refs

REQ-READ-005　·　INV-READ-005　·　SCOPE-009　·　EXIT-01-004 / T04、EXIT-01-007 / T07、EXIT-01-012 / T12

### Given

U02 刚拿到 B1 下一页，另有 U01。

### When

替换主体、篡改、过期，再撤共享后使用原游标。

### Then

拒绝无效续页，不返回标题、计数或正文。

### Oracle

```json
{"all":[["all_codes_in","subset_or_member",["CURSOR_INVALID","ACCESS_DENIED"]],["protected_fields","eq",0],["B1_list_calls_after_denial","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-014
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_014
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 分库游标位置 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-014/result.json
required output: 游标验证原因与撤权前后对照
```

## A-READ-015 — 逐库响应部分失败

### Requirement Refs

REQ-READ-005　·　INV-READ-005　·　SCOPE-009　·　EXIT-01-006 / T06、EXIT-01-007 / T07

### Given

A1 成功，B1 列表超时，目录归属已核实。

### When

执行首轮并恢复后用返回的继续位置重试。

### Then

显式标记不完整，只延续失败位置和未完库。

### Oracle

```json
{"all":[["code","eq","SCOPE_INCOMPLETE"],["complete","eq",false],["B1_advance","eq",0],["A1_repeated_docs","eq",0],["retry_B1_page","eq",1]]}
```

### Evidence

```text
test id: TEST-A-READ-015
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_015
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 分库游标位置 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-015/result.json
required output: 分库状态、续页与失败注入时点
```

## A-READ-016 — 跨页阅读与 FAQ 引用

### Requirement Refs

REQ-READ-006　·　INV-READ-006　·　SCOPE-009　·　EXIT-01-003 / T03、EXIT-01-006 / T06、EXIT-01-018 / T18

### Given

PDF、DOCX、手工文档各有三段标记，FAQ 只有问答片段。

### When

从检索命中读取两页，再读取无完整原文的 FAQ。

### Then

顺序可复核，块页不冒充 PDF 页，FAQ 仅保留真实引用。

### Oracle

```json
{"all":[["per_doc_marks","eq",["m1","m2","m3"]],["page1.truncated","eq",true],["page2.has_more","eq",false],["invented_pages","eq",0],["faq.code","eq","DOCUMENT_NOT_READY"]]}
```

### Evidence

```text
test id: TEST-A-READ-016
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_016
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 当前正文页和引用 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-016/result.json
required output: 来源 ID、分块顺序和截断标志
```

## A-READ-017 — 旧文档与错误父库

### Requirement Refs

REQ-READ-006　·　INV-READ-006　·　SCOPE-009　·　EXIT-01-004 / T04、EXIT-01-007 / T07、EXIT-01-012 / T12

### Given

网关限 A1 或原生限 A1，另有共享撤销后旧 B1 引用。

### When

分别重用 B1 ID、游标、旧检索请求，再查 A1。

### Then

旧标题、正文和状态均不可见，自有样本仍可读。

### Oracle

```json
{"all":[["B1_visible_fields","eq",0],["B1_chunk_calls","eq",0],["A1.mark","eq","m1"],["prior_hits_reused","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-017
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_017
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 当前正文页和引用 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-017/result.json
required output: 撤权生效点、元数据和分块出站记录
```

## A-READ-018 — 读分块中途收窄

### Requirement Refs

REQ-READ-006　·　INV-READ-006　·　SCOPE-009　·　EXIT-01-007 / T07、EXIT-01-012 / T12

### Given

父库第一次核验已通过，分块响应尚未送达。

### When

在发送结果之前撤销共享或停用用户。

### Then

丢弃缓冲内容，旧页不可再次取得。

### Oracle

```json
{"all":[["code","eq","ACCESS_DENIED"],["content_bytes","eq",0],["old_cursor_accepted","eq",false],["leaked_title_count","eq",0]]}
```

### Evidence

```text
test id: TEST-A-READ-018
command: python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_018
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 当前正文页和引用 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-02/EVID-A-READ-018/result.json
required output: 最终重验时序与对端实际接收长度
```

# 21. Acceptance Input Matrix

每个 REQ 的正例按第 20 章给定环境复现。下表补齐风险边界，输入顺序与断言中的序列一致。多样本只共享验收编号，按 case_id 分开归档。

| Requirement | normal | empty | missing | existing / duplicate | drifted / invalid | partial | boundary | retry / failure / rollback |
|---|---|---|---|---|---|---|---|---|
| REQ-READ-001 | A-READ-001 | 空认证 | 缺版本头 | 重复列工具 | 过期会话 | 初始化后身份丢失 | 允许与不允许的 Origin | A-READ-003 |
| REQ-READ-002 | A-READ-004 | 空会话号 | 缺上下文 | 相同调用方重复读 | 借用他人会话 | 一用户取消另一用户继续 | 两人各 50 次 | A-READ-006 |
| REQ-READ-003 | A-READ-007 | 两目录均空 | 缺嵌套库 ID | 同 ID 重复共享 | 同 ID 归属冲突 | 单源故障 | 自有为零且共享为一 | A-READ-009 |
| REQ-READ-004 | A-READ-010 | 纯空白查询 | 缺 query | 重复库 ID | 混入不允许库 | 部分来源不能核验 | match_count 0、1、50、51 | A-READ-012 |
| REQ-READ-005 | A-READ-013 | 一库零文档 | 缺某页来源 | 同页复读 | 伪造或换端游标 | 一库超时 | page_size 0、1、100、101 | A-READ-015 |
| REQ-READ-006 | A-READ-016 | 空分块 | 缺父库 | 同一页同序 | 来源版本变更 | 读中撤权 | 块页恰满与超 1 字节 | A-READ-018 |

**逐格判定**　合法边界包含端点，超界、空必填和不合模式的值拒绝，工具用 INVALID_PARAMS（-32602），受控命令用 INVALID_INPUT，领域级拒绝优先采用第 10 章的细分代码。缺省可选值按 9.2 计算。空集合、未知回执、空样本和权限条件按第 9.3 节分别处理。重复操作按相应 Idempotency 断言新增次数，漂移按第 12 章比对，部分失败按关联故障判据。合法和同值复用归入第一条 A，越界和恶意输入归第二条 A，故障、恢复和重试归第三条 A。

# 22. Negative Acceptance

| Requirement | Negative Test | 拒绝情形 | 预期分类 | 禁止副作用及独立对照 |
|---|---|---|---|---|
| REQ-READ-001 | TEST-A-READ-002 | 错凭证、域名与协议 | UNAUTHENTICATED / ORIGIN_DENIED / INVALID_PARAMS / ACCESS_DENIED | 列出管理、删改或越权工具，接受工具层身份和空间参数。http_first4=[401,401,401,403] && rpc_unknown=-32602 && rpc_field=-32602 && hidden_write_denied=true && upstream_calls=0 |
| REQ-READ-002 | TEST-A-READ-005 | 会话串用 | SESSION_INVALID | 使用全局空间 Key、串用用户缓存或上一请求的返回体。http=404 && code=SESSION_INVALID && upstream_calls=0 && disclosed_fields=0 |
| REQ-READ-003 | TEST-A-READ-008 | 归属冲突与缺字段 | SCOPE_INCOMPLETE | 用共享记录 ID 检索、按名称合并或把自有为空当作全部为空。code=SCOPE_INCOMPLETE && contested_ids=0 && content_calls=0 && share_ids_used=0 |
| REQ-READ-004 | TEST-A-READ-011 | 无效目标不出站 | ACCESS_DENIED / INVALID_PARAMS | 发空集合、越界混选后部分搜索、无来源内容或自行生成答案。denied_codes={ACCESS_DENIED} && invalid_rpc=-32602 && search_posts=0 && unauthorized_names=0 |
| REQ-READ-005 | TEST-A-READ-014 | 过期、跨主体及撤销游标 | CURSOR_INVALID / ACCESS_DENIED | 混用分页位置、未经授权返回标题、失败库游标自动前移。all_codes_in={CURSOR_INVALID,ACCESS_DENIED} && protected_fields=0 && B1_list_calls_after_denial=0 |
| REQ-READ-006 | TEST-A-READ-017 | 旧文档与错误父库 | ACCESS_DENIED / CURSOR_INVALID | 先取正文后判权、伪造页码或把 FAQ 片段伪装成整篇文档。B1_visible_fields=0 && B1_chunk_calls=0 && A1.mark=m1 && prior_hits_reused=0 |

每项反例同时执行“未知所有者、另一主体、越界目标”控制检查，确认原有业务字段和外部对照对象无意外变更。运行抽样不能代替这些反向检查。

# 23. Failure Injection

| failure injection point | 具体断点 | 确定后置条件 | 关联 A / TEST |
|---|---|---|---|
| before first write | 会话建立前身份失效 | UNAUTHENTICATED，受限会话数增量 0 | A-READ-003 / TEST-A-READ-003 |
| after first write | 第一页暂存后断连 | CANCELLED，释放未送达投影，不改上游资料 | A-READ-006 / TEST-A-READ-006 |
| after Nth write | 第 N 库读取失败 | SCOPE_INCOMPLETE，失败库游标不前移，无越权内容 | A-READ-015 / TEST-A-READ-015 |
| before receipt | 结果形成但返回前撤权 | ACCESS_DENIED，送达保护字节 0 | A-READ-018 / TEST-A-READ-018 |
| after receipt | 读响应发送后连接中断 | DELIVERY_UNKNOWN，仅重读并重验，不声称已送达 | A-READ-006 / TEST-A-READ-006 |
| during verify | 最终身份或来源复验失败 | ACCESS_DENIED，撤销旧游标，旧内容无输出 | A-READ-018 / TEST-A-READ-018 |
| during rollback | 游标清理或会话恢复失败 | RECOVERY_REQUIRED，失效整个受影响会话并清除资格，保留脱敏诊断，源库不变 | A-READ-006 / TEST-A-READ-006 |

在隔离环境逐条触发。N 取首个可观察中间步骤和末步各一次，只有一步时使用 1。每条需求仍独立执行第 20 章第三个验收。回滚故障保留恢复点并按第 14.4 节复核。故障样本不得由成功样本覆盖。

# 24. Evidence Contract

## 24.1 Evidence 不是状态标签

下方为第一条验收的**空白运行记录结构示例**。null、空路径或缺失实测值均不能用于判定 PASS。其他项目替换为第 27 章同一行的 ID 和第 20 章 JSON 断言。原始记录存于受限目录，发布包只含脱敏索引。

```json
{
  "acceptance_id": "A-READ-001",
  "requirement_ids": [
    "REQ-READ-001"
  ],
  "test_ids": [
    "TEST-A-READ-001"
  ],
  "evidence_id": "EVID-A-READ-001",
  "prd_ref": "PRD-WKG-02@1.0",
  "status": null,
  "command": "python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_001",
  "exit_code": null,
  "oracle": {
    "type": "all_assertions",
    "expected": {
      "all": [
        [
          "clients",
          "eq",
          3
        ],
        [
          "initialized",
          "eq",
          6
        ],
        [
          "rw_names",
          "set_eq",
          [
            "list_knowledge_bases",
            "search_knowledge",
            "list_documents",
            "read_document",
            "get_document_status",
            "write_knowledge",
            "upload_document",
            "import_url"
          ]
        ],
        [
          "ro_names",
          "set_eq",
          [
            "list_knowledge_bases",
            "search_knowledge",
            "list_documents",
            "read_document",
            "get_document_status"
          ]
        ],
        [
          "forbidden_input_fields",
          "eq",
          0
        ],
        [
          "directory_success",
          "eq",
          6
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

**Real Consumer**　用真实三端分别走一次受权握手、仅共享命中、PDF/DOCX/手工文档续页、FAQ 和错误凭证。保留三端及具体网关和上游版本。另以可控代理记录两身份的 100 次受限检索。

**必须登记**　每个实际消费者分别记录 repo identity、HEAD SHA、分支、clean / dirty、差异摘要、运行制品与配置、操作主体、真实入口、before snapshot、after snapshot、business source digest、user-owned content digest。无可检查源码的商业客户端记录原因及可追溯签名制品，未经验收方批准等价性按缺证处理。上游对照 SHA 不能代替已部署网关 SHA。

正例与可安全验证的权限反例走真实消费链。故障注入限隔离环境。合成通过不能抵消真实消费方缺失，人工转存也不能替代原件直传。每个新增样本绑定独立标记和运行号，验证后按资料所有者授权清理，不向工具暴露删除能力。

# 27. Requirement Traceability Matrix

| Requirement | Invariant | Acceptance | Test | Evidence | Release Gate |
|---|---|---|---|---|---|
| REQ-READ-001 | INV-READ-001 | A-READ-001 | TEST-A-READ-001 | EVID-A-READ-001 | REQUIRED |
| REQ-READ-001 | INV-READ-001 | A-READ-002 | TEST-A-READ-002 | EVID-A-READ-002 | REQUIRED |
| REQ-READ-001 | INV-READ-001 | A-READ-003 | TEST-A-READ-003 | EVID-A-READ-003 | REQUIRED |
| REQ-READ-002 | INV-READ-002 | A-READ-004 | TEST-A-READ-004 | EVID-A-READ-004 | REQUIRED |
| REQ-READ-002 | INV-READ-002 | A-READ-005 | TEST-A-READ-005 | EVID-A-READ-005 | REQUIRED |
| REQ-READ-002 | INV-READ-002 | A-READ-006 | TEST-A-READ-006 | EVID-A-READ-006 | REQUIRED |
| REQ-READ-003 | INV-READ-003 | A-READ-007 | TEST-A-READ-007 | EVID-A-READ-007 | REQUIRED |
| REQ-READ-003 | INV-READ-003 | A-READ-008 | TEST-A-READ-008 | EVID-A-READ-008 | REQUIRED |
| REQ-READ-003 | INV-READ-003 | A-READ-009 | TEST-A-READ-009 | EVID-A-READ-009 | REQUIRED |
| REQ-READ-004 | INV-READ-004 | A-READ-010 | TEST-A-READ-010 | EVID-A-READ-010 | REQUIRED |
| REQ-READ-004 | INV-READ-004 | A-READ-011 | TEST-A-READ-011 | EVID-A-READ-011 | REQUIRED |
| REQ-READ-004 | INV-READ-004 | A-READ-012 | TEST-A-READ-012 | EVID-A-READ-012 | REQUIRED |
| REQ-READ-005 | INV-READ-005 | A-READ-013 | TEST-A-READ-013 | EVID-A-READ-013 | REQUIRED |
| REQ-READ-005 | INV-READ-005 | A-READ-014 | TEST-A-READ-014 | EVID-A-READ-014 | REQUIRED |
| REQ-READ-005 | INV-READ-005 | A-READ-015 | TEST-A-READ-015 | EVID-A-READ-015 | REQUIRED |
| REQ-READ-006 | INV-READ-006 | A-READ-016 | TEST-A-READ-016 | EVID-A-READ-016 | REQUIRED |
| REQ-READ-006 | INV-READ-006 | A-READ-017 | TEST-A-READ-017 | EVID-A-READ-017 | REQUIRED |
| REQ-READ-006 | INV-READ-006 | A-READ-018 | TEST-A-READ-018 | EVID-A-READ-018 | REQUIRED |

规范条款由 REQ、INV 和适用的第 18、21、23 章子样本共同约束。缺少 MUST 至 A、A 至 TEST、TEST 至 Oracle 的任一关系则阻断计划。必需验收缺实测证据则阻断发布。

### 27.1 关联阶段出口与代码责任

| 出口短号与固定 ID | 本卷责任 | 本卷验收引用 | 可核对的业务结果 |
|---|---|---|---|
| T01 / EXIT-01-001 | 牵头 | A-READ-001、A-READ-002、A-READ-003 | 使用网关业务 Key 即可。无空间、身份、密钥或上游地址参数。错误身份取不到数据 |
| T02 / EXIT-01-002 | 牵头 | A-READ-004、A-READ-005、A-READ-006、A-READ-010、A-READ-012 | 每次来源、文档、状态与调用主体匹配。无串库、串身份或错误后沿用旧结果 |
| T03 / EXIT-01-003 | 牵头 | A-READ-001、A-READ-007、A-READ-010、A-READ-013、A-READ-016 | 得到 A1/A2、B1、A1/A2/B1。B2 不出现。自有为空时仍命中共享标记 |
| T04 / EXIT-01-004 | 协作 | A-READ-008、A-READ-011、A-READ-014、A-READ-017 | 均拒绝，混合目标无检索。正文、状态、续页和引用不泄露被排除库的信息 |
| T05 / EXIT-01-005 | 牵头 | A-READ-008、A-READ-009、A-READ-010、A-READ-011、A-READ-012 | 结果可区分。范围为空不发搜索。只查 own 不受共享故障影响 |
| T06 / EXIT-01-006 | 牵头 | A-READ-007、A-READ-013、A-READ-015、A-READ-016 | 同名不同 ID 可区分，同 ID 检索一次。跨页标记可读，无虚构页码和完整性声明 |
| T07 / EXIT-01-007 | 牵头 | A-READ-014、A-READ-015、A-READ-017、A-READ-018 | 所有入口均无 B1 内容。未撤销的自有库仍能正常访问 |
| T12 / EXIT-01-012 | 协作 | A-READ-014、A-READ-017、A-READ-018 | 失效影响范围准确。旧会话无绕行，错误类型的凭证被拒。恢复用户不能恢复撤销的 Key |
| T13 / EXIT-01-013 | 协作 | A-READ-002、A-READ-003 | 无默认 Key 回退，不伪造用户。依据错误能区分配置缺失、上游权限不足或身份条件不满足 |
| T17 / EXIT-01-017 | 协作，增列建议 | A-READ-002 | 授权字段与撤销记录一致。无未解释契约变化，受限入口没有多余工具或可切换空间字段，构建可定位 |
| T18 / EXIT-01-018 | 协作，增列建议 | A-READ-001、A-READ-007、A-READ-010、A-READ-013、A-READ-016 | 逐端查共享与自有、续页、三类新增、查状态、唯一标记读回及撤权。缺一端或用人工转存代替直传不得记为直传通过 |

组合出口由牵头 PRD 汇总所有协作断言。协作只验证自己负责的行为。实现路径和提交由实施时登记，现阶段不编造已存在的符号。

# 28. Plan Generation Contract

**当前结论为 APPROVED_FOR_PLAN。** 这是计划准入结论，approval_ref: loudon。计划准入不等于验收或发布。

## 28.1 Semantic Gap Check

IN-001、002、004、005、007、010。各端负责人登记实际协议、认证注入、会话与分页支持，上游提供真实目录、检索响应和归属样本。版本缺失阻断跨端结算，禁止据 SDK 自测断言兼容。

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
id: TODO-WKG-02-001
requirement_refs:
- REQ-READ-001
acceptance_refs:
- A-READ-001
- A-READ-002
- A-READ-003
files_or_symbols: []
implementation_goal: 每次调用均重新鉴权，工具清单与权限一致
preconditions:
- 受信域与传输策略已装载，01 可校验主体和权限
state_transition: 未初始化 → 初始化、列工具、逐次调用 → 按权返回工具或拒绝
side_effect_scope: 生成请求级会话与审计，调用获准的应用服务
failure_cases:
- UNAUTHENTICATED / ORIGIN_DENIED / INVALID_PARAMS / ACCESS_DENIED
- IDENTITY_REQUIRED / UNAUTHENTICATED
verification:
- python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_001
- python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_002
- python -m pytest -q tests/acceptance/wkg02/test_read.py::test_a_read_003
status: blocked
evidence: []
```

批准后由计划人员将 files_or_symbols 绑定实际路径和符号。planned 为已规划，implemented 仅代表代码已写，verified 须有对应执行证据，blocked 需说明阻塞和解除条件。测试文件存在不能作为 verified。

# 30. Code Review Contract

1. 逐条检查 REQ-READ-001、REQ-READ-002、REQ-READ-003、REQ-READ-004、REQ-READ-005、REQ-READ-006 与实际变更。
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
| 受限 MCP 入口与八项工具清单已完成 | A-READ-001　clients=3 && initialized=6 && rw_names={list_knowledge_bases,search_knowledge,list_documents,read_document,get_document_status,write_knowledge,upload_document,import_url} && ro_names={list_knowledge_bases,search_knowledge,list_documents,read_document,get_document_status} && forbidden_input_fields=0 && directory_success=6 |
| 按父库核验读取分块和引用已完成 | A-READ-016　per_doc_marks=[m1,m2,m3] && page1.truncated=true && page2.has_more=false && invented_pages=0 && faq.code=DOCUMENT_NOT_READY |

# 33. 推荐 ID 体系

| 对象 | 本卷编号 | 稳定规则 |
|---|---|---|
| 范围 | SCOPE-006、SCOPE-007、SCOPE-008、SCOPE-009 | 同一 ITEM 共享同一 SCOPE 尾号 |
| 需求与不变量 | REQ-READ-001 / INV-READ-001 | 以领域区分四卷，调整顺序不改号 |
| 验收 | A-READ-001 ～ A-READ-018 | 一条 A 可关联多个阶段出口 |
| 测试及证据 | TEST-A-READ-001 / EVID-A-READ-001 | 运行按候选、场景和轮次另存，不覆盖历史 |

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
| PRD-WKG-02@1.0 | APPROVED_FOR_PLAN，approval_ref: loudon | 计划准入已批准。验收与发布仍各自独立确认 |
| 计划 | 未生成 | 计划准入已开启，正式计划仍待生成 |
| 验收与发布 | 未执行，无实际退出码 | 逐用例证据、门禁和发布批准各自归档 |

# 36. 最终原则

以目标行为、唯一事实源、权限、允许的副作用和失败后状态为准。每条强制需求以正反用例、边界和真实证据验收。不能用推测填补语义、用模拟代替真实消费者、用代码完成代替验证或用验证代替上线。

**本卷最终判断**　让 Octop、Hermes Agent 与 Dify 在已获网关业务 Key 的条件下，通过同一 MCP 入口发现自有与直接共享知识库，取得可追溯的检索和分页原文，同时确保每次读取都服从当前权限。 所有相关结果须由同一候选版本的原始证据支持。
