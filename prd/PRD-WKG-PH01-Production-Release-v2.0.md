---
title: "WeKnora Gateway 一期生产上线与交接"
subtitle: "标准协议验收、资源初始化、发布与恢复"
template_version: "1.0"
prd_id: PRD-WKG-PH01-REL
version: "2.0"
status: APPROVED_FOR_PLAN
approval_ref: loudon
product: WKG
repository: https://github.com/smc-copilot/weknora-gateway
branch: master
base_commit: "3e43bb10112c5b73e8a5bd669fa854195fcbc064"
owner: 网关交付负责人
reviewers: [产品负责人, 架构负责人, 测试负责人, 运维负责人, WeKnora管理员]
created_at: "2026-12-19"
updated_at: "2026-12-19"
target_release: "PH-01 / D6"
change_type: [BROWNFIELD_CHANGE, INTEGRATION, MIGRATION, BUGFIX, GOVERNANCE]
golden_consumer: "独立标准 MCP 测试客户端，通过真实 HTTP 调用候选网关"
related_docs: ["BP-WKG@2.2", "SB-WKG@2.3", "DI-WKG@2.2", "PRD-WKG-01@1.0", "PRD-WKG-02@1.0", "PRD-WKG-03@1.0", "PRD-WKG-04@1.0", "WKG-PH01-Cursor-Correction@1.2"]
supersedes: "PRD-WKG-PH01-REL@1.0"
---

# WeKnora Gateway 一期生产上线与交接

**V2.0 计划准入已批准　｜　approval_ref: loudon　｜　2026-12-19　｜　交付对象为独立网关服务、上下游合同、标准测试套件和运维交接包**

计划准入不授权真实 WeKnora 连接，也不等于验收或生产发布。

网关通过标准 MCP 客户端接受黑盒验收。任何遵守合同的下游都能按约定申请业务 Key 接入。删除指定客户端的安装、版本、截图、文件转传、应用负责人签字和逐端联合验收要求。下游未部署、未排期或未通过其内部适配测试，均不阻塞网关自身发布。

| 阅读入口 | 解决的问题 | 负责角色 |
|---|---|---|
| §3～4、§25 | 当前差距与何时能上线 | 产品、交付 |
| §8～10、§14、§17 | 资源开通、权限、恢复及协议实现 | 开发、架构 |
| §20～27、附录 A | 标准用例、证据、门禁改造 | 测试、开发 |
| §8、§16、§25、附录 B | 人工配置、切换、回退、接收 | 运维、接收方 |

> **现场停点 H1**　编写文档、代码和离线测试不授权真实连接。即将向真实 WeKnora 发出首次 DNS、TCP、TLS 或 HTTP 请求时，执行器必须先停下，等现场人员完成目标机配置并明确放行范围。不要把任何凭证发到会话。过往样本的放行不能自动沿用。

# 0. PRD 使用原则

## 0.1 PRD 的职责

本卷定义一期发布的有效需求、验收边界与交付条件。经批准后替换原上线交接卷，并以附录 A 覆盖原四卷、BP、SB、计划与门禁里的冲突项。原四卷未冲突的产品规则、负例和编号保留。历史快照留档。不得复制下游产品名称作为测试客户端身份，也不得删除原有隔离、写入或恢复断言来消除门禁失败。

## 0.2 强制规范关键词

MUST 表示必须交付并留证，MUST NOT 对应禁止操作及负例。SHOULD 偏离需记录理由，MAY 不影响门禁。§7～19 及附录的约束归入 §10 同主题需求，按 §27 执行。所有未特别标记的验收均为必需。

## 0.3 No-Inference Rule

仅凭成功日志、脚本存在或文档状态不能判定通过。发现合同无法唯一决定行为时，记录 SPEC_SEMANTIC_GAP、相冲突的原文、受影响编号和待裁决点，停止对应计划生成。缺现场许可记 BLOCKED，不自行试连。文内标明“拟交付”的命令、字段、状态与文件均为开发目标。

# 1. 文档元数据

上方 YAML 为文档身份。以 [GitHub 固定提交](https://github.com/smc-copilot/weknora-gateway/commit/3e43bb10112c5b73e8a5bd669fa854195fcbc064) 为设计依据。当前包版本 0.2.0。PRD 的 2.0 只表示需求修订版，候选程序版本由实际构建清单确定。原卷的计划批准记录不移植到新卷。用户已明确采用协议验收，本文中的技术设计和门禁迁移方案提交评审。

# 2. 一句话目标

让网关团队在不依赖任何指定下游产品的情况下，从一个已注册员工邮箱完成受控空间接入，用标准测试套件验证上下游合同，在可恢复的生产环境独立上线，并交给运维与后续研发。

# 3. 背景与问题定义

## 3.1 Current State

| 证据层 | 固定提交可确认的事实 | 对交付的含义 |
|---|---|---|
| 源码 | [workspace.py](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/wkg/workspace.py#L308-L506) 已按邮箱查询、核验主空间、签发和落盘。[admin.py](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/wkg/admin.py#L88-L112) 单独负责连接写库 | 复用已实现能力。KEY_STORED 和 CONNECTION_BOUND 是两个结果 |
| 现场报告 | [DI §3](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/docs/DI-WKG-v2.2.md#L67-L73) 记录某样本完成管理员核验、Key 托管、DOCX 解析和同 ID 召回、MCP 握手及七工具 | 支持继续开发。尚不能证明新候选、双员工隔离、完整三类新增及恢复 |
| 文档 | [DI 前段](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/docs/DI-WKG-v2.2.md#L26-L50) 仍保留早期 H1 描述，[计划 Task 11](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/docs/DEV-PLAN-PH01.md#L194-L206) 绑定实际应用 | 按候选、环境和证据更新唯一 DI，区分历史运行和当前状态 |
| 代码审查与离线复现 | 同一员工两个并发申请触发两次模拟签发。首次探测返回 503 后，再运行直接 KEY_REUSED 且未重新探测。远端列表为空仍复用。本地拦截观察到模拟模式会进入默认传输层 | REL-002/003 必修。上次为隔离模拟复现，未执行完整数据库回归 |
| 验收实现 | [gate.py](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/scripts/gate.py#L118-L129) 硬编码三个品牌。[release_gate.py](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/scripts/release_gate.py#L9-L49) 增量只看文件存在。[测试入口](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/tests/acceptance/ph01/test_release.py) 只重导出部分用例 | 标准测试客户端无法独立通过现门禁，增量结果也不能只凭文件采信 |
| 构建与数据 | [Compose](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/compose.yaml) 采用 PostgreSQL 16、回环端口和私有配置挂载。[verify_install.py](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/scripts/verify_install.py#L197-L221) 会读取配置、清空 public | 禁止使用生产 DSN 做测试。测试与运行配置必须物理或凭据隔离 |

## 3.2 Problem

原验收将品牌接入列为网关能力。现有资源开通可能把本地有记录误判为远端仍有效，碰到并发或中断时不能证明仅创建一次。新增凭证初始权限为 retrieve，不能据此认定 ingest 已就绪。旧发布门禁不能排除错误版本、空文件或失败结果。上述任一事实都需要可重复的测试判据。

## 3.3 Impact

交付可能被外部项目排期阻塞，也可能在凭证无效、授权未绑定、恢复不可用时误放行。此次改造将风险收敛到网关自己的接口及可观测副作用。没有现场证据不等同于功能失效，已知代码缺陷也不能靠补写进度文档关闭。

# 4. Scope

## 4.1 In Scope

| 范围 | 结果 | 里程碑 | 需求 |
|---|---|---|---|
| SCOPE-REL-001 | 单一配置与运行隔离 | D1 | REQ-REL-001 |
| SCOPE-REL-002 | H1 与模拟模式离线隔离 | D1 | REQ-REL-002 |
| SCOPE-REL-003 | 注册邮箱开通、凭证对账与真实绑定 | D2 | REQ-REL-003 |
| SCOPE-REL-004 | 专用测试库与附件生命周期 | D1 | REQ-REL-004 |
| SCOPE-REL-005 | 可重建 wheel 候选与迁移 | D1 | REQ-REL-005 |
| SCOPE-REL-006 | 知识读取、直接共享及撤权 | D2 | REQ-REL-006 |
| SCOPE-REL-007 | 自有库新增、幂等和同文档读回 | D3 | REQ-REL-007 |
| SCOPE-REL-008 | 独立协议合同与标准客户端验收 | D4 | REQ-REL-008 |
| SCOPE-REL-009 | 恢复、审计及可重放发布门禁 | D5 | REQ-REL-009 |
| SCOPE-REL-010 | 生产切换、回退和 HO-001 | D6 | REQ-REL-010 |

## 4.2 Out of Scope

- NON-GOAL-001　不安装、修改、要求或验收任何指定下游产品。产品专用插件、UI、原生附件桥接、私有协议、下游发版签字由消费方负责。
- NON-GOAL-002　不开发二期管理门户、企业 IAM、批量开户或模型运营。邮箱查无用户或无个人空间时不隐式注册、补建空间或更改成员角色。
- NON-GOAL-003　不新增业务 MCP 管理工具，不开放直接指定空间、代登录、共享库新增、覆盖或删除。禁止修改原生数据库与上游权限配置来通过测试。
- NON-GOAL-004　不增加强制中间件、外部代理或新的部署平台。生产保持经批准的既有拓扑。超出本期的可选兼容性报告不能参与发版判定。

## 4.3 Architecture Boundary

| Domain | Owner | 输入 | 输出 | 不负责 |
|---|---|---|---|---|
| 需求 | 产品负责人 | 一期边界 | 合同和验收范围 | 现场放行 |
| Spec | 网关架构负责人 | BP/SB、当前协议 | 版本化合同和判据 | 变更下游 |
| Plan | 研发负责人 | 获批 PRD | 需求、测试、回退任务 | 自行批准需求 |
| Execution | 开发及独立测试 | 候选、隔离样本 | 构建物、实测证据 | 签收自己的生产部署 |
| Governance | 发布负责人和运维 | 候选门禁、恢复点 | 放行决定、运行记录、HO-001 | 强制消费方上线 |

# 5. Terminology / Domain Model

| 名称 | 唯一含义 |
|---|---|
| 标准客户端 | 独立进程，以锁定的 MCP SDK 或等价标准实现，通过 HTTP 调用运行中的网关。不得引用网关内部函数伪造响应 |
| 测试身份 | 服务端授权的主体、应用实例、连接、授权和业务 Key 的组合。可由同一测试程序创建多个独立会话 |
| 用户与空间 | email 是查找条件。实例加稳定 user_id 标识用户，tenant_id 先为主空间候选，回读与成员核验后才可用 |
| 凭证 | Admin JWT 办理管理动作，平台 Key 仅独立核验，空间 Key 用于对应空间知识业务，网关业务 Key 交付调用方 |
| 绑定与授权 | 注册表保存凭证版本。数据库连接指向核验后的条目。授权限定主体和库范围。三者分别记录，成功不可互推 |
| 候选 | 同一源码提交、锁文件、迁移、协议、验收规则及 wheel、镜像构成的不可变构建集合 |
| 实现、验证、发布 | 代码已合入、指定判据有合格证据、实际生产切换成功三个独立事实。最终接收另记 |

# 6. System Context

## 6.1 Context Diagram

```mermaid
flowchart TD
    A["受权操作人提交注册邮箱"] --> B["网关资源管理"]
    B --> C["WeKnora 管理接口"]
    C --> B
    B --> D["私有凭证及连接"]
    E["标准 MCP 测试客户端"] --> F["网关业务入口"]
    F --> D
    F --> G["WeKnora 知识接口"]
    F --> H["回执和审计"]
    H --> I["离线验收门禁"]
    E --> I
```

## 6.2 System Boundary

受控运维入口与业务入口隔离。信任范围只含校验后的批准记录、当前受管配置与权威关系。邮箱、参数、文档、URL、查询文本、模型输出及任何客户端声明均为非可信输入。WeKnora 管实际角色、索引和资源。网关管上游适配、授权、错误和一致性。下游按网关合同自行适配。

# 7. Authoritative State / Source of Truth

| 状态 | 类别 | 权威范围 | 写入方 → 读取方 | 自动覆盖 |
|---|---|---|---|---|
| 已批合同、权限模板与操作许可 | DESIRED_STATE | 允许什么 | 产品及现场授权人 → 计划、执行器 | 禁止 |
| src/.env 与目标配置版本 | DESIRED_STATE | 本次受控地址和运维秘密 | 目标机运维 → 独立管理进程 | 禁止自动重写 |
| 用户、成员、空间、Key 清单、原生响应 | OBSERVED_STATE | 上游当次观察事实 | WeKnora → 管理和业务适配器 | 仅追加观察，缺证不推断 |
| 个人空间核验、可读和可写集合 | RESOLVED_STATE | 本次决定 | 网关 → 请求处理器 | 每次重算，无跨主体复用 |
| 操作记录、registry 版本与 connections 绑定 | LAST_APPLIED_STATE | 上次成功托管、激活的版本 | 受控管理服务 → 网关 | 仅归属、版本和锁均通过 |
| subjects、grants、business_keys、sessions、receipts、attachments | RUNTIME_STATE | 当前访问、会话、回执与附件状态 | PostgreSQL 事务 → 网关 | 仅按授权状态机 |
| events、检查点、快照、测试材料、发布清单和签收 | EVIDENCE_STATE | 可追溯结果 | 采集器与签收人 → 门禁、DI | 追加，禁止原地改写 |

DI 是交付索引，不是权限或验收事实源。生效访问取各授权层的交集。发现归属、摘要或上游事实冲突时拒绝该资源，不以旧缓存补位。

# 8. State Machine

| 对象 | 事件及前置条件 | 转移与持久化 | 失败与恢复 |
|---|---|---|---|
| 放行 | H1 验证人、运行号、候选、目标、有效期及动作 | WAIT_MANUAL_CONFIG → AUTHORIZED，受控批准记录 | 缺失、过期、漂移均停，清除会话，重新确认 |
| 邮箱解析 | 有只读许可，唯一启用用户，空间归属成立 | RESOLVING_USER → WORKSPACE_RESOLVED，只读结果不写连接 | 邮箱缺失 WAIT_USER_EMAIL。缺空间、用户冲突及拒绝分项返回 |
| 资源开通 | 有目标授权且需要新建 | PREPARED → ISSUING → KEY_STORED → PROBED → CONNECTION_BOUND，受管操作记录与 DB | 发送后未知 → PROVISION_UNKNOWN 仅对账。探测失败 → WAIT_SECRET_BINDING，从探测恢复 |
| 凭证复用 | 远端有效，范围、版本和实例相同 | KEY_REUSED → PROBED → CONNECTION_BOUND | 失效、目标或用途不符 → KEY_RECONCILIATION_REQUIRED，禁止静默重签 |
| 业务开放 | 已绑定，独立发布授权，受领人确认 | 业务 Key pending → active → revoked | 过期或撤销后拒绝旧会话、引用、回执取数。revoked 不逆转 |
| 写入 | 合法授权、意图及有效目标 | receipts 中 SENDING → ACCEPTED、REJECTED 或 UNKNOWN。只有解析、检索、读回一致才 verified | 未知不重发，核实原操作后续办。断连不推断失败 |
| 发布 | 证据齐全、现场批准 | CANDIDATE_PASS → DEPLOYED_PENDING_CHECK → LIVE → HANDED_OVER，发布记录和 DI | 冒烟失败摘流并回退。交接缺证留在 LIVE，禁止伪造或跳级 |

**H1 现场通知原文**　“已暂停真实 WeKnora 请求。请在目标机配置或核对 src/.env 中的实例地址、管理员用户名及密码、平台 API Key，并确认本次候选、实例和可执行动作。员工注册邮箱通过受控入口输入。请勿把凭证、配置正文或空间 Key 发到对话。”

只读、资源变更、知识新增、发布切换独立授权。允许在同一次人工确认中明确多项，禁止从一项推导另一项。首次真实操作前停一次，同一有效范围内续办不反复索要配置。生产换环境重核。H1 适用开发、验证和变更执行器，日常已放行的 MCP 服务按业务授权运行。

# 9. Data / Schema Contract

## 9.1 Schema Rule

内部契约均要求版本，以下表列出必填和可选字段。无默认值的必填字段缺失即拒绝。自有对象 additionalProperties=false。上游可增加无关响应字段，必需字段缺失、歧义、重复或类型漂移拒绝。禁止将未知字段映射为额外权限。破坏性变更升主版本，保留旧版读取迁移，禁止静默修改旧绑定。

## 9.2 Field Semantic Table

| 合同与字段 | 类型及必填 | 默认、来源和语义 |
|---|---|---|
| WKG-ENV/1 | WEKNORA_BASE_URL、WEKNORA_ADMIN_USERNAME、WEKNORA_ADMIN_PASSWORD、WEKNORA_PLATFORM_API_KEY 四个非空字符串 | 目标机 src/.env。HTTPS 地址规范化到唯一 /api/v1。管理员用户名按邮箱。禁止第五个空间 Key 或写入 JWT。保留其他网关配置 |
| WKG-EMAIL/1 | email，唯一必填字符串 | 标准输入单个 JSON 对象。去两端空白，保留加号，不折叠别名、大小写或域。未知键、重复键、多个地址拒绝 |
| WKG-APPROVAL/2，拟交付 | run_id、environment_ref、candidate_ref、target_ref、config_version、actor_ref、approval_ref、expires_at 均为字符串，approved、live_read 布尔，actions 为非空去重枚举数组 | 来自受控批准记录，不来自业务输入。目标引用对应批准的实例和人员或库范围。UTC 到期。动作 read、provision、bind、knowledge_write、release。缺许可默认拒绝，旧许可不自动升级 |
| WKG-RESOURCE/2，拟交付 | operation_id、instance_id、user_id、tenant_id、purpose、policy_ref、state、updated_at 必填字符串，key_id、proof_ref、connection_id、secret_version、error_code 可空 | ID 无损字符串，版本正整数。业务唯一项为实例、稳定用户、空间和用途。模板版本变化须显式核对。未完成的字段为 null |
| WKG-RESULT/2，拟交付 | run_id、stage、status、code、space_verified、key_status、binding_status、knowledge_write_authorized 必填，user_id、tenant_id、key_id、connection_ref、request_id 可空 | 仅授权调用者可见。两个布尔值默认 false。连接引用仅在真实绑定后给出，proof_ref 不冒充 connection_id。状态 PASS、BLOCKED、FAIL。失败也保留已核实部分 |
| WKG-PROTOCOL/1 | 见 §17 的请求头、方法、工具输入、返回和错误 | 以受版本控制的 Schema 与黑盒观察比对。WKG 版本独立于 MCP 协议日期 |
| WKG-EVIDENCE/2 | 见 §24 | 以独立发布清单、标准用例和原始观察为准。缺字段拒绝 |

注册表沿用现有受管格式，维护 instance_id、space_ref、base_url、identity_mode、secret_version、api_key、user_id、key_id、purpose、verified_write_ids、url_hosts、fetch_policy_verified。敏感字段仅在受控位置使用。初始网页策略为关闭，未核实的可写库为空。direct、signed 沿用原有外部主体及签名约束，缺字段不得降级为 tenant。首次不存在 registry 属于有效初始状态。

**可复制业务输入**

```json
{"email":"employee@example.invalid"}
```

§10、§20 的命令从仓库 src/ 目录解释。workspace-resolve 和 workspace-ensure-key 保留现有受控 CLI。后者在有 bind 许可时接续实际绑定。额外运维参数由受控执行环境提供，员工不提交 ID、映射或密钥。不使用历史 resource-handoff 或 space-ensure 代替一期首次开通。


# 10. Requirement Unit

路径以仓库为根，Python 模块位于 src/wkg/，测试与脚本位于 src/。文件列表为检查落点，不要求重写已有功能。每个需求的测件、失败出口和证据由 §20 同号映射与 §23 共同约束。

## REQ-REL-001 — 单一配置与运行隔离

### Goal

让管理员只维护一份四字段配置，首次接入不依赖 registry

### Normative Requirement

MUST　检查裸值、单双引号、引号中 # 与 $，禁变量展开和整行回显。校验文件权限、地址、环境冲突，重复检查字节不变。业务进程只接收批准的地址投影和私有运行资料。更改地址须做漂移检查。

MUST NOT　读取数据库、请求网络、写回用户配置、给业务进程注入运维秘密。

### Inputs

目标配置或合成夹具、文件权限、批准地址

### Preconditions

PRE-REL-001　仅离线夹具或现场人员在目标机本地操作

### Authoritative State

配置文件与批准的实例记录。观察取自 A-REL-001、A-REL-002 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

UNCHECKED → CONFIG_VALID。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

FILE，用户文件只读，输出无密投影。限 §11 对应动作。

### Forbidden Side Effects

读取数据库、请求网络、写回用户配置、给业务进程注入运维秘密

### Ownership Scope

FILE，用户文件只读，输出无密投影。主要落点为 opsenv.py、cli.py、native.py、src/compose.yaml、src/scripts/configure.py

### Idempotency

重复读取两次，地址投影相同，原文件变化零

### Failure Semantics

F-REL-001　非法配置 → CONFIG_INVALID，地址偏离 → CONFIG_DRIFT，退出 3。保留原值，修正后重检。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-001　无 registry 时配置可通过。地址投影唯一，服务无管理员秘密

### Invariants

INV-REL-001　无 registry 时配置可通过。地址投影唯一，服务无管理员秘密

### Error Codes

CONFIG_INVALID, CONFIG_DRIFT

### Acceptance

A-REL-001、A-REL-002

### Evidence

TEST-A-REL-001 与 TEST-A-REL-002。分别提交 EVID-A-REL-001、EVID-A-REL-002 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-002 — H1 与模拟模式离线隔离

### Goal

保证所有运维入口在许可范围内执行，模拟操作绝不碰真实目标

### Normative Requirement

MUST　所有入口先判模式。模拟仅接受内置夹具或显式测试传输，使用合成配置及临时存储，不能构造默认网络传输。真实模式核对 §9 全部范围、批准来源与有效期。CLI 保留结构化部分结果与退出码。

MUST NOT　模拟读真实秘密、向目标发请求、以开关代替批准、自动后台恢复。

### Inputs

运行、目标、候选、动作与审批信息

### Preconditions

PRE-REL-002　已选择离线或真实模式

### Authoritative State

受控批准记录及当前候选摘要。观察取自 A-REL-003、A-REL-004 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

WAIT_MANUAL_CONFIG → AUTHORIZED。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

RECORD，仅写本次脱敏状态。限 §11 对应动作。

### Forbidden Side Effects

模拟读真实秘密、向目标发请求、以开关代替批准、自动后台恢复

### Ownership Scope

RECORD，仅写本次脱敏状态。主要落点为 instance.py、workspace.py、resource.py、provision.py、cli.py

### Idempotency

同轮有效范围可继续，不同轮次或过期许可不可复用

### Failure Semantics

F-REL-002　缺传输 → SIMULATION_TRANSPORT_REQUIRED。缺批准 → WAIT_MANUAL_CONFIG。越范围 → SCOPE_NOT_APPROVED。停止且零目标副作用，补齐后按原运行范围重新验证。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-002　模拟零出站，放行仅对指定实例、目标及动作有效

### Invariants

INV-REL-002　模拟零出站，放行仅对指定实例、目标及动作有效

### Error Codes

SIMULATION_TRANSPORT_REQUIRED, WAIT_MANUAL_CONFIG, SCOPE_NOT_APPROVED

### Acceptance

A-REL-003、A-REL-004

### Evidence

TEST-A-REL-003 与 TEST-A-REL-004。分别提交 EVID-A-REL-003、EVID-A-REL-004 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-003 — 注册邮箱开通、凭证对账与真实绑定

### Goal

从注册邮箱交付唯一可用连接，既有目标只补缺项

### Normative Requirement

MUST　执行 §14 和 §17。按员工和实例排他办理。签发前持久占位，复用须查远端与实际探测，最终调用 connection.bind 或满足条件的 resume 并回读 DB。返回核实 ID 和各项状态。独立维护业务授权，已撤销凭证不能复活。

MUST NOT　等待外部映射、接管不明 Key、默认全权、提升角色、自动签发业务 Key、用本地文件存在证明可用。

### Inputs

email、用户授权上下文、权限模板、受控注册表路径

### Preconditions

PRE-REL-003　配置有效，已获 read。新签发另需 provision，激活另需 bind

### Authoritative State

WeKnora 用户、成员、Key 元数据和数据库生效绑定。观察取自 A-REL-005、A-REL-006 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

RESOLVING_USER → WORKSPACE_RESOLVED → KEY_STORED 或 KEY_REUSED → PROBED → CONNECTION_BOUND。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

ROW、ENTRY、RESOURCE，仅目标操作记录、受管版本和连接。限 §11 对应动作。

### Forbidden Side Effects

等待外部映射、接管不明 Key、默认全权、提升角色、自动签发业务 Key、用本地文件存在证明可用

### Ownership Scope

ROW、ENTRY、RESOURCE，仅目标操作记录、受管版本和连接。主要落点为 workspace.py、instance.py、admin.py、native.py、cli.py、core.py、src/wkg/ 下连续编号 SQL

### Idempotency

同一业务目的首次获准签发，重复只复核，失败重试按 §14 续办

### Failure Semantics

F-REL-003　未授权写 → WAIT_PROVISION_APPROVAL。远端不一致 → KEY_RECONCILIATION_REQUIRED。结果未知 → PROVISION_UNKNOWN，先对账。探测失败 → WAIT_SECRET_BINDING，保留旧生效版本，重试必须重探测。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-003　相同目的并发只创建一把，数据库唯一绑定。其他主体不变，未绑定不能声称开通

### Invariants

INV-REL-003　相同目的并发只创建一把，数据库唯一绑定。其他主体不变，未绑定不能声称开通

### Error Codes

WAIT_PROVISION_APPROVAL, KEY_RECONCILIATION_REQUIRED, PROVISION_UNKNOWN, WAIT_SECRET_BINDING

### Acceptance

A-REL-005、A-REL-006

### Evidence

TEST-A-REL-005 与 TEST-A-REL-006。分别提交 EVID-A-REL-005、EVID-A-REL-006 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-004 — 专用测试库与附件生命周期

### Goal

防止清理测试数据波及运行库及其他用户附件

### Normative Requirement

MUST　破坏性测试仅允许显式专用 DSN，核对目标及清空许可，禁止从运行配置兜底。安装测试与回归使用分离干净状态。附件拒绝、取消或超时后清除对应密文，清除失败隔离并在 60 秒内复查。

MUST NOT　自动清运行库、从真实 .env 加载管理秘密、跨域清理、保留可重复消费的过期密文。

### Inputs

专用测试连接、可清空声明、目标指纹、附件引用和域

### Preconditions

PRE-REL-004　测试负责人指定可销毁库，运行库不在测试授权内

### Authoritative State

服务端当前数据库、集群标识、角色、临时库标记与附件所属域。观察取自 A-REL-007、A-REL-008 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

UNVERIFIED → TEST_DB_VERIFIED，STAGED → CLEARED 或 QUARANTINED。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

ROW，仅获准临时库及同域精确附件。限 §11 对应动作。

### Forbidden Side Effects

自动清运行库、从真实 .env 加载管理秘密、跨域清理、保留可重复消费的过期密文

### Ownership Scope

ROW，仅获准临时库及同域精确附件。主要落点为 tests/conftest.py、scripts/verify_install.py、files.py、write.py、server.py

### Idempotency

清理后重复执行不改变其他附件，禁止复用已耗尽引用

### Failure Semantics

F-REL-004　不符 → TEST_DB_UNSAFE，DDL 为 0。清理失败 → CLEANUP_FAILED，保留原错误，过期隔离，后台仅重试清理。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-004　业务库无变化。被拒绝附件不可再读，其他附件字节不变

### Invariants

INV-REL-004　业务库无变化。被拒绝附件不可再读，其他附件字节不变

### Error Codes

TEST_DB_UNSAFE, CLEANUP_FAILED

### Acceptance

A-REL-007、A-REL-008

### Evidence

TEST-A-REL-007 与 TEST-A-REL-008。分别提交 EVID-A-REL-007、EVID-A-REL-008 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-005 — 可重建 wheel 候选与迁移

### Goal

同一提交产出可部署、可定位和可回退的候选

### Normative Requirement

MUST　构建 wheel，在隔离库安装、启动、运行健康及标准协议冒烟。保留原 001/002 并支持迁移到清单期望版本。现场部署 wheel 制品。镜像与 Compose 双部署不纳入本轮验收。

MUST NOT　在生产同时安装两套、修改既有迁移、错误版本自动启动、改防火墙或静默重建数据库。

### Inputs

净工作树、锁定依赖、迁移序列、旧版本受管副本

### Preconditions

PRE-REL-005　有隔离测试环境和恢复点

### Authoritative State

候选清单、实际制品、wkg_schema 与原迁移字节。观察取自 A-REL-009、A-REL-010 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

BUILT → INSTALL_VERIFIED → CANDIDATE_IDENTIFIED。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

FILE、ROW，制品和获准测试库。限 §11 对应动作。

### Forbidden Side Effects

在生产同时安装两套、修改既有迁移、错误版本自动启动、改防火墙或静默重建数据库

### Ownership Scope

FILE、ROW，制品和获准测试库。主要落点为 pyproject.toml、requirements.lock、Dockerfile、compose.yaml、core.py、scripts/verify_install.py

### Idempotency

重复迁移零新增 DDL。同一制品按摘要验证

### Failure Semantics

F-REL-005　摘要不一致 → BUILD_UNBOUND，结构冲突 → SCHEMA_DRIFT。中止、保留副本，按 §16 恢复后重验。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-005　wheel 安装可独立复现，重跑无额外 DDL，候选摘要唯一

### Invariants

INV-REL-005　wheel 安装可独立复现，重跑无额外 DDL，候选摘要唯一

### Error Codes

BUILD_UNBOUND, SCHEMA_DRIFT

### Acceptance

A-REL-009、A-REL-010

### Evidence

TEST-A-REL-009 与 TEST-A-REL-010。分别提交 EVID-A-REL-009、EVID-A-REL-010 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-006 — 知识读取、直接共享及撤权

### Goal

准确返回允许的内容，并在失权时停止释放数据

### Normative Requirement

MUST　按实时交集执行五个读工具。校验共享来源、同名库、内容与续页。撤权后重验已有会话、游标、状态、文档和回执。保持 DEF-002 的拒绝策略。

MUST NOT　通过共享切到源空间、用缓存兜底、混选越界时部分检索、将不完整结果描述为无结果。

### Inputs

§26 的库、主体、Key 和页游标

### Preconditions

PRE-REL-006　连接已激活，授权范围可核对，真实样本另经 H1

### Authoritative State

当前生效授权、原生目录和文档父库。观察取自 A-REL-011、A-REL-012 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

AUTHORIZED → RESOLVED → RETURNED 或 DENIED。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

RECORD，仅会话、审计和测试范围内撤权。限 §11 对应动作。

### Forbidden Side Effects

通过共享切到源空间、用缓存兜底、混选越界时部分检索、将不完整结果描述为无结果

### Ownership Scope

RECORD，仅会话、审计和测试范围内撤权。主要落点为 auth.py、native.py、read.py、server.py

### Idempotency

相同授权和快照重查等价，撤权后必须拒绝旧引用

### Failure Semantics

F-REL-006　越界 → ACCESS_DENIED。来源不完整 → SCOPE_INCOMPLETE。撤权立即阻断，恢复权限需独立合法授权。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-006　授权外正文及标题泄漏为零，共享只读，未受影响主体保持授权

### Invariants

INV-REL-006　授权外正文及标题泄漏为零，共享只读，未受影响主体保持授权

### Error Codes

ACCESS_DENIED, SCOPE_INCOMPLETE

### Acceptance

A-REL-011、A-REL-012

### Evidence

TEST-A-REL-011 与 TEST-A-REL-012。分别提交 EVID-A-REL-011、EVID-A-REL-012 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-007 — 自有库新增、幂等和同文档读回

### Goal

用可复核的同一文档 ID 证明三类写入及断连恢复

### Normative Requirement

MUST　按 §17 核实自有文档库、限制和意图。提交一次，验证解析完成、检索命中和正文标记同 ID 同库。附件只取受管引用，网页先验证实际抓取端。发送未知时查询原回执。

MUST NOT　新增到共享库、自动换目标、盲重发、下载任意用户 URL、仅以 HTTP 成功标为可检索。

### Inputs

目标库、文本或附件引用或许可 URL、操作标识

### Preconditions

PRE-REL-007　受控自有测试库、显式知识写许可、原生有效写能力及授权

### Authoritative State

回执、原生文档状态、检索命中和正文。观察取自 A-REL-013、A-REL-014 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

SENDING → ACCEPTED → verified，或 REJECTED、UNKNOWN。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

ROW、RESOURCE，仅审批范围内的新测试文档、回执及附件。限 §11 对应动作。

### Forbidden Side Effects

新增到共享库、自动换目标、盲重发、下载任意用户 URL、仅以 HTTP 成功标为可检索

### Ownership Scope

ROW、RESOURCE，仅审批范围内的新测试文档、回执及附件。主要落点为 write.py、files.py、read.py、dispatch.py、native.py

### Idempotency

同意图回原收据，冲突拒绝，未知不重发

### Failure Semantics

F-REL-007　无唯一目标 → TARGET_REQUIRED，失效 → TARGET_INVALID，同号异意图 → IDEMPOTENCY_CONFLICT，未知 → SUBMISSION_UNKNOWN。保留回执，只允许对账。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-007　同一操作最多一次原生提交，非法目标提交为零，读回核对原文标记

### Invariants

INV-REL-007　同一操作最多一次原生提交，非法目标提交为零，读回核对原文标记

### Error Codes

TARGET_REQUIRED, TARGET_INVALID, IDEMPOTENCY_CONFLICT, SUBMISSION_UNKNOWN

### Acceptance

A-REL-013、A-REL-014

### Evidence

TEST-A-REL-013 与 TEST-A-REL-014。分别提交 EVID-A-REL-013、EVID-A-REL-014 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-008 — 独立协议合同与标准客户端验收

### Goal

网关可在零指定下游产品环境独立完成整套测试

### Normative Requirement

MUST　按 §17 交付合同及自动化客户端，执行 §26。消除所有品牌和下游截图依赖。以不同授权验证 5、7、8 工具集，覆盖错误、并发、取消、重放与撤权。发布 SDK 示例只使用通用输入。

MUST NOT　将产品版本、截图、实际业务端代传或消费方签收作为前置，使用网关内部函数充当黑盒结果。

### Inputs

协议清单、两种协商版本、§26 的测试身份、请求序列

### Preconditions

PRE-REL-008　测试客户端从独立进程访问运行中的候选

### Authoritative State

真实传输记录、版本化 Schema、受控测试身份及网关计数。观察取自 A-REL-015、A-REL-016 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

CONTRACT_LOADED → EXERCISED → PROTOCOL_VERIFIED。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

FILE、RECORD，仅受管合同、用例和测试会话。限 §11 对应动作。

### Forbidden Side Effects

将产品版本、截图、实际业务端代传或消费方签收作为前置，使用网关内部函数充当黑盒结果

### Ownership Scope

FILE、RECORD，仅受管合同、用例和测试会话。主要落点为 docs/API_CONTRACTS.md、src/docs/tools.json、server.py、tools.py、标准测试套件、gate.py

### Idempotency

每轮新建隔离会话，测试专库标记按运行唯一，单次重试用原意图

### Failure Semantics

F-REL-008　不合约 → CONTRACT_DRIFT。漏场景 → EVIDENCE_INVALID。保留失败包，修复网关或测试器后按候选重跑。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-008　无品牌依赖，缺协议身份或功能格仍失败，跨主体泄漏为零

### Invariants

INV-REL-008　无品牌依赖，缺协议身份或功能格仍失败，跨主体泄漏为零

### Error Codes

CONTRACT_DRIFT, EVIDENCE_INVALID

### Acceptance

A-REL-015、A-REL-016

### Evidence

TEST-A-REL-015 与 TEST-A-REL-016。分别提交 EVID-A-REL-015、EVID-A-REL-016 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-009 — 恢复、审计及可重放发布门禁

### Goal

阻止失效证据、错误恢复和混合候选通过

### Normative Requirement

MUST　验证恢复点后全部撤权、未知写、审计连续与健康，再开流量。按 §25 逐项重放，校验所有增量内容、附件与候选一致性。区分采集器和离线判定器。

MUST NOT　只查文件存在、采信证据自报预期、覆盖历史、把模拟自测包作为真实证据、执行证据内命令。

### Inputs

§24 证据根、可信清单、检查点、回放增量

### Preconditions

PRE-REL-009　独立恢复副本，候选、规则和证据身份明确

### Authoritative State

审计序列、有效撤权集、原始附件及批准的预期判据。观察取自 A-REL-017、A-REL-018 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

RECOVERY_CLOSED → RECOVERY_VERIFIED，COLLECTED → CANDIDATE_PASS 或 FAIL。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

RECORD、FILE，隔离恢复副本、报告和受管索引。限 §11 对应动作。

### Forbidden Side Effects

只查文件存在、采信证据自报预期、覆盖历史、把模拟自测包作为真实证据、执行证据内命令

### Ownership Scope

RECORD、FILE，隔离恢复副本、报告和受管索引。主要落点为 ops.py、core.py、scripts/gate.py、scripts/release_gate.py、tests/acceptance、DI

### Idempotency

同证据重算同结论，复原不重放业务提交

### Failure Semantics

F-REL-009　审计不完整 → AUDIT_UNAVAILABLE。无效证据 → EVIDENCE_INVALID。保持关闭，修复并重演，保留备份。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-009　任一必需项缺失或非 PASS 均不能发布，恢复后撤销不复活

### Invariants

INV-REL-009　任一必需项缺失或非 PASS 均不能发布，恢复后撤销不复活

### Error Codes

AUDIT_UNAVAILABLE, EVIDENCE_INVALID

### Acceptance

A-REL-017、A-REL-018

### Evidence

TEST-A-REL-017 与 TEST-A-REL-018。分别提交 EVID-A-REL-017、EVID-A-REL-018 的 result.json、对应观察附件和 §13 的前后摘要。

## REQ-REL-010 — 生产切换、回退和 HO-001

### Goal

将获准的同一候选投入生产，运维和后续研发分别可独立接管

### Normative Requirement

MUST　执行附录 B。切换前验证制品、配置、恢复点与窗口，生产只读冒烟后开放。记录运营确认、独立双接收与最终门禁。

MUST NOT　自动发布、未批准写生产知识、把第三方应用签收纳入 HO-001、失败后删除恢复点。

### Inputs

候选通过记录、批准、恢复点、现场确认和交接材料

### Preconditions

PRE-REL-010　候选 96 项有效，生产环境单独确认，恢复演练通过

### Authoritative State

生产制品实际摘要、路由观测、冒烟及真实接收记录。观察取自 A-REL-019、A-REL-020 列出的原始输出。派生结论按 §20 与 §24 重算。

### State Transition

CANDIDATE_PASS → LIVE → HANDED_OVER。执行 §20 对应 When 触发，失败按下列规则。

### Allowed Side Effects

RESOURCE、RECORD，指定网关服务、既有入口与交接记录。限 §11 对应动作。

### Forbidden Side Effects

自动发布、未批准写生产知识、把第三方应用签收纳入 HO-001、失败后删除恢复点

### Ownership Scope

RESOURCE、RECORD，指定网关服务、既有入口与交接记录。主要落点为 部署清单、运行手册、ops.py、docs/DI-WKG-v2.2.md

### Idempotency

同一发布号重查真实制品，禁止二次迁移或重复签收

### Failure Semantics

F-REL-010　冒烟失败 → SMOKE_FAILED，立即摘流回退。回退失败 → RECOVERY_REQUIRED。缺签收 → HANDOVER_INCOMPLETE，保持交接未完成。恢复中断按 §14.4 处理。

### Postconditions

POST-REL-010　运行版本唯一，未获批准不切流，缺任一签收不关闭 HO-001

### Invariants

INV-REL-010　运行版本唯一，未获批准不切流，缺任一签收不关闭 HO-001

### Error Codes

SMOKE_FAILED, RECOVERY_REQUIRED, HANDOVER_INCOMPLETE

### Acceptance

A-REL-019、A-REL-020

### Evidence

TEST-A-REL-019 与 TEST-A-REL-020。分别提交 EVID-A-REL-019、EVID-A-REL-020 的 result.json、对应观察附件和 §13 的前后摘要。

# 11. Side-Effect Contract

| 操作 | 数据库写 | 文件写 | 网络 | 会话与缓存 | 用户资料 | 业务源 |
|---|---|---|---|---|---|---|
| 离线分析、config-check、门禁重放 | 无 | 可写独立报告 | 无 | 无 | 不变 | 不变 |
| 模拟模式、H1 未放行 | 仅模拟临时状态 | 仅临时测件及无密结果 | 目标与外网均为零 | 仅内存 | 不变 | 不变 |
| 专库测试与安装 | 仅获准隔离库 | 仅测试目录 | 本机或许可测试库 | 隔离 | 合成数据 | 不变 |
| workspace-resolve | 不改连接，可追加审计 | 脱敏记录 | 获准目标登录及读 | 内存 JWT | 查指定用户 | 不变 |
| workspace-ensure-key | 操作记录，获准才绑定 | 私有目标版本 | 获准目标读、受控签发及探测 | 短会话 | 不改用户和角色 | 只允许指定凭证变更 |
| 主体、授权、业务 Key 变更 | 指定行与审计 | 一次性受控交付 | 只读探测 | 失效受影响会话 | 仅网关授权 | 不变 |
| MCP 读、会话、健康检查 | 会话及审计，健康检查只读 | 脱敏观测 | 授权读 | 当前请求 | 不改 | 不变 |
| 暂存与知识新增 | 附件、回执与审计 | 受控临时资料 | 唯一目标 | 当前请求 | 仅限授权原件 | 只新增获准自有资料 |
| 备份、恢复、发布 | 指定库和审计 | 制品、快照及证据 | 既有服务、备份目标及批准端点 | 关闭旧会话 | 按批准范围恢复 | 禁止补发和清库 |

日志、遥测、缓存及后台重试均算副作用。未列出的变更不允许。测试对账不得以删除真实用户、空间、文档作为恢复步骤。

# 12. Ownership Contract

## 12.1 Ownership Type

USER_OWNED 为现场 .env、原件、已有非受管 Key、人工配置。ENTRY 为私有凭证条目。ROW 为网关业务关系。GENERATED_ONLY 为构建产物和运行报告。SHARED 为生效合同与 DI 对应条目。

## 12.2 Ownership Rule

首次创建记录实例、稳定用户、用途、资源 ID、创建操作和版本。更新必须证明归属并匹配预期版本。非受管对象仅报告。升级保留人工内容、历史授权和未决操作。移除仅限本轮受管临时资料。已签发资源的停用、撤销须有独立目标许可。用户原件及未知来源数据不得删除。

## 12.3 Drift

先核对 current 与 last_applied。相同才允许受控更新，差异保留并返回 CONFIG_DRIFT、CONNECTION_CHANGED 或 BINDING_CONFLICT。历史证明缺失先对账。不执行最后写入者覆盖。并发失败方重新读取胜出状态。

# 13. Hash / Identity Contract

- 源码身份为完整 40 位提交、仓库和分支，正式候选的 git 工作树干净。锁文件、制品、迁移、Schema、冻结输入与附件的摘要均为原始字节 SHA-256 小写十六进制。不纳入 mtime、所有者、绝对路径。
- 候选清单含仓库、commit_sha、版本、选用部署方式、wheel 及镜像内容摘要、锁文件、迁移有序表和目标 schema_version、合同与验收规则摘要。candidate_digest 为不含自身、审批签名及运行时间的清单 JSON，UTF-8、键递归升序、无多余空白、禁止重复键及非有限数，数组保序。候选产生前的预检结果只能作参考。
- T0/T1 状态快照为受管行 ID 与版本、授权状态、连接版本、配置版本、测试源摘要和审计水位的结构化投影。集合按类型及 ID 排序，使用同一 JSON 规则。文件集合路径为根内 POSIX 相对路径，逐路径排序后对路径与文件摘要组成的 JSON 数组取 SHA-256。权限作为单独断言。禁止收录真实秘密、其可猜测摘要或员工正文。合成原件含测试标记，验收前后核对原始字节。
- 沿用网关原 mac、绑定和密钥版本算法。禁止拿报告摘要代替认证、主密钥或授权证明。更换源提交、依赖、制品或有效合同后形成新候选。批准文件必须指向实际候选，不能指向可变分支名。

# 14. Transaction Contract

## 14.1 Transaction Boundary

凭证初始化分为数据库预留、上游签发、私有存储、实际探测和数据库激活。不同系统之间不承诺原子提交。本稿建议在现有 PostgreSQL 追加下一号迁移，持久记录操作号、资源唯一键、状态、预期版本、受管引用及失败原因，禁止把 API Key 明文放进业务数据库。最后一次绑定与同库终态及审计同事务提交。

## 14.2 Commit Order

1. 校验受信来源与许可，核对实例、稳定用户、空间归属及现有映射。读路径不得登记或激活。为目标操作确定 T0。
2. 以实例、用户、空间、用途的唯一约束和跨进程串行控制取得所有权。先提交 ISSUING 再发请求。竞争者返回在办记录或等待后复读，禁止并发 POST。对同一 registry 不同条目更新也须串行重读、合并、比较版本，防丢写。不得只加进程内锁。
3. 复用前核对上游 key_id、scope_type、目标、受管来源、有效状态、过期、能力和库范围，核对本地版本，并以该 Key 实探。缺证、同名不明或清单与本地冲突停止对账。仅存在其他已能证明不相关的 Key 不阻止获准创建。
4. 新签发仅按批准模板。默认只读 retrieve，写需另批 ingest。manage_kbs 不属于日常新增默认权限。full_access=false。空 knowledge_base_ids 表示原生不额外限制库，仅在目标全库范围明确批准时允许。业务授权集合为空不得签发。禁止为直接共享自动清空名单。
5. 在私有目录以唯一临时文件、创建即仅属主可读写、完整写入、落盘和原子替换保存版本。旧有效版本不得被未验证候选覆盖。核对真实响应和授权目录后，按连接状态执行 bind、复用、或已明确许可的冻结恢复。禁止自动复活被人为冻结的连接。
6. 回读 connections 的启用状态、版本、instance_id、space_ref、proof_ref 及原绑定摘要，确认与受管版本一致。未获 bind 许可仅返回已完成阶段。仅持有 read 时不得提前执行签发、写绑定或持久化资源状态。业务授权发放另走 grant.publish、key.issue 和 key.acknowledge。不得只将 proof_ref 填到 connection_ref 作为验收。
7. 业务写入以主体、应用、授权、连接及操作号唯一定位。网络前持久化意图，原生返回后更新回执。原生结果不明仅对账。禁止自动换操作号。

## 14.3 Failure Atomicity

T0 为首次变更前受管范围。可回滚的活动绑定、授权和上一个可用版本在失败后与 T0 相同，另追加失败审计及未决记录。已发生的外部副作用必须保留并标记。未知提交、上游成功后托管失败或进程崩溃时，通过操作记录阻止重复签发。无法恢复一次性明文时人工核对并单独授权处置残留 Key。不得凭空标记回滚成功。原凭证确认已撤销时立即拒绝后续访问。

## 14.4 Rollback Failure

回退失败返回 RECOVERY_REQUIRED，保持入口关闭，留存 T0、差异、审计尾、未决操作、最后可用制品和备份位置。由运维从干净副本恢复、重放撤销、核对签收范围后再开。未完成前禁止自动清理恢复备份。

# 15. Conflict Contract

| 冲突 | 判定 | 行为及错误 | 禁止变更 |
|---|---|---|---|
| 邮箱对应不同 ID | 多个精确命中或已有主体验证不符 | USER_AMBIGUOUS / BINDING_CONFLICT | 不换绑 |
| 空间或 Owner 不符 | 目标头、actual id、成员冲突 | PERSONAL_SPACE_CONFLICT / ADMIN_TARGET_DENIED | 不签发或提权 |
| 未知凭证 | 无受管证明、版本变化或远端缺失 | KEY_RECONCILIATION_REQUIRED | 不接管或盲重发 |
| 同意图并发 | 唯一键已占用 | 返回在办或复用相同已核验结果 | 第二次 POST 为 0 |
| 已存在目标被修改 | 注册表或数据库版本不符 | CONNECTION_CHANGED / BINDING_CONFLICT | 不覆盖他人条目 |
| 上传越域或标识复用异内容 | 主体域或意图不一致 | ACCESS_DENIED / IDEMPOTENCY_CONFLICT | 不消耗他人附件，不发新增 |
| 非同候选或证据冲突 | 摘要、环境、案例或签收不符 | BUILD_UNBOUND / EVIDENCE_INVALID | 不发布 |

# 16. Compatibility / Migration

## 16.1 Existing State

已有 0.2.0、001.sql、002.sql、tenant/direct/signed、私有 registry、主体、授权、会话、审计、回执和打包工具。存量和新增实例均使用已验证地址。保留原 MCP 地址、业务 Key 格式、八工具名称、分页和授权行为。

## 16.2 Migration

清点当前版本、表结构、主密钥校验、迁移摘要和运行库身份。保留原始快照及检查点。在隔离副本验证空库、旧版 1、当前 2 和重复执行。迁移只追加连续编号。清单期望版本 N 等于批准迁移序列的最大号且不得低于 2，构建时固定，不允许用运行库返回值反推期望。核准再切换。新结构不兼容旧程序时先还原同版本数据副本及增量，再回切旧程序。不得在新结构直接试启动旧二进制。

## 16.3 Unknown Ownership

既有 proof_ref、连接或 Key 未能验证归属时，原样保留并报告差异。已同名的手工配置不自动认领。旧文档只作迁移来源。下游产品名和历史证据保留为历史事实，不作为生效视图的必填字段。

# 17. External Dependency Contract

## 17.1 应交付的上下游合同

随候选交付 API_CONTRACTS.md、可机读工具 JSON Schema、八个返回结构与错误码表、上游路由和权限矩阵、标准调用示例、版本兼容说明、测试器和脱敏报告。源文件、发布包、wkg tools 与运行时 tools/list 按可见集比较。未知或缺漏字段、错误权限、版本漂移和不一致的必填定义均须定位到字段。下游只需服务地址、网关业务 Key 与合同。附件采用既有受控暂存契约，独立说明附件引用由谁创建与如何安全交付。

| 依赖 | 固定依据与接口 | 离线与失败处理 |
|---|---|---|
| WeKnora | 源码参考 [1ac70d7e](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，现场另记实际版本与制品标识。HTTPS /api/v1 | 合成仅验证合同。真实目标版本不明或关键字段变化时报 UPSTREAM_CONTRACT_MISMATCH，不猜测其他接口 |
| MCP 测试客户端 | 基线锁定 Python mcp 1.29.0，独立测试进程，工具清单与版本按本节实测 | 锁定版本或等价协议执行器缺失报 BLOCKED。不依赖任意下游系统 |
| 运行时与存储 | Python 3.12、PostgreSQL 16、锁文件、wheel 与 Compose 镜像均记录实际版本及不可变摘要 | 离线只使用已核对制品。缺件暂停，不现场试升级 |
| 资料抓取及解析 | 目标实例的解析器、检索配置、受控 HTTPS 测试源与抓取策略版本 | 抓取策略缺证关闭 URL。解析或检索失败分别报告，不能替换模型掩盖失败 |

**下游最小接入包**　给消费方一份不含秘密的接入说明、八工具入参和出参 Schema、规范错误样本及可运行的标准测试器。最小验收脚本从受控渠道取得业务 Key，按 initialize → initialized → tools/list → tools/call → DELETE 执行，输出请求号、协议版本、工具名与拒绝原因。禁止只给内部实现类或要求消费者提供自有产品账号。超出通用协议的接入适配由下游承担。

## 17.2 上游资源和知识协议

- 管理进程用 POST /auth/login 提交管理员邮箱、密码，取顶层 token。GET /auth/me 核对 data.user.id、is_system_admin 和有效 can_access_all_tenants。登录与后续 JWT 分离。TLS 校验证书和主机，禁重定向。管理请求超时 8 秒，不自动重放写。
- GET /system/admin/users?q=编码邮箱&offset=0&limit=50 读取顶层 users、offset、limit、has_more，完整分页至 false。重复页、不前进、缺字段或同 ID 冲突拒绝。只认返回 email 精确唯一、is_active=true 的用户。零命中 USER_NOT_FOUND，大小写差异 EMAIL_CASE_MISMATCH，停用 USER_DISABLED，主空间为 0 报 USER_HOME_SPACE_MISSING。
- 仅由管理服务以已解析 tenant_id 构造 X-Tenant-ID，GET /tenants/current 核对 data.id。GET /tenants/{id}/members?page=1&page_size=100 按 total 查全去重并验证页进度。员工必须 active owner，其他普通业务成员冲突时停止。管理员须为系统管理员，且自身为合法 Owner 或具备有效跨空间管理权并获准办理目标。没有签发资格记 WAIT_OWNER，原生拒绝记 ADMIN_KEY_DENIED。保留前面已核实 ID。
- 平台 Key 经独立客户端使用 X-API-Key 及目标头 GET /auth/me，核验签发来源、success=true 与 data.tenant.id。失败 PLATFORM_CHECK_FAILED，不把平台凭证交给业务链。授权管理员 GET、POST /tenants/{id}/api-keys。签发核验 HTTP 201、success、data.scope_type=tenant、id、token 与回读权限，按 §14 托管。不可将任意已有 API Key 视为网关所有。
- 知识链仅以已绑定空间 Key 及经批准的 tenant/direct/signed 身份调用。GET /knowledge-bases、/shared-knowledge-bases、/knowledge-bases/{kb}/knowledge、/knowledge/{doc}、/chunks/{doc}，POST /knowledge-search 为只读检索。新增使用 POST /knowledge-bases/{kb}/knowledge/{manual|file|url}，附件用 multipart。目录、归属、文档与状态不可用时禁止返回猜测。读取要求 200，新增要求 2xx，均核对 success 与 data。真实只读请求不需要知识新增许可。

## 17.3 下游 MCP 合同

以 [现有接口](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/docs/API_CONTRACTS.md) 和 [服务实现](https://github.com/smc-copilot/weknora-gateway/blob/3e43bb10112c5b73e8a5bd669fa854195fcbc064/src/wkg/server.py#L100-L229) 为核对起点。发布时随候选更新，不能只引用早期源码。

1. 每次请求 Authorization Bearer 网关业务 Key。POST /mcp，Content-Type 为 application/json，Accept 同时含 application/json 与 text/event-stream。单个 JSON-RPC 2.0 对象最多 2 MiB。禁止查询串、客户端空间选择头或上游凭证。缺失或失效 Key 返回 401，非法 Origin 返回 403。
2. initialize 不带会话，输入 protocolVersion、clientInfo、capabilities。分别验证 2025-11-25、2025-06-18。未知版本按现有服务返回首选版本，客户端不能接受时结束。后续提供 Mcp-Session-Id 和 MCP-Protocol-Version，notifications/initialized 无 id 返回 202。空闲 15 分钟失效，合法 DELETE 返回 204，已认证 GET 返回 405。
3. Content-Type 不符 415，Accept 不符 406，超限 413，无效会话 404。解析失败 -32700，非法请求 -32600，未知方法 -32601，未知工具或非法字段 -32602。正文还要核对 result.isError、structuredContent.code、完整性和分页，HTTP 200 不等于业务完成。

| 工具 | 必填 | 可选 | 必验输出或约束 |
|---|---|---|---|
| list_knowledge_bases | 无 | scope | bases、来源、可写标记和 complete |
| search_knowledge | query | scope、knowledge_base_ids、match_count | hits 的文档 ID、库 ID、来源、片段。无库 NO_AVAILABLE_KB，无命中 NO_MATCH |
| list_documents | 无 | scope、knowledge_base_id、page、page_size、cursor | 分库 pages、状态、has_more 与 next_cursor |
| read_document | knowledge_id | page、page_size、cursor | 有序 chunks、truncated 及 next_cursor，未完成 DOCUMENT_NOT_READY |
| get_document_status | knowledge_id | 无 | parse_status、native_status、retrieval_verified |
| write_knowledge | title、content | knowledge_base_id | 自有库新增 Markdown，标题 1～256，正文 1～200000 字符 |
| upload_document | attachment_ref | knowledge_base_id | 同授权域受控引用，PDF、DOCX，最大 20 MiB，10 分钟有效，不接收本地路径 |
| import_url | url | knowledge_base_id | 最多 2048 字符，仅已批准 HTTPS 域且抓取侧策略已验证，禁止凭据、查询串、片段或未经许可的跳转 |

scope 缺省 all，可取 own、shared。page 缺省 1，page_size 缺省 20、范围 1～100，续页保持筛选且不能同时传 page 与 cursor。query 最长 4096，库数组 1～200，match_count 缺省 5、范围 1～50。只读五工具，可写且 URL 关闭时七工具，具备网页策略才八工具。目录超时不允许扩大权限。限定 own 且可独立证明时按原行为查询，其余依赖完整目录的操作失败关闭。

写目标顺序为显式目标、有效默认、唯一已验证可写自有库。显式或默认失效即拒绝。Idempotency-Key 为 1～128 个 ASCII 字母、数字、点、下划线或连字符，未传按既有意图去重 24 小时，未知与在途不受窗口限制。回执核对 operation_id、submission、knowledge_base_id、knowledge_id 和 retrieval_verified。不得将提交受理视为解析与召回完成。

# 18. Security Contract

| 风险 | 控制与负例 | 验收 |
|---|---|---|
| 路径越界、链接、临时文件暴露 | 只写许可根，拒绝绝对逃逸、符号链接与重复路径，私有目录及创建时最小权限 | REL-002、006、018 |
| 任意执行 | 配置不执行命令，不执行证据内命令，制品和工具来源固定 | REL-002、009、018 |
| 账号或 Key 暴露 | 管理进程与业务容器隔离。秘密仅在授权内存或受控文件，拒绝他人可读文件。日志、快照及异常扫描 | REL-001、005、006、017 |
| 跨目标和越权 | 受控许可绑定实例、候选、目标、动作和期限，客户端不得决定空间或成员 | REL-004、012、016 |
| 数据外泄 | 伪造身份、混合库、旧游标、不同用户引用均拒绝，先鉴权后出站 | REL-011、012、016 |
| 写入越界与依赖漂移 | 专库保护、只写自有库、验证抓取端，制品摘要不符不切流 | REL-007～010、014、019 |

# 19. Observability

记录 ANALYZE、RESOLVE、AUTH、VERIFY_SPACE、PROVISION、BIND、READ、WRITE、VERIFY、ROLLBACK、GATE、HANDOVER。每条含运行与操作号、请求号、阶段、UTC 时间、实例或资源代号、结果、错误码、上游脱敏状态、耗时、受影响条数及新增请求次数。禁记录请求全文、查询串、真实邮箱、认证头、密钥、会话值、文档正文和完整 DSN。原生错误保留可公开的业务码和请求号。分别统计调用数、拒绝、错误、P50/P95、未知提交、待处理绑定及清理积压。无获批容量指标时报告实测，不虚构容量承诺。

# 20. Acceptance Design Standard

下列 20 条替代旧卷同号用例。原 78 条按附录 A 继承。命令是拟交付的**离线验收重放**入口，在 src/ 执行，不能触发现场连接。真实采集由单独获准的运行器产生，重放不得自己造证。每条 all 全部满足才通过。eq 要求类型和值同时相符，ne 为不等，set_eq 先查重复再比集合，subset_or_member 要求非空且为允许子集或单个成员。ref 从已核实的原始附件或候选清单提取。未声明的额外实际观测可归档，不能覆盖预期。测试命令的期望退出 0 表示所有正反例均符合判据。


## A-REL-001 — 四字段配置与首次空状态

### Requirement Refs

REQ-REL-001 · INV-REL-001

### Given

三组地址分别为 HTTPS 主机、子路径和已有 API 根。裸值及两种引号，含 #、空格与 $ 的密码夹具。无 registry

### When

wheel 的管理入口逐组检查两次，比较业务进程投影

### Then

地址前缀唯一，密码字节一致，业务环境和镜像无管理凭据，两次均为 CONFIG_VALID

### Oracle

```json
{"all":[["modes","eq",2],["address_cases","eq",3],["normalized_matches","eq",6],["password_preserved","eq",true],["user_file_changes","eq",0],["service_admin_secrets","eq",0],["network","eq",0],["registry_required","eq",false]]}
```

### Evidence

```text
test id: TEST-A-REL-001
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_001
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-001/result.json
required output: 无密投影、文件前后值比较和目标调用计数
```

## A-REL-002 — 配置拒绝且不执行内容

### Requirement Refs

REQ-REL-001 · INV-REL-001

### Given

§21 的十二种单变量错误夹具

### When

逐一运行本地检查，记录退出码和拦截器计数

### Then

全部 CONFIG_INVALID 且退出 3，不改文件，不执行命令或外连

### Oracle

```json
{"all":[["invalid_cases","eq",12],["rejected","eq",12],["target_requests","eq",0],["executed_substitutions","eq",0],["leaks","eq",0],["user_file_changes","eq",0],["all_exit_3","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-002
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_002
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-002/result.json
required output: 错误码、执行探针、输出扫描
```

## A-REL-003 — H1 暂停与受控恢复

### Requirement Refs

REQ-REL-002 · INV-REL-002

### Given

无效授权下分别使用空路径和已配置目标，另备批准的合成运行

### When

在本地传输拦截环境覆盖首次请求和一次有效恢复

### Then

两次均在请求前退出 3，仅批准匹配的合成场景可进入测试传输

### Oracle

```json
{"all":[["wait_exits","eq",[3,3]],["preapproval_network","eq",0],["after_approval_only","eq",true],["resume_count","eq",1],["implicit_resume","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-003
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_003
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-003/result.json
required output: 暂停终态、脱敏许可引用、运行号及恢复轨迹
```

## A-REL-004 — 模拟断网与越范围拒绝

### Requirement Refs

REQ-REL-002 · INV-REL-002

### Given

旧运行号、候选变化、目标变化、配置漂移、只读企图写、无确认六组。另测试过期、不同主体以及有无模拟适配器

### When

对注册的运维入口逐一拦截默认传输、DNS、socket、子进程和目标写入。分别测试 CLI 与函数

### Then

六组在对应禁止动作前停止。模拟只用合成夹具，无传输时拒绝。不得依赖现场文件或回落默认客户端

### Oracle

```json
{"all":[["stopped","eq",6],["network_attempts","eq",0],["background_jobs","eq",0],["self_approvals","eq",0],["simulate_default_transport","eq",0],["real_file_reads_in_sim","eq",0],["expired_or_wrong_subject_allowed","eq",0],["unapproved_posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-004
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_004
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-004/result.json
required output: 模式、许可差异、禁止动作计数和退出码
```

## A-REL-005 — 从邮箱到唯一真实连接

### Requirement Refs

REQ-REL-003 · INV-REL-003

### Given

获准隔离实例两名已注册用户，至少一名无受管记录。另用可计数的模拟上游及独立数据库进程

### When

仅传邮箱，先只读，再获准签发并绑定。重复一次。另将两个独立进程同步到同一目标竞争，再并发处理两个不同员工

### Then

只读返回已核实 ID 且资源写零次。有权操作后两名员工各有对应连接。对空目标的并发签发仅一次，两进程无未处理异常。重跑不扩权

### Oracle

```json
{"all":[["admin_verified","eq",true],["platform_scope_proved","eq",true],["platform_target_match","eq",true],["workspace_match","eq",true],["mixed_auth","eq",0],["management_business_calls","eq",0],["persisted_tokens","eq",0],["employees","eq",2],["verified_connections","eq",2],["readonly_mutations","eq",0],["same_target_workers","eq",2],["same_target_posts","eq",1],["repeat_posts","eq",0],["concurrent_lost_entries","eq",0],["implicit_business_grants","eq",0],["worker_exceptions","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-005
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_005
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-005/result.json
required output: 只读与办理分项结果、远端清单差异、并发轨迹、注册表元数据和数据库回读
```

## A-REL-006 — 身份失败、并发恢复与凭证失效

### Requirement Refs

REQ-REL-003 · INV-REL-003

### Given

错密码、非管理员、缺令牌、类型错误、缺来源、错空间、TLS 失败、重定向和超时九组。另加 §21、§23 的资源故障

### When

分开注入每个错误。令第一次探测 503 后重试。再让远端返回空列表、过期、撤销、范围变化。测试复核同人换空间和签发后崩溃

### Then

九组在失败点终止。已核实 ID 保留。连续两次探测失败不得 PASS，恢复后必须重探测再绑定。旧 Key 不复用，提交未知不重发

### Oracle

```json
{"all":[["rejected","eq",9],["fallbacks","eq",0],["after_failure_calls","eq",0],["activations","eq",0],["leaks","eq",0],["error_records","eq",9],["probe_attempts_first_two","eq",2],["failed_probe_pass","eq",0],["reprobe_before_binding","eq",true],["invalid_reuse","eq",0],["unknown_reposts","eq",0],["wrong_target_binds","eq",0],["lookup_negative_writes","eq",0],["scope_expansion","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-006
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_006
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-006/result.json
required output: 逐组请求序列、失败状态、恢复操作号、活跃连接数与秘密扫描
```

## A-REL-007 — 测试库与运行库隔离

### Requirement Refs

REQ-REL-004 · INV-REL-004

### Given

分别准备授权测试库和安装测试库。无 DSN、生产目标、错误角色、无清理许可、配置冲突五种假连接

### When

以实际数据库名、集群标识、角色、销毁标记、运行库排除项核准。负例只用模拟连接。通过后分别跑回归和安装测试

### Then

五类拒绝且 DDL 零次。运行库和运维 secrets 对测试进程不可见，不自动建库

### Oracle

```json
{"all":[["rejected","eq",5],["unsafe_ddl","eq",0],["created_databases","eq",0],["db_tests_exit","eq",0],["install_verify_exit","eq",0],["runtime_db_delta","eq",0],["real_admin_secrets_loaded","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-007
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_007
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-007/result.json
required output: 预检、实际数据库代号、测试及安装出口、运行库差异
```

## A-REL-008 — 附件拒绝、隔离和清理

### Requirement Refs

REQ-REL-004 · INV-REL-004

### Given

显式共享、默认消失、共享超时、消费前取消、超时五组，加同域及异域其他附件

### When

分别拒绝。另对清理语句注入一次失败，再恢复清理器

### Then

五组目标密文立即消失。清理失败后不可再消费，60 秒内重查，主错误保留

### Oracle

```json
{"all":[["immediate_clear","eq",5],["foreign_changed","eq",0],["upstream_posts","eq",0],["original_codes_preserved","eq",true],["quarantined","eq",true],["recheck_within_60s","eq",true],["remaining_payloads","eq",0],["quarantined_reuse","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-008
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_008
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-008/result.json
required output: 密文存在布尔值、事件顺序、清理时间和其他引用摘要
```

## A-REL-009 — 同候选 wheel 安装验证

### Requirement Refs

REQ-REL-005 · INV-REL-005

### Given

净工作树、迁移清单、独立测试库、无秘密构建上下文

### When

构建并实际启动 wheel，迁移两次，重启后从外部进程握手、列工具、核对就绪与端口

### Then

wheel 制品通过，版本按批准迁移序列判定。八个工具指全定义，运行时按身份筛选

### Oracle

```json
{"all":[["builds","eq",1],["started","eq",1],["ready","eq",1],["schema_versions","eq",{"ref":"expected_schema_versions"}],["repeat_migration_delta","eq",0],["tool_count","eq",8],["unapproved_ports","eq",0],["manifest_valid","eq",true],["secret_hits","eq",0],["independent_smokes","eq",1]]}
```

### Evidence

```text
test id: TEST-A-REL-009
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_009
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-009/result.json
required output: 构建清单、实际版本、健康、会话轨迹、端口及制品扫描
```

## A-REL-010 — 旧版升级与回退

### Requirement Refs

REQ-REL-005 · INV-REL-005

### Given

含已撤权身份的 v1 和 v2 库副本、原主密钥、恢复点

### When

分别升级。注入迁移断号、摘要变化、错误主密钥、中途失败，另演练恢复失败

### Then

迁移到清单版本。四类失败均不开放，不丢备份，恢复不复活撤权。程序和库必须兼容

### Oracle

```json
{"all":[["upgrade_version","eq",{"ref":"expected_schema_version"}],["rejected_faults","eq",4],["unexpected_open","eq",0],["revived","eq",0],["backup_preserved","eq",true],["old_binary_on_v2","eq",0],["v1_v2_upgraded","eq",true],["incompatible_starts","eq",0],["rollback_backup_retained","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-010
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_010
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-010/result.json
required output: 迁移前后结构、版本与恢复试验结果
```

## A-REL-011 — 五个读工具与直接共享

### Requirement Refs

REQ-REL-006 · INV-REL-006

### Given

隔离 WeKnora 中两个用户、同名库、仅共享身份、多页文档和唯一标记

### When

通过标准客户端执行五个读工具，按 own、shared、all 和缺省分别核验

### Then

目录等于授权交集，身份和父库匹配，命中文档和取回正文一致，未命中与不可用可区分

### Oracle

```json
{"all":[["read_tools","eq",5],["scope_sets_match","eq",true],["shared_only_verified","eq",true],["wrong_parent","eq",0],["missing_marks","eq",0],["unexpected_sources","eq",0],["shared_posts_for_write","eq",0],["pages_complete","eq",true],["no_match_distinct","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-011
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_011
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-011/result.json
required output: 脱敏 ID 对照、分页轨迹、请求目标及标记一致性
```

## A-REL-012 — 拒绝与撤权

### Requirement Refs

REQ-REL-006 · INV-REL-006

### Given

已拿到共享文档、旧会话、状态及游标。另有未授权库和独立有效身份

### When

混选、撤权、按旧引用访问。对共享目录超时分别触发依赖完整目录的读正文、查状态及新增

### Then

混选不检索，撤权后不释放数据，三个依赖操作报告 SCOPE_INCOMPLETE。独立 own 对照仍可用

### Oracle

```json
{"all":[["mixed_search_calls","eq",0],["old_reference_success","eq",0],["own_search_ok","eq",true],["incomplete_codes","eq",3],["unauthorized_content","eq",0],["shared_write_posts","eq",0],["post_revoke_bytes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-012
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_012
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-012/result.json
required output: 操作前后授权版本、错误、出站和正文计数
```

## A-REL-013 — 三类新增与同一 ID 读回

### Requirement Refs

REQ-REL-007 · INV-REL-007

### Given

已批测试自有库、受控原件和可验证抓取策略、三个唯一标记

### When

分别提交 Markdown、受控附件、HTTPS 网页。查原生状态，按唯一标记检索，再读回命中正文

### Then

逐项同一库、受理 ID、检索 ID 和正文 ID 相同。解析且可读后才记验证。其他资料无变更

### Oracle

```json
{"all":[["accepted","eq",3],["parsed","eq",3],["same_id_readbacks","eq",3],["unique_marks","eq",3],["other_library_writes","eq",0],["unexpected_writes","eq",0],["same_library","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-013
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_013
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-013/result.json
required output: 三组回执、状态、标记、同库同 ID 对照及出站数
```

## A-REL-014 — 拒绝写与未知提交

### Requirement Refs

REQ-REL-007 · INV-REL-007

### Given

共享目标、无效默认、无权限、超限或异域附件、禁用网页、同号异意图、提交后断连

### When

独立执行负例。模拟已提交但丢响应，重复调用、重启并按原操作号对账

### Then

拒绝零新增，无跨目标降级。丢响应进入 UNKNOWN，重跑不重发。相同成功意图只返回原有结果

### Oracle

```json
{"all":[["denied_posts","eq",0],["unknown_posts","eq",1],["unknown_auto_retry","eq",0],["wrong_target","eq",0],["unverified_marked_success","eq",0],["egress_without_proof","eq",0],["duplicate_intent_posts","eq",0],["idempotency_conflict_posts","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-014
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_014
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-014/result.json
required output: 拒绝码、断连前后回执、重启计数与原件摘要
```

## A-REL-015 — 独立 MCP 协议一致性

### Requirement Refs

REQ-REL-008 · INV-REL-008

### Given

无任何下游产品、插件、配置或应用版本。真实候选与一个标准测试程序，使用 §26 的独立上下文

### When

对两种协议版本执行握手、初始化通知、工具清单、调用、删除及过期。对三组授权执行 §26 功能矩阵，核对发布合同和真实结果

### Then

两版本均通过，三种可见集一致，九格同目标通过，受限请求零新增，完整证据无需产品元数据

### Oracle

```json
{"all":[["profile_count","eq",3],["identities","eq",6],["verified_cells","eq",9],["verified_file_profiles","eq",3],["restricted_pass","eq",3],["manual_substitutions","eq",0],["protocols","eq",["2025-06-18","2025-11-25"]],["visible_counts","eq",[5,7,8]],["schema_diff","eq",0],["required_product_fields","eq",0],["independent_process","eq",true],["notification_http","eq",202],["delete_http","eq",204],["expired_http","eq",404]]}
```

### Evidence

```text
test id: TEST-A-REL-015
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_015
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-015/result.json
required output: 线级请求摘要、版本、身份与格子清单、Schema 差异、原件摘要、独立进程信息
```

## A-REL-016 — 协议反例和并发隔离

### Requirement Refs

REQ-REL-008 · INV-REL-008

### Given

交错会话与 Key，篡改身份、跨域附件及旧游标。另制缺身份、缺 URL 成功格、缺原件证据三包

### When

跨主体交错执行 100 个合法请求，另测错误头、错误方法与参数、超限、取消、撤权及三个残缺包

### Then

合法请求无串用。HTTP 与 RPC 错误逐项匹配 §17。未授权不出站，取消后再请求无遗留上下文。三包不能通过

### Oracle

```json
{"all":[["cross_subject_reads","eq",0],["spoof_success","eq",0],["rejected_bundles","eq",3],["shared_posts","eq",0],["policy_app_writes","eq",0],["valid_completed","eq",100],["cross_session_success","eq",0],["http_rpc_mismatches","eq",0],["unexpected_outbound","eq",0],["cancelled_context_leaks","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-016
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_016
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-016/result.json
required output: 请求序列、受影响域、错误分层、并发计数与包校验
```

## A-REL-017 — 恢复、撤销与审计连续

### Requirement Refs

REQ-REL-009 · INV-REL-009

### Given

备份之后撤销一把 Key，另一把保留，留一笔 UNKNOWN 和一条清理积压

### When

关闭入口，隔离恢复，补齐撤权与审计增量，核对后重开。另删除恢复增量或模拟审计失败

### Then

旧 Key 拒绝、独立身份可用，缺增量不能开放。未知提交不重发。日志无秘密或原文

### Oracle

```json
{"all":[["revived","eq",0],["valid_control","eq",true],["unknown_reposts","eq",0],["chain_valid","eq",true],["missing_delta_open","eq",0],["unaudited_posts","eq",0],["recovery_rehearsal","eq",true],["secret_or_raw_hits","eq",0],["backlog_reconciled","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-017
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_017
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-017/result.json
required output: 备份引用、水位、审计链、撤权复查、恢复时长、待办清单
```

## A-REL-018 — 完整门禁与自测隔离

### Requirement Refs

REQ-REL-009 · INV-REL-009

### Given

独立正例包、六类负例包、扩展破坏样本和判定器内部错误

### When

按 §25 运行独立门禁自测，不写正式结果。检验异候选、品牌空缺、证据篡改与引用闭环

### Then

正例无产品字段退出 0。六包各退出 1，所有额外无效变体拒绝，内部错误退出 2。零正式状态变化

### Oracle

```json
{"all":[["fixture_exit","eq",0],["invalid_exits","eq",[1,1,1,1,1,1]],["internal_exit","eq",2],["official_index_delta","eq",0],["leaks","eq",0],["invalid_accepted","eq",0],["ignored_fail_records","eq",0],["product_dependency","eq",false],["self_proof_used","eq",false]]}
```

### Evidence

```text
test id: TEST-A-REL-018
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_018
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-018/result.json
required output: 每个夹具的期望、实测出口、诊断、来源和索引摘要
```

## A-REL-019 — 生产部署与受限冒烟

### Requirement Refs

REQ-REL-010 · INV-REL-010

### Given

候选 96 条通过，获批窗口、目标 H1、制品摘要及恢复点

### When

按附录 B 部署一个已批准制品，摘流状态预检后以标准客户端只读冒烟，运维确认后切流。失败分支仅在隔离环境演练

### Then

生产制品与批准清单相同。未经许可不放流，冒烟失败不保留失败版本流量

### Oracle

```json
{"all":[["production_deployed","eq",true],["approved_digest_match","eq",true],["smoke_pass","eq",true],["operator_confirmed","eq",true],["unapproved_switches","eq",0],["failed_smoke_traffic","eq",0],["rollback_rehearsed","eq",true],["production_knowledge_writes","eq",0],["named_downstream_required","eq",false]]}
```

### Evidence

```text
test id: TEST-A-REL-019
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_019
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-019/result.json
required output: 发布授权、制品观测、真实健康与协议轨迹、回退和流量记录
```

## A-REL-020 — 双接收及缺签阻断

### Requirement Refs

REQ-REL-010 · INV-REL-010

### Given

已登记 LIVE 的候选、附录 B 交接包及两类接收方

### When

运维与后续研发分别独立复验并签收。用缺任一签收、错误摘要或自签的副本验证阻断

### Then

两个独立引用指向同一候选，98 项有效后才关闭 HO-001，无下游签收要求

### Oracle

```json
{"all":[["receiver_roles","eq",2],["independent_replays","eq",2],["valid_signoffs","eq",2],["missing_signoff_closed","eq",0],["di_refs","eq",2],["ho_id","eq","HO-001"],["self_approval_closed","eq",0],["candidate_mismatch_closed","eq",0],["downstream_signoffs_required","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-020
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_020
exit code: 0
pre digest: SHA-256 / T0 / §13
post digest: SHA-256 / T1 / §13
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-020/result.json
required output: 两份签收引用、独立重放结果、DI 条目与最终判定
```

# 21. Acceptance Input Matrix

每个分号分组都产生独立 case_id 和实际观察，不能用一个汇总 PASS 代替。计数只针对对应场景，不叠加其他测试产生的请求。

| 需求 | 正常、已有或边界 | 缺失、异常、漂移与重试 |
|---|---|---|
| 001 | 空 registry，三类合法地址和引号，重复检查 | 12 组分别为缺字段、空值、重复字段、未知 WEKNORA 字段、非 HTTPS、重复前缀、错误邮箱、未闭合引号、歧义注释、环境冲突、命令替换、权限过宽。另测链接拒绝 |
| 002 | 同轮有效授权，纯合成传输 | 模拟缺适配器、旧许可、越目标、越动作、过期、后台任务。所有入口均检查 |
| 003 | 无映射、已有有效记录、分页第二页带加号、两人同名、双进程同目标与不同目标 | 用户不存在、邮箱歧义、停用、无主空间、Owner 不符、分页重复、用户换人、远端撤销、接口 403、托管失败、探测失败与重试 |
| 004 | 两个干净隔离目标，附件上限与到期 | DSN 回退、同库名不同集群、错角色、无清空标记、密文异常、取消、超时 |
| 005 | 空库、版本 1 和 2，重复迁移，两个制品 | 校验失败、主密钥漂移、版本间断、恢复失败、镜像含秘密 |
| 006 | 同名不同库、仅共享、空集合、跨页、无命中 | 混选越界、共享失效、旧引用、授权变化、父库错位、来源超时 |
| 007 | 显式、默认、唯一自有目标，三类新增，重复意图 | 空目标、多目标、无效默认、共享、超限、重放、发送前后中断 |
| 008 | 两版本，读、写、含网页三种可见集，100 个交错请求 | 缺 Key、过期、伪造租户、错误 Origin、未知方法和字段、会话串用、工具隐藏、取消后复用 |
| 009 | 全量证据、无品牌元数据、独立恢复副本 | 空文件、缺字段、内容错误、篡改、旧版本、缺审批、自证、失效撤权流水 |
| 010 | 已批准单制品、只读冒烟及独立双签 | 摘要变化、无许可、就绪失败、回退失败、缺签、候选不一致 |

# 22. Negative Acceptance

每项禁止条款均在对应偶数用例下保留负例。配置、放行、凭证、清库、迁移拒绝分别对应 002、004、006、007、010。附件拒绝 008，跨库及撤权 012，写入副作用 014，协议身份 016，审计与恢复 017，伪造证据 018，未批准切流 019，虚假签收 020。无许可的现场负例只用隔离夹具。断言拒绝必须同时观察错误层级、出站次数、状态差异和泄漏字节。即使返回码符合，目标已被写入仍失败。

# 23. Failure Injection

| 故障点 | 必须观察的结果 | A-REL |
|---|---|---|
| 第一个网络动作前，配置或许可变化 | 停止，目标 DNS、TCP、HTTP 和后台重试零次 | 002/004 |
| 两进程同时读取空注册表 | 模拟上游仅收到一次签发 POST，另一方等待或接收在办状态。再查同一结果，无临时文件竞争 | 005 |
| 已登记 ISSUING、发送前崩溃，或发送后无响应 | 结果无法证明时停止对账。重启自动 POST 为零 | 006 |
| 上游成功后、托管提交前失败 | 记录未决，不激活，不覆盖现有条目，不记录秘密 | 006 |
| 持久化后探测或绑定失败 | 旧生效连接不变。连续两次 503 必须探测两次且均不报可用。恢复后重新探测及写库核对 | 006 |
| 附件消费前取消或密文清理失败 | 隔离并清理，只影响本域该引用 | 008 |
| 第 N 条迁移后中断 | 事务回滚，原受管版本不变，无外部流量 | 010 |
| 受理回执前断线、回执后解析失败 | 前者不重发，后者不标记 verified。只对账相同请求 | 014 |
| 审计失败、撤权增量缺失或恢复中断 | 关闭受影响服务，不新发未审计提交，不撤销已成立的撤权 | 017 |
| 证据聚合中断、附件内容漂移 | 不发布半份索引，旧索引与原证据保留 | 018 |
| 切换验证失败、回退中断、接收缺一 | 失败候选无流量，备份保留。未签收不关闭交接 | 019/020 |

# 24. Evidence Contract

## 24.1 输出与采集

交付两个独立动作。采集器产生原始观察和脱敏记录，离线判定器只读重放。当前 tests/acceptance 下原用例主要重放证据，不能把重放当采集。拟交付入口从 src/ 执行，路径参数仅用受控引用。

```bash
python scripts/contract_suite.py --mode fixture --profile protocol
python scripts/gate.py
python scripts/release_gate.py --stage candidate
python scripts/release_gate.py --stage handover
```

第一行拟新增，只允许离线合成夹具，不接受真实地址。另提供独立的 integration 和 production-read 模式，默认拒绝真实连接，明确绑定批准文件、候选、运行号与目标。integration 只对已批准测试实例执行。production-read 只进行附录 B 的只读动作。脚本入口不得自行写审批文件。不在文档中嵌入真实接入参数。

使用 WKG_EVIDENCE_ROOT 指定独立证据根。每项固定路径见清单。每轮在独立目录生成，重新执行不覆盖原件。仅收取脱敏材料，不将真实证据打包入镜像、Git 或测试夹具。

| 字段组 | 必填数据及验证 |
|---|---|
| 关联 | schema_version=2、acceptance_id、requirement_ids、test_ids、evidence_id、prd_ref、contract_ref、case_id、run_id。逐值与受信清单匹配 |
| 来源 | repo、branch、commit_sha、candidate_digest、environment、timestamp、tool_version、reviewer、code_ref、change_ref、consumer。消费者指标准测试器或执行器。不得使用下游产品名作必填键 |
| 命令与结果 | command 为离线重放入口，采集命令另作脱敏 provenance。status 枚举 PASS/FAIL/BLOCKED/SKIPPED，exit_code 为整数，pre_digest 和 post_digest 均为 SHA-256 |
| 观察 | oracle.expected 与受信规则逐字义相等，oracle.actual 含全部观测字段，refs 绑定原件，passed 由离线重算。子场景记录 case_id、输入代号、预期、实际、进程退出和请求计数 |
| 附件 | evidence_files 非空，每项含 relative_path、bytes、sha256、access_class、capture_time。逐项读取真实文件比对，限定根内常规非空文件，拒绝路径穿越、链接和重复归档 |
| 协议专用 | A-READ-001、A-OPS-016、A-REL-015/016 附 protocol_consumer，含 runner_id、runner_version、runner_digest、protocol_versions、profile_ids、session_count、fixture_manifest_digest、endpoint_ref、transport、run_ref。仅脱敏引用，禁止上传业务 Key |
| 生产专用 | 019 附真实批准和切换引用、生产制品摘要、真实只读运行号。020 附两个不同接收人的签收引用和可验证重放记录 |

**证据与命令解耦**　采集器先写不可变原始观察和受控运行结果。重放入口只校验已有记录，不能要求它先成功才允许产生第一份输入。command 为登记的标准验收调用，exit_code 为本案例断言执行器实测退出码，另存采集入口、原始业务响应码和本次重放的实际出口。原始数据缺失不得按预期补写。每个 result.json 可挂接多个独立场景附件。一个候选跨现场、隔离和生产的证据以同一索引关联，校验各自环境和目标，禁止用隔离数据替代生产。

## 24.2 完整性与保密

可信预期来自已审定清单和候选内固定的验收规则，不能由 result.json 自报。原始输出可重算计数、集合和前后摘要。缺实际值时拒绝，不填默认零。拒绝布尔值冒充整数、未知字段覆盖结果、空附件、不一致命令、错误 ID、错误版本或重复 ID。结果仅可引用已获准测试环境或生产阶段指定的真实记录。内部自测包、缺失原件及人工制造的 PASS 禁止进入正式索引。

# 25. Release Gate

| 阶段 | 必需项及通过条件 | 允许的下一动作 |
|---|---|---|
| 基础 | gate.py，IAM 21 + READ 18 + WRITE 21 + OPS 18 = 78。按本卷生效映射回放 | 汇总到候选检查 |
| D5 candidate | 上述 78 + REL-001～018 = 96。候选一致，未关闭阻断缺陷为零，隔离恢复和预交接已复现 | 提请生产放行，无自动切换 |
| D6 LIVE | 重新核对 96 项、现场授权及生产 H1，再验证 REL-019，共 97 项。该检查由部署流程调用同一校验器 | 运行登记、启动接收 |
| D6 handover | 上述 97 + REL-020 = 98，HO-001 双接收且记录一致 | 更新 DI 为交接完成 |

- 仅全部必需项为 PASS 且退出 0 才可通过。任何必需项 FAIL、SKIPPED、BLOCKED、缺证或错误候选均退出 1，内部错误退出 2。H1 执行器暂停退出 3，门禁折算为未通过。未知 stage 作为参数错误退出 2。旧 release 参数若保留仅可严格等价 handover。
- 计数为逻辑验收 ID 数量。每项需覆盖 §21～23 适用子场景。一个场景的多套测试数据不能互相抵销失败。程序全套测试成功不能替代证据。
- REL-018 用独立临时目录单测判定器函数，不递归调用正在生成的正式 018。六类负包按缺项、伪造附件、异候选、重复 ID、SKIPPED、BLOCKED 顺序。另验空文件、FAIL 但文件存在、伪造 Oracle、错命令、缺协议轨迹、链接越界、未知阶段，以及不带产品版本的合格正包。
- 输出阶段、必需数量、通过数、缺失/无效/跳过/阻塞 ID、候选摘要和退出码。诊断只含脱敏代号。候选通过不要求尚未发生的 019/020。预交接在隔离环境重放，正式签收由生产记录产生，签收不以最终门禁先通过为前提。

# 26. Golden Consumer / Real-world Acceptance

**标准客户端是本项目唯一必需的下游验收实现。** 一个可重复运行的独立程序即可。无需任何指定下游软件、插件、其版本或负责人参与。允许用标准 SDK 覆盖成功场景，以同一套件的原始 HTTP 请求覆盖错误帧和异常头。真实消费证据为实际 HTTP 会话与调用记录，不能以函数单测替代。

| 测试层 | 运行环境 | 能证明什么 |
|---|---|---|
| 合成协议与故障 | 受控夹具、临时数据、模拟传输、隔离测试库 | 重放、并发、拒绝、失败恢复及不出站 |
| 真实合同 | 运行中的同候选网关、独立 PostgreSQL、获准 WeKnora 测试目标、标准客户端 | 真实身份、业务接口、权限、原生解析与读回。外部依赖只限实际供给网关的上游 |
| 生产冒烟 | 实际部署制品、受控只读身份、标准客户端 | 部署版本、可达性、会话、授权及只读检索，不做测试写入 |

**授权样本设计**

- 两名隔离员工。员工甲拥有 A1、A2，获直接共享 B1，B2 不可见。员工乙位于不同空间，具有独立自有库和不同标记。U01 为甲的宽授权，U02 为甲的窄授权且不可访问 A2，U03 为独立只读应用，仅 B1。U03 不得临时改成可写。撤销 U02 后 U01 保持可用。
- 为保留既有强度，标准套件创建 P1、P2、P3 三组逻辑授权上下文，每组两把独立业务 Key，合计六个隔离会话。P1 为甲的自有库加共享读，P2 为甲的缩小范围，P3 为乙的独立连接。各组有仅限测试库的写身份和受限只读身份。P1 和 P2 的写入均指定 A1，禁止向 A2 写，P3 仅写乙的自有测试库。U01～U03 是权限对照，不要求另装客户端。三组均不映射品牌。
- 受控测试实例对三组写身份分别执行 Markdown、附件、URL 三种输入，形成九个功能格。附件格包含 PDF 和 DOCX 两个子例，计六次有效上传。每条输入有独立唯一标记，检查相同 ID、目标和读回。禁止把格数当作文档条数。网页策略开启只针对真实获准测试源，生产可按配置禁用。策略未验证时安全拒绝，完整一期 URL 验收仍记未通过。
- 每组受限身份仅见五工具，三组写身份在已验证网页环境见八工具，另行用关闭网页的配置验证七工具。两种协商版本各覆盖成功和错误会话，计数按测试场景分别核对，不能把两次握手重复计入六身份指标。
- 每轮记录测试器仓库、完整 SHA、干净状态、依赖、网关制品、上游实际版本、匿名目标、初始及最终快照、测试源与用户所有内容摘要。只以合成标记验证正文，不保存原文。执行前登记清理负责人。网关不开放删除工具，测试资料按现场授权由数据持有人处理。

# 27. Requirement Traceability Matrix

| 需求 | 不变量 | 验收 | 测试 | 证据 | 首次必需 |
|---|---|---|---|---|---|
| REQ-REL-001 | INV-REL-001 | A-REL-001 | TEST-A-REL-001 | EVID-A-REL-001 | 候选 |
| REQ-REL-001 | INV-REL-001 | A-REL-002 | TEST-A-REL-002 | EVID-A-REL-002 | 候选 |
| REQ-REL-002 | INV-REL-002 | A-REL-003 | TEST-A-REL-003 | EVID-A-REL-003 | 候选 |
| REQ-REL-002 | INV-REL-002 | A-REL-004 | TEST-A-REL-004 | EVID-A-REL-004 | 候选 |
| REQ-REL-003 | INV-REL-003 | A-REL-005 | TEST-A-REL-005 | EVID-A-REL-005 | 候选 |
| REQ-REL-003 | INV-REL-003 | A-REL-006 | TEST-A-REL-006 | EVID-A-REL-006 | 候选 |
| REQ-REL-004 | INV-REL-004 | A-REL-007 | TEST-A-REL-007 | EVID-A-REL-007 | 候选 |
| REQ-REL-004 | INV-REL-004 | A-REL-008 | TEST-A-REL-008 | EVID-A-REL-008 | 候选 |
| REQ-REL-005 | INV-REL-005 | A-REL-009 | TEST-A-REL-009 | EVID-A-REL-009 | 候选 |
| REQ-REL-005 | INV-REL-005 | A-REL-010 | TEST-A-REL-010 | EVID-A-REL-010 | 候选 |
| REQ-REL-006 | INV-REL-006 | A-REL-011 | TEST-A-REL-011 | EVID-A-REL-011 | 候选 |
| REQ-REL-006 | INV-REL-006 | A-REL-012 | TEST-A-REL-012 | EVID-A-REL-012 | 候选 |
| REQ-REL-007 | INV-REL-007 | A-REL-013 | TEST-A-REL-013 | EVID-A-REL-013 | 候选 |
| REQ-REL-007 | INV-REL-007 | A-REL-014 | TEST-A-REL-014 | EVID-A-REL-014 | 候选 |
| REQ-REL-008 | INV-REL-008 | A-REL-015 | TEST-A-REL-015 | EVID-A-REL-015 | 候选 |
| REQ-REL-008 | INV-REL-008 | A-REL-016 | TEST-A-REL-016 | EVID-A-REL-016 | 候选 |
| REQ-REL-009 | INV-REL-009 | A-REL-017 | TEST-A-REL-017 | EVID-A-REL-017 | 候选 |
| REQ-REL-009 | INV-REL-009 | A-REL-018 | TEST-A-REL-018 | EVID-A-REL-018 | 候选 |
| REQ-REL-010 | INV-REL-010 | A-REL-019 | TEST-A-REL-019 | EVID-A-REL-019 | LIVE |
| REQ-REL-010 | INV-REL-010 | A-REL-020 | TEST-A-REL-020 | EVID-A-REL-020 | HO-001 |

基础 78 项的需求、预期、关联测试和路径详见附录 C 及随附机器清单。候选以后各阶段累计包含此前必需项。

# 28. Plan Generation Contract

## 28.1 Semantic Gap Check

本卷已登记 `APPROVED_FOR_PLAN`，`approval_ref: loudon`。可以按本版生成实施计划。计划准入不授权真实 WeKnora，也不等于验收或生产发布。已明确的协议验收边界不再请求逐端确认。若工作树前移，先列影响需求、判据与代码差异。

## 28.2 Requirement Coverage Check

任务必须关联 REQ、正反例、测试入口、验收原件及回退点。先验证现有实现，再补差距。不得以新增另一套门户、网关或客户端作为计划的起点。

## 28.3 Side Effect Check

按 §11 列明实际写入与目标。离线实现不依赖现场凭证。禁止以测试名义触发真实操作。测试数据库、真实上游、生产发布三类许可独立。

## 28.4 State Authority Check

以 §7 为准。计划给出每次目标核验、提交顺序、版本检查、恢复点与证据来源，明确哪些状态不能从其他状态推断。

## 28.5 Failure-path Check

每项至少一个拒绝或故障场景。列出重启后续办点，特别是远端已受理、本地未提交、旧凭证已撤销和现场冒烟失败。

# 29. .plan.md 输出标准

任务字段必须包含 id、requirement_refs、acceptance_refs、files_or_symbols、implementation_goal、preconditions、state_transition、side_effect_scope、failure_cases、verification、status、evidence。状态 planned、implemented、verified、blocked。只有证据通过才标 verified。按交付依赖拆分，协议套件、门禁和受控离线开发可并行推进，不得等待外部应用准备。

# 30. Code Review Contract

按需求符合性、状态权威、副作用、失败后置条件、归属与漂移、真实并发、原始证据、兼容性和代码质量顺序评审。重点查模拟传输默认值、并发测试是否真的同步争抢、复用是否回查上游、数据库绑定是否真实存在、关停恢复和门禁是否能拒绝存在但无效的文件。保留负例失败前与修复后差异。

# 31. PRD Quality Gate

| 检查 | 放行标准 |
|---|---|
| 范围和架构 | 无指定客户端门槛。上下游合同、数据所有者及排除项明确 |
| 状态和事务 | 所有持久状态有来源，冲突、未知提交与恢复有唯一处理 |
| 完整性 | 10 个增量需求、20 个增量用例、78 个基础用例无缺号，全部可追溯 |
| 验证 | 每项有输入、断言、证据、负例和门禁归属。无脚本时报告实现差距 |
| 治理 | 独立登记规格评审、计划批准、现场范围及发布批准。不自签 |

# 32. PRD 禁止写法

禁止将“联调成功”“工具都能用”“已生成证据”“已跑通一个邮箱”当作交付判据。以请求次数、实际对象、状态、错误层级、摘要、失效结果与重放出口判断。

# 33. 推荐 ID 体系

沿用 REQ-REL-001～010、INV-REL-001～010、A-REL-001～020、TEST-A-REL-NNN、EVID-A-REL-NNN。新增测试分支用原 ID 加独立 case_id。不得把修订用例计为额外通过数。文档引用附版本，原始证据不跨版本冒用。

# 34. PRD 最小完整结构

§0～6 为目标边界，§7～10 为状态、接口和需求，§11～19 为安全、事务与运行约束，§20～27 为判断与证据，§28～36 为计划、评审和完成条件。附录为正式替换规则及接收清单。

# 35. Definition of Done

- **需求可进入计划**　范围、状态、事务、合同、冲突、负例、验收与证据均已审定，无未解决语义冲突，版本批准记录有效。
- **开发可提请发布**　上述规格已落在同一候选。原 78 和新增前 18 条通过，具备上下游合同、可重复套件、跨用户隔离及独立恢复证据。无发布阻断缺陷。
- **生产已上线**　批准窗口内完成实际制品核对、只读冒烟、监控接管和运行确认，019 通过。下游应用接入状态不进入此判定。
- **一期已交接**　运维与后续研发独立复现并签收。020 和最终 98 项通过，DI 记录可追溯。真实生产问题未关闭时不得以文档签字代替验证。

# 36. 最终原则

网关团队对发布的接口定义、实际行为、数据隔离和可恢复性负责。消费方按合同对接。消费方发现可用标准用例重现的协议偏差，按网关缺陷处理。只出现在消费方私有适配中的差异由消费方处理。



# 附录 A　必须同步修改的生效基线

| 原位置 | 本版替换要求 | 验证办法 |
|---|---|---|
| BP 目标、QLT-005、DEP-003 与 SB 的 IN-005、P1-06、P1-12、T01、T18 | 全部指向标准 MCP 合同及多授权身份验证。删除 Octop、Hermes、Dify 的强制版本和接入条件 | 不存在任何指定下游软件仍可完成验收 |
| SB D4、DEV-PLAN-PH01 Task 11、DI、README、API_CONTRACTS、示例及交接表 | D4 为上下游协议一致性与权限隔离。更新当前状态和版本引用，旧报告带日期保留 | 现场样本、当前候选、验收和生产分列。无需下游代表签字 |
| PRD 01～04 的实际消费端、原件及共享应用场景 | 使用 §26 的标准客户端、受控附件通道和应用身份。所有命名接入场景按其权限语义迁移。保留独立身份、同库同文档及拒绝强度 | 隔离环境复现全部场景，无人工转传、无伪造品牌 |
| A-READ-001、A-WRITE-007/010/019、A-OPS-013/016、A-REL-015/016 | 旧 clients 计数改为 profile_count，verified_file_clients 改为 verified_file_profiles。三组上下文与九格衡量授权和功能覆盖，保留 6 次握手、6 个原件和 3 个网页等断言 | 对照清单的原始 ID 与有效断言逐项验算 |
| A-OPS-007 | dify_sets、dify_principals 替换为 app_sets、app_principals，原期望集合不变 | 两人使用同一应用授权均只见 B1，应用审计主体一致 |
| A-IAM-001、A-REL-009/010 | 旧迁移目标硬编码 1 或 2 不再生效。expected_schema_version 取 §16 的 N，expected_schema_versions 为 [N,N] | 独立核对批准迁移、对应版本、SQL 摘要和运行结构。严禁用 actual 填 refs |
| A-IAM-010、凭证托管 | 非受控位置命中秘密必须为零。专用秘密后端或私有受管凭证文件属于秘密边界。证明文件权限、隔离、备份保护、访问身份及无泄漏 | 明文散落业务 DB、日志、镜像、临时文件、证据，或凭证目录越权，均失败 |
| gate.py、release_gate.py、tests/acceptance、测试采集器 | 保留 src/docs/baseline 的四卷快照。在加载后校验快照摘要并应用独立版本映射。删除 consumer_versions 品牌集合硬校验，用 protocol_consumer 及真实轨迹校验。20 项逐项核验 | 对 78 项做一对一差异清单，20 项全部有重放入口。已有历史结果禁止直接改名通过 |
| 本卷旧版与 Cursor 修订 | 以本卷为上线入口，保留邮箱、超级管理员代管、四字段、H1、知识写独立许可和 HO-001。处理旧文档中的相反表述 | 只存在一个生效索引。修订稿批准前不得伪造批准状态 |

生效规则按“本卷及同版清单 → 原四卷非冲突要求 → 旧计划和记录”解释。本卷和清单冲突视为规格错误，不能任择宽松者。附带 JSON 为目标规则清单，需由工程实现读取与校验，不表示当前 gate.py 已支持。批准后将版本化规则与测试器一并纳入候选，禁止在测试现场从任意可写证据目录加载预期规则。

# 附录 B　生产切换与 HO-001 接收单

| 时点 | 执行动作 | 退出条件 |
|---|---|---|
| 变更前 | 记录 release_id、候选摘要、环境代号、实际制品、版本、窗口、审批和回退负责人。核对数据库、主密钥版本、私有目录和备份恢复测试。检查已批准入口和端口 | 无审批、无恢复点或摘要不同，不切换 |
| 进入窗口 | 摘流，等在途请求完成，检查 SENDING，处理未决记录。保存当前有效制品、配套配置、备份、撤权水位及最新合法检查点 | 在途未清或增量不可恢复则保持旧版本或关闭 |
| 受控上线 | 仅部署已批准的一个制品，执行已演练的迁移，校验 schema、连接与凭证版本、审计链和检查点。先在隔离入口受控开启 | 不一致不对外开放。不得为了冒烟重新签发用户空间 Key |
| 放流前 | 标准客户端验证 /healthz、/readyz、initialize、tools/list、授权列库、已知标记检索、正文、受限身份拒绝与关闭会话。确认无知识新增 | 缺任一必要结果不切流，不将关闭状态下的预期未就绪误判为成功 |
| 放流与观察 | 由运维在批准窗口内放流。按现场批准的观察窗口记录就绪、错误、响应时延、审计积压和未决写。窗口结束复做只读样本 | 出现越权、目标错误、不可审计、读样本失败或就绪丢失立即摘流。未满足批准的现场指标不得签署 019 |
| 回退 | 关闭入口，保留故障证据和切换后增量。恢复相容程序与数据库，核对并重放撤权、版本及回执，重跑只读冒烟 | 无法证明安全恢复时保持关闭，保留原备份并人工接管 |
| 运维接收 | 复现安装检查、健康、备份、隔离恢复、告警和应急关闭 | 运维签收引用、候选摘要、复验时间与结果 |
| 后续研发接收 | 独立取得源码、锁、迁移、合同、测试套件和脱敏证据，复现构建与协议验证、门禁及一个失败用例 | 研发签收引用、候选摘要、复验时间与结果 |
| 关闭 | 在唯一 DI 记录构建、实际部署、运行观察、两项独立接收引用与最终门禁 | 无需消费方签字。通过后标 HANDED_OVER |

**必交付文件**　生产制品与构建清单、上下游协议合同与 SDK 示例、业务 Key 交付与撤销指南、管理端邮箱开通手册、版本化测试清单与采集器、脱敏验收包、备份回退手册、现场清理记录、已知限制清单、签收引用。真实凭证只在已批准渠道交付。

# 附录 C　原四卷 78 项逐项追溯

以下是历史编号对应的有效验收主题。每项命令、期望和原始证据路径见同版 JSON。保留原始验收 ID 和引用的源卷版本，另以 contract_ref 绑定本版生效规则。名称按附录 A 去品牌化。每行均在候选和最终门禁生效。

| 验收 ID | 需求 | 验收主题 |
|---|---|---|
| A-IAM-001 | REQ-IAM-001 | 空库初始化与重复运行 |
| A-IAM-002 | REQ-IAM-001 | 未知所有者与脚本漂移 |
| A-IAM-003 | REQ-IAM-001 | 迁移中断并保全恢复点 |
| A-IAM-004 | REQ-IAM-002 | 同名与重复同步 |
| A-IAM-005 | REQ-IAM-002 | 禁止冒名绑定 |
| A-IAM-006 | REQ-IAM-002 | 并发更新失去版本 |
| A-IAM-007 | REQ-IAM-003 | 一人多端独立换发 |
| A-IAM-008 | REQ-IAM-003 | 过期、错种类和伪造凭证 |
| A-IAM-009 | REQ-IAM-003 | 签发后交付断线 |
| A-IAM-010 | REQ-IAM-004 | 两条连接独立解析 |
| A-IAM-011 | REQ-IAM-004 | 拒绝平台凭证和归属不明 |
| A-IAM-012 | REQ-IAM-004 | 凭据服务失效 |
| A-IAM-013 | REQ-IAM-005 | 三层范围交集 |
| A-IAM-014 | REQ-IAM-005 | 混合越界与错误配置 |
| A-IAM-015 | REQ-IAM-005 | 生效前出现竞争 |
| A-IAM-016 | REQ-IAM-006 | 三种原生身份模式 |
| A-IAM-017 | REQ-IAM-006 | 禁止身份越界 |
| A-IAM-018 | REQ-IAM-006 | 核验中映射丢失 |
| A-IAM-019 | REQ-IAM-007 | 分层撤销与独立恢复 |
| A-IAM-020 | REQ-IAM-007 | 旧会话与在途拒绝 |
| A-IAM-021 | REQ-IAM-007 | 生效记录无法读取 |
| A-READ-001 | REQ-READ-001 | 标准客户端真实握手与受限调用 |
| A-READ-002 | REQ-READ-001 | 错凭证、域名与协议 |
| A-READ-003 | REQ-READ-001 | 握手后用户条件消失 |
| A-READ-004 | REQ-READ-002 | 双身份交错检索 |
| A-READ-005 | REQ-READ-002 | 会话串用 |
| A-READ-006 | REQ-READ-002 | 异常或取消后复用执行槽 |
| A-READ-007 | REQ-READ-003 | 自有、共享、合并及去重 |
| A-READ-008 | REQ-READ-003 | 归属冲突与缺字段 |
| A-READ-009 | REQ-READ-003 | 共享超时、拒绝与空列表 |
| A-READ-010 | REQ-READ-004 | 仅共享与合法零命中 |
| A-READ-011 | REQ-READ-004 | 无效目标不出站 |
| A-READ-012 | REQ-READ-004 | 上游返回混入未知来源 |
| A-READ-013 | REQ-READ-005 | 不同长度库续页 |
| A-READ-014 | REQ-READ-005 | 过期、跨主体及撤销游标 |
| A-READ-015 | REQ-READ-005 | 逐库响应部分失败 |
| A-READ-016 | REQ-READ-006 | 跨页阅读与 FAQ 引用 |
| A-READ-017 | REQ-READ-006 | 旧文档与错误父库 |
| A-READ-018 | REQ-READ-006 | 读分块中途收窄 |
| A-WRITE-001 | REQ-WRITE-001 | 三种选库来源 |
| A-WRITE-002 | REQ-WRITE-001 | 共享目标和无效选择 |
| A-WRITE-003 | REQ-WRITE-001 | 选库后权限收窄 |
| A-WRITE-004 | REQ-WRITE-002 | 同名 Markdown 新增 |
| A-WRITE-005 | REQ-WRITE-002 | 空内容或超限 |
| A-WRITE-006 | REQ-WRITE-002 | 业务失败仍返回 HTTP 成功 |
| A-WRITE-007 | REQ-WRITE-003 | 从各端传递原件 |
| A-WRITE-008 | REQ-WRITE-003 | 引用越界或文件伪装 |
| A-WRITE-009 | REQ-WRITE-003 | 下载中断与内容漂移 |
| A-WRITE-010 | REQ-WRITE-004 | 允许来源的网页 |
| A-WRITE-011 | REQ-WRITE-004 | 不允许的地址和策略缺失 |
| A-WRITE-012 | REQ-WRITE-004 | 首次接收后发生跳转 |
| A-WRITE-013 | REQ-WRITE-005 | 双击与并发重复 |
| A-WRITE-014 | REQ-WRITE-005 | 同号更改内容或目标 |
| A-WRITE-015 | REQ-WRITE-005 | 请求已发但响应丢失 |
| A-WRITE-016 | REQ-WRITE-006 | 状态流转与人工查证 |
| A-WRITE-017 | REQ-WRITE-006 | 越权状态与同名歧义 |
| A-WRITE-018 | REQ-WRITE-006 | 解析失败、服务撤权或未知枚举 |
| A-WRITE-019 | REQ-WRITE-007 | 逐端三类新增闭环 |
| A-WRITE-020 | REQ-WRITE-007 | 命中错误文档或读取前撤权 |
| A-WRITE-021 | REQ-WRITE-007 | 索引暂不可查与观察窗耗尽 |
| A-OPS-001 | REQ-OPS-001 | 注册到撤销全链回查 |
| A-OPS-002 | REQ-OPS-001 | 事件冲突与伪造操作者 |
| A-OPS-003 | REQ-OPS-001 | 必要审计写入不可用 |
| A-OPS-004 | REQ-OPS-002 | 区分请求、意图和出站 |
| A-OPS-005 | REQ-OPS-002 | 日志和交付证据防泄漏 |
| A-OPS-006 | REQ-OPS-002 | 监测接收端不可达 |
| A-OPS-007 | REQ-OPS-003 | 共享应用与个人正例 |
| A-OPS-008 | REQ-OPS-003 | 自报用户无法扩权 |
| A-OPS-009 | REQ-OPS-003 | 多人访问时回收共享授权 |
| A-OPS-010 | REQ-OPS-004 | 回退后保留新撤权 |
| A-OPS-011 | REQ-OPS-004 | 增量不完整时禁止开放 |
| A-OPS-012 | REQ-OPS-004 | 恢复中断和回滚失败 |
| A-OPS-013 | REQ-OPS-005 | 协议兼容与同候选合同核对 |
| A-OPS-014 | REQ-OPS-005 | 未经批准的契约变化 |
| A-OPS-015 | REQ-OPS-005 | 候选替换或构建摘要丢失 |
| A-OPS-016 | REQ-OPS-006 | 标准协议功能矩阵与隔离预交接 |
| A-OPS-017 | REQ-OPS-006 | 缺测、缺证或人工上传替代 |
| A-OPS-018 | REQ-OPS-006 | 合并途中中断或证据摘要不符 |

当前候选 WKG-PH01-Acceptance-v2.0.json 的 SHA-256 为 `05169a440a17518968144f22a482de8a152494d0fe4f703043233653b4024176`。RC3 只调整版本标识与迁移文件相对路径，沿用 98 条原始断言，按附录 A 固定迁移 001 至 005 与各文件摘要，N=5，重复迁移预期 [5,5]。清单处于 CANDIDATE_REVIEW，原计划准入仅适用于计划。正式判定须由责任人独立核准当前清单和迁移序列，不能继承历史签署。
