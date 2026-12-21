---
title: WeKnora 网关｜三种新增与状态核对
subtitle: 工程级需求 PRD · 第一阶段
template_version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
goal: 让获准用户在明确提出保存后，通过三种 MCP 新增工具把成果送入唯一自有库，能辨别受理、解析和实际可查，且共享目标零提交，响应丢失不重复入库。
prd_id: PRD-WKG-03
version: '1.0'
product: WKG
---

消费端冲突条款由 [PRD-WKG-PH01-REL@2.0](PRD-WKG-PH01-Production-Release-v2.0.md) 附录 A 覆盖。原件通道使用受控附件引用，不强制指定下游产品。

# PRD-WKG-03　三种新增与状态核对

**WeKnora Gateway　/　PH-01　/　V1.0 计划准入已批准**　　7 条需求 · 21 条必需验收定义

> 让获准用户在明确提出保存后，通过三种 MCP 新增工具把成果送入唯一自有库，能辨别受理、解析和实际可查，且共享目标零提交，响应丢失不重复入库。

[产品蓝图](../docs/archive/BP-WKG-v2.1.md)　·　[阶段基线](../docs/archive/SB-WKG-v2.2.md)　·　[交付索引](../docs/archive/DI-WKG-v2.2.md)

# 0. PRD 使用原则

## 0.1 PRD 的职责

本卷独立定义 03 的三类新增、回执和核对。第 2～6 章界定目标和职责，第 7～19 章约定状态、输入、输出与失败后的可见结果，第 20～27 章约定证据和门禁，第 28～36 章约定计划准入与评审。业务方向继承 BP、SB 2.1。本文新定的数字、字段、命令、协议选择和操作顺序均为本次评审方案。未获得部署、执行、审批或上线记录。

## 0.2 强制规范关键词

`MUST` 表示实现并以证据验收。`MUST NOT` 表示违反即失败。`SHOULD` 与 `SHOULD NOT` 的偏离须记录。`MAY` 仅为选项。第 10 章给出规范条款的固定编号，其他章节对其定义和检查作补充。每条需求通过第 27 章对应正例、反例和故障验收。

## 0.3 No-Inference Rule

当状态权威、默认值、目标选择、所有权、摘要范围、事务、冲突、错误、恢复或验收判据存在两种解释，输出 `SPEC_SEMANTIC_GAP`，写明 REQ、相互冲突的具体条款、影响与最小补件，阻断该卷的开发计划。不得由执行者自行裁决。

# 1. 文档元数据

```yaml
title: WeKnora 网关｜三种新增与状态核对
prd_id: PRD-WKG-03
version: '1.0'
status: APPROVED_FOR_PLAN
approval_ref: loudon
product: WKG
repository: null
branch: null
owner: 写入负责人
reviewers:
- 产品负责人
- 安全负责人
- 文件服务与原生服务代表
- 架构负责人
- 测试负责人
created_at: '2026-12-18'
updated_at: '2026-12-18'
target_release: null
change_type:
- NEW_FEATURE
- INTEGRATION
golden_consumer: 三端明确保存任务
related_docs:
- BP-WKG@2.1#OBJ-003
- BP-WKG@2.1#OBJ-004
- BP-WKG@2.1#CAP-009
- BP-WKG@2.1#CAP-010
- BP-WKG@2.1#EXCL-003
- BP-WKG@2.1#EXCL-007
- BP-WKG@2.1#FLOW-004
- BP-WKG@2.1#FLOW-005
- BP-WKG@2.1#FLOW-006
- BP-WKG@2.1#QLT-003
- BP-WKG@2.1#QLT-004
- BP-WKG@2.1#RULE-005
- BP-WKG@2.1#RULE-006
- BP-WKG@2.1#RULE-007
- BP-WKG@2.1#RULE-008
- BP-WKG@2.1#RULE-009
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
- SB-WKG@2.1#ITEM-01-010
- SB-WKG@2.1#ITEM-01-011
- SB-WKG@2.1#EXIT-01-007
- SB-WKG@2.1#EXIT-01-008
- SB-WKG@2.1#EXIT-01-009
- SB-WKG@2.1#EXIT-01-010
- SB-WKG@2.1#EXIT-01-014
- SB-WKG@2.1#EXIT-01-018
- DI-WKG@2.1-r02
- PRD-WKG-01@1.0
- PRD-WKG-02@1.0
supersedes: null
```

**版本解释**　仓库、分支及发布版本为 null 表示本次输入未绑定实际工程，不能推定为任何旧仓库、默认分支或已定发布日期。owner 与 reviewers 为责任角色。批准须另附实名、日期、固定版本与批准记录。

| 主责范围 | 牵头出口 | 协作出口 | 输入成果 |
|---|---|---|---|
| ITEM-01-010、ITEM-01-011 | T08、T09、T10、T14 | T07、T18 | PRD-WKG-01@1.0、PRD-WKG-02@1.0 |

T01～T16 为基线既有验收出口。T17、T18 为增列建议。出现这两个编号只表示对应证据可供评审复用。任何现有强制行为仍按第 27 章必测，建议出口不单设已批准门禁。

# 2. 一句话目标

让获准用户在明确提出保存后，通过三种 MCP 新增工具把成果送入唯一自有库，能辨别受理、解析和实际可查，且共享目标零提交，响应丢失不重复入库。

# 3. 背景与问题定义

## 3.1 Current State

对照原生路由有 manual、file、url、文档元数据及阶段查询。此前候选实验中三次共享写请求已经送达模拟上游，即便上游拒绝，也不满足本产品的零出站判据。三端附件通道尚无现场验收记录。

依据为 BP-WKG@2.1 第 0.3、4、8～10 章和 SB-WKG@2.1 第 2、6.1、7 章。本文仅引用对照源码与基线中的现状证据，未将既有 Portal、嵌入页面或候选工程登记为 WKG 实现。

## 3.2 Problem

收到超时后无法仅凭网关错误判断上游是否生成了文档。按标题重试可能多写一份，按受理回执宣称可检索也无法证明内容已进入目标库。

## 3.3 Impact

| 维度 | 需要解决的影响 |
|---|---|
| 业务 | 明确保存位置和最终可查状态 |
| 工程 | 统一发送权和回执流程 |
| 安全 | 防共享误写及文件越界 |
| 运维 | 可按操作号对账和接管 |
| AI Coding | 明确哪些故障禁止自动重试 |

# 4. Scope

## 4.1 In Scope

| 范围 | 阶段交付项 | 业务结果 | 对应 Requirement | 验收短号 |
|---|---|---|---|---|
| SCOPE-010 | ITEM-01-010 文本、附件、网页新增 | 明确目标，禁止误写，共享目标零写请求 | REQ-WRITE-001、REQ-WRITE-002、REQ-WRITE-003、REQ-WRITE-004、REQ-WRITE-005 | T08、T09、T10、T14、T18 |
| SCOPE-011 | ITEM-01-011 状态、回执与复核 | 确定回执可追踪，未知不重放，按唯一标记检索读回 | REQ-WRITE-006、REQ-WRITE-007 | T07、T09、T10、T18 |

## 4.2 Out of Scope

- `NON-GOAL-001`　不写共享资料，不更新、不覆盖、不删除旧文档或分块。
- `NON-GOAL-002`　不另建检索、解析、文件托管或网页抓取系统，分别复用 02、原生服务及受控文件通道。
- `NON-GOAL-003`　不引入第九个业务工具，不以后台对账替代用户确认，不更改原生账号和授权。

## 4.3 Architecture Boundary

| Domain | Owner | Input | Output | 不负责 |
|---|---|---|---|---|
| 需求 | 写入负责人 | BP、SB 和业务场景 | 03 的三类新增、回执和核对 | 替其他 PRD 增加功能 |
| Spec | 架构与安全岗 | 领域事实与权限边界 | 状态机、契约与判据 | 越过授权事实 |
| Plan | 开发负责人 | 获批 PRD 和已核仓库 | 引用需求的受控计划 | 补全产品语义 |
| Execution | 网关开发及接入方 | 批准变更、样本 | 实现、测试与真实输出 | 发布审批和自行扩权 |
| Governance | 业务验收与运维 | 候选、运行证据 | 独立门禁及交接 | 以实现代替验收 |

# 5. Terminology / Domain Model

一次意图指授权主体在应用中明确要求保存的一次内容提交。发送权是持久记录中唯一的原生 POST 资格。UNKNOWN 表示已有提交可能而没有可证结论。PARSED 表示原生解析完成。VERIFIED 仅用于同一文档已检索且正文已读回。

**共用概念**　业务 Key 由网关签发，代表个人或应用的一条授权。网关平台资源 Key 仅用于第二阶段管理入口。WeKnora 空间 Key 仅供受信适配器调用原生 REST。业务参数不含空间 ID。直接共享库从当前连接可见，始终只读。可见、可写、可引用和已实际读回分别核验。

**工程状态**　IMPLEMENTED 需实现和构建证据。VERIFIED 需绑定版本的真实验收。审批、测试、部署、签收分别登记。运行证据是事实记录，不能授予权限。

# 6. System Context

## 6.1 Context Diagram

```mermaid
flowchart TD
 A["明确保存"] --> B{"唯一自有目标"}
 B -->|不成立| X["拒绝且零提交"]
 B -->|成立| C{"内容和操作号核验"}
 C -->|重复| R["按原回执核对"]
 C -->|首次| D["持久预留与最终判权"]
 D -->|拒绝| X
 D -->|获准| E["原生单次新增"]
 E -->|不确定| F["冻结发送并人工核对"]
 E -->|文档 ID| G["查原生解析状态"]
 F -->|证明归属| G
 G --> H["02 搜索和正文复核"]
```

## 6.2 System Boundary

| 边界类别 | 实际范围 |
|---|---|
| Inside boundary | 选库、三种新增、发送控制、状态和受控核对 |
| Outside boundary | 原生解析与索引、删除、审批、客户端文件存储 |
| External dependency | 01 判权、02 阅读、受控原件、上游实际抓取服务 |
| Trusted input | 受信来源签发的受限引用、原生回执和权限复核 |
| Untrusted input | 用户正文、URL、标题、本机路径、模型输出、已过期引用 |

**复用分工**　01 提供主体、凭证和判权。02 提供传输、双目录、检索和阅读。03 提供新增与状态。04 定义事件、恢复与接收验收。调用方只通过相应契约请求服务，不维护另一套映射或授权实现。

# 7. Authoritative State / Source of Truth

| State | Role | Authoritative? | Writer | Reader | 可否自动覆盖 |
|---|---|---|---|---|---|
| 明确保存意图和目标输入 | DESIRED_STATE | 仅对意图 | 调用者与受信接入端 | 写服务 | 否，须可追溯 |
| 原件版本、文档与解析状态 | OBSERVED_STATE | 仅对当前源事实 | 附件提供方和原生服务 | 适配器 | 新观察覆盖视图，不改源 |
| 唯一自有目标及发送资格 | RESOLVED_STATE | 当次决策，不能扩权 | 01 与 03 | 出站执行器 | 逐次重算 |
| 操作记录、发送标志、回执与核对关联 | LAST_APPLIED_STATE | 是，已提交本域事实 | 03 事务 | 受限状态查询 | 否，按版本更新 |
| 上传流、短时句柄和观察时钟 | RUNTIME_STATE | 否，短期 | 写入任务 | 当前调用 | 过期即丢弃 |
| 检索、读回和恢复核对结果 | EVIDENCE_STATE | 仅对已记录结果 | 验收岗与 04 | 运维和验收岗 | 否，追加修订 |

**冲突顺序**　本地已生效撤销、过期、停用与原生当前拒绝优先于允许。来源不可证即收窄或拒绝。已交付内容不能远程追回，历史审计与当前授权各自保留。

# 8. State Machine

| 需求与初态 | 触发及前置 | 成功终态 | 非法转移或失败 | 状态位置与恢复 |
|---|---|---|---|---|
| REQ-WRITE-001 待选择 | 显式、默认或唯一已核可写目标校验。调用为明确的新增工具操作，01 可取得实时范围 | 锁定单一自有库 | TARGET_INVALID / ACCESS_DENIED / TARGET_REQUIRED。明确拒绝或提示选库，既不试写也不读取附件 | OBJECT 本次目标判定。终止本次操作，不改投其他自有库 |
| REQ-WRITE-002 已预留 | 按 publish 提交。已锁定自有文档库与一次提交资格 | 获得可追踪文档或未知状态 | INVALID_PARAMS。输入无效且没有创建、更新或删除 | RESOURCE 唯一自有库内本次新稿。无有效受理证据，无法排除已提交时进入待核 |
| REQ-WRITE-003 引用有效 | 限流校验并上传。目标先验通过，可信附件通道返回绑定的短时引用 | 文档回执与临时副本释放 | ATTACHMENT_INVALID / TARGET_INVALID。拒绝所有输入，不向上游提交、不跟随链接 | FILE 当前任务临时副本，原件归提供方。无新增，隔离未清理副本并由清理任务再次处理 |
| REQ-WRITE-004 待检查 | 验证网址和实际抓取约束。目标已核定，原生抓取侧的网络策略有对应版本证据 | 一次 URL 导入或阻断 | URL_DENIED / FETCH_POLICY_MISSING。在提交前阻断，明确区分目的地不允许与缺少抓取保障 | ENTRY 当前 URL 导入申请。禁止抓取违规目的地。已受理任务按实际失败或待查呈现，不删除任务 |
| REQ-WRITE-005 未登记 | 预留并抢占发送权。已取得可写判定，流水存储可用 | 受理、拒绝或未知 | IDEMPOTENCY_CONFLICT / ACCESS_DENIED。冲突或拒绝，不披露原始记录 | ROW 操作号、提交权和回执。发送后断连和回执落库前终止均待核，落库后断连复用回执，均不重复写 |
| REQ-WRITE-006 受理或未知 | 核验归属并查证。当前身份有读权，状态接口先校验父库 | 处理中、失败、解析完成或仍未知 | ACCESS_DENIED / SUBMISSION_UNKNOWN。不泄漏 B1，不能自动认领或重发 | RECORD 核对记录和状态投影。分别返回失败、拒绝和不确定，均不称可检索 |
| REQ-WRITE-007 解析完成 | 检索标记再按同一 ID 读回。任务已解析，仍有目标读权限，使用 02 的检索和正文接口 | 确认可查或保留未验证 | VERIFY_MISMATCH / ACCESS_DENIED。错文档不得确认，撤权返回无内容 | RECORD 验证记录，原件只读。超过观察窗仍未验证，恢复后只读补证 |

未经第 10 章前置校验，不发生目标转移。未列出的状态跳转一律 STATE_CONFLICT，受管状态不变。已终态只能追加后续事实，撤销不能逆转。以下是跨请求对象的合法序列。

提交记录 RESERVED → SENDING → ACCEPTED、REJECTED 或 UNKNOWN。确认未出站的 RESERVED 可取消为 REJECTED。SENDING 崩溃按 UNKNOWN。UNKNOWN 仅凭受信证据变为 ACCEPTED 或已证明未执行的 REJECTED。同号终态不可再向上游投递。解析 PROCESSING → PARSED 或 FAILED。核验 UNVERIFIED → VERIFIED，失权停止展示。

# 9. Data / Schema Contract

## 9.1 Schema Rule

逻辑契约 `WKG.PH01.WRITE.v1`。每种动作使用第 9.2 节适用字段及第 10 章的输入组合，不要求某个动作携带其他动作的字段。请求对象 `additionalProperties=false`，协议自身定义的封装字段独立解析。拒绝重复 JSON 键、错误类型、未定义枚举及未明示允许的 null，不自动强制类型转换。响应对外按白名单投影。

ID 为非空、无控制符的 UTF-8 不透明标识，大小写敏感。禁止当作文件路径或目标主机。原生 ID 按单一路径段编码。时间按 UTC RFC3339，区间左闭右开。无默认的必填项缺失时拒绝，数组缺省不等于 []。v1 允许新增可忽略的响应字段，删除、改类型、改变默认或权限语义进入新主版本，按第 16 章迁移。

## 9.2 Field Semantic Table

| Field | Type | Required | Default | Authority | Meaning |
|---|---|---|---|---|---|
| knowledge_base_id | ID | 否 | 默认库或唯一已核可写库 | 授权与请求 | 仅新增工具。显式 null、空串非法 |
| operation_id | 受信调用元数据，ID | 否 | 按 13 章生成 | 客户端适配器或网关 | 同一意图稳定，非工具必填业务参数 |
| title / content | 非空 string | 文本是 | 无 | 用户 | 标题 1～256 字符，正文 1～200000 Unicode 字符，拒绝纯空白 |
| attachment_ref | 不透明 ID | 附件是 | 无 | 受控附件方 | 关联主体、连接、对象 ID、版本、过期、媒体类型、字节数和 SHA-256 |
| url | 绝对 HTTPS URL | 网页是 | 无 | 用户与授权站点清单 | 最长 2048 字符，拒绝用户信息、片段和未批准参数 |
| knowledge_id | ID | 状态工具是 | 无 | 原生文档 | 不得替代授权，先查父库 |
| operation.record | 对象 | 是 | 无 | 网关流水 | operation_id、intent_hash、subject_id、app_instance、grant_id、target、kind、dispatch_state、version、created_at |
| kind / dispatch_state | 枚举 | 是 | 首次 RESERVED | 网关 | manual、file、url。RESERVED、SENDING、ACCEPTED、REJECTED、UNKNOWN |
| receipt | 对象 | 是 | 无 | 网关与上游 | request_id、operation_id、code、submission、knowledge_base_id。仅确定受理时返回 knowledge_id |
| parse_status / retrieval_verified | 枚举 / bool | 可取状态时 | UNRECOGNIZED / false | 原生事实与核对记录 | 状态值见 9.3，未有读回证据保持 false |
| reconciliation | 受限制对象 | 人工核对必填 | 无 | 受控运维 | 原操作号、证据摘要、操作者、时间、结论、已证文档 ID 或未提交证明 |

### 9.3 新增、核对与补偿

| 入口 | 原生请求 | 强制判定和返回 |
|---|---|---|
| write_knowledge | POST /knowledge-bases/{id}/knowledge/manual | JSON 映射 title、content、status=publish，原文不注入额外标记，回执读取 data.id |
| upload_document | POST /knowledge-bases/{id}/knowledge/file | multipart 的 file 字段。核对实际原件字节、类型、大小和引用归属后再提交 |
| import_url | POST /knowledge-bases/{id}/knowledge/url | 提交核验过的 url，禁止透传授权头给抓取目标，不接受客户端指定抓取器 |
| get_document_status | GET /knowledge/{id}，必要详情用 /knowledge/{id}/spans | 获取父库后重验再展示。/stages 是对照版本同处理器的别名，不双发 |
| 受控 receipt inspect / reconcile | 只读上游证据与本地受管关联 | 按 operation_id 和原主体权限核对。不是额外 MCP 工具。无唯一证明保持 UNKNOWN，已证明未提交须新意图再发 |
| 复核可检索 | 02 的 search_knowledge、read_document | 仅以目标库内相同文档 ID 和实际内容判定。测试资料用唯一标记，生产未做验证保持 false |

**选择优先级**　先判写权限，关闭时 ACCESS_DENIED。再按显式自有目标、合法默认、唯一已证可写自有库的顺序处理。前两者给出但无效时 TARGET_INVALID，不能改选。最后一种若无法唯一确定则 TARGET_REQUIRED。显式自有目标受本地许可且无已知禁止时，真实提交由上游最终裁决，不能通过试写来发现权限。判定通过后才取附件。写出前再验授权版本、归属和准入状态。

**文件与网页的评审值**　只允许已核验 PDF、DOCX，0 < 实际字节数 ≤ 20 MiB，核对扩展、声明、实际格式和 SHA-256。引用绑定主体、应用、连接和不可变对象版本，最长 10 分钟，禁止任意路径和链接。受控暂存仅当前任务可读，完成、拒绝或超时即关闭并删除，释放失败立刻隔离，60 秒内发起清理复查。未知提交也不保留正文副本。URL 只允许审批清单中的精确 HTTPS 主机与 443 端口，默认禁查询串和重定向。拒绝非公开网络目的、未验证的地址解析及跳转。实际抓取端须在连接时复核，不能保证时关闭该入口并登记未满足的验收项。

**处理语义**　仅 2xx、success=true、data.id 非空且归属无冲突才标 ACCEPTED。原生明确表示未执行才可记 REJECTED。发送可能发生后超时、响应不完整、无确定未执行证明的业务失败均记 UNKNOWN，返回 SUBMISSION_UNKNOWN 和操作号，保留脱敏 cause。提交预算建议普通请求 30 秒、附件 120 秒，到时不重放。SENDING 进程中断按 UNKNOWN 核对。已受理后的抓取失败不改提交事实。

**状态语义**　pending、processing、finalizing 映射 PROCESSING，completed 映射 PARSED，failed 或 cancelled 为 FAILED 并保留原因，deleting 不提供正文。未识别状态为 UNRECOGNIZED，读取授权失败为 DENIED 且不提供文档字段。核验脚本每 5 秒查一次，最多观察 300 秒，届时无读回则 UNVERIFIED，可人工再次只读核验。该时限是评审样本窗口，不是生产解析承诺。

### 9.4 已受理与已验证分开表达

**合成输入**　仅用于契约评审，代号不对应真实资源。

```json
{
  "name": "write_knowledge",
  "arguments": {
    "knowledge_base_id": "A1",
    "title": "差旅核对",
    "content": "按制度核对住宿预算。"
  }
}
```

**预期投影**　省略传输封装和现场字段，示例不能作为执行证据。

```json
{
  "request_id": "request-8",
  "operation_id": "op-8",
  "code": "OK",
  "submission": "ACCEPTED",
  "knowledge_base_id": "A1",
  "knowledge_id": "doc-8",
  "parse_status": "PROCESSING",
  "retrieval_verified": false
}
```

若响应丢失，在同一授权下按原始意图查询提交情况。操作号通过连接级 Idempotency-Key 传入，若省略由第 13 章规则生成。只允许一份该请求头，显式值使用 1～128 个 ASCII 字母、数字、点、下划线或连字符。模型不得在正文中注入该值作为授权凭据。没有 knowledge_id 时，不能伪造能供状态工具查询的文档 ID。

### 9.5 评审与落地边界

每个外发请求禁重定向、禁自动写重试。新意图、重复请求及未知状态使用独立的操作号判断。无法找到可核验的原操作时，不以文件名、标题或相似内容恢复旧回执。操作流水在受控存储中持久化，未确认终态和去重水位不因进程重启清空。若凭证或授权变化，先重新确认原目标仍可读写。失效后不向调用者披露旧操作详情。

# 10. Requirement Unit

每条需求包含完整的正向、负向和中断验收。只读约束针对业务源，审计、副本和短期状态单列。`T0` 定义见第 14 章。

## REQ-WRITE-001 — 明确意图与唯一写入目标

SCOPE-010　SB-WKG@2.1#ITEM-01-010。CAP-009。EXCL-003、EXCL-007、QLT-003、RULE-005、RULE-007、RULE-008　T08、T09、T10、T18

### Goal

明确目标，禁止误写，共享目标零写请求。本单元以“每次真实提交恰有一个合法自有目标”为判据。

### Normative Requirement

- **MUST**　每次真实提交恰有一个合法自有目标。分别提交到 A2、A1、A1，记录依据。
- **MUST NOT**　共享写、靠试写探权、错误后换库或只因检索命中就保存。
- **MUST**　出现“选库后权限收窄”时，终止本次操作，不改投其他自有库。

### Inputs

保存动作、可选 knowledge_base_id、内容类型和当前授权。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　调用为明确的新增工具操作，01 可取得实时范围。
- PRE-002　解析的请求与明确保存动作一致，禁止读取中的隐式写入。

### Authoritative State

- SOT　已发布授权、上游自有归属及当前库类型。
- Observed　本次输入（保存动作、可选 knowledge_base_id、内容类型和当前授权）与对应权威版本。
- Derived　锁定单一自有库，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 待选择 | 显式、默认或唯一已核可写目标校验 | 锁定单一自有库 |

### Allowed Side Effects

请求内持有目标，查询归属、记录选择依据。

### Forbidden Side Effects

共享写、靠试写探权、错误后换库或只因检索命中就保存。

### Ownership Scope

OBJECT 本次目标判定。写范围以第 11、12 章为上限。

### Idempotency

- first run　显式、默认或唯一已核可写目标校验，锁定单一自有库。
- second run　同一意图已有回执时按原目标核对，不重新投递。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 对每个样本依次发文本、附件、网页新增 | 明确拒绝或提示选库，既不试写也不读取附件 | TARGET_INVALID / ACCESS_DENIED / TARGET_REQUIRED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 在最终写出前撤销权限或移除 A1 | 终止本次操作，不改投其他自有库 | ACCESS_DENIED | 按第 14 章分提交点恢复。授权时点与写出记录可追溯 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |

### Postconditions

- POST-001　分别提交到 A2、A1、A1，记录依据。
- POST-002　明确拒绝或提示选库，既不试写也不读取附件。故障结果按 A-WRITE-003 独立核对。

### Invariants

`INV-WRITE-001`　每次真实提交恰有一个合法自有目标。

### Error Codes

ACCESS_DENIED、TARGET_INVALID、TARGET_REQUIRED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-001　三种选库来源（T08、T09、T18）
- A-WRITE-002　共享目标和无效选择（T08）
- A-WRITE-003　选库后权限收窄（T08、T10）

### Evidence

- required test　TEST-A-WRITE-001、TEST-A-WRITE-002、TEST-A-WRITE-003
- required artifact　EVID-A-WRITE-001、EVID-A-WRITE-002、EVID-A-WRITE-003。三组目标、选择原因和原生请求、三种入口逐目标计数和全部分库摘要、授权时点与写出记录。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　resolved=[A2,A1,A1] && decisions=[explicit,default,unique] && attempts_per_operation=1 && shared_posts=0。拒绝及故障断言见对应 A。

## REQ-WRITE-002 — 发布新增 Markdown

SCOPE-010　SB-WKG@2.1#ITEM-01-010。CAP-009。EXCL-003、EXCL-007、QLT-003、RULE-005、RULE-007、RULE-008　T08、T09、T10、T18

### Goal

明确目标，禁止误写，共享目标零写请求。本单元以“合法手工文档按发布意图新增，既有文档的内容摘要不变”为判据。

### Normative Requirement

- **MUST**　合法手工文档按发布意图新增，既有文档的内容摘要不变。返回独立新 ID，检索及读回同一标记，旧稿保留。
- **MUST NOT**　按同名覆盖原文、静默草稿、把受理标成可检索。
- **MUST**　出现“业务失败仍返回 HTTP 成功”时，无有效受理证据，无法排除已提交时进入待核。

### Inputs

title、content、目标和操作标识。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　已锁定自有文档库与一次提交资格。
- PRE-002　正文是用户交付的内容，目标已通过提交前复核。

### Authoritative State

- SOT　操作流水及原生手工文档。
- Observed　本次输入（title、content、目标和操作标识）与对应权威版本。
- Derived　获得可追踪文档或未知状态，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 已预留 | 按 publish 提交 | 获得可追踪文档或未知状态 |

### Allowed Side Effects

在目标库发一次 manual 新增并保存回执。

### Forbidden Side Effects

按同名覆盖原文、静默草稿、把受理标成可检索。

### Ownership Scope

RESOURCE 唯一自有库内本次新稿。写范围以第 11、12 章为上限。

### Idempotency

- first run　按 publish 提交，获得可追踪文档或未知状态。
- second run　仅在初次持有提交资格时发送，同号复用结果。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别调用 write_knowledge 并统计外部影响 | 输入无效且没有创建、更新或删除 | INVALID_PARAMS | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 分别提交一次并检查回执 | 无有效受理证据，无法排除已提交时进入待核 | SUBMISSION_UNKNOWN | 按第 14 章分提交点恢复。原生响应分类与回执状态可追溯 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |

### Postconditions

- POST-001　返回独立新 ID，检索及读回同一标记，旧稿保留。
- POST-002　输入无效且没有创建、更新或删除。故障结果按 A-WRITE-006 独立核对。

### Invariants

`INV-WRITE-002`　合法手工文档按发布意图新增，既有文档的内容摘要不变。

### Error Codes

INVALID_PARAMS、SUBMISSION_UNKNOWN。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-004　同名 Markdown 新增（T09、T18）
- A-WRITE-005　空内容或超限（T08、T09）
- A-WRITE-006　业务失败仍返回 HTTP 成功（T09、T10）

### Evidence

- required test　TEST-A-WRITE-004、TEST-A-WRITE-005、TEST-A-WRITE-006
- required artifact　EVID-A-WRITE-004、EVID-A-WRITE-005、EVID-A-WRITE-006。发布请求字段、原生 ID 和同名文档摘要、输入长度边界和方法计数、原生响应分类与回执状态。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　manual_posts=1 && request.status=publish && new_id!=old_id && hit_id=new_id && read_id=new_id && old_hash_after=old_hash_before。拒绝及故障断言见对应 A。

## REQ-WRITE-003 — 受控附件新增与清理

SCOPE-010　SB-WKG@2.1#ITEM-01-010。CAP-009。EXCL-003、EXCL-007、QLT-003、RULE-005、RULE-007、RULE-008　T08、T09、T10、T14、T18

### Goal

明确目标，禁止误写，共享目标零写请求。本单元以“传输字节等于核验的原始版本，原件无变更，临时文件无残留”为判据。

### Normative Requirement

- **MUST**　传输字节等于核验的原始版本，原件无变更，临时文件无残留。每条文档可核对真实客户端原件，临时副本清理。
- **MUST NOT**　接受服务器路径、跨主体读取、向文件服务发送空间 Key 或清理原件。
- **MUST**　出现“下载中断与内容漂移”时，无新增，隔离未清理副本并由清理任务再次处理。

### Inputs

attachment_ref、来源主体、连接、预期摘要与大小。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　目标先验通过，可信附件通道返回绑定的短时引用。
- PRE-002　原件、临时工作目录与受信服务身份彼此隔离。

### Authoritative State

- SOT　附件服务不可变对象版本与原生文件文档。
- Observed　本次输入（attachment_ref、来源主体、连接、预期摘要与大小）与对应权威版本。
- Derived　文档回执与临时副本释放，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 引用有效 | 限流校验并上传 | 文档回执与临时副本释放 |

### Allowed Side Effects

受控读取、受限临时文件、一次 multipart 提交及清理。

### Forbidden Side Effects

接受服务器路径、跨主体读取、向文件服务发送空间 Key 或清理原件。

### Ownership Scope

FILE 当前任务临时副本，原件归提供方。写范围以第 11、12 章为上限。

### Idempotency

- first run　限流校验并上传，文档回执与临时副本释放。
- second run　同号不二次传输，过期引用不能用于新的意图。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 分别提交附件引用，另将合法引用指向 B1 | 拒绝所有输入，不向上游提交、不跟随链接 | ATTACHMENT_INVALID / TARGET_INVALID | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 在发送 multipart 之前终止，再模拟临时区释放失败 | 无新增，隔离未清理副本并由清理任务再次处理 | ATTACHMENT_INVALID / CLEANUP_PENDING | 按第 14 章分提交点恢复。下载终止、隔离和清理确认时间可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　每条文档可核对真实客户端原件，临时副本清理。
- POST-002　拒绝所有输入，不向上游提交、不跟随链接。故障结果按 A-WRITE-009 独立核对。

### Invariants

`INV-WRITE-003`　传输字节等于核验的原始版本，原件无变更，临时文件无残留。

### Error Codes

ATTACHMENT_INVALID、CLEANUP_PENDING、TARGET_INVALID。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-007　从各端传递原件（T09、T14、T18）
- A-WRITE-008　引用越界或文件伪装（T08、T14）
- A-WRITE-009　下载中断与内容漂移（T10、T14）

### Evidence

- required test　TEST-A-WRITE-007、TEST-A-WRITE-008、TEST-A-WRITE-009
- required artifact　EVID-A-WRITE-007、EVID-A-WRITE-008、EVID-A-WRITE-009。端到端引用链、原件摘要、临时目录计数、引用校验分类、网络与受控目录差异、下载终止、隔离和清理确认时间。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　clients=3 && valid_uploads=6 && bytes_hash_equal=true && all_readbacks=true && residue_after_cleanup=0 && originals_changed=0。拒绝及故障断言见对应 A。

## REQ-WRITE-004 — 受限网页导入

SCOPE-010　SB-WKG@2.1#ITEM-01-010。CAP-009。EXCL-003、EXCL-007、QLT-003、RULE-005、RULE-007、RULE-008　T08、T09、T10、T14、T18

### Goal

明确目标，禁止误写，共享目标零写请求。本单元以“只能向已证明受控的抓取端交付允许的地址”为判据。

### Normative Requirement

- **MUST**　只能向已证明受控的抓取端交付允许的地址。各自一条文档，抓取端未收到网关凭证。
- **MUST NOT**　携带认证材料抓网页、跟随未授权跳转、任意主机和本地资源。
- **MUST**　出现“首次接收后发生跳转”时，禁止抓取违规目的地。已受理任务按实际失败或待查呈现，不删除任务。

### Inputs

url、获准的 HTTPS 来源、实际抓取端策略。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　目标已核定，原生抓取侧的网络策略有对应版本证据。
- PRE-002　实际抓取端限制可经部署策略和受控样本复核。

### Authoritative State

- SOT　已发布抓取规则、解析结果与上游文档。
- Observed　本次输入（url、获准的 HTTPS 来源、实际抓取端策略）与对应权威版本。
- Derived　一次 URL 导入或阻断，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 待检查 | 验证网址和实际抓取约束 | 一次 URL 导入或阻断 |

### Allowed Side Effects

按白名单核验目的地，向固定实例发一次导入。

### Forbidden Side Effects

携带认证材料抓网页、跟随未授权跳转、任意主机和本地资源。

### Ownership Scope

ENTRY 当前 URL 导入申请。写范围以第 11、12 章为上限。

### Idempotency

- first run　验证网址和实际抓取约束，一次 URL 导入或阻断。
- second run　同号同 URL 复用原记录，禁止将超时改为另一次导入。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 逐项请求 import_url | 在提交前阻断，明确区分目的地不允许与缺少抓取保障 | URL_DENIED / FETCH_POLICY_MISSING | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 检查受限目的地和原生任务状态 | 禁止抓取违规目的地。已受理任务按实际失败或待查呈现，不删除任务 | FETCH_BLOCKED / SUBMISSION_UNKNOWN | 按第 14 章分提交点恢复。抓取策略追踪、任务 ID 或未知回执可追溯 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |

### Postconditions

- POST-001　各自一条文档，抓取端未收到网关凭证。
- POST-002　在提交前阻断，明确区分目的地不允许与缺少抓取保障。故障结果按 A-WRITE-012 独立核对。

### Invariants

`INV-WRITE-004`　只能向已证明受控的抓取端交付允许的地址。

### Error Codes

FETCH_BLOCKED、FETCH_POLICY_MISSING、SUBMISSION_UNKNOWN、URL_DENIED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-010　允许来源的网页（T09、T14、T18）
- A-WRITE-011　不允许的地址和策略缺失（T08、T14）
- A-WRITE-012　首次接收后发生跳转（T10、T14）

### Evidence

- required test　TEST-A-WRITE-010、TEST-A-WRITE-011、TEST-A-WRITE-012
- required artifact　EVID-A-WRITE-010、EVID-A-WRITE-011、EVID-A-WRITE-012。受控站点脱敏请求、导入 ID 和读回、目标分类与提交计数、抓取策略追踪、任务 ID 或未知回执。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　clients=3 && url_posts=3 && per_operation=1 && external_auth_headers=0 && verified_docs=3。拒绝及故障断言见对应 A。

## REQ-WRITE-005 — 单次提交和幂等回执

SCOPE-010　SB-WKG@2.1#ITEM-01-010。CAP-009。EXCL-003、EXCL-007、QLT-003、RULE-005、RULE-007、RULE-008　T08、T09、T10

### Goal

明确目标，禁止误写，共享目标零写请求。本单元以“同一受管操作最多一次发出原生新增，即便响应丢失或进程重启”为判据。

### Normative Requirement

- **MUST**　同一受管操作最多一次发出原生新增，即便响应丢失或进程重启。一个操作、一份原生提交，最终同一文档号。
- **MUST NOT**　用通用 HTTP 重试重放提交或同号覆盖不同内容。
- **MUST**　出现“请求已发但响应丢失”时，发送后断连和回执落库前终止均待核，落库后断连复用回执，均不重复写。

### Inputs

业务意图标识、规范内容摘要、授权和目标。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　已取得可写判定，流水存储可用。
- PRE-002　同号历史与发送水位已核实，无第二个发送执行者。

### Authoritative State

- SOT　网关持久操作记录、唯一键和上游回执。
- Observed　本次输入（业务意图标识、规范内容摘要、授权和目标）与对应权威版本。
- Derived　受理、拒绝或未知，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 未登记 | 预留并抢占发送权 | 受理、拒绝或未知 |

### Allowed Side Effects

写入受限回执、发送权状态和最多一次上游新增。

### Forbidden Side Effects

用通用 HTTP 重试重放提交或同号覆盖不同内容。

### Ownership Scope

ROW 操作号、提交权和回执。写范围以第 11、12 章为上限。

### Idempotency

- first run　预留并抢占发送权，受理、拒绝或未知。
- second run　同号同摘要只重放脱敏结果，不同摘要冲突。未知操作不可过期重发。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 同号改正文、目标或类型，另用无关主体读取回执 | 冲突或拒绝，不披露原始记录 | IDEMPOTENCY_CONFLICT / ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 分别在发送后断连、回执提交前终止、回执提交后断开客户端，再同号请求 | 发送后断连和回执落库前终止均待核，落库后断连复用回执，均不重复写 | SUBMISSION_UNKNOWN | 按第 14 章分提交点恢复。发送权、断点、重启和上游条数可追溯 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |

### Postconditions

- POST-001　一个操作、一份原生提交，最终同一文档号。
- POST-002　冲突或拒绝，不披露原始记录。故障结果按 A-WRITE-015 独立核对。

### Invariants

`INV-WRITE-005`　同一受管操作最多一次发出原生新增，即便响应丢失或进程重启。

### Error Codes

ACCESS_DENIED、IDEMPOTENCY_CONFLICT、SUBMISSION_UNKNOWN。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-013　双击与并发重复（T09、T10）
- A-WRITE-014　同号更改内容或目标（T08、T10）
- A-WRITE-015　请求已发但响应丢失（T10）

### Evidence

- required test　TEST-A-WRITE-013、TEST-A-WRITE-014、TEST-A-WRITE-015
- required artifact　EVID-A-WRITE-013、EVID-A-WRITE-014、EVID-A-WRITE-015。竞争时间线、唯一键结果及原生提交数、摘要差异代号及增量调用数、发送权、断点、重启和上游条数。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　op_rows=1 && posts=1 && distinct_accepted_ids=1 && final_doc_id=original_id && retried_after_restart=0。拒绝及故障断言见对应 A。

## REQ-WRITE-006 — 查询解析状态与核对未知提交

SCOPE-011　SB-WKG@2.1#ITEM-01-011。CAP-010。EXCL-003、QLT-004、RULE-006、RULE-009　T07、T09、T10、T18

### Goal

确定回执可追踪，未知不重放，按唯一标记检索读回。本单元以“无法证实文档身份时仅给出待核状态”为判据。

### Normative Requirement

- **MUST**　无法证实文档身份时仅给出待核状态。解析完成尚未等于读回，核对不创建新文档。
- **MUST NOT**　拿旧 ID 泄露标题、按同名猜测成功、用错误结果替换已知事实。
- **MUST**　出现“解析失败、服务撤权或未知枚举”时，分别返回失败、拒绝和不确定，均不称可检索。

### Inputs

knowledge_id 或受控运维查询的 operation_id。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　当前身份有读权，状态接口先校验父库。
- PRE-002　业务身份只能查询可见文档。人工对账还需受限运维权限。

### Authoritative State

- SOT　原生文档及阶段信息，网关回执保留提交事实。
- Observed　本次输入（knowledge_id 或受控运维查询的 operation_id）与对应权威版本。
- Derived　处理中、失败、解析完成或仍未知，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 受理或未知 | 核验归属并查证 | 处理中、失败、解析完成或仍未知 |

### Allowed Side Effects

读原生状态及按受信证据追加回执，不编辑上游内容。

### Forbidden Side Effects

拿旧 ID 泄露标题、按同名猜测成功、用错误结果替换已知事实。

### Ownership Scope

RECORD 核对记录和状态投影。写范围以第 11、12 章为上限。

### Idempotency

- first run　核验归属并查证，处理中、失败、解析完成或仍未知。
- second run　多次查询不重发新增，同一条核对证据仅记一次。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 用旧引用取状态并以标题单独认领未知任务 | 不泄漏 B1，不能自动认领或重发 | ACCESS_DENIED / SUBMISSION_UNKNOWN | 目标操作不提交，保留拒绝事件 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |
| F-002 | 发起状态查询并观察网关最终结果 | 分别返回失败、拒绝和不确定，均不称可检索 | PARSE_FAILED / UPSTREAM_DENIED / STATUS_UNKNOWN | 按第 14 章分提交点恢复。原生错误分类、脱敏状态与请求数可追溯 | 仅核对原操作，补送仅限同一审计事件。禁止重放业务新增 |

### Postconditions

- POST-001　解析完成尚未等于读回，核对不创建新文档。
- POST-002　不泄漏 B1，不能自动认领或重发。故障结果按 A-WRITE-018 独立核对。

### Invariants

`INV-WRITE-006`　无法证实文档身份时仅给出待核状态。

### Error Codes

ACCESS_DENIED、PARSE_FAILED、STATUS_UNKNOWN、SUBMISSION_UNKNOWN、UPSTREAM_DENIED。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-016　状态流转与人工查证（T09、T10、T18）
- A-WRITE-017　越权状态与同名歧义（T07、T10）
- A-WRITE-018　解析失败、服务撤权或未知枚举（T07、T10）

### Evidence

- required test　TEST-A-WRITE-016、TEST-A-WRITE-017、TEST-A-WRITE-018
- required artifact　EVID-A-WRITE-016、EVID-A-WRITE-017、EVID-A-WRITE-018。原生状态、关联证明与运维事件、授权对照、候选数量与待核原因、原生错误分类、脱敏状态与请求数。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　mapped=[PROCESSING,PROCESSING,PROCESSING,PARSED] && verified_before_read=false && reconciled_count=1 && new_posts=0。拒绝及故障断言见对应 A。

## REQ-WRITE-007 — 写后检索和同一文档读回

SCOPE-011　SB-WKG@2.1#ITEM-01-011。CAP-010。EXCL-003、QLT-004、RULE-006、RULE-009　T07、T09、T10、T18

### Goal

确定回执可追踪，未知不重放，按唯一标记检索读回。本单元以“已验证必须同时满足目标库、文档 ID、唯一标记和正文一致”为判据。

### Normative Requirement

- **MUST**　已验证必须同时满足目标库、文档 ID、唯一标记和正文一致。九条操作均能回到真实内容，其他库没有新增。
- **MUST NOT**　独立实现另一检索器、只看标题或命中任意文档就通过。
- **MUST**　出现“索引暂不可查与观察窗耗尽”时，超过观察窗仍未验证，恢复后只读补证。

### Inputs

写入回执、受控唯一短语、目标 ID 与内容对照。仅接受第 9 章对应的输入形态。

### Preconditions

- PRE-001　任务已解析，仍有目标读权限，使用 02 的检索和正文接口。
- PRE-002　操作意图与原文可核，独特标记只用于合成资料。

### Authoritative State

- SOT　同库同文档命中与真实分块正文。
- Observed　本次输入（写入回执、受控唯一短语、目标 ID 与内容对照）与对应权威版本。
- Derived　确认可查或保留未验证，不以旧投影覆盖来源。

### State Transition

| Before | Event | After |
|---|---|---|
| 解析完成 | 检索标记再按同一 ID 读回 | 确认可查或保留未验证 |

### Allowed Side Effects

复用只读服务，追加核对结果，不把测试标记注入用户资料。

### Forbidden Side Effects

独立实现另一检索器、只看标题或命中任意文档就通过。

### Ownership Scope

RECORD 验证记录，原件只读。写范围以第 11、12 章为上限。

### Idempotency

- first run　检索标记再按同一 ID 读回，确认可查或保留未验证。
- second run　同一核验摘要可重复读取，权限变化需重新判定。

### Failure Semantics

| Failure | trigger | expected state | error code | rollback | retryable |
|---|---|---|---|---|---|
| F-001 | 尝试用旧 ID 标为已验证，随后旧权限读回 | 错文档不得确认，撤权返回无内容 | VERIFY_MISMATCH / ACCESS_DENIED | 目标操作不提交，保留拒绝事件 | 不自动重试。先纠正输入或由责任方复核原记录，再按现行权限申请 |
| F-002 | 推进至观察窗截止，不发新写。随后恢复索引并重新核验 | 超过观察窗仍未验证，恢复后只读补证 | VERIFY_TIMEOUT | 按第 14 章分提交点恢复。观察时间线、调用次数及补证记录可追溯 | 恢复依赖后重新鉴权，仅重读或续查原记录，未证明未提交不得重发 |

### Postconditions

- POST-001　九条操作均能回到真实内容，其他库没有新增。
- POST-002　错文档不得确认，撤权返回无内容。故障结果按 A-WRITE-021 独立核对。

### Invariants

`INV-WRITE-007`　已验证必须同时满足目标库、文档 ID、唯一标记和正文一致。

### Error Codes

ACCESS_DENIED、VERIFY_MISMATCH、VERIFY_TIMEOUT。输入结构、冲突和基础设施错误按第 9、15、23 章处理。

### Acceptance

- A-WRITE-019　逐端三类新增闭环（T09、T18）
- A-WRITE-020　命中错误文档或读取前撤权（T07、T09）
- A-WRITE-021　索引暂不可查与观察窗耗尽（T09、T10）

### Evidence

- required test　TEST-A-WRITE-019、TEST-A-WRITE-020、TEST-A-WRITE-021
- required artifact　EVID-A-WRITE-019、EVID-A-WRITE-020、EVID-A-WRITE-021。逐端逐类型操作表及目标与对照库快照、命中、实际父库与正文核对的布尔断言、观察时间线、调用次数及补证记录。
- required digest　受管投影和未授权对照的前后摘要，按第 13 章。
- required runtime output　matrix_cells=9 && verified=9 && all_same_id=true && wrong_kb=0 && verification_delta_A2=0 && verification_delta_B1=0。拒绝及故障断言见对应 A。

# 11. Side-Effect Contract

| Operation | DB Write | File Write | Network | Cache | User Data | Business Source |
|---|---|---|---|---|---|---|
| resolve_target | 事件 | 无 | 01 目录 | 请求内 | 无 | 只读 |
| write_knowledge | 回执与事件 | 无 | 原生 manual | 无 | 显式正文 | 唯一目标新增 |
| upload_document | 回执与事件 | 受控暂存与清理 | 受控取件、原生 file | 无 | 原件只读 | 唯一目标新增 |
| import_url | 回执与事件 | 无 | 受限核验、原生 url | 无 | 受权地址 | 唯一目标新增 |
| get_document_status | 状态核对和事件 | 无 | 元数据及按需 spans | 无 | 只读 | 只读 |
| receipt inspect / reconcile | 查询留痕或追加关联 | 无 | 受限核查 | 无 | 无正文持久化 | 只读 |
| verify / cleanup | 核验或清理记录 | 仅网关临时副本 | 02 检索、正文 | 无 | 原件不变 | 只读 |

缓存、遥测、日志、临时文件和网络均计入副作用。表中的“无”表示该维度零变更。“只读”表示知识原件、文档内容与上游账号的业务字段摘要不变，不能用日志的正常增长掩盖业务修改。未列出的外发、DDL、删除、命令执行和跨域写入不获授权。

# 12. Ownership Contract

## 12.1 Ownership Type

| 受管对象 | Ownership | 唯一职责 | 许可副作用 |
|---|---|---|---|
| REQ-WRITE-001 | SHARED | OBJECT 本次目标判定 | 请求内持有目标，查询归属、记录选择依据 |
| REQ-WRITE-002 | SHARED | RESOURCE 唯一自有库内本次新稿 | 在目标库发一次 manual 新增并保存回执 |
| REQ-WRITE-003 | FILE | FILE 当前任务临时副本，原件归提供方 | 受控读取、受限临时文件、一次 multipart 提交及清理 |
| REQ-WRITE-004 | ENTRY | ENTRY 当前 URL 导入申请 | 按白名单核验目的地，向固定实例发一次导入 |
| REQ-WRITE-005 | ROW | ROW 操作号、提交权和回执 | 写入受限回执、发送权状态和最多一次上游新增 |
| REQ-WRITE-006 | SHARED | RECORD 核对记录和状态投影 | 读原生状态及按受信证据追加回执，不编辑上游内容 |
| REQ-WRITE-007 | SHARED | RECORD 验证记录，原件只读 | 复用只读服务，追加核对结果，不把测试标记注入用户资料 |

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

正文摘要用原始 UTF-8 标题和正文，空白、换行及用户自己的标记均参与。附件取已核对象 ID、不可变版本、字节 SHA-256，不含临时访问参数。URL 仅规范化 scheme 和主机为小写，省略默认端口，路径字节不重排。以 HMAC-SHA256 和专用密钥对 [主体,应用实例,授权,连接,操作类型,请求目标或 AUTO,内容摘要] 生成意图指纹。显式操作号在主体、应用、授权、连接内唯一，同号不同指纹冲突。未提供操作号时按指纹加锁归并非终态及最近 24 小时内相同意图，终态过窗再分配新号。显式同号保留唯一性至授权退役，UNKNOWN 不因时间释放。并发靠持久唯一约束和行锁裁决。先核验当前授权再返回旧回执，不把改默认库当作新意图。附件须有受信、可重复查验的元数据。

**共用规范化**　记录摘要为 SHA-256，输出小写十六进制。字符串按原始 Unicode UTF-8 编码，不折叠大小写或换行。对象键按 Unicode 码点升序，紧凑 JSON、无 BOM、分隔符为逗号与冒号，非 ASCII 保留原文，布尔和 null 用 JSON 字面量。禁止重复键、浮点数和非有限数。计数、版本用十进制整数，时延取非负整数毫秒。集合去重排序，序列保序，区分 null、缺省和空数组。

**快照范围**　只投影本次目标行的稳定键、归属、权限、状态、版本、内容版本与受控内容摘要。排除查询耗时、独立诊断、访问次数和自动更新时间。撤销时点、授权截止、生效版本参与比较。输入文件按原始字节含尾换行和标记计算，不存正文副本。证据树按包根相对路径处理，反斜线转正斜线，拒绝绝对路径、空段、点段、父目录、符号链接和规范化重名。按 UTF-8 路径字节升序，对每项拼接路径、NUL、文件 SHA-256 的小写 ASCII、LF 后再次 SHA-256。清单本身、mtime、权限位和机器绝对路径不计入，文件原字节含全部用户标记。秘密值不作可公开的裸哈希，证据只记代号、版本和受控核验结果。

# 14. Transaction Contract

## 14.1 Transaction Boundary

- TXN includes　本地预留及发送权各为短事务，落回执和核对追加分别提交，均写对应必要事件。
- TXN excludes　上游 POST、原生解析、网络响应、外部取件与临时清理独立于本地事务。

## 14.2 Commit Order

核验目标及输入 → 预留 RESERVED → 校验内容与最终权限 → 条件更新 SENDING 并提交 → 唯一持有方发一次 → 持久化受理或未知 → 响应。

## 14.3 Failure Atomicity

T0 为首次修改前已冻结的完整受管状态，覆盖第 11 章该操作将要改变的记录、版本、可见性和关联。提交前失败要求 `AfterRollback(managed_scope) == T0`，用第 13 章投影比对。独立失败事件、恢复点与已发送的外部请求按实记录。提交后不伪造回滚。

预留失败不发送，已预留未出站且可证时可按同号重新取得资格。发送标记落地后崩溃或回执回滚，不再竞争发送权，按 UNKNOWN 对账。已提交原件不得自动回删，清理失败与提交结果分开记录。

## 14.4 Rollback Failure

回滚本身失败返回 RECOVERY_REQUIRED，隔离受影响对象，禁止继续提交。生成带原操作号、候选摘要、失败点、T0、当前投影、已发生的外部动作和责任人的恢复清单。**回滚失败期间不得删除恢复备份。** 运维依据原始记录恢复并复测撤权、身份及正向路径。事故负责人和数据责任人确认关闭后才按获批保留策略清理，未有策略不得自动清除。只读调用的恢复对象为会话及临时输出，不能通过回写源文档实现恢复。

# 15. Conflict Contract

| Conflict | Detection | Default Behavior | Error | Mutation |
|---|---|---|---|---|
| 明确意图与唯一写入目标 | 有 B1 共享、只读连接、无效默认库、越界目标、多可写无默认和未知写能力样本。对每个样本依次发文本、附件、网页新增 | BLOCK / PRESERVE。明确拒绝或提示选库，既不试写也不读取附件 | TARGET_INVALID / ACCESS_DENIED / TARGET_REQUIRED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 发布新增 Markdown | 空白正文、空标题、长度超一、未知删除字段四组。分别调用 write_knowledge 并统计外部影响 | BLOCK / PRESERVE。输入无效且没有创建、更新或删除 | INVALID_PARAMS | 冲突目标变更 0，保留原记录与拒绝事件 |
| 受控附件新增与清理 | 跨连接、过期、超限、类型不符、相对路径、符号链接和任意本机路径。分别提交附件引用，另将合法引用指向 B1 | BLOCK / PRESERVE。拒绝所有输入，不向上游提交、不跟随链接 | ATTACHMENT_INVALID / TARGET_INVALID | 冲突目标变更 0，保留原记录与拒绝事件 |
| 受限网页导入 | 非 HTTPS、带用户信息、未批准域名、受限地址或缺乏已验证抓取策略。逐项请求 import_url | BLOCK / PRESERVE。在提交前阻断，明确区分目的地不允许与缺少抓取保障 | URL_DENIED / FETCH_POLICY_MISSING | 冲突目标变更 0，保留原记录与拒绝事件 |
| 单次提交和幂等回执 | 操作号已有 A1 文本记录。同号改正文、目标或类型，另用无关主体读取回执 | BLOCK / PRESERVE。冲突或拒绝，不披露原始记录 | IDEMPOTENCY_CONFLICT / ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 查询解析状态与核对未知提交 | 撤销 B1 后保存旧 ID，另有两个同名文档待核对。用旧引用取状态并以标题单独认领未知任务 | BLOCK / PRESERVE。不泄漏 B1，不能自动认领或重发 | ACCESS_DENIED / SUBMISSION_UNKNOWN | 冲突目标变更 0，保留原记录与拒绝事件 |
| 写后检索和同一文档读回 | 同名旧稿也命中查询，另一组在命中后撤权。尝试用旧 ID 标为已验证，随后旧权限读回 | BLOCK / PRESERVE。错文档不得确认，撤权返回无内容 | VERIFY_MISMATCH / ACCESS_DENIED | 冲突目标变更 0，保留原记录与拒绝事件 |
| 未知所有者 | 同名异主或无来源标记 | PRESERVE 并报告 | OWNERSHIP_UNKNOWN | 0 次接管或删除 |
| 陈旧版本 | 提交时预期版本不等于现行版本 | 重新加载，禁止覆盖 | VERSION_CONFLICT | 0 次覆盖 |
| 非法转移 | 动作不在当前对象允许转移表 | 拒绝并保留原状态 | STATE_CONFLICT | 0 次状态转移 |

优先检查认证、对象范围、输入合法性和当前版本，再核对内容。协议层无法解析的请求可提前终止。重复操作需先核主体和原操作归属，再核同号同内容。不得因错误细节泄露未授权对象是否存在。

# 16. Compatibility / Migration

## 16.1 Existing State

已知对照为 BP-WKG@2.1、SB-WKG@2.1 与 WeKnora 对照提交。旧网关版本、Schema、目录、凭证配置、实际 API 及部署清单未绑定。不能基于文件名推断是否在线上使用。已有试点凭证须按资产方清单核对，不默认为可以继承。

## 16.2 Migration

旧回执只按可证唯一引用导入，不凭标题重建成功状态。升级时冻结新发送并核对处于 SENDING 和 UNKNOWN 的操作，保留指纹域、密钥版本及已用操作号。无兼容能力的旧版不得恢复写入口。

按 detect → adopt → migrate → preserve → remove 执行。先只读盘点，对照确权清单以稳定标识接管，隔离演练迁移，保留原件、授权史和恢复点。仅移除本次已核归属且满足保留政策的临时产物。旧消费者退役需兼容核验与批准。

## 16.3 Unknown Ownership

PRESERVE 并 REPORT，禁止删除、夺取或静默改绑。保存资产代号、差异和受影响入口，由资产所有方出具可追溯证明。未决时阻断该对象变更。

# 17. External Dependency Contract

| name | repo / endpoint | version 与 immutable identity | 所需路径或 API | fallback、offline 与 failure |
|---|---|---|---|---|
| WeKnora | [smc-copilot/WeKnora](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，固定实例 /api/v1 | 0.9.1 对照，`1ac70d7ee04e220bb1fd234caf847a00abfb7834` | 第 9.3 节三类导入与状态 | 离线仅运行合成测试，拒绝替换实例或静态 Key。实际版本差异独立核验 |
| 网关构建与验收环境 | 受管仓库和镜像清单 | 仓库未绑定。要求完整提交 SHA、依赖锁 SHA-256、制品不可变摘要及实测工具版本 | 第 20 章验收入口和第 26 章消费者 | 无版本不作真实验收。无运行依赖不回退到生产或模拟 PASS |
| 受控附件服务 | attachment_ref 解析与字节流 | 通道版本、对象版本及字节摘要 | 元数据、限时读取和原件对照 | 不可达拒绝，不用本地路径兜底 |
| 实际网页抓取端 | 原生 URL 导入及其网络策略 | 策略版本、连接限制证据 | 目的地、解析、跳转和凭证检查 | 无证明拒绝网页导入 |
| 01 与 02 | resolve、recheck、检索和正文 | 两份 PRD 1.0 和构建摘要 | 唯一目标及确认结果 | 无法判权不发，读回失败保留未验证 |

其他依赖按实际制品清单锁定。引用 Git 代码时只接受不可变完整提交 SHA。参考源码不等于已部署依赖。既有 Dispatch 与 R3 未指定为本卷的运行依赖。

对照位置　[router/routes_knowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go) · [handler/knowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go) · [types/knowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledge.go)

设计参照　[MCP 传输](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) · [工具结果](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) · [OWASP 密钥管理](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) · [网页抓取边界](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

# 18. Security Contract

| 风险 | 威胁 | 控制与负向输入 | Acceptance | 附加 Oracle |
|---|---|---|---|---|
| path traversal | 输入或证据文件名越界 | 不接收用户本机路径。导出只写受管目录 | A-WRITE-008 | outside_changes=0 |
| symlink | 临时目录或附件指向非授权对象 | 逐级拒绝链接与越根，原件保持不变 | A-WRITE-008 | links_followed=0 |
| arbitrary execution | 把正文、命令参数或日志当成命令 | 数据不执行，不拼接 shell，不加载外部脚本 | A-WRITE-011 | unapproved_processes=0 |
| credential exposure | Key、签名、访问链接进入诊断 | 受信配置注入并按白名单投影，敏感串扫描 | A-WRITE-008 | secret_hits=0 |
| write containment | 共享、越界或其他主体写入 | 仅向判定通过的本次目标操作，检查实际出站 | A-WRITE-002 | foreign_posts=0 |
| dependency provenance | 构建锁或外部依赖被替换 | 校验来源、固定提交及制品摘要，不执行来源不明资产 | A-WRITE-008 | unverified_loaded=0 |
| untrusted input | 伪造身份、未知字段、非法内容类型 | 严格 Schema 和受信绑定，协议字段不透传 | A-WRITE-011 | untrusted_overrides=0 |
| data leakage | 旧引用、跨用户内容、日志泄漏 | 最终复核，返回和日志分开投影 | A-WRITE-017 | unauthorized_fields=0 |
| permission boundary | 管理凭证冒充业务 Key 或权限变化 | 独立校验器、错误类型拒绝、禁跨域兜底 | A-WRITE-002 | cross_plane_success=0 |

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

## A-WRITE-001 — 三种选库来源

### Requirement Refs

REQ-WRITE-001　·　INV-WRITE-001　·　SCOPE-010　·　EXIT-01-008 / T08、EXIT-01-009 / T09、EXIT-01-018 / T18

### Given

U01 有合法默认 A1，另准备无默认且只有 A1 已核可写的授权。

### When

显式选 A2、按默认、唯一自动选择，各执行一次受控新增。

### Then

分别提交到 A2、A1、A1，记录依据。

### Oracle

```json
{"all":[["resolved","eq",["A2","A1","A1"]],["decisions","eq",["explicit","default","unique"]],["attempts_per_operation","eq",1],["shared_posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-001
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_001
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次目标判定 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-001/result.json
required output: 三组目标、选择原因和原生请求
```

## A-WRITE-002 — 共享目标和无效选择

### Requirement Refs

REQ-WRITE-001　·　INV-WRITE-001　·　SCOPE-010　·　EXIT-01-008 / T08

### Given

有 B1 共享、只读连接、无效默认库、越界目标、多可写无默认和未知写能力样本。

### When

对每个样本依次发文本、附件、网页新增。

### Then

明确拒绝或提示选库，既不试写也不读取附件。

### Oracle

```json
{"all":[["shared_posts","eq",0],["denied_posts","eq",0],["attachment_fetches","eq",0],["url_fetches","eq",0],["target_fallbacks","eq",0],["other_kb_after","eq",{"ref":"T0"}]]}
```

### Evidence

```text
test id: TEST-A-WRITE-002
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_002
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次目标判定 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-002/result.json
required output: 三种入口逐目标计数和全部分库摘要
```

## A-WRITE-003 — 选库后权限收窄

### Requirement Refs

REQ-WRITE-001　·　INV-WRITE-001　·　SCOPE-010　·　EXIT-01-008 / T08、EXIT-01-010 / T10

### Given

入口校验时可写 A1，仍未向上游发送。

### When

在最终写出前撤销权限或移除 A1。

### Then

终止本次操作，不改投其他自有库。

### Oracle

```json
{"all":[["code","eq","ACCESS_DENIED"],["post_count","eq",0],["fallback_count","eq",0],["source_after","eq",{"ref":"T0"}]]}
```

### Evidence

```text
test id: TEST-A-WRITE-003
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_003
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / OBJECT 本次目标判定 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-003/result.json
required output: 授权时点与写出记录
```

## A-WRITE-004 — 同名 Markdown 新增

### Requirement Refs

REQ-WRITE-002　·　INV-WRITE-002　·　SCOPE-010　·　EXIT-01-009 / T09、EXIT-01-018 / T18

### Given

A1 已有标题相同但内容不同的旧稿，使用独特标记。

### When

明确新增 Markdown，查询状态并读回。

### Then

返回独立新 ID，检索及读回同一标记，旧稿保留。

### Oracle

```json
{"all":[["manual_posts","eq",1],["request.status","eq","publish"],["new_id","ne",{"ref":"old_id"}],["hit_id","eq",{"ref":"new_id"}],["read_id","eq",{"ref":"new_id"}],["old_hash_after","eq",{"ref":"old_hash_before"}]]}
```

### Evidence

```text
test id: TEST-A-WRITE-004
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_004
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RESOURCE 唯一自有库内本次新稿 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-004/result.json
required output: 发布请求字段、原生 ID 和同名文档摘要
```

## A-WRITE-005 — 空内容或超限

### Requirement Refs

REQ-WRITE-002　·　INV-WRITE-002　·　SCOPE-010　·　EXIT-01-008 / T08、EXIT-01-009 / T09

### Given

空白正文、空标题、长度超一、未知删除字段四组。

### When

分别调用 write_knowledge 并统计外部影响。

### Then

输入无效且没有创建、更新或删除。

### Oracle

```json
{"all":[["rpc","eq",-32602],["manual_posts","eq",0],["update_delete_calls","eq",0],["business_after","eq",{"ref":"T0"}]]}
```

### Evidence

```text
test id: TEST-A-WRITE-005
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_005
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RESOURCE 唯一自有库内本次新稿 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-005/result.json
required output: 输入长度边界和方法计数
```

## A-WRITE-006 — 业务失败仍返回 HTTP 成功

### Requirement Refs

REQ-WRITE-002　·　INV-WRITE-002　·　SCOPE-010　·　EXIT-01-009 / T09、EXIT-01-010 / T10

### Given

模拟 HTTP 200 携 success=false，再模拟成功却缺少文档 ID。

### When

分别提交一次并检查回执。

### Then

无有效受理证据，无法排除已提交时进入待核。

### Oracle

```json
{"all":[["state","eq","UNKNOWN"],["code","eq","SUBMISSION_UNKNOWN"],["causes","eq",["UPSTREAM_ERROR","INVALID_RECEIPT"]],["verified_count","eq",0],["resend_count","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-006
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_006
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RESOURCE 唯一自有库内本次新稿 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-006/result.json
required output: 原生响应分类与回执状态
```

## A-WRITE-007 — 从各端传递原件

### Requirement Refs

REQ-WRITE-003　·　INV-WRITE-003　·　SCOPE-010　·　EXIT-01-009 / T09、EXIT-01-014 / T14、EXIT-01-018 / T18

### Given

三端各自提供受控的 PDF 和 DOCX，含可检索唯一标记。

### When

上传后查询、读回并核对字节及原件。

### Then

每条文档可核对真实客户端原件，临时副本清理。

### Oracle

```json
{"all":[["clients","eq",3],["valid_uploads","eq",6],["bytes_hash_equal","eq",true],["all_readbacks","eq",true],["residue_after_cleanup","eq",0],["originals_changed","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-007
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_007
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FILE 当前任务临时副本，原件归提供方 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-007/result.json
required output: 端到端引用链、原件摘要、临时目录计数
```

## A-WRITE-008 — 引用越界或文件伪装

### Requirement Refs

REQ-WRITE-003　·　INV-WRITE-003　·　SCOPE-010　·　EXIT-01-008 / T08、EXIT-01-014 / T14

### Given

跨连接、过期、超限、类型不符、相对路径、符号链接和任意本机路径。

### When

分别提交附件引用，另将合法引用指向 B1。

### Then

拒绝所有输入，不向上游提交、不跟随链接。

### Oracle

```json
{"all":[["file_posts","eq",0],["symlinks_followed","eq",0],["path_escape","eq",0],["headers_leaked","eq",0],["unauthorized_fetches","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-008
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_008
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FILE 当前任务临时副本，原件归提供方 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-008/result.json
required output: 引用校验分类、网络与受控目录差异
```

## A-WRITE-009 — 下载中断与内容漂移

### Requirement Refs

REQ-WRITE-003　·　INV-WRITE-003　·　SCOPE-010　·　EXIT-01-010 / T10、EXIT-01-014 / T14

### Given

引用声明值正确，下载中途断流或实际摘要不同。

### When

在发送 multipart 之前终止，再模拟临时区释放失败。

### Then

无新增，隔离未清理副本并由清理任务再次处理。

### Oracle

```json
{"all":[["file_posts","eq",0],["cleanup_failed_event","eq",1],["quarantined_readable","eq",false],["residue_after_retry","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-009
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_009
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / FILE 当前任务临时副本，原件归提供方 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-009/result.json
required output: 下载终止、隔离和清理确认时间
```

## A-WRITE-010 — 允许来源的网页

### Requirement Refs

REQ-WRITE-004　·　INV-WRITE-004　·　SCOPE-010　·　EXIT-01-009 / T09、EXIT-01-014 / T14、EXIT-01-018 / T18

### Given

受控 HTTPS 样本含唯一标记，真实抓取策略已核验。

### When

经三端导入不同标记，查询并读回。

### Then

各自一条文档，抓取端未收到网关凭证。

### Oracle

```json
{"all":[["clients","eq",3],["url_posts","eq",3],["per_operation","eq",1],["external_auth_headers","eq",0],["verified_docs","eq",3]]}
```

### Evidence

```text
test id: TEST-A-WRITE-010
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_010
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 当前 URL 导入申请 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-010/result.json
required output: 受控站点脱敏请求、导入 ID 和读回
```

## A-WRITE-011 — 不允许的地址和策略缺失

### Requirement Refs

REQ-WRITE-004　·　INV-WRITE-004　·　SCOPE-010　·　EXIT-01-008 / T08、EXIT-01-014 / T14

### Given

非 HTTPS、带用户信息、未批准域名、受限地址或缺乏已验证抓取策略。

### When

逐项请求 import_url。

### Then

在提交前阻断，明确区分目的地不允许与缺少抓取保障。

### Oracle

```json
{"all":[["url_posts","eq",0],["unauthorized_fetches","eq",0],["codes_subset","subset_or_member",["URL_DENIED","FETCH_POLICY_MISSING"]],["source_after","eq",{"ref":"T0"}]]}
```

### Evidence

```text
test id: TEST-A-WRITE-011
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_011
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 当前 URL 导入申请 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-011/result.json
required output: 目标分类与提交计数
```

## A-WRITE-012 — 首次接收后发生跳转

### Requirement Refs

REQ-WRITE-004　·　INV-WRITE-004　·　SCOPE-010　·　EXIT-01-010 / T10、EXIT-01-014 / T14

### Given

起始页允许，真实抓取服务在提交后收到跨域跳转或目标解析漂移。

### When

检查受限目的地和原生任务状态。

### Then

禁止抓取违规目的地。已受理任务按实际失败或待查呈现，不删除任务。

### Oracle

```json
{"all":[["url_posts","eq",1],["disallowed_fetch_count","eq",0],["retrieval_verified","eq",false],["repeat_posts","eq",0],["outcome_in","subset_or_member",["PROCESSING","FAILED","UNKNOWN"]]]}
```

### Evidence

```text
test id: TEST-A-WRITE-012
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_012
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ENTRY 当前 URL 导入申请 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-012/result.json
required output: 抓取策略追踪、任务 ID 或未知回执
```

## A-WRITE-013 — 双击与并发重复

### Requirement Refs

REQ-WRITE-005　·　INV-WRITE-005　·　SCOPE-010　·　EXIT-01-009 / T09、EXIT-01-010 / T10

### Given

同主体、授权、应用和目标，同一操作号、内容和凭证范围。

### When

并行提交十次，完成后再重试一次并重启读取。

### Then

一个操作、一份原生提交，最终同一文档号。

### Oracle

```json
{"all":[["op_rows","eq",1],["posts","eq",1],["distinct_accepted_ids","eq",1],["final_doc_id","eq",{"ref":"original_id"}],["retried_after_restart","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-013
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_013
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 操作号、提交权和回执 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-013/result.json
required output: 竞争时间线、唯一键结果及原生提交数
```

## A-WRITE-014 — 同号更改内容或目标

### Requirement Refs

REQ-WRITE-005　·　INV-WRITE-005　·　SCOPE-010　·　EXIT-01-008 / T08、EXIT-01-010 / T10

### Given

操作号已有 A1 文本记录。

### When

同号改正文、目标或类型，另用无关主体读取回执。

### Then

冲突或拒绝，不披露原始记录。

### Oracle

```json
{"all":[["conflict","eq","IDEMPOTENCY_CONFLICT"],["other_subject","eq","ACCESS_DENIED"],["additional_posts","eq",0],["old_receipt_unchanged","eq",true]]}
```

### Evidence

```text
test id: TEST-A-WRITE-014
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_014
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 操作号、提交权和回执 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-014/result.json
required output: 摘要差异代号及增量调用数
```

## A-WRITE-015 — 请求已发但响应丢失

### Requirement Refs

REQ-WRITE-005　·　INV-WRITE-005　·　SCOPE-010　·　EXIT-01-010 / T10

### Given

上游写入一次，网关未取得确定回执。

### When

分别在发送后断连、回执提交前终止、回执提交后断开客户端，再同号请求。

### Then

发送后断连和回执落库前终止均待核，落库后断连复用回执，均不重复写。

### Oracle

```json
{"all":[["states","eq",["UNKNOWN","UNKNOWN","ACCEPTED"]],["posts_each","eq",1],["recovery_resends","eq",0],["first_two_code","eq","SUBMISSION_UNKNOWN"]]}
```

### Evidence

```text
test id: TEST-A-WRITE-015
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_015
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / ROW 操作号、提交权和回执 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-015/result.json
required output: 发送权、断点、重启和上游条数
```

## A-WRITE-016 — 状态流转与人工查证

### Requirement Refs

REQ-WRITE-006　·　INV-WRITE-006　·　SCOPE-011　·　EXIT-01-009 / T09、EXIT-01-010 / T10、EXIT-01-018 / T18

### Given

已知文档经历 pending、processing、finalizing、completed，另一未回包操作有受信一一对应记录。

### When

依次查状态，运维核对后只绑定可证实的文档。

### Then

解析完成尚未等于读回，核对不创建新文档。

### Oracle

```json
{"all":[["mapped","eq",["PROCESSING","PROCESSING","PROCESSING","PARSED"]],["verified_before_read","eq",false],["reconciled_count","eq",1],["new_posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-016
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_016
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 核对记录和状态投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-016/result.json
required output: 原生状态、关联证明与运维事件
```

## A-WRITE-017 — 越权状态与同名歧义

### Requirement Refs

REQ-WRITE-006　·　INV-WRITE-006　·　SCOPE-011　·　EXIT-01-007 / T07、EXIT-01-010 / T10

### Given

撤销 B1 后保存旧 ID，另有两个同名文档待核对。

### When

用旧引用取状态并以标题单独认领未知任务。

### Then

不泄漏 B1，不能自动认领或重发。

### Oracle

```json
{"all":[["B1_fields","eq",0],["B1_spans_calls","eq",0],["reconciled_count","eq",0],["state","eq","UNKNOWN"],["retry_posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-017
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_017
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 核对记录和状态投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-017/result.json
required output: 授权对照、候选数量与待核原因
```

## A-WRITE-018 — 解析失败、服务撤权或未知枚举

### Requirement Refs

REQ-WRITE-006　·　INV-WRITE-006　·　SCOPE-011　·　EXIT-01-007 / T07、EXIT-01-010 / T10

### Given

文档解析失败、上游撤 Key、未知原生状态三组。

### When

发起状态查询并观察网关最终结果。

### Then

分别返回失败、拒绝和不确定，均不称可检索。

### Oracle

```json
{"all":[["states","eq",["FAILED","DENIED","UNRECOGNIZED"]],["verified_count","eq",0],["return_on_revoke_bytes","eq",0],["posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-018
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_018
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 核对记录和状态投影 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-018/result.json
required output: 原生错误分类、脱敏状态与请求数
```

## A-WRITE-019 — 逐端三类新增闭环

### Requirement Refs

REQ-WRITE-007　·　INV-WRITE-007　·　SCOPE-011　·　EXIT-01-009 / T09、EXIT-01-018 / T18

### Given

三端各持受控读写连接，每端三类各一个新标记，固定 A2/B1 对照。

### When

提交到 A1，限时查状态，用目标库搜索标记并读回相同 ID。

### Then

九条操作均能回到真实内容，其他库没有新增。

### Oracle

```json
{"all":[["matrix_cells","eq",9],["verified","eq",9],["all_same_id","eq",true],["wrong_kb","eq",0],["verification_delta_A2","eq",0],["verification_delta_B1","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-019
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_019
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 验证记录，原件只读 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-019/result.json
required output: 逐端逐类型操作表及目标与对照库快照
```

## A-WRITE-020 — 命中错误文档或读取前撤权

### Requirement Refs

REQ-WRITE-007　·　INV-WRITE-007　·　SCOPE-011　·　EXIT-01-007 / T07、EXIT-01-009 / T09

### Given

同名旧稿也命中查询，另一组在命中后撤权。

### When

尝试用旧 ID 标为已验证，随后旧权限读回。

### Then

错文档不得确认，撤权返回无内容。

### Oracle

```json
{"all":[["false_verifications","eq",0],["wrong_id_rejected","eq",true],["revoked_bytes","eq",0],["write_posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-WRITE-020
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_020
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 验证记录，原件只读 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-020/result.json
required output: 命中、实际父库与正文核对的布尔断言
```

## A-WRITE-021 — 索引暂不可查与观察窗耗尽

### Requirement Refs

REQ-WRITE-007　·　INV-WRITE-007　·　SCOPE-011　·　EXIT-01-009 / T09、EXIT-01-010 / T10

### Given

文档已解析，但检索未命中或正文未就绪，使用可控时钟。

### When

推进至观察窗截止，不发新写。随后恢复索引并重新核验。

### Then

超过观察窗仍未验证，恢复后只读补证。

### Oracle

```json
{"all":[["at_deadline","eq","UNVERIFIED"],["later","eq","VERIFIED"],["additional_posts","eq",0],["verify_after_revoke","eq",false]]}
```

### Evidence

```text
test id: TEST-A-WRITE-021
command: python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_021
exit code: 0 (expected on assertion success)
pre digest: SHA-256 / RECORD 验证记录，原件只读 / T0 与未授权对照
post digest: SHA-256 / 同一投影 / 核对上述断言及第 11 章许可差异
artifact: evidence/PRD-WKG-03/EVID-A-WRITE-021/result.json
required output: 观察时间线、调用次数及补证记录
```

# 21. Acceptance Input Matrix

每个 REQ 的正例按第 20 章给定环境复现。下表补齐风险边界，输入顺序与断言中的序列一致。多样本只共享验收编号，按 case_id 分开归档。

| Requirement | normal | empty | missing | existing / duplicate | drifted / invalid | partial | boundary | retry / failure / rollback |
|---|---|---|---|---|---|---|---|---|
| REQ-WRITE-001 | A-WRITE-001 | 空目标 | 省略选库 | 同一意图重复选择 | 默认已失效 | 归属查证中断 | 已核可写数 0、1、2 | A-WRITE-003 |
| REQ-WRITE-002 | A-WRITE-004 | 空白正文 | 缺标题 | 同名不同意图 | 同号不同内容 | 成功响应缺 ID | 正文 1、200000、200001 字符 | A-WRITE-006 |
| REQ-WRITE-003 | A-WRITE-007 | 空文件 | 缺引用 | 相同字节同号 | 摘要或 MIME 不一致 | 读取中断 | 20 MiB 与多 1 字节 | A-WRITE-009 |
| REQ-WRITE-004 | A-WRITE-010 | 空 URL | 缺实际抓取策略 | 同号同地址 | 域名解析变化 | 提交后违规跳转 | 2048 与 2049 字符 | A-WRITE-012 |
| REQ-WRITE-005 | A-WRITE-013 | 空操作号 | 未传操作号 | 十路并发同意图 | 同号异摘要 | 发送后响应丢失 | 24 小时前后、未知不释放 | A-WRITE-015 |
| REQ-WRITE-006 | A-WRITE-016 | 空文档 ID | 缺归属 | 重复查询 | 原生凭证失效 | 阶段详情不可用 | 未识别状态与最终失败 | A-WRITE-018 |
| REQ-WRITE-007 | A-WRITE-019 | 空核验词 | 缺可核对回执 | 同样本重复核验 | 命中另一同名文档 | 索引完成正文未就绪 | 观察窗 299 秒和 300 秒 | A-WRITE-021 |

**逐格判定**　合法边界包含端点，超界、空必填和不合模式的值拒绝，工具用 INVALID_PARAMS（-32602），受控命令用 INVALID_INPUT，领域级拒绝优先采用第 10 章的细分代码。缺省可选值按 9.2 计算。空集合、未知回执、空样本和权限条件按第 9.3 节分别处理。重复操作按相应 Idempotency 断言新增次数，漂移按第 12 章比对，部分失败按关联故障判据。合法和同值复用归入第一条 A，越界和恶意输入归第二条 A，故障、恢复和重试归第三条 A。

# 22. Negative Acceptance

| Requirement | Negative Test | 拒绝情形 | 预期分类 | 禁止副作用及独立对照 |
|---|---|---|---|---|
| REQ-WRITE-001 | TEST-A-WRITE-002 | 共享目标和无效选择 | TARGET_INVALID / ACCESS_DENIED / TARGET_REQUIRED | 共享写、靠试写探权、错误后换库或只因检索命中就保存。shared_posts=0 && denied_posts=0 && attachment_fetches=0 && url_fetches=0 && target_fallbacks=0 && other_kb_after=T0 |
| REQ-WRITE-002 | TEST-A-WRITE-005 | 空内容或超限 | INVALID_PARAMS | 按同名覆盖原文、静默草稿、把受理标成可检索。rpc=-32602 && manual_posts=0 && update_delete_calls=0 && business_after=T0 |
| REQ-WRITE-003 | TEST-A-WRITE-008 | 引用越界或文件伪装 | ATTACHMENT_INVALID / TARGET_INVALID | 接受服务器路径、跨主体读取、向文件服务发送空间 Key 或清理原件。file_posts=0 && symlinks_followed=0 && path_escape=0 && headers_leaked=0 && unauthorized_fetches=0 |
| REQ-WRITE-004 | TEST-A-WRITE-011 | 不允许的地址和策略缺失 | URL_DENIED / FETCH_POLICY_MISSING | 携带认证材料抓网页、跟随未授权跳转、任意主机和本地资源。url_posts=0 && unauthorized_fetches=0 && codes_subset={URL_DENIED,FETCH_POLICY_MISSING} && source_after=T0 |
| REQ-WRITE-005 | TEST-A-WRITE-014 | 同号更改内容或目标 | IDEMPOTENCY_CONFLICT / ACCESS_DENIED | 用通用 HTTP 重试重放提交或同号覆盖不同内容。conflict=IDEMPOTENCY_CONFLICT && other_subject=ACCESS_DENIED && additional_posts=0 && old_receipt_unchanged=true |
| REQ-WRITE-006 | TEST-A-WRITE-017 | 越权状态与同名歧义 | ACCESS_DENIED / SUBMISSION_UNKNOWN | 拿旧 ID 泄露标题、按同名猜测成功、用错误结果替换已知事实。B1_fields=0 && B1_spans_calls=0 && reconciled_count=0 && state=UNKNOWN && retry_posts=0 |
| REQ-WRITE-007 | TEST-A-WRITE-020 | 命中错误文档或读取前撤权 | VERIFY_MISMATCH / ACCESS_DENIED | 独立实现另一检索器、只看标题或命中任意文档就通过。false_verifications=0 && wrong_id_rejected=true && revoked_bytes=0 && write_posts=0 |

每项反例同时执行“未知所有者、另一主体、越界目标”控制检查，确认原有业务字段和外部对照对象无意外变更。运行抽样不能代替这些反向检查。

# 23. Failure Injection

| failure injection point | 具体断点 | 确定后置条件 | 关联 A / TEST |
|---|---|---|---|
| before first write | 操作预留提交前故障 | TX_ABORTED，发送数为 0，不持有可发送记录 | A-WRITE-015 / TEST-A-WRITE-015 |
| after first write | 已预留但尚未取得发送权时异常 | PREPARE_FAILED，原生新增 0，按同一预留记录受控恢复 | A-WRITE-015 / TEST-A-WRITE-015 |
| after Nth write | 第 N 个文件块暂存后异常 | ATTACHMENT_INVALID，未发原生请求，暂存删除或隔离 | A-WRITE-009 / TEST-A-WRITE-009 |
| before receipt | SENDING 已持久化，发出后未持久化回执即崩溃 | SUBMISSION_UNKNOWN，最多一次出站，不能竞争第二发送权 | A-WRITE-015 / TEST-A-WRITE-015 |
| after receipt | 落回执后客户端响应丢失 | ACCEPTED 已保留，同号返回原 ID，额外 POST 为 0 | A-WRITE-015 / TEST-A-WRITE-015 |
| during verify | 检索命中后撤权或核验超时 | ACCESS_DENIED 或 VERIFY_TIMEOUT，verified=false，不回删原文 | A-WRITE-021 / TEST-A-WRITE-021 |
| during rollback | 回执事务回滚失败或无法读取发送记录 | RECOVERY_REQUIRED，隔离该操作并保全发送标记，禁止重复新增 | A-WRITE-015 / TEST-A-WRITE-015 |

在隔离环境逐条触发。N 取首个可观察中间步骤和末步各一次，只有一步时使用 1。每条需求仍独立执行第 20 章第三个验收。回滚故障保留恢复点并按第 14.4 节复核。故障样本不得由成功样本覆盖。

# 24. Evidence Contract

## 24.1 Evidence 不是状态标签

下方为第一条验收的**空白运行记录结构示例**。null、空路径或缺失实测值均不能用于判定 PASS。其他项目替换为第 27 章同一行的 ID 和第 20 章 JSON 断言。原始记录存于受限目录，发布包只含脱敏索引。

```json
{
  "acceptance_id": "A-WRITE-001",
  "requirement_ids": [
    "REQ-WRITE-001"
  ],
  "test_ids": [
    "TEST-A-WRITE-001"
  ],
  "evidence_id": "EVID-A-WRITE-001",
  "prd_ref": "PRD-WKG-03@1.0",
  "status": null,
  "command": "python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_001",
  "exit_code": null,
  "oracle": {
    "type": "all_assertions",
    "expected": {
      "all": [
        [
          "resolved",
          "eq",
          [
            "A2",
            "A1",
            "A1"
          ]
        ],
        [
          "decisions",
          "eq",
          [
            "explicit",
            "default",
            "unique"
          ]
        ],
        [
          "attempts_per_operation",
          "eq",
          1
        ],
        [
          "shared_posts",
          "eq",
          0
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

**Real Consumer**　在三个目标客户端分别绑定独立的受控读写身份，再使用受限身份。同一测试窗口内完成三种输入的九格真实交付。记录附件原件摘要链与网页实际抓取证据，另行验证断连，无需对生产数据试写。

**必须登记**　每个实际消费者分别记录 repo identity、HEAD SHA、分支、clean / dirty、差异摘要、运行制品与配置、操作主体、真实入口、before snapshot、after snapshot、business source digest、user-owned content digest。无可检查源码的商业客户端记录原因及可追溯签名制品，未经验收方批准等价性按缺证处理。上游对照 SHA 不能代替已部署网关 SHA。

正例与可安全验证的权限反例走真实消费链。故障注入限隔离环境。合成通过不能抵消真实消费方缺失，人工转存也不能替代原件直传。每个新增样本绑定独立标记和运行号，验证后按资料所有者授权清理，不向工具暴露删除能力。

# 27. Requirement Traceability Matrix

| Requirement | Invariant | Acceptance | Test | Evidence | Release Gate |
|---|---|---|---|---|---|
| REQ-WRITE-001 | INV-WRITE-001 | A-WRITE-001 | TEST-A-WRITE-001 | EVID-A-WRITE-001 | REQUIRED |
| REQ-WRITE-001 | INV-WRITE-001 | A-WRITE-002 | TEST-A-WRITE-002 | EVID-A-WRITE-002 | REQUIRED |
| REQ-WRITE-001 | INV-WRITE-001 | A-WRITE-003 | TEST-A-WRITE-003 | EVID-A-WRITE-003 | REQUIRED |
| REQ-WRITE-002 | INV-WRITE-002 | A-WRITE-004 | TEST-A-WRITE-004 | EVID-A-WRITE-004 | REQUIRED |
| REQ-WRITE-002 | INV-WRITE-002 | A-WRITE-005 | TEST-A-WRITE-005 | EVID-A-WRITE-005 | REQUIRED |
| REQ-WRITE-002 | INV-WRITE-002 | A-WRITE-006 | TEST-A-WRITE-006 | EVID-A-WRITE-006 | REQUIRED |
| REQ-WRITE-003 | INV-WRITE-003 | A-WRITE-007 | TEST-A-WRITE-007 | EVID-A-WRITE-007 | REQUIRED |
| REQ-WRITE-003 | INV-WRITE-003 | A-WRITE-008 | TEST-A-WRITE-008 | EVID-A-WRITE-008 | REQUIRED |
| REQ-WRITE-003 | INV-WRITE-003 | A-WRITE-009 | TEST-A-WRITE-009 | EVID-A-WRITE-009 | REQUIRED |
| REQ-WRITE-004 | INV-WRITE-004 | A-WRITE-010 | TEST-A-WRITE-010 | EVID-A-WRITE-010 | REQUIRED |
| REQ-WRITE-004 | INV-WRITE-004 | A-WRITE-011 | TEST-A-WRITE-011 | EVID-A-WRITE-011 | REQUIRED |
| REQ-WRITE-004 | INV-WRITE-004 | A-WRITE-012 | TEST-A-WRITE-012 | EVID-A-WRITE-012 | REQUIRED |
| REQ-WRITE-005 | INV-WRITE-005 | A-WRITE-013 | TEST-A-WRITE-013 | EVID-A-WRITE-013 | REQUIRED |
| REQ-WRITE-005 | INV-WRITE-005 | A-WRITE-014 | TEST-A-WRITE-014 | EVID-A-WRITE-014 | REQUIRED |
| REQ-WRITE-005 | INV-WRITE-005 | A-WRITE-015 | TEST-A-WRITE-015 | EVID-A-WRITE-015 | REQUIRED |
| REQ-WRITE-006 | INV-WRITE-006 | A-WRITE-016 | TEST-A-WRITE-016 | EVID-A-WRITE-016 | REQUIRED |
| REQ-WRITE-006 | INV-WRITE-006 | A-WRITE-017 | TEST-A-WRITE-017 | EVID-A-WRITE-017 | REQUIRED |
| REQ-WRITE-006 | INV-WRITE-006 | A-WRITE-018 | TEST-A-WRITE-018 | EVID-A-WRITE-018 | REQUIRED |
| REQ-WRITE-007 | INV-WRITE-007 | A-WRITE-019 | TEST-A-WRITE-019 | EVID-A-WRITE-019 | REQUIRED |
| REQ-WRITE-007 | INV-WRITE-007 | A-WRITE-020 | TEST-A-WRITE-020 | EVID-A-WRITE-020 | REQUIRED |
| REQ-WRITE-007 | INV-WRITE-007 | A-WRITE-021 | TEST-A-WRITE-021 | EVID-A-WRITE-021 | REQUIRED |

规范条款由 REQ、INV 和适用的第 18、21、23 章子样本共同约束。缺少 MUST 至 A、A 至 TEST、TEST 至 Oracle 的任一关系则阻断计划。必需验收缺实测证据则阻断发布。

### 27.1 关联阶段出口与代码责任

| 出口短号与固定 ID | 本卷责任 | 本卷验收引用 | 可核对的业务结果 |
|---|---|---|---|
| T07 / EXIT-01-007 | 协作 | A-WRITE-017、A-WRITE-018、A-WRITE-020 | 所有入口均无 B1 内容。未撤销的自有库仍能正常访问 |
| T08 / EXIT-01-008 | 牵头 | A-WRITE-001、A-WRITE-002、A-WRITE-003、A-WRITE-005、A-WRITE-008、A-WRITE-011、A-WRITE-014 | B1 上游写请求数为零。网关已知拒绝时拦截，其他情形无误写与改投 |
| T09 / EXIT-01-009 | 牵头 | A-WRITE-001、A-WRITE-004、A-WRITE-005、A-WRITE-006、A-WRITE-007、A-WRITE-010、A-WRITE-013、A-WRITE-016、A-WRITE-019、A-WRITE-020、A-WRITE-021 | 每条有文档 ID、状态、唯一标记检索和同一文档读回证据。A2、B1 无新增 |
| T10 / EXIT-01-010 | 牵头 | A-WRITE-003、A-WRITE-006、A-WRITE-009、A-WRITE-012、A-WRITE-013、A-WRITE-014、A-WRITE-015、A-WRITE-016、A-WRITE-017、A-WRITE-018、A-WRITE-021 | 提交不确定时只提交一次，不重放。错误不报已可检索，撤 Key 后不得返回新内容 |
| T14 / EXIT-01-014 | 牵头 | A-WRITE-007、A-WRITE-008、A-WRITE-009、A-WRITE-010、A-WRITE-011、A-WRITE-012 | 不合规输入无上游写入，文件和网页均不携带外部敏感凭证。合法样例留原件与文档对应证据 |
| T18 / EXIT-01-018 | 协作，增列建议 | A-WRITE-001、A-WRITE-004、A-WRITE-007、A-WRITE-010、A-WRITE-016、A-WRITE-019 | 逐端查共享与自有、续页、三类新增、查状态、唯一标记读回及撤权。缺一端或用人工转存代替直传不得记为直传通过 |

组合出口由牵头 PRD 汇总所有协作断言。协作只验证自己负责的行为。实现路径和提交由实施时登记，现阶段不编造已存在的符号。

# 28. Plan Generation Contract

**当前结论为 APPROVED_FOR_PLAN。** 这是计划准入结论，approval_ref: loudon。计划准入不等于验收或发布。

## 28.1 Semantic Gap Check

IN-001、002、004～007、010。写入和三端负责人锁定受信附件通道、网络拦截证据及操作号传递能力，业务负责人审定默认去重窗口和核对方式。缺证不开放相应路径，不能用复制文本代替附件。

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
id: TODO-WKG-03-001
requirement_refs:
- REQ-WRITE-001
acceptance_refs:
- A-WRITE-001
- A-WRITE-002
- A-WRITE-003
files_or_symbols: []
implementation_goal: 每次真实提交恰有一个合法自有目标
preconditions:
- 调用为明确的新增工具操作，01 可取得实时范围
state_transition: 待选择 → 显式、默认或唯一已核可写目标校验 → 锁定单一自有库
side_effect_scope: 请求内持有目标，查询归属、记录选择依据
failure_cases:
- TARGET_INVALID / ACCESS_DENIED / TARGET_REQUIRED
- ACCESS_DENIED
verification:
- python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_001
- python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_002
- python -m pytest -q tests/acceptance/wkg03/test_write.py::test_a_write_003
status: blocked
evidence: []
```

批准后由计划人员将 files_or_symbols 绑定实际路径和符号。planned 为已规划，implemented 仅代表代码已写，verified 须有对应执行证据，blocked 需说明阻塞和解除条件。测试文件存在不能作为 verified。

# 30. Code Review Contract

1. 逐条检查 REQ-WRITE-001、REQ-WRITE-002、REQ-WRITE-003、REQ-WRITE-004、REQ-WRITE-005、REQ-WRITE-006、REQ-WRITE-007 与实际变更。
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
| 明确意图与唯一写入目标已完成 | A-WRITE-001　resolved=[A2,A1,A1] && decisions=[explicit,default,unique] && attempts_per_operation=1 && shared_posts=0 |
| 写后检索和同一文档读回已完成 | A-WRITE-019　matrix_cells=9 && verified=9 && all_same_id=true && wrong_kb=0 && verification_delta_A2=0 && verification_delta_B1=0 |

# 33. 推荐 ID 体系

| 对象 | 本卷编号 | 稳定规则 |
|---|---|---|
| 范围 | SCOPE-010、SCOPE-011 | 同一 ITEM 共享同一 SCOPE 尾号 |
| 需求与不变量 | REQ-WRITE-001 / INV-WRITE-001 | 以领域区分四卷，调整顺序不改号 |
| 验收 | A-WRITE-001 ～ A-WRITE-021 | 一条 A 可关联多个阶段出口 |
| 测试及证据 | TEST-A-WRITE-001 / EVID-A-WRITE-001 | 运行按候选、场景和轮次另存，不覆盖历史 |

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
| PRD-WKG-03@1.0 | APPROVED_FOR_PLAN，approval_ref: loudon | 计划准入已批准。验收与发布仍各自独立确认 |
| 计划 | 未生成 | 计划准入已开启，正式计划仍待生成 |
| 验收与发布 | 未执行，无实际退出码 | 逐用例证据、门禁和发布批准各自归档 |

# 36. 最终原则

以目标行为、唯一事实源、权限、允许的副作用和失败后状态为准。每条强制需求以正反用例、边界和真实证据验收。不能用推测填补语义、用模拟代替真实消费者、用代码完成代替验证或用验证代替上线。

**本卷最终判断**　让获准用户在明确提出保存后，通过三种 MCP 新增工具把成果送入唯一自有库，能辨别受理、解析和实际可查，且共享目标零提交，响应丢失不重复入库。 所有相关结果须由同一候选版本的原始证据支持。
