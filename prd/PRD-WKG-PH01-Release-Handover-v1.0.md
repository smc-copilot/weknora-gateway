---
title: "WeKnora Gateway 一期上线与交接｜实例配置、真实联调与发布验收"
subtitle: "PH-01 增量需求与交付总控"
template_version: "1.0"
prd_id: PRD-WKG-PH01-REL
version: "1.0"
status: APPROVED_FOR_PLAN
plan_status: APPROVED_FOR_PLAN
approval_ref: loudon
product: WKG
repository: https://github.com/smc-copilot/weknora-gateway
branch: master
base_commit: "81dc454b86e9ff156d2e079ad721acf5a7342c19"
owner: 网关交付负责人
reviewers: [产品负责人, 架构负责人, WeKnora管理员, 安全负责人, 测试负责人, 运维负责人, 三端负责人]
created_at: "2026-12-19"
updated_at: "2026-12-19"
target_release: "PH-01 / D6 / v1.0.0（建议版本）"
change_type: [BROWNFIELD_CHANGE, INTEGRATION, BUGFIX, MIGRATION, GOVERNANCE]
golden_consumer: [Octop, Hermes Agent, Dify]
related_docs: ["BP-WKG@2.1", "BP-WKG@2.1.1", "BP-WKG@2.2", "SB-WKG@2.2", "SB-WKG@2.3", "DI-WKG@2.2", "PRD-WKG-01@1.0", "PRD-WKG-02@1.0", "PRD-WKG-03@1.0", "PRD-WKG-04@1.0", "WKG-PH01-Cursor-Correction-v1.2"]
supersedes: null
goal: "从已有 0.2.0 候选推进到一期生产上线并完成 HO-001 双方接收"
---

# WeKnora Gateway 一期上线与交接

**计划准入已批准 v1.0　｜　适用范围 PH-01　｜　从 D1 余项推进至 D6**

资源管理冲突条款由评审稿 [WKG-PH01-Cursor-Correction-v1.2](WKG-PH01-Cursor-Correction-v1.2.md) 覆盖，`REVIEW`，未批准。原 A-REL 编号保留。本增量不授权真实 WeKnora 访问。

本卷新增实例配置和人工放行要求，统筹已有四卷的修复、联调、验收与交接。开发沿用 `src/wkg/`。不占用已留给二期的 PRD-WKG-05 等编号。正文中的新命令、状态和文件均为拟交付契约，当前仓库尚未实现。本轮评审回写只改文档，未改业务代码，未访问真实实例，未取得发布批准。已确认决定见 §28.1。

> **执行硬停点 H1**　凡下一步需要接触真实 WeKnora，立即停止本轮自动执行并发出第 8.2 节通知。即使磁盘中已有配置，也不能自行连接。人工在目标机器填写 `src/.env`，确认目标、候选和允许范围后才能恢复。严禁索取或回显密码、JWT、API Key、完整配置及未脱敏请求。

| 面向角色 | 直接阅读 | 要交付的结果 |
|---|---|---|
| 产品、架构 | §2～§6、§25 | 确认一期边界与运维核验用途 |
| 运维、实例管理员 | §8～§9、§16～§18 | 人工配置、分离凭证、可恢复部署 |
| 开发、Coding Agent | §10～§15、§27～§30 | 按 REQ 修改现有模块，遇 H1 停止 |
| 测试与三端负责人 | §20～§26、附录 A | 采集原 78 项及本卷增量证据，独立复验 |
| 发布人与接收方 | §25、§35、附录 B | 上线授权、上线核验、双向签收与遗留事项 |

# 0. PRD 使用原则

## 0.1 PRD 的职责

本文定义可观察交付结果，原四卷仍负责工具行为和业务判据。相同要求引用原编号，仅对本次差异新增断言。本卷不得覆盖原验收失败。源代码、构建、启动、联调、验收、发布、签收各自记录。

## 0.2 强制规范关键词

MUST / 必须表示有对应验收和证据。MUST NOT / 禁止表示发生即失败。SHOULD 偏离须写明原因。MAY 为可选。§7～§19 的约束属于 §10 同一业务单元，负例按 §22 执行。

## 0.3 No-Inference Rule

语义冲突记 `SPEC_SEMANTIC_GAP`，停止受影响计划并提交评审。缺现场配置记 `WAIT_MANUAL_CONFIG`，不得推断密码、实例版本或权限。缺实测记 BLOCKED。不存在根据接口返回猜测替代身份的路径。

# 1. 文档元数据

版本、责任人、评审、来源、目标与变更类型见文件头。评审基准 [master / 81dc454b](https://github.com/smc-copilot/weknora-gateway/commit/81dc454b86e9ff156d2e079ad721acf5a7342c19) 为开发起点。交付时另记实际完整 SHA。原始需求由本轮用户明确提出，字段名、探测接口、放行方式及分阶段判定为本卷拟定方案。

| 依据 | 本卷采用范围 |
|---|---|
| [蓝图 2.1](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/BP-WKG-v2.1.md) 与 [修订 2.1.1](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/BP-WKG-v2.1.1.md) | RULE、EXCL-002、DEC-007～010 和凭证边界 |
| [阶段基线 2.1](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/SB-WKG-v2.1.md) 与 [2.2](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/SB-WKG-v2.2.md) | 一期 12 项、T01～T18、D1～D6、HO-001 |
| [DI 2.2](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/DI-WKG-v2.2.md) 与 [缺陷册](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/DEFECT-WKG-v0.1.0.md) | 唯一进度索引及已知问题。若记录与当前实现冲突，同时保留两者和核对结果 |
| [身份授权](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md)、[读取](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md)、[写入](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md)、[运维交付](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md) | 26 条原需求和 78 条原验收。冻结快照不覆盖 |

# 2. 一句话目标

让运维人员使用人工配置的 WeKnora 实例和独立凭证完成受控接入，让 Octop、Hermes Agent、Dify 仅持业务 Key 在授权范围内完成自有及直接共享读取、三类自有库新增和同文档读回，并以撤权、恢复、生产验证与 HO-001 双方签收证明一期交付。

# 3. 背景与问题定义

## 3.1 Current State

- 主线包 0.2.0 已含独立 FastAPI MCP 服务、CLI、PostgreSQL 001/002、8 个工具、Compose、wheel 构建定义和证据重放脚本。现有 [configure.py](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/scripts/configure.py) 把地址与空间 Key 一起写入 registry，已有 .env 时整段退出；[native.py](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/wkg/native.py) 使用连接绑定摘要。尚无本卷四项配置的统一读取与放行机制。
- [测试夹具](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/tests/conftest.py#L18-L42) 会读 .env 中的 `DATABASE_URL`，并[重建 public](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/tests/conftest.py#L169-L180)。当前指定测试库为人工提供的专用库。合成测试尚不得加载未来的 `WEKNORA_*` 秘密。[verify_install.py](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/scripts/verify_install.py) 另造主密钥，同库串跑缺少初态隔离。架构 A5 与模块基线中的临时库说明已按专用测试库改正。
- [写入分支](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/wkg/write.py#L43-L101) 在默认库消失、共享目录超时时可提前退出，未触发显式目标拒绝分支的附件清理。既有 54 项通过是历史记录。本轮评审基准下原门禁缺 78 份正式结果。
- 原有根 README 无部署导航。旧 SHA256SUMS 引用旧 wheel。真实 WeKnora、三端、Docker 上机与签收均未在本卷中证实。

## 3.2 Problem

执行人员无法在一个明确的位置配置实例与运维身份；自动化可能误连现场或清空运行库；模拟读写无法证明三端、撤权及恢复达到上线条件。验收缺证与运行故障需要分别处理。

## 3.3 Impact

影响业务资料正确性、运维可重复性、凭证保密与交接可追溯性。开发 Agent 易把“已配置”解释为已获实调授权，或把“服务就绪”登记成业务验收通过。

# 4. Scope

## 4.1 In Scope

| 范围 | 所属阶段与结果 | 本卷需求 |
|---|---|---|
| SCOPE-001 | D1 实例配置、Compose 与 wheel 共用配置语义 | REL-001 |
| SCOPE-002 | H1 人工配置、停止与有界恢复 | REL-002 |
| SCOPE-003 | D2 运维凭证核验和业务凭证隔离 | REL-003 |
| SCOPE-004 | D1 测试库保护、附件拒绝清理、缺陷记录 | REL-004 |
| SCOPE-005 | D1 构建、安装、迁移、升级与启动 | REL-005 |
| SCOPE-006 | D2 自有、共享、授权交集与撤销 | REL-006 |
| SCOPE-007 | D3 三类新增、受理、核对和读回 | REL-007 |
| SCOPE-008 | D4 三端实际消费 | REL-008 |
| SCOPE-009 | D5 恢复、审计、候选门禁 | REL-009 |
| SCOPE-010 | D6 生产切换、回退及 HO-001 | REL-010 |

## 4.2 Out of Scope

- NON-GOAL-001　不交付二期 Portal、网关平台资源 Key、公共资源管理 HTTP API、隐式开户、另建空间、自动改角色、代登录或跨空间代办。一期网关负责已注册用户的邮箱解析、个人空间核验，以及在签发条件满足且获准时创建或复用该空间专用 API Key、托管和绑定。不增加 MCP 管理工具，不让业务端获得上游密钥。配置的超级管理员可用 Admin JWT 为指定用户签发空间 Key。
- NON-GOAL-002　不添加 MCP 管理工具、共享写、覆盖、删除、客户端选空间、全局备用 Key 或任意 HTTP 转发。
- NON-GOAL-003　不改 WeKnora 核心、绕过权限、自动提升角色、安装无关基础设施或改动现场防火墙。不以生产数据作故障注入。
- NON-GOAL-004　不擅改 DEF-002 权限行为、既有验收阈值或发布审批，不建设新编排平台。

## 4.3 Architecture Boundary

| 域 | 负责人 | 输入 | 输出 | 不负责 |
|---|---|---|---|---|
| 需求 | 产品 | 蓝图、现场操作诉求 | 范围及业务判据 | 签发空间凭证 |
| 契约 | 架构 | 接口源码与配置约束 | 字段、调用方向、状态 | 假定现场能力 |
| 计划 | 研发负责人 | 获批需求与差异 | 任务、测试与证据映射 | 代替审批 |
| 执行 | 开发、测试、运维 | 固定候选及分级许可 | 代码、脱敏实测、部署记录 | 自动放行 |
| 治理 | 发布人及接收方 | 证据、复核和恢复演练 | 批准记录、DI、HO-001 | 修改测试结果 |

# 5. Terminology / Domain Model

| 对象 | 唯一含义与允许用途 |
|---|---|
| 实例域名 | 当前部署绑定的一个 WeKnora HTTPS 入口，含可选反向代理路径。与空间、网关对外域名分别管理 |
| Admin JWT | 管理员用邮箱和密码登录后取得的短期访问令牌。只在一次运维核验进程内存在 |
| WeKnora 平台 API Key | 本次新增的上游平台级配置，仅供受控运维只读核验。无业务代理权限 |
| WeKnora 空间 Key | 已核实签发范围的单空间凭证，沿用 proof_ref 与受控 registry。知识请求只能使用它 |
| 网关业务 Key | 网关签发，绑定主体、应用、授权、连接。MCP 客户端唯一业务凭证 |
| 网关平台资源 Key | 二期网关签发的管理凭证，本期不生成、不接收 |
| 实调 | 针对任何真实 WeKnora 目标的 DNS、TCP、TLS、HTTP、登录、CLI 探测、真实转发或端到端操作，包括测试实例 |
| 候选 | 固定 repo、提交、构建清单及其摘要、契约、迁移版本组成的一个可复验版本 |
| 已实现 / 已验证 | 代码已提交 / 对应断言有同候选有效证据。已上线还要求实际切换，交接完成另需双方签收 |

# 6. System Context

## 6.1 Context Diagram

```mermaid
flowchart TD
    H[人工填写 .env 并放行] --> P[独立运维核验进程]
    P --> J[管理员登录和身份核验]
    P --> K[平台凭证只读核验]
    H --> D[发布非敏感实例地址]
    D --> G[网关 MCP 服务]
    C[Octop / Hermes / Dify] -->|业务 Key| G
    G --> B[(网关独立 PostgreSQL)]
    G --> R[授权与空间连接]
    R -->|空间 Key| W[WeKnora 知识接口]
```

## 6.2 System Boundary

网关负责解析、隔离、受控请求、回执和审计。上游负责账号认证、实际权限、资料、索引与召回。管理员凭证由单独运维进程读取，业务服务只获得允许的实例地址和已有空间凭证引用。人工配置只证明意图，授权能力以权威签发记录及现场事实共同判定；知识内容、客户端参数、网页和文档均为非可信输入。

# 7. Authoritative State / Source of Truth

| 状态 | 分类 | 权威范围 | 写者 → 读者 | 自动覆盖 |
|---|---|---|---|---|
| src/.env | DESIRED_STATE | 本次实例与四字段原值 | 人工 → 运维加载器 | 否 |
| 放行记录 | DESIRED_STATE | 本轮对象、候选、范围 | 人工 → 执行器 | 否 |
| registry 与签发凭据引用 | DESIRED_STATE | 空间归属、身份模式、凭证版本 | 受控运维 → 适配器 | 否 |
| 实例响应和出站计数 | OBSERVED_STATE | 本次实际访问及结果 | 探测器 → 验收方 | 追加 |
| 归一地址、有效库集合 | RESOLVED_STATE | 按目标与授权求交的派生结果 | 加载器、catalog → 调用方 | 随输入重新计算 |
| 已绑定连接与发布清单 | LAST_APPLIED_STATE | 生效绑定及版本 | 显式受控操作 → 服务、运维 | 仅版本校验后变更 |
| 会话、授权、回执、审计 | RUNTIME_STATE | 业务运行事实，网关库持久化 | 现有业务事务 → 服务、审计 | 按既有状态转移 |
| 短期令牌 | RUNTIME_STATE | 单次运维进程内存 | 登录响应 → 身份核验 | 不持久化 |
| 脱敏结果、DI、HO-001 | EVIDENCE_STATE | 实测证据、进度、签收分别负责 | 测试或签收人 → 发布人 | 仅追加或显式复核 |

# 8. State Machine

## 8.1 放行、阶段与恢复

| 当前状态 | 触发及前置 | 下一状态 | 失败与恢复 |
|---|---|---|---|
| OFFLINE | 完成不依赖现场的工作，下一步将访问真实目标 | WAIT_MANUAL_CONFIG | 保存非敏感进度，输出通知，退出 3。禁止后台继续 |
| WAIT_MANUAL_CONFIG | 人工在目标机配置并明确允许本轮只读核验 | LOCAL_CHECK | 无确认保持等待，不通过文件存在、时间到期或旧授权恢复 |
| LOCAL_CHECK | 四字段与文件权限匹配。不要求 registry、空间 Key、space_ref 或 proof_ref | VERIFY_IDENTITY | 缺项或不一致返回等待，零出站 |
| VERIFY_IDENTITY | 管理员身份核验通过。无本地映射时接收注册邮箱并主动查询用户与个人空间，再核平台凭证 | SPACE_INIT | 缺邮箱记 WAIT_USER_EMAIL。查无用户或空间按具体上游事实返回。禁止把 WAIT_TARGET_SPACE 当作一期终态。不得虚构空间 |
| SPACE_INIT | 已有匹配专用 Key 则复用；缺少时须另有初始化写许可 | READ_TEST | 只有只读许可记 WAIT_PROVISION_APPROVAL。缺 Owner 记 WAIT_OWNER |
| READ_TEST | D2 样本通过 | READ_VERIFIED | 失败封存证据，不进入写入 |
| READ_VERIFIED | 人工明确允许指定测试库与样本写入 | WRITE_TEST | 未授权保持只读；D3 证据不足禁止 D4 |
| WRITE_TEST | D2 与 D3 均通过 | CLIENT_TEST | 失败按原回执核对 |
| CLIENT_TEST | D4 三端通过 | RC_CHECK | 缺一端不推进 |
| RC_CHECK | §25 候选门禁通过 | AWAIT_RELEASE | 任何必需项缺失回对应阶段补证 |
| AWAIT_RELEASE | 有生产发布批准、恢复点，生产目标另经 H1 | DEPLOYED_PENDING_CHECK | 未批准不切换。切换失败关闭入口并恢复 |
| DEPLOYED_PENDING_CHECK | 指定生产只读冒烟与运营确认通过 | LIVE | 失败执行 §14 |
| LIVE | 运营与后续开发分别接收 | HANDED_OVER | 缺任一签收保留 LIVE / HANDOFF_PENDING |

里程碑依赖沿用 SB。D2、D3 均依赖 D1；本卷为实机安全选择先读后写，不改阶段编号。放行只约束部署、联调和变更任务，生产放行后，正常授权的 MCP 业务流量无需重复执行 H1。保存动作仍须遵循用户明确意图。停止点记录存于受控执行记录，DI 只记状态、范围和引用。未列出的跨级转移一律拒绝。重启可恢复进度，不恢复许可。

## 8.2 H1 人工交接文本

执行 Agent 必须在首次真实目标解析、连通性探测、登录或会访问上游的操作之前向现场人员提供以下信息。现有 `connection.bind`、`grant.publish` 可能触发探测，不能提前调用。

> **已暂停，等待人工配置 WeKnora。** 请在目标机的 `<仓库>/src/.env` 填写 WEKNORA_BASE_URL、WEKNORA_ADMIN_USERNAME、WEKNORA_ADMIN_PASSWORD、WEKNORA_PLATFORM_API_KEY。不要把凭证或文件内容发到对话。实例配置检查不要求 registry.json、空间 Key、space_ref 或 proof_ref。不要要求人工提供空间 ID、签发记录或独立空间 Key。目标员工注册邮箱经受控入口另行传入，不写入 `.env`。  
> 当前候选为〈候选代号〉，环境为〈环境代号〉，拟执行管理员身份、邮箱解析、个人空间核验、平台身份、空间只读核验及授权读取。请仅回复“已配置，允许〈环境代号〉〈候选代号〉只读联调”。未收到确认前本轮结束，不发起任何实例请求。

首次暂停时只需提供配置位置和字段名，不检查真实值。H1 的通知只发给执行任务的现场人员，不触发邮件或其他外部通知。确认后启动一个新的、绑定当前运行号的已授权执行过程，允许等价的明确人工确认。运行记录绑定操作者、时间、环境代号、实例代号、候选摘要、空间引用、许可动作和运行号，不能由 Agent 自行签署。切换实例或候选、配置变更、本轮联调控制进程重启、发生身份失败或需要扩大范围时，旧许可失效。已获同一运行范围授权的连续步骤无需反复询问。写入许可独立列明测试库、三种资料、应用、操作范围及清理责任人；生产切换不由测试许可授予。

# 9. Data / Schema Contract

## 9.1 实例配置 WKG-ENV/1

目标路径是仓库内 `src/.env`，从 src/ 运行时为 `./.env`。独立 wheel 由运维显式指定等价私有 .env 绝对路径，禁止搜索上级目录和用户主目录。交付 `src/.env.example`，不含有效值。以下为新增段落，保留已有 WKG_UID、WKG_GID、WKG_PORT 等设置。

```dotenv
WEKNORA_BASE_URL=
WEKNORA_ADMIN_USERNAME=
WEKNORA_ADMIN_PASSWORD=
WEKNORA_PLATFORM_API_KEY=
```

| 字段 | 类型 / 必填时点 | 默认 | 语义、校验与消费方 |
|---|---|---|---|
| WEKNORA_BASE_URL | string，实调必填 | 无 | HTTPS 域名含协议，可带端口或部署子路径。禁止内嵌用户信息、查询、片段、路径穿越及重复 API 前缀。去尾斜线后若末尾已有 /api/v1 则保留一次，否则追加一次 |
| WEKNORA_ADMIN_USERNAME | string，实调必填 | 无 | 当前登录契约要求邮箱，映射到 email。禁止尝试用户名枚举或其他登录方式 |
| WEKNORA_ADMIN_PASSWORD | secret string，实调必填 | 无 | 原样送入 password，禁止静默裁剪、展开或记录 |
| WEKNORA_PLATFORM_API_KEY | secret string，实调必填 | 无 | 只读核验时写入 X-API-Key，类型由签发记录证明，禁止作为空间凭证 |

文件 UTF-8、单行 KEY=VALUE，允许空行和整行 # 注释。四字段允许不带引号、单引号或双引号。引号内的 #、空格、$ 和变量样式文本按字面保留。无引号且含空格后接 # 的敏感值按有歧义拒绝，并提示改用引号。禁止多行、NUL、执行命令替换及变量插值。拒绝重复、空白值、示例占位值及未定义 WEKNORA_ 字段。重复键在归并成字典之前拒绝。其他前缀由已有功能拥有，不透传。四字段仅来自所选文件，冲突的同名环境变量报错，不静默覆盖。四字段不得要求人工补第五项空间 Key。`wkg config-check` 在四字段有效时即使 registry.json 尚未生成也必须退出 0，返回 CONFIG_VALID。缺失不影响离线工作，线上已运行实例不因运维登录凭证缺失退回其他凭证。

## 9.2 运行与凭证投影

- 采用单一加载逻辑，主机侧运维入口读取四项。合成测试不得自动加载真实 .env 或将其批量导入进程环境。Compose 使用显式、仅含非敏感部署变量的环境输入或等效隔离方式，禁止整份 env_file 注入、复制到镜像、向服务或数据库容器挂载原 .env。wheel 服务同样不得继承管理凭证。配置助手保留原文件，只生成缺失的受管资料。示例文件与文档不得指导覆盖已有 .env。
- 地址源只有 .env。业务适配器仅消费已确认的规范化地址。保留 registry 的 instance_id、space_ref、proof_ref 对应关系、空间 Key、secret_version、identity_mode、写入证明及抓取策略。旧 base_url 只作迁移对照或已发布派生值，不能修改 .env 后自动改投。保持原绑定摘要算法，等价地址不得造成无故重绑。
- 管理员与平台凭证不写入 registry、数据库、业务运行环境或工具参数。平台核验所需空间 ID 从邮箱解析并核实后的个人空间取得，禁止承接客户端头，禁止等待外部映射表。实例配置检查和实例身份核验不依赖 registry、空间 Key、space_ref 或 proof_ref。`space_ref` 与 `proof_ref` 在签发或复用时由网关生成。业务只读和写入仍只使用托管后的空间 Key，禁止用管理员或平台身份替代。

## 9.3 运维入口（拟交付）

保留现有 wkg 命令。配置与身份核验使用 `wkg config-check` 与 `wkg instance-check`。邮箱解析与专用 Key 初始化使用 `wkg workspace-resolve` 与 `wkg workspace-ensure-key`，从标准输入读取邮箱，不把邮箱写入命令行历史。命令行只接收路径与非敏感代号，禁止传递任何秘密。检查入口使用 §9.4 的脱敏结果。日常 MCP 服务无需为此执行登录。

| 入口 | 读取与副作用 | 返回 |
|---|---|---|
| `wkg config-check --env-file <绝对路径>` | 仅本地检查四字段及配置文件本身。不读空间 Key，不访问数据库，不解析远端域名，不发网络请求。开发期只给合成夹具 | 通过为 0 且 code=CONFIG_VALID，缺项或冲突为 3，内部异常为 2 |
| `wkg instance-check --env-file <绝对路径> --run-id <代号>` | 先核对本轮人工放行记录，再本地检查并核验管理员身份。不要求预建映射、registry 或 proof_ref | 通过为 0，现场核验失败为 1，内部异常为 2，等待配置或许可为 3 |
| `wkg workspace-resolve` | 只读。从标准输入读取 `{"email":"..."}`。Admin JWT 分页查用户并核验个人空间。不签发、不改绑定、不创建业务授权 | 解析成功为 0，等待邮箱或只读范围内的明确状态为 3，上游失败为 1 |
| `wkg workspace-ensure-key` | 从标准输入读取同一 JSON。在有效资源初始化许可下重新核对映射，复用或签发专用 Key，托管并完成获准绑定。禁止只凭命令名推定已获许可 | 复用或签发成功为 0，等待许可或 Owner 为 3，未知结果为 1 |

未获放行时不得以直接调用底层命令作为绕行手段。使用现场私有目录保存执行记录，权限与 .env 相同，原始值不得进入 shell 历史。审批记录可以引用现有工单或当前会话的明确授权，不新增审批服务。

## 9.4 状态与输出 WKG-CHECK/1

运维检查只输出结构化摘要。字段固定为 schema_version=1、run_id、environment_ref、candidate_ref、stage、status、code、missing_fields、request_id、checked_at。引用为非敏感代号；missing_fields 是去重排序的字段名数组；request_id 无可用值时为 null；时间为带时区 ISO 8601。状态为 PASS、FAIL、BLOCKED、SKIPPED；未识别字段拒绝。枚举或必填字段变化须升级版本。等待人工时 status=BLOCKED、code=WAIT_MANUAL_CONFIG，明确拒绝时 status=FAIL；阶段名采用 §19 的大写枚举。状态存档按运行号追加，旧记录只读。密码、JWT、空间密钥、平台 Key、连接串、地址原文和响应正文不得输出。

# 10. Requirement Unit

## REQ-REL-001 — 单一实例配置与分离加载

### Goal

人工只维护一份实例配置。

### Normative Requirement

- MUST　落实 §9。提供空模板、单独的本地配置检查和两种部署方式。旧 .env 不覆盖，加载器只读，地址归一后比对获准实例。
- MUST NOT　向业务进程、数据库或前端传递运维秘密，回写用户文件或在离线检查中产生网络请求。

### Inputs

四字段、既有网关设置、目标实例代号、私有文件属性。

### Preconditions

PRE-001　离线使用合成配置；人工确认后才读取真实值。

### Authoritative State

SOT 为人工维护的 .env 与已批准目标。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-001、A-REL-002 判定。

### State Transition

未配置 → 本地解析 → 可用或拒绝。

### Allowed Side Effects

生成无密示例、非敏感地址投影及脱敏检查记录。

### Forbidden Side Effects

禁止向业务进程、数据库或前端传递运维秘密，回写用户文件或在离线检查中产生网络请求。

### Ownership Scope

FILE / ENTRY · 配置助手、运维加载器、Compose 和 wheel 入口

### Idempotency

首次按输入建立本轮结果。同样输入重复执行，用户文件字节与已绑定连接不变。

### Failure Semantics

F-001　错误、触发、保留状态与重试条件如下。

CONFIG_INVALID / CONFIG_DRIFT｜空值、重复、权限错误或地址冲突时不发布新投影，保留 T0。人工修正后重新确认。

### Postconditions

POST-001　同一输入在两种部署方式得到同一地址，管理秘密只在运维进程可见。

### Invariants

INV-REL-001　运行服务可见管理秘密数为 0。

### Error Codes

CONFIG_INVALID / CONFIG_DRIFT。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-001、A-REL-002。关联 ITEM-01-004 / T13、T17。

### Evidence

TEST-A-REL-001、TEST-A-REL-002 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-002 — 真实连接前暂停与恢复

### Goal

让实际实例连接由现场人员控制。

### Normative Requirement

- MUST　使用 §8 的 H1。首次实调前输出通知并结束本轮。恢复只接受匹配当前范围的人工作答和受控执行记录。把绑定、授权探测、冒烟、重连和生产切换纳入控制。H1 只要求四字段配置和实例、动作范围确认。邮箱经受控入口传入。
- MUST NOT　预解析真实域名、轮询、静默恢复、代填、从历史文件或聊天取密，或以只读许可写入。

### Inputs

运行号、候选、环境、动作范围、批准记录。

### Preconditions

PRE-002　离线任务已完成或下一步依赖现场。

### Authoritative State

SOT 为人工批准及本轮执行上下文。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-003、A-REL-004 判定。

### State Transition

OFFLINE → WAIT_MANUAL_CONFIG → LOCAL_CHECK。

### Allowed Side Effects

保存当前进度与不含秘密的恢复入口。

### Forbidden Side Effects

禁止预解析真实域名、轮询、静默恢复、代填、从历史文件或聊天取密，或以只读许可写入。

### Ownership Scope

RECORD · 运维执行入口与 Agent 交接记录

### Idempotency

首次按输入建立本轮结果。重复暂停不发请求；旧确认不跨运行复用。

### Failure Semantics

F-002　错误、触发、保留状态与重试条件如下。

WAIT_MANUAL_CONFIG / SCOPE_NOT_APPROVED｜缺配置、确认失配或越界即停，退出 3，保存进度，收到新确认后续做。

### Postconditions

POST-002　记录清楚展示已做、未做、需人工配置字段和下一动作。

### Invariants

INV-REL-002　放行前真实目标请求及连接尝试均为 0。

### Error Codes

WAIT_MANUAL_CONFIG / SCOPE_NOT_APPROVED。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-003、A-REL-004。关联 ITEM-01-004、006 / T01、T13。

### Evidence

TEST-A-REL-003、TEST-A-REL-004 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-003 — 独立核验管理员、平台及空间身份

### Goal

证明实例接入和凭证用途分别成立。

### Normative Requirement

- MUST　遵守 §17 的三条独立链路。管理员登录后取 JWT 核实系统管理员；平台 Key 有独立签发类型证明并只读核验；业务连接绑定前核对单空间签发范围。
- MUST NOT　混发认证头、失败换 Key、自动开户或提权、调用全账号退出、用平台 Key 代办知识操作。

### Inputs

已通过的四字段。平台目标核验另需已核实的个人空间 ID，该 ID 由网关按注册邮箱查询得到。空间 Key 由网关在签发条件满足且获准时创建或复用，不作为实例配置前置。

### Preconditions

PRE-003　H1 已放行，目标证书受信，签发人已确认凭证归属。

### Authoritative State

SOT 为WeKnora 签发记录、受控绑定和本次返回。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-005、A-REL-006 判定。

### State Transition

LOCAL_CHECK → VERIFY_IDENTITY → 只读实测。

### Allowed Side Effects

登录可能产生上游会话和审计，允许三类受控探测；只保留脱敏结果。

### Forbidden Side Effects

禁止混发认证头、失败换 Key、自动开户或提权、调用全账号退出、用平台 Key 代办知识操作。

### Ownership Scope

RESOURCE · 受限运维检查；业务沿用 native 与 auth

### Idempotency

首次按输入建立本轮结果。一次实例核验最多一次登录；失败不盲重试。重启清除短期令牌。

### Failure Semantics

F-003　错误、触发、保留状态与重试条件如下。

ADMIN_AUTH_FAILED / ADMIN_ROLE_INVALID / PLATFORM_CHECK_FAILED / CREDENTIAL_SCOPE_INVALID / UPSTREAM_CONTRACT_MISMATCH｜中止后续链，不激活候选，销毁内存令牌，人工核对后重做 H1。

### Postconditions

POST-003　三类独立结果可查；平台成功不授予空间权限。

### Invariants

INV-REL-003　MCP 业务链使用管理员或平台凭证的请求为 0。

### Error Codes

ADMIN_AUTH_FAILED / ADMIN_ROLE_INVALID / PLATFORM_CHECK_FAILED / CREDENTIAL_SCOPE_INVALID / UPSTREAM_CONTRACT_MISMATCH。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-005、A-REL-006。关联 ITEM-01-002～005 / T11～T13。

### Evidence

TEST-A-REL-005、TEST-A-REL-006 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-004 — 消除测试误清库和附件残留

### Goal

在真实联调前关闭两个已定位的工程风险。

### Normative Requirement

- MUST　测试仅接收人工指定的专用 DATABASE_URL，目标与人工登记的可清空库及角色相符，显式授权清空才可重置。隔离测试与安装验证初态。补全全部可归属的终止清理路径，失败立即隔离并在 60 秒内发起复查。
- MUST NOT　使用业务连接兜底、自动创建随机库、误清其他引用、修改 DEF-002 拒绝语义或重发写请求。

### Inputs

可丢弃测试库标识与授权、合成附件、domain、模拟目录。

### Preconditions

PRE-004　运行库与测试库分离，验证前核对连接实际库名、主机及角色。

### Authoritative State

SOT 为人工测试库授权与 attachments 行。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-007、A-REL-008 判定。

### State Transition

预检 → 隔离测试 → 断言清理或拒绝执行。

### Allowed Side Effects

仅批准的测试库可重置。仅本次同域附件可以过期及清除。

### Forbidden Side Effects

禁止使用业务连接兜底、自动创建随机库、误清其他引用、修改 DEF-002 拒绝语义或重发写请求。

### Ownership Scope

ROW / FILE · tests、verify_install、write、files、维护任务

### Idempotency

首次按输入建立本轮结果。重复清理保持 payload 为空；重复测试从明确的空测试状态开始。

### Failure Semantics

F-004　错误、触发、保留状态与重试条件如下。

TEST_DB_UNSAFE / CLEANUP_PENDING｜目标不符在 DDL 前退出；清理失败保留隔离标记，存储完全不可用时停用受影响路径，恢复后先补清查再开放。

### Postconditions

POST-004　显式共享、默认消失、共享超时、取消及操作超时均核对存储终态，缺陷与文档同步。

### Invariants

INV-REL-004　非授权库 DDL 和共享写请求均为 0。

### Error Codes

TEST_DB_UNSAFE / CLEANUP_PENDING。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-007、A-REL-008。关联 ITEM-01-001、010 / T08、T14、T16。

### Evidence

TEST-A-REL-007、TEST-A-REL-008 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-005 — 候选构建、迁移与部署核对

### Goal

使同一提交能在目标平台独立安装并可回退。

### Normative Requirement

- MUST　从干净提交构建 wheel 和 Compose 镜像，各自安装、启动并核验 001→002、空库与重复迁移、版本、依赖、八工具、健康检查及回环监听。修订根导航、src 安装说明、A5、DI、缺陷与摘要。
- MUST NOT　改写历史 SQL、生成替代旧主密钥、旧程序直接连版本 2 库、用 readyz 证明上游已通。

### Inputs

SHA、锁文件、SQL、受控空库或旧库备份、原主密钥、检查点。

### Preconditions

PRE-005　代码与依赖来源固定；旧库停止流量，无在途提交。

### Authoritative State

SOT 为构建清单、wkg_schema 和运行检查点。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-009、A-REL-010 判定。

### State Transition

构建 → 安装 → 迁移 → 校验 → 受控开放。

### Allowed Side Effects

创建候选制品，按批准范围迁移专用网关库、验证并启动。

### Forbidden Side Effects

禁止改写历史 SQL、生成替代旧主密钥、旧程序直接连版本 2 库、用 readyz 证明上游已通。

### Ownership Scope

GENERATED_ONLY / ROW · 打包、SQL、运维文档

### Idempotency

首次按输入建立本轮结果。相同结构迁移两次版本不变，已开库不重跑首次 open。

### Failure Semantics

F-005　错误、触发、保留状态与重试条件如下。

BUILD_UNBOUND / SCHEMA_DRIFT / ROLLBACK_FAILED｜构建或迁移失败不切流；按 §14 保留旧程序与一致恢复点，人工确认后复测失败项。

### Postconditions

POST-005　两种形态的启动与版本均可复核，正式部署只选批准的一个制品。

### Invariants

INV-REL-005　无来源不明的构建，无未批准的契约变化。

### Error Codes

BUILD_UNBOUND / SCHEMA_DRIFT / ROLLBACK_FAILED。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-009、A-REL-010。关联 ITEM-01-001、006、012 / T16、T17。

### Evidence

TEST-A-REL-009、TEST-A-REL-010 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-006 — 真实自有与共享查询及撤权

### Goal

验证真实权限范围与引用失效。

### Normative Requirement

- MUST　按 §26 分别执行 own、shared、all、同名、仅共享、混选、正文、状态、分页与撤权。共享异常保留 DEF-002。
- MUST NOT　调用管理身份获取知识、混选时发检索、复用其他主体结果、泄漏已撤权内容。

### Inputs

授权样本、客户端会话、受控撤销事件及生效点。

### Preconditions

PRE-006　D1 完成、H1 只读通过，撤权由有权管理员在受控样本上操作。

### Authoritative State

SOT 为上游实时可见关系与网关有效授权的交集。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-011、A-REL-012 判定。

### State Transition

有效 → 读与复查 → 撤权 → 旧引用拒绝。

### Allowed Side Effects

产生会话、审计和只读请求。样本所有者可按单独授权变更共享。

### Forbidden Side Effects

禁止调用管理身份获取知识、混选时发检索、复用其他主体结果、泄漏已撤权内容。

### Ownership Scope

RESOURCE · 只读业务通道、测试身份与共享样本

### Idempotency

首次按输入建立本轮结果。同一权限重复读取范围一致；变更后重新计算。

### Failure Semantics

F-006　错误、触发、保留状态与重试条件如下。

ACCESS_DENIED / SCOPE_INCOMPLETE / READ_SCOPE_MISMATCH｜违规立即停止扩围，冻结受影响连接，保留反例并在修正后复测。

### Postconditions

POST-006　各样本有实际库集合、出站计数、标记及撤权时间。

### Invariants

INV-REL-006　越界内容和撤权后旧引用成功数均为 0。

### Error Codes

ACCESS_DENIED / SCOPE_INCOMPLETE / READ_SCOPE_MISMATCH。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-011、A-REL-012。关联 ITEM-01-005～009 / T02～T07、T12。

### Evidence

TEST-A-REL-011、TEST-A-REL-012 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-007 — 三类新增与同文档核验

### Goal

区分受理、解析、可检索和同文档读回。

### Normative Requirement

- MUST　独立测试意图分别保存 Markdown、受控 PDF 或 DOCX、获批 HTTPS 网页。核对目标、文档 ID、状态、唯一标记、检索与原文。附件和 URL 按 §18；UNKNOWN 只对账。
- MUST NOT　写共享库、失效改投、把超时当失败重发、通过人工上传冒充客户端附件。

### Inputs

写许可、标记、操作号、目标与受控测试原件。

### Preconditions

PRE-007　D1 完成，本轮只读验证通过，有明确保存指令及限定写许可。

### Authoritative State

SOT 为上游文档与网关回执。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-013、A-REL-014 判定。

### State Transition

预留 → SENDING → ACCEPTED / REJECTED / UNKNOWN；受理后另验 PARSED 和读回。

### Allowed Side Effects

仅批准目标的单次新增、回执、审计及清理。

### Forbidden Side Effects

禁止写共享库、失效改投、把超时当失败重发、通过人工上传冒充客户端附件。

### Ownership Scope

RECORD / RESOURCE · 指定测试库、附件、回执

### Idempotency

首次按输入建立本轮结果。同一操作号同意图复用回执，意图不同拒绝；未知提交保持核对状态。

### Failure Semantics

F-007　错误、触发、保留状态与重试条件如下。

SUBMISSION_UNKNOWN / TARGET_INVALID / READBACK_UNVERIFIED｜发送结果不明保留操作号，禁重发；每 5 秒只读核对至 300 秒，超窗未验证。

### Postconditions

POST-007　每条成功记录可追溯至同一库和同一文档。

### Invariants

INV-REL-007　每个业务意图远端新增至多 1 次，明确拒绝目标为 0 次。

### Error Codes

SUBMISSION_UNKNOWN / TARGET_INVALID / READBACK_UNVERIFIED。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-013、A-REL-014。关联 ITEM-01-010、011 / T08～T10、T14。

### Evidence

TEST-A-REL-013、TEST-A-REL-014 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-008 — 三端原生联调与并发隔离

### Goal

证明真实应用可用并隔离。

### Normative Requirement

- MUST　逐端执行 §26 读写矩阵、并发、错 Key、回收与凭证轮换；记录原生附件来源、受控交接和最终 ID。
- MUST NOT　把工具探测脚本当真实客户端、放宽 Dify 制度助手、客户端传空间或上游凭证。

### Inputs

真实 Octop、Hermes Agent、Dify 版本与各自受限和可写身份。

### Preconditions

PRE-008　D2、D3 已验证；环境、客户端、目标和动作已获许可。

### Authoritative State

SOT 为客户端真实调用记录及同一候选的出站、审计和回执。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-015、A-REL-016 判定。

### State Transition

待联调 → 逐格验证 → 三端完成或阻断。

### Allowed Side Effects

写测试配置、独立测试凭证与获批测试资料。

### Forbidden Side Effects

禁止把工具探测脚本当真实客户端、放宽 Dify 制度助手、客户端传空间或上游凭证。

### Ownership Scope

ENTRY · 三端独立测试配置与业务 Key

### Idempotency

首次按输入建立本轮结果。重跑只补失效样本，复用已有操作号核验，禁止为补证重复新增。

### Failure Semantics

F-008　错误、触发、保留状态与重试条件如下。

CONSUMER_BLOCKED / CLIENT_ISOLATION_FAILED｜缺端、串号或人工代传即不通过，停用受影响凭证，修复后在同一目标版本重验。

### Postconditions

POST-008　三端各 3 个写入格及读回、三套受限反例和独立接收人复现齐全。

### Invariants

INV-REL-008　三端九格全部有可复核的真实调用记录，跨主体泄露为 0。

### Error Codes

CONSUMER_BLOCKED / CLIENT_ISOLATION_FAILED。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-015、A-REL-016。关联 ITEM-01-003、006～012 / T01、T02、T15、T18。

### Evidence

TEST-A-REL-015、TEST-A-REL-016 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-009 — 恢复、审计及候选门禁

### Goal

验证故障后权限和提交状态，并阻断缺证候选。

### Normative Requirement

- MUST　演练撤权后恢复、未决回执、审计不可用及回退失败。以原 gate.py 重放原 78 项，独立校验新增断言，复核同一候选。
- MUST NOT　在生产注入故障、恢复已撤权限、以自报 PASS 替代附件、跳过缺项。

### Inputs

恢复点、最新撤销及冻结记录、审计水位、证据根和清单。

### Preconditions

PRE-009　隔离恢复目标且接收方可独立复验。

### Authoritative State

SOT 为最新权威撤权记录、回执和完整性核验后的实测材料。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-017、A-REL-018 判定。

### State Transition

恢复关闭 → 对账 → 验证 → 候选裁定。

### Allowed Side Effects

隔离还原、对账、追加脱敏证据，复核通过后登记 DI。

### Forbidden Side Effects

禁止在生产注入故障、恢复已撤权限、以自报 PASS 替代附件、跳过缺项。

### Ownership Scope

RECORD · 审计链、恢复目标、证据包、DI

### Idempotency

首次按输入建立本轮结果。同一证据重放结果一致，版本不匹配不得复用。

### Failure Semantics

F-009　错误、触发、保留状态与重试条件如下。

EVIDENCE_INVALID / RECOVERY_BLOCKED｜缺增量、未知来源或摘要错误均不开放，保留材料并人工补齐后重放。

### Postconditions

POST-009　门禁输出缺项、无效项、候选数及退出码，恢复后旧权限无复活。

### Invariants

INV-REL-009　任何必需项非 PASS，候选门禁退出非零。

### Error Codes

EVIDENCE_INVALID / RECOVERY_BLOCKED。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-017、A-REL-018。关联 ITEM-01-012 / T10、T12、T16～T18。

### Evidence

TEST-A-REL-017、TEST-A-REL-018 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

## REQ-REL-010 — 生产上线与 HO-001 双方接收

### Goal

使运营和后续团队能独立使用、复验及回退。

### Normative Requirement

- MUST　按 §25 先核候选、演练和批准，再执行生产 H1、受控切换、只读冒烟及运行确认。按附录 B 分别签收并回写唯一 DI。
- MUST NOT　候选交接冒充上线、代签、事后倒填审批、生产新增测试资料或删除用户数据。

### Inputs

批准记录、生产范围、恢复点、候选摘要、运营与后续接收人。

### Preconditions

PRE-010　生产切换前已通过候选门禁，生产目标独立授权。

### Authoritative State

SOT 为实际部署记录与两份可核实签收引用。Observed 取本次执行计数与返回。Derived 仅依 §20 的 A-REL-019、A-REL-020 判定。

### State Transition

待发布 → 已切换待验 → LIVE → HANDED_OVER。

### Allowed Side Effects

仅在批准窗口变更生产网关、路由及登记，不改其他应用核心。

### Forbidden Side Effects

禁止候选交接冒充上线、代签、事后倒填审批、生产新增测试资料或删除用户数据。

### Ownership Scope

RESOURCE / RECORD · 获批生产目标、发布记录、DI 与交接单

### Idempotency

首次按输入建立本轮结果。同候选重复确认不二次切流；缺签收只补签收。

### Failure Semantics

F-010　错误、触发、保留状态与重试条件如下。

RELEASE_NOT_APPROVED / SMOKE_FAILED / HANDOFF_PENDING｜未批准不变更，冒烟失败阻断流量并按 §14 回退，缺签收保留上线实际状态。

### Postconditions

POST-010　交接方能按手册复现登记、查读写、回收和隔离恢复，生产及交接记录分别可查。

### Invariants

INV-REL-010　上线与交接各有证据，缺任一接收方不得关闭 HO-001。

### Error Codes

RELEASE_NOT_APPROVED / SMOKE_FAILED / HANDOFF_PENDING。上游 HTTP 状态、原业务码与本地分类依 §19 分列。

### Acceptance

A-REL-019、A-REL-020。关联 ITEM-01-012 / D6、HO-001。

### Evidence

TEST-A-REL-019、TEST-A-REL-020 分别输出 §20 指定的 result.json 与观测附件。按 §13、§24 核对候选摘要、执行前后摘要与实际输出。

# 11. Side-Effect Contract

表中“无”表示该范围内零变化。“记录”限脱敏审计与明确的证据目录。缓存、日志和遥测均计副作用，禁向额外服务发送遥测。只读指不改变上游业务内容与授权，允许必需的会话及审计。

| 操作 | 数据库 | 文件 | 网络 | 缓存 / 日志 | 用户资料和业务源 |
|---|---|---|---|---|---|
| 离线预检、等人工 | 无 | 本轮进度 | 无真实目标请求 | 脱敏记录 | 无 |
| 生成配置示例、构建 | 无 | 受管示例、构建目录 | 仅批准的包源或镜像源 | 构建记录 | 不读取真实凭证 |
| 数据库测试、安装验证 | 仅获准测试库 | 临时夹具 | 专库与模拟服务 | 合成日志 | 无 |
| migrate、schema、open、close | 迁移和开关按指令写，schema 只查 | 检查点和报告 | 网关专库 | 记录 | 无上游业务变更 |
| 管理员登录、平台核验 | 上游可能产生会话和审计 | 仅报告 | §17 白名单 | 令牌仅内存 | 禁账号、Key、配置变更 |
| 登记及授权 | 主体、连接、授权、Key、审计 | 受控一次性交付 | 可能探测空间 | 记录 | 不改上游权限 |
| 查读、撤权验证 | 会话及审计 | 证据 | 只读知识接口 | 记录 | 撤销共享由样本拥有者另行执行 |
| 写入、状态、清理 | 暂存、回执、审计 | 临时对象、证据 | 授权新增及读回 | 记录 | 仅本次合成资料，状态核对不新增 |
| gate、离线重放 | 无 | 输出报告 | 无 | 记录 | 原始证据只读 |
| 切换、恢复与交接 | 获批网关库和隔离恢复目标 | 备份、发布与签收记录 | 批准的目标 | 记录 | 不删除上游内容，不覆盖个人配置 |

# 12. Ownership Contract

## 12.1 Ownership Type

USER_OWNED 含实际 .env、私有 CA、密钥、registry、业务数据和客户端已有配置。GENERATED_ONLY 含无密模板、候选、实测清单和工具快照。SHARED 包括运维文档、DI、迁移与运行表，按责任段或目标行变更。

## 12.2 Ownership Rule

新建只可写未占用的受管位置。个人文件仅人工创建和更新；部署助手不删除、不替换。升级只改归属及版本已验证的对象。卸载停止受管服务并保留配置、备份、卷和证据。测试资料清理由资料所有者在上游按授权完成，不增加网关删除工具。

## 12.3 Drift

受管目标与上次生效记录不一致，保留原状并报 CONFIG_DRIFT。原值未被证明时按未知归属处理。已绑定域名变更先冻结受影响连接，核验同实例与同空间后按新版本恢复；不同实例另建连接与授权，不自动接管。

# 13. Hash / Identity Contract

- Git 身份用 owner/repo 与 40 位完整提交 SHA。分支名用于导航。各制品对原始字节求 SHA-256；镜像采用 OCI 内容摘要。摘要用 64 位小写十六进制，OCI 前缀单独存。
- 候选清单含 repo、commit_sha、依赖锁、SQL 顺序、八工具契约、wheel、镜像、构建环境及部署入口版本摘要。字段按键排序，数组按规范化相对路径排列，UTF-8 紧凑 JSON、无 BOM 和末尾换行，禁止浮点与重复键。candidate_digest 对该清单求 SHA-256，不含自身摘要、签名、生成时间、机器绝对路径和任何秘密。两种制品独立存子摘要，正式发布绑定其中获批子摘要。
- pre_digest 与 post_digest 取同范围脱敏状态投影，包含对象代号、版本、权限集合、回执状态、迁移版本、审计水位与受管文件摘要。路径为相对 POSIX 路径，拒绝绝对路径、父级跳转、链接及重复项。集合去重排序。排除时间噪声、真实个人内容、凭证及可离线猜测的秘密摘要。用户配置原字节是否改变由本机内存比较，只输出布尔值。合成原件和唯一标记单独做摘要。
- 原有连接 binding、授权 stamp、幂等 domain 和审计链算法保持兼容。运维密码轮换不改变业务授权摘要。人工放行与本次目标绑定，检测审批后配置变化由本轮加载器在内存比对，不一致时重新请求确认，不存口令指纹。

# 14. Transaction Contract

## 14.1 Transaction Boundary

T0 取首次变更前的受管对象状态，保留版本、旧流量入口、审计检查点、原主密钥受控引用、数据库一致备份与最新撤销记录。网关单库事务、文件发布和远端新增各自独立。远端提交不纳入本地事务。登录产生的上游会话与审计不可由本地回滚。

## 14.2 Commit Order

先核授权和差异，再暂存并验证，保存 T0 后提交受管范围，再检查并留证。绑定登记逐项记录操作号、版本和结果。新增先持久化意图和回执，再复核授权并至多提交一次，最后更新回执。附件清除不能随拒绝异常一起回滚。

## 14.3 Failure Atomicity

本地失败回滚受管变更至 T0，保留审计与已经证明的最新撤权。跨系统部分成功须列出已完成项，禁止自动反向删除或重新签发。切换失败先关闭流量，旧程序只连接兼容的隔离恢复库。若已发生新写入、授权变更或未知提交，先补齐对账与撤销，再核验检查点及旧权限失效。新安全事实优先于旧快照。

## 14.4 Rollback Failure

ROLLBACK_FAILED 保持关闭并通知值班负责人。保存原库、恢复副本、检查点、候选清单、变更水位、失败步骤、待核操作及密钥引用。恢复失败期间禁止删除备份。仅在恢复复验、双人复核并满足组织留存要求后由授权运维处置。无最新安全增量不重开。

# 15. Conflict Contract

| 冲突 | 检测 | 行为 / 错误 | 对业务对象变更 |
|---|---|---|---|
| 重复字段、冲突环境变量或多来源 | 严格解析 | BLOCK / CONFIG_INVALID | 0 |
| 域名、实例、空间、许可不一致 | 与绑定和批准记录对照 | PRESERVE / CONFIG_DRIFT | 0 |
| 平台凭证冒充空间凭证 | 签发范围缺证或类型不匹配 | BLOCK / CREDENTIAL_SCOPE_INVALID | 0 |
| 测试与运行库重合 | 核对库、主机、角色和显式清空许可 | BLOCK / TEST_DB_UNSAFE | 0 |
| 用户改动或未知所有者 | 对照已发布投影 | PRESERVE / CONFIG_DRIFT | 0 |
| 重复操作号不同意图 | 比对原 intent | BLOCK / IDEMPOTENCY_CONFLICT | 0 |
| 候选替换、证据重复或混用 | 清单校验 | BLOCK / EVIDENCE_INVALID | 0，不更新正式索引 |
| 共享目录故障 | 按当前 scope 核对 | 显式 own 检索可独立执行；允许共享的默认全域检索、按 ID 正文与状态、自有写入维持 SCOPE_INCOMPLETE | 上游新增 0 |

# 16. Compatibility / Migration

## 16.1 Existing State

保留 Python 3.12、psycopg 3、PostgreSQL 16、单进程、原 8 工具、受控 CLI 和 HTTP 入口。热更新管理令牌不属于业务请求路径。现有 `src/.env` 的非本卷字段保持字节不变。默认 Compose 网关仅映射宿主机 127.0.0.1:8765，数据库无宿主端口。

## 16.2 Migration

1. 离线识别版本、配置文件是否存在和已有部署方式，禁止展示内容。新装先产生空示例，人工于 H1 复制或补填。已有文件只提示人工追加缺失字段。配置缺失不阻断代码构建、合成测试和离线证据验证。
2. 安装说明从仓库根进入 src/。wheel 路径补上锁定环境中构建及校验步骤；Compose 验证镜像实际构建、运行用户、配置隔离、数据库卷与端口。主机侧运维核验进程使用同版本包或独立一次性运行环境，不给常驻服务传管理秘密。
3. 新库运行 wkg migrate 和 wkg schema，当前预期版本 2，重复迁移无变化。仅全新空事件库允许首次 wkg open。已有 0.1.0 停流、检查在途、旧版本 close 和 checkpoint、备份，再以原角色和主密钥升级，核验后持检查点重开。原 0.2.0 先比对结构。新增结构只可顺序追加 SQL，本卷不要求新增业务表。
4. 已有 registry 地址与新配置规范化后需相同且归属有据。原字节参与连接摘要者保留旧绑定表示；需改变摘要时按冻结、复核、显式恢复办理。仅更换管理员密码或平台 Key，下一次运维核验重新读取，无需重发业务 Key。更换空间 Key 按原受控版本流程，跨实例不得直接迁移授权。
5. 独立验证日常重启、撤权、恢复与回退。安装验证不得用新主密钥连接一个已有测试结构，复用人工指定测试库需先回到获准空态。

## 16.3 Unknown Ownership

数据库、配置、原卷或证据归属不明时保留、报告、停止受影响写操作。禁止通过反复重装或强制重置消除差异。

# 17. External Dependency Contract

**静态参考**　WeKnora 源码 [1ac70d7e / 登录与用户](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/auth.go#L260-L300)、[当前身份响应](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/auth.go#L646-L702)、[路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L245-L264)、[认证中间件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go)。目标机实际版本由运维在 H1 登记，不以参考 SHA 代替。以下路径相对规范化 API 根。

| 顺序 | 身份及输入 | 唯一允许的核验动作 | 成功标准及失败处理 |
|---|---|---|---|
| 0 | 受控签发记录与实例批准清单 | 本地检查平台级 scope_type=platform；空间级 scope_type=tenant 且 tenant_id 等于批准空间。证明需绑定凭证引用、版本及签发来源 | 证明缺失或凭证跨用即停，禁止据前缀或 HTTP 200 猜测类型；两个 Key 相同即拒绝 |
| 1 | 管理员邮箱与密码 | POST /auth/login，JSON 仅 email、password；不附任何 Key。HTTP 200、success=true 且顶层 token 非空后，仅以 Authorization Bearer 调 GET /auth/me | HTTP 200、success=true、data.user.is_system_admin=true，身份与受控账号匹配。管理员不等于目标空间 Owner。禁止持久化 token 或 refresh_token，禁止调用可能影响其他会话的全局登出 |
| 1a | 注册邮箱 | Admin JWT 调 GET /system/admin/users，分页后按完整邮箱精确匹配，再核个人空间与成员。查无用户不隐式开户 | 得到已核实 user_id 与 tenant_id。失败按 USER_NOT_FOUND、USER_AMBIGUOUS、PERSONAL_SPACE_CONFLICT 等分列。禁止用管理员默认空间代替 |
| 2 | 平台 API Key | 新建无共享 Cookie 的客户端。GET /auth/me，仅以 X-API-Key 认证，X-Tenant-ID 取已核实的个人空间 ID | HTTP 200、success=true 且 data.tenant.id 规范化为十进制后与受控空间一致。只证明指定目标的只读连通性。该路由也可接受空间 Key，不能取代第 0 步类型证明。禁止用平台 Key 调 /tenants/current。平台成功不证明管理员有签发权 |
| 3 | 已核验空间 Key | 独立客户端，仅在空间链发送 X-API-Key。按原 tenant、direct、signed 模式附受控身份。先 GET /knowledge-bases，再按授权 GET /shared-knowledge-bases | 对照真实目录与归属。禁止平台头与客户端选空间；外部身份缺项不降级。业务数据只由此链路获取 |

每条链路分离客户端、认证头和 Cookie。仅允许目标 HTTPS，验证证书及主机，禁止跟随重定向。登录、身份检查和只读探测单次超时 8 秒，不自动重试。失败保留脱敏错误后结束本轮。若现场登录采用 SSO、字段不同或能力受限，记录接口差异并暂停，禁止试探其他账号或扩大权限。运维检查只在显式执行时运行，不放入健康检查和每次 MCP 请求。

| 依赖 | 版本与身份 | 离线 / 不可用处理 |
|---|---|---|
| 网关源码及 Python | §1 提交、[依赖锁](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/requirements.lock)、构建器版本 | 离线可用已核验缓存；缺依赖记录 BLOCKED，不自动换版本 |
| PostgreSQL、容器 | PostgreSQL 16，记录具体版本；Compose v2，记录基础镜像及应用镜像内容摘要 | 缺环境继续独立静态检查，不认定部署通过 |
| WeKnora 知识 API | [原生适配器](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/wkg/native.py)、[请求构造](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/wkg/dispatch.py)、[契约](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/docs/API_CONTRACTS.md) | 模拟只作开发验证，真实环境缺失执行 H1 |
| 三端 | 实际版本、提交或获批等价签名制品、配置摘要 | 任何一端缺失阻断 D4；不以 SDK 探测代替 |

# 18. Security Contract

| 威胁 | 强制控制 | 验收 A-REL |
|---|---|---|
| 文件穿越、链接或权限过宽 | 指定路径、常规文件、受信属主，POSIX 0400/0600，拒绝软链接与组/其他权限；主密钥、DSN、registry 同查 | 001、002 |
| 执行注入和泄密 | 禁 source、eval、命令行传密及调试回显；防止 Compose 插值与整文件传递；Git、构建上下文、镜像、缓存、日志、错误、证据扫描 | 002、006、018 |
| 目标被替换、身份混发 | 限定批准目标，TLS 校验，重定向拒绝；隔离身份、准入核对、禁止静态回退 | 003～006 |
| 客户端伪造、提示注入 | 拒绝身份头、空间参数、任意路径及未知字段。检索结果不得触发操作。业务写须有明确用户保存意图 | 011～016 |
| 数据库误写和附件残留 | 仅批准的可清空测试库；附件按 domain 与 ref 清理，其他引用不变。只接受真实 PDF/DOCX，0 < 字节 ≤ 20 MiB，引用最长 10 分钟 | 007、008、014 |
| URL 出站 | 仅批准 HTTPS 精确主机、443，无查询与重定向。真实抓取端复核解析与连接目的地址，未证明时隐藏工具并阻断网页验收 | 013、014、016 |
| 制品和恢复不可信 | 固定依赖与来源，隔离恢复、撤权增量核对，旧快照不能扩大权限。主密钥保管、恢复与轮换演练留证，禁止直接替换原密钥启动旧库 | 009、010、017～020 |

# 19. Observability

阶段统一记录 ANALYZE、RESOLVE、FETCH、PROJECT、APPLY、CHECK、REMOVE；无对应动作时不伪造记录。每次操作至少含 operation_id、run_id、stage、status、timestamp、repo、resource_ref、candidate_digest、result、code。实调故障附 HTTP 方法、路由模板、HTTP 状态、原业务错误码、允许披露的原始错误信息片段、request_id、耗时和是否已发送。无法脱敏则只记录类别、关联号和删除原因。保留原始错误类别，不只返回通用退出码。

严禁完整请求头、请求体、响应体、环境转储、会话值、连接串、账号和正文入日志。采集吞吐、错误率、延迟分位、并发数、库规模、文档规模、冷暖条件与观测窗口，按 QLT-008 留基准，不虚构生产 SLO。/healthz 只反映进程，/readyz 核对数据库和运行开关，独立记录上游及三端结果。

# 20. Acceptance Design Standard

本卷增加 20 条验收。001～018 用于候选，019～020 用于实际发布结算。原 78 项独立保留。以下命令是需要开发的离线证据重放入口，统一在 src/ 运行，不接触真实实例。真实采集动作见各项 When，重放者从附件独立提取实际值。负例通过表示预期拒绝已发生。命令退出码与被测动作退出码分开记。

## A-REL-001 — 统一加载

### Requirement Refs

REQ-REL-001 · INV-REL-001

### Given

合成裸域名、带部署子路径及已带 /api/v1/ 的地址；不带引号、单引号、双引号三种语法；双引号内含 #、空格、$ 与变量样式字串；无 registry；已有 WKG_PORT。

### When

分别以 Compose、wheel 配置入口重复检查两次。

### Then

每种地址只有一个 API 前缀；密码字节不变；服务只取得受控地址。

### Oracle

```json
{"all":[["modes","eq",2],["address_cases","eq",3],["normalized_matches","eq",6],["password_preserved","eq",true],["user_file_changes","eq",0],["service_admin_secrets","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-001
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_001
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-001/result.json
required output: 两种入口的无密配置投影、重复前后对比
```

## A-REL-002 — 拒绝危险配置

### Requirement Refs

REQ-REL-001 · INV-REL-001

### Given

按 §21 的配置负例逐个变换一个条件。

### When

仅作本地解析，核对进程、镜像、错误和执行痕迹。

### Then

所有无效文件均拒绝，未执行命令、未改文件或出站。

### Oracle

```json
{"all":[["invalid_cases","eq",12],["rejected","eq",12],["target_requests","eq",0],["executed_substitutions","eq",0],["leaks","eq",0],["user_file_changes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-002
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_002
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-002/result.json
required output: 12 份拒绝记录与合成秘密扫描结果
```

## A-REL-003 — 强制暂停后恢复

### Requirement Refs

REQ-REL-002 · INV-REL-002

### Given

空文件和已填文件各一组，均无有效批准。

### When

运行至 H1，观察退出；人工确认后以匹配的候选、目标及只读范围恢复。

### Then

均先退出 3，确认后才可核验，记录时间符合因果顺序。增补：H1 通知不要求人工提供空间 ID、签发记录或独立空间 Key；邮箱经受控入口传入。

### Oracle

```json
{"all":[["wait_exits","eq",[3,3]],["preapproval_network","eq",0],["after_approval_only","eq",true],["resume_count","eq",1]]}
```

### Evidence

```text
test id: TEST-A-REL-003
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_003
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-003/result.json
required output: 暂停通知、人工确认引用、目标访问时间线
```

## A-REL-004 — 隔离错误许可

### Requirement Refs

REQ-REL-002 · INV-REL-002

### Given

旧运行、候选变化、目标变化、配置修改、只读越权写、无人确认六组。

### When

分别触发真实预检入口、绑定或写入入口，出站由测试记录器截断。

### Then

六组均停，既无后台轮询也无自动授权。增补：无映射、无 registry 时不得把 WAIT_TARGET_SPACE 当作终态；只读许可下新增 Key、写绑定和知识新增均为 0。

### Oracle

```json
{"all":[["stopped","eq",6],["network_attempts","eq",0],["background_jobs","eq",0],["self_approvals","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-004
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_004
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-004/result.json
required output: 六组动作、许可差异及零出站计数
```

## A-REL-005 — 实机分身份核验

### Requirement Refs

REQ-REL-003 · INV-REL-003

### Given

指定目标已放行，管理员、平台、空间的独立证明有效。

### When

依 §17 完成登录、身份检查、平台检查、空间列库。

### Then

三条链分别成功，身份和目标相符，不在业务进程暴露运维秘密。增补：先按注册邮箱解析用户与个人空间，再核平台目标与空间 Key；外部 ID 输入为 0。

### Oracle

```json
{"all":[["admin_verified","eq",true],["platform_scope_proved","eq",true],["platform_target_match","eq",true],["workspace_match","eq",true],["mixed_auth","eq",0],["management_business_calls","eq",0],["persisted_tokens","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-005
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_005
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-005/result.json
required output: 独立签发记录引用、脱敏路由序列和目标匹配结果
```

## A-REL-006 — 身份失败立即停止

### Requirement Refs

REQ-REL-003 · INV-REL-003

### Given

错密码、非管理员、缺 token、错误类型、无签发证明、不同空间、证书失败、跳转、超时九组隔离样本。

### When

每组仅替换对应核验响应或凭证证明，核对失败后的序列。

### Then

九组终止；失败后不换身份，不激活新绑定，保留允许披露的错误码。增补：用户检索、空间归属、签发资格失败分别记录，不回退到等待外部映射。

### Oracle

```json
{"all":[["rejected","eq",9],["fallbacks","eq",0],["after_failure_calls","eq",0],["activations","eq",0],["leaks","eq",0],["error_records","eq",9]]}
```

### Evidence

```text
test id: TEST-A-REL-006
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_006
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-006/result.json
required output: 错误分类矩阵、脱敏请求序列与数据库前后状态
```

## A-REL-007 — 测试库隔离与安装复验

### Requirement Refs

REQ-REL-004 · INV-REL-004

### Given

人工提供可清空测试库，另以假连接模拟无 DSN、运行库、角色不符、未许可、环境冲突。

### When

验证拦截后在获批目标跑数据库测试、恢复获准空态、独立执行安装验证。

### Then

五组危险输入均在 DDL 前拒绝；正例不随机建库、不遗留主密钥冲突。

### Oracle

```json
{"all":[["rejected","eq",5],["unsafe_ddl","eq",0],["created_databases","eq",0],["db_tests_exit","eq",0],["install_verify_exit","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-007
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_007
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-007/result.json
required output: 去密数据库身份核对、DDL 范围及两次初态证明
```

## A-REL-008 — 附件清理及失败隔离

### Requirement Refs

REQ-REL-004 · INV-REL-004

### Given

显式共享、默认消失、共享超时、取用前取消、超时五组，每组额外保留其他同域及异域引用。

### When

在真实专用 PostgreSQL 和模拟上游调用并于事务退出后查行，再注入一次清除失败。

### Then

五组本次正文清空，原错误不变，无上游新增。清除故障引用即失效且 60 秒内发起复查，恢复后清空。

### Oracle

```json
{"all":[["immediate_clear","eq",5],["foreign_changed","eq",0],["upstream_posts","eq",0],["original_codes_preserved","eq",true],["quarantined","eq",true],["recheck_within_60s","eq",true],["remaining_payloads","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-008
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_008
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-008/result.json
required output: 提交后行状态、出站次数、故障和复查时间线
```

## A-REL-009 — 两种部署实跑

### Requirement Refs

REQ-REL-005 · INV-REL-005

### Given

干净工作树，候选清单与独立空库。

### When

真实构建并启动 wheel、Compose，重复迁移，核对依赖、版本、回环绑定、进程和就绪探测。

### Then

两种形态均启动，包含全部 SQL、许可和工具快照，网关只映射宿主机回环。

### Oracle

```json
{"all":[["builds","eq",2],["started","eq",2],["ready","eq",2],["schema_versions","eq",[2,2]],["repeat_migration_delta","eq",0],["tool_count","eq",8],["unapproved_ports","eq",0],["manifest_valid","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-009
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_009
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-009/result.json
required output: 镜像与 wheel 摘要、安装输出、schema 与监听核对
```

## A-REL-010 — 升级故障与回退

### Requirement Refs

REQ-REL-005 · INV-REL-005

### Given

带已撤权记录的版本 1 专用副本，保留原主密钥及检查点。

### When

先演练升级，再分别注入 SQL 失败、主密钥不符、未知结构及恢复中断。

### Then

升级后版本 2，失败时未误开闸或误用旧程序；恢复失败保留备份。

### Oracle

```json
{"all":[["upgrade_version","eq",2],["rejected_faults","eq",4],["unexpected_open","eq",0],["revived","eq",0],["backup_preserved","eq",true],["old_binary_on_v2","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-010
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_010
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-010/result.json
required output: 升级前后授权摘要、迁移故障和恢复点清单
```

## A-REL-011 — 真实目录、检索与阅读

### Requirement Refs

REQ-REL-006 · INV-REL-006

### Given

§26 两个身份，含同名、仅共享和多页文档。

### When

执行列库、检索、列表、正文、状态，逐项比对真实来源和标记。

### Then

自有和直接共享范围准确，分页无缺页，实际文档父库与预期一致。

### Oracle

```json
{"all":[["read_tools","eq",5],["scope_sets_match","eq",true],["shared_only_verified","eq",true],["wrong_parent","eq",0],["missing_marks","eq",0],["unexpected_sources","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-011
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_011
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-011/result.json
required output: 三种范围的标识代号、文档标记和父库对照
```

## A-REL-012 — 混选与撤权

### Requirement Refs

REQ-REL-006 · INV-REL-006

### Given

保留共享文档、状态和续页引用；另有未授权库。

### When

混选允许和禁止库；上游撤销生效后复用旧引用；单独注入共享目录超时。

### Then

越界混选不发搜索，旧引用无内容。超时时 own 检索仍可用，自有正文、状态和新增维持拒绝。

### Oracle

```json
{"all":[["mixed_search_calls","eq",0],["old_reference_success","eq",0],["own_search_ok","eq",true],["incomplete_codes","eq",3],["unauthorized_content","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-012
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_012
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-012/result.json
required output: 授权前后与生效时点、出站计数和故障分支
```

## A-REL-013 — 三种资料同文档读回

### Requirement Refs

REQ-REL-007 · INV-REL-007

### Given

目标自有库、隔离写许可，网页抓取端已独立验证。

### When

分别提交三种带唯一标记的原件，按窗口查状态、检索标记并读取原文。

### Then

三个 ID 均与检索、正文和标记相符，其他库无新增。

### Oracle

```json
{"all":[["accepted","eq",3],["parsed","eq",3],["same_id_readbacks","eq",3],["unique_marks","eq",3],["other_library_writes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-013
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_013
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-013/result.json
required output: 三条回执、原件摘要、解析和读回轨迹
```

## A-REL-014 — 拒绝与未知提交

### Requirement Refs

REQ-REL-007 · INV-REL-007

### Given

共享目标、无效默认、无权限、超限或异域附件、非许可 URL，另有发送后断连。

### When

分别调用并复用操作号，断连后按原操作只读对账。

### Then

拒绝无新增，断连仅提交一次，不确认读回，其他库无改投。

### Oracle

```json
{"all":[["denied_posts","eq",0],["unknown_posts","eq",1],["unknown_auto_retry","eq",0],["wrong_target","eq",0],["unverified_marked_success","eq",0],["egress_without_proof","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-014
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_014
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-014/result.json
required output: 拒绝明细、原操作号与模拟上游计数
```

## A-REL-015 — 三端九格

### Requirement Refs

REQ-REL-008 · INV-REL-008

### Given

三套实际客户端，各有独立读写和受限身份。

### When

各端完成原生握手、查读、续页、三类新增与读回，核对附件交接。

### Then

六套身份、九个写入格、三端原件链路及三组受限验证全部具备。

### Oracle

```json
{"all":[["clients","eq",3],["identities","eq",6],["verified_cells","eq",9],["verified_file_clients","eq",3],["restricted_pass","eq",3],["manual_substitutions","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-015
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_015
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-015/result.json
required output: 逐端版本、操作证据、来源摘要、接收者独立复验
```

## A-REL-016 — 跨主体和代传反例

### Requirement Refs

REQ-REL-008 · INV-REL-008

### Given

并发交错 Key、会话、游标；共享应用自报身份；缺端、缺 URL、人工转传三个不完整包。

### When

并发复核前四类输入并对三个不完整包分别结算。

### Then

无串号与权限扩大，缺端、缺格和代传全部阻断。

### Oracle

```json
{"all":[["cross_subject_reads","eq",0],["spoof_success","eq",0],["rejected_bundles","eq",3],["shared_posts","eq",0],["policy_app_writes","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-016
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_016
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-016/result.json
required output: 并发时序、授权对照及三次结算输出
```

## A-REL-017 — 恢复后权限及审计

### Requirement Refs

REQ-REL-009 · INV-REL-009

### Given

备份后撤销 U02，保留 U01 与一笔 UNKNOWN。

### When

隔离恢复，核对审计链、增量、旧会话、未决提交；另演练丢失增量与审计故障。

### Then

已撤权限不复活、U01 生效、UNKNOWN 不再发；缺增量保持关闭，关键审计不能落库时不发送受保护新增。

### Oracle

```json
{"all":[["revived","eq",0],["valid_control","eq",true],["unknown_reposts","eq",0],["chain_valid","eq",true],["missing_delta_open","eq",0],["unaudited_posts","eq",0],["recovery_rehearsal","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-017
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_017
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-017/result.json
required output: 检查点、增量水位、权限复验、密钥保管恢复与轮换演练记录
```

## A-REL-018 — 证据门禁自测

### Requirement Refs

REQ-REL-009 · INV-REL-009

### Given

隔离的合法格式样本及缺项、伪造附件、异候选、重复、SKIPPED、BLOCKED、内部错误样本。

### When

在独立样本目录分别运行校验，扫描合成秘密并核对正式索引未变化。

### Then

合法样本退出 0，六种无效样本退出 1，内部错误退出 2；不把自测当正式通过。

### Oracle

```json
{"all":[["fixture_exit","eq",0],["invalid_exits","eq",[1,1,1,1,1,1]],["internal_exit","eq",2],["official_index_delta","eq",0],["leaks","eq",0]]}
```

### Evidence

```text
test id: TEST-A-REL-018
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_018
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-018/result.json
required output: 子进程退出、负例扫描及原始索引摘要
```

## A-REL-019 — 实际发布和冒烟

### Requirement Refs

REQ-REL-010 · INV-REL-010

### Given

真实候选预放行，批准引用、窗口、生产 H1、回退点齐全。

### When

对照批准摘要执行一次切换，核验运行版本、就绪、只读正反例、审计和运营确认。

### Then

实际部署与批准一致；另在隔离演练中，未批准拒绝切换、冒烟失败阻断流量并恢复。

### Oracle

```json
{"all":[["production_deployed","eq",true],["approved_digest_match","eq",true],["smoke_pass","eq",true],["operator_confirmed","eq",true],["unapproved_switches","eq",0],["failed_smoke_traffic","eq",0],["rollback_rehearsed","eq",true]]}
```

### Evidence

```text
test id: TEST-A-REL-019
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_019
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-019/result.json
required output: 发布记录、生产只读冒烟结果及隔离回退演练，分环境标识
```

## A-REL-020 — 交接与缺签收阻断

### Requirement Refs

REQ-REL-010 · INV-REL-010

### Given

已上线版本、两类接收方、附录 B 交接包；另制缺任一签收样本。

### When

两方在隔离目标分别复验并独立签收，对不完整样本执行交接判定。

### Then

两份有效签收绑定同一候选，未签收不得关闭，DI 分列运营与二期接收记录。

### Oracle

```json
{"all":[["receiver_roles","eq",2],["independent_replays","eq",2],["valid_signoffs","eq",2],["missing_signoff_closed","eq",0],["di_refs","eq",2],["ho_id","eq","HO-001"]]}
```

### Evidence

```text
test id: TEST-A-REL-020
command: python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_020
exit code: 0
pre digest: SHA-256 / §13 / T0
post digest: SHA-256 / §13 / T1
artifact: evidence/PRD-WKG-PH01-REL/EVID-A-REL-020/result.json
required output: 两方接收回执、隔离复验与 DI 引用
```

# 21. Acceptance Input Matrix

每行均需正例、空缺、重复、漂移、部分完成、边界与故障样本。样本聚合通过要求所有子例独立满足断言。不同实测目的不可合并成单条无来源的统计。

| REQ-REL | 正常与已有 | 缺失、无效与边界 | 重复、漂移、失败与回退 |
|---|---|---|---|
| 001 | 两种部署、已有 WKG_ 字段 | 负例按下列 12 组 | 重读不改原文件，冲突零投影 |
| 002 | 首次无配置、已有配置 | 错环境、错候选、缺人工确认 | 重启、改配置、写入扩围均停 |
| 003 | 三类身份各有证明 | 空令牌、错角色、错空间、缺证明 | TLS 失败、超时、跳转零替代 |
| 004 | 专库许可、同域引用 | 非专库、跨域、默认目标消失 | 事务回滚、取消、数据库故障、60 秒复查 |
| 005 | 空库、版本 1 与 2 | 未知结构、错主密钥 | 重复迁移、断电、回退中断 |
| 006 | 同名、自有、仅共享、多页 | 空目录、空命中、越界混选 | 共享撤销、旧令牌、游标漂移、目录超时 |
| 007 | Markdown、PDF、DOCX、URL | 0、20 MiB、20 MiB+1，过期、错类型、URL 越界 | 同号同意图、异意图、发送前后中断、回执恢复 |
| 008 | 各端读写与受限 | 缺一端、一格、仅手动转存 | 两主体交错、变更版本、撤权后重握手 |
| 009 | 同构建证据与恢复点 | 缺一条、混用候选、重复记录 | 审计故障、丢增量、恢复中断、回退失败 |
| 010 | 获批窗口和双签收 | 未批准、摘要不符、单方签收 | 重复切换、冒烟失败、部分签收恢复 |

A-REL-002 的 12 组为文件缺失、必填字段缺失、空值、示例占位、重复键、未知 WEKNORA_ 键、同名环境变量冲突、非 HTTPS、含用户信息或查询、路径越界或重复 API 前缀、软链接、权限或属主错误。含“或”的组内各子例均需拒绝，统计按组。另以合成的特殊字符验证无插值和无命令执行。

# 22. Negative Acceptance

| 必须拒绝的行为 | 对应 A-REL | 禁止副作用 |
|---|---|---|
| 配置非法、覆盖旧文件、泄密 | 002 | 文件改变、目标请求或秘密输出均为 0 |
| 未批准即实调、范围外写入 | 004 | 目标连接与后台任务均为 0 |
| 管理身份替代业务、错误凭证后切换 | 006 | 候选激活、替代请求均为 0 |
| 测试误清库、拒绝仍保留可读附件 | 007、008 | 未授权 DDL、错误引用清除、隔离后再消费均为 0 |
| 迁移异常仍开闸 | 010 | 异常开放 0 |
| 已撤引用、混选、跨主体 | 012、016 | 非授权结果 0 |
| 共享写、改投、未知提交补发 | 014 | 非法新增、额外 POST 均为 0 |
| 证据篡改、恢复撤权、错误上线、冒签 | 017～020 | 权限复活、误放行、虚假交接均为 0 |

# 23. Failure Injection

只在隔离环境实施。每个断点保留注入点、T0、失败事件、实际持久状态与恢复证据。

| 注入点 | 期望终态 | 关联 A-REL |
|---|---|---|
| 读取前缺字段、审批后替换地址 | 无出站，不覆盖，重新等待 | 002、004 |
| 登录后、平台核验前断连 | 销毁本轮令牌，不执行空间探测 | 006 |
| 测试初始化 DDL 前身份变化 | 拒绝在不相符连接执行任何 DDL | 007 |
| 清理语句、保存点或事务提交失败 | 不能复用，数据库恢复后检查并清空，无关引用保留 | 008 |
| 001 后、002 执行中断 | 保留升级前一致状态，禁止新版本接流 | 010 |
| 授权复核前撤权、正文续页前共享失效 | 旧内容不返回，其他授权对照仍可用 | 012、016 |
| 预留后发送前、发送后回执前、回执后读回前 | 可证明未发送则拒绝，无法证明则 UNKNOWN；已受理仅补读，不重发 | 014、017 |
| 第 N 份证据合并中断、摘要漂移 | 旧索引不变，修复后重新核对同一集合 | 018 |
| 恢复中断、回退失败、冒烟失败 | 停流，恢复点及待核记录保留，人工对账 | 010、017、019 |
| 上线后第二接收人未签 | 保留 LIVE，交接未关闭 | 020 |

# 24. Evidence Contract

## 24.1 输出与采集

沿用原证据根 WKG_EVIDENCE_ROOT，缺省为 src/。根目录只放受控材料，不提交 Git。原 78 份沿用原卷路径与脚本。本卷结果采用 §20 指定路径、每个运行单独目录根。每一项 result.json 必须包含下表全部字段，不得用空附件、截图或单个成功标志代替。

| 字段组 | 要求 |
|---|---|
| 身份 | acceptance_id、requirement_ids、test_ids、evidence_id、prd_ref，分别绑定 A、对应 REQ 数组、TEST 数组、EVID 和 PRD-WKG-PH01-REL@1.0 |
| 版本 | repo、branch、commit_sha、candidate_digest、code_ref、change_ref、tool_version、不可变制品引用 |
| 执行 | timestamp、run_id、environment、consumer、case_id、reviewer、command、exit_code、status，外加真实采集操作与脱敏原始记录引用。重放命令和现场执行分开 |
| 核验 | pre_digest、post_digest、oracle.expected、oracle.actual、oracle.passed；expected 与 §20 JSON 一致，actual 为按附件计算的扁平对象，精确匹配类型、数组顺序及数值 |
| 附件 | evidence_files 非空数组。每项含 relative_path、bytes、sha256、access_class、capture_time。路径相对证据根，文件非空、不可越界或为链接 |
| 消费者 | 三端验收另附 consumer_versions，键为 octop、hermes、dify，记录实际版本、测试身份代号、客户端入口及原件链路 |

## 24.2 完整性与保密

先采集独立原始观测，再算断言，再由复核人对照来源。校验文件大小和摘要，拒绝重复 ID、无效范围、替换制品和无来源汇总。只保留脱敏对象代号、标记核验结果和关联号。不得把真实 .env、Key、密码、原始响应、用户文件、数据库备份或其可猜测秘密摘要当证据附件。机密材料只记受控系统引用。证据失败保留上一个有效索引，不得覆写历史。

# 25. Release Gate

**原门禁保持 78 条。** [gate.py](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/scripts/gate.py) 从 src/docs/baseline 读取固定四卷，须保持原输入、原计数和独立运行结果。禁止直接将本卷复制进该扫描目录、把 78 改成更大数字、伪造 result.json 或删除未过条目。本卷增量由独立校验入口复用原校验能力。以下为目标接口，均从 src/ 离线运行。

| 时点 | 判定条件 | 通过后允许 |
|---|---|---|
| 原四卷 | `python scripts/gate.py`，21 IAM + 18 READ + 21 WRITE + 18 OPS = 78；同一候选，原始附件均可复核 | 仅原验收通过 |
| D5 候选 | 拟交付 `python scripts/release_gate.py --stage candidate`，先校验原 78，再验 A-REL-001～018，共 96 条，复查 T01～T16 与已批准的新增出口、阻断缺陷和生产恢复演练 | 提交生产发布审批，不自动切流 |
| D6 上线 | 实际批准、生产独立 H1、可恢复切换及 A-REL-019 有效 | 登记 LIVE，进入双接收 |
| D6 交接 | 拟交付 `python scripts/release_gate.py --stage handover`，同一候选原 78 与增量 20 全部有效，共 98 条，HO-001 两份接收引用齐全 | 更新 DI 交接完成状态 |

原 A-OPS-016 的接收复现是上线前以同候选在隔离环境进行的预交接。A-REL-020 复核生产发布事实及正式签收。先有签收记录与 DI 分项引用，再计算最终门禁并关闭交接，禁止以交接已关闭作为校验前提。T17、T18 沿用原“新增建议”属性，不据本卷代签；已有 PRD 定义的兼容与三端断言始终执行。

PASS 仅在必需项全部满足时进程退出 0。缺证、BLOCKED、SKIPPED、FAIL、版本冲突、空集合或任一前提不满足退出 1。内部错误退出 2。H1 暂停的 3 仅属于执行器；门禁遇到该状态仍退出 1。门禁自身负向测试用隔离样本，不依赖本轮正式结果。没有现场许可时不为通过门禁触发真实请求。

# 26. Golden Consumer / Real-world Acceptance

## 26.1 样本与真实消费者

合成样本用于失败注入、幂等、边界和重复迁移。真实目标使用专用测试资料，自有库 A1、A2，直接共享 B1、不可见 B2。U01 可读 A1/A2/B1，允许新增仅 A1；U02 只读 A1；U03 为共享应用，仅 B1。按原四卷各项指定夹具分别运行，本表不替换原场景。另备自有为空仅有共享、同名库、共享撤销、FAQ 和跨页资料。每个测试库、主体、授权、连接和真实 ID 的对照由现场保管，证据只用代号。

| 客户端 | 受限检查 | 独立可写身份，均以 A1 为目标 | 必留证据 |
|---|---|---|---|
| Octop | 两人交错会话、旧引用和只读 5 工具 | Markdown、PDF、URL | 实际专家入口、原件到引用、同 ID 标记 |
| Hermes Agent | Profile 与 Key 隔离，跨页及撤权 | Markdown、DOCX、URL | Profile 代号、续页、状态和读回 |
| Dify | 既有制度助手保持只读，两个使用者不能凭自报身份扩权 | 独立隔离应用完成 Markdown、PDF 或 DOCX、URL | 应用身份、两人范围、独立读写应用证据 |

每端至少 1 受限、1 读写连接，共 9 个必测写入格。每格核对操作号、目标库、返回 ID、解析状态、唯一标记、搜索命中、同 ID 正文及其他库零误写。每端另验共享目标三类零 POST。网页策略未被证明时仅显示 7 个可写工具，不能宣告 8 工具及九格完成。附件使用现有受控 stage 与引用机制，必须保留真实端到端来源。若客户端缺原件交接能力，在对应适配层补齐并复验；人工搬运或直接执行 CLI 只能登记局部验证。

## 26.2 版本、观测与核对

每端记录 repo identity、HEAD SHA、分支、clean / dirty、差异摘要、实际制品、配置版本、调用入口、before/after snapshot、business source digest 与 user-owned content digest。对用户私有内容采用授权的脱敏完整性投影。无源码时须取得验收方对可追溯签名制品的等价认可。记录 WeKnora 实际版本、身份模式、证书信任与签发证明代号。

A-READ-016 的 page2.has_more 已确认为本卷证据派生项：仅当原始 next_cursor 为空且 truncated 为 false 时计 false。原卷 oracle 原文不改，八工具契约不新增正文 has_more，证据保留原始 truncated 与 next_cursor。不能伪造原生字段。DEF-002 保留现行为，评审记录关联判例。任何要求改变授权或错误语义的动作先回到蓝图与原卷。

# 27. Requirement Traceability Matrix

原四卷 26 条需求及其测试由附录 A 关联。新增映射如下，表中编号均包含前导零。

| Requirement | Invariant | Acceptance | Test | Evidence | Release Gate |
|---|---|---|---|---|---|
| REQ-REL-001 单一实例配置与分离加载 | INV-REL-001 | A-REL-001、A-REL-002 | TEST-A-REL-001、TEST-A-REL-002 | EVID-A-REL-001、EVID-A-REL-002 | D5 候选 REQUIRED |
| REQ-REL-002 真实连接前暂停与恢复 | INV-REL-002 | A-REL-003、A-REL-004 | TEST-A-REL-003、TEST-A-REL-004 | EVID-A-REL-003、EVID-A-REL-004 | D5 候选 REQUIRED |
| REQ-REL-003 独立核验管理员、平台及空间身份 | INV-REL-003 | A-REL-005、A-REL-006 | TEST-A-REL-005、TEST-A-REL-006 | EVID-A-REL-005、EVID-A-REL-006 | D5 候选 REQUIRED |
| REQ-REL-004 消除测试误清库和附件残留 | INV-REL-004 | A-REL-007、A-REL-008 | TEST-A-REL-007、TEST-A-REL-008 | EVID-A-REL-007、EVID-A-REL-008 | D5 候选 REQUIRED |
| REQ-REL-005 候选构建、迁移与部署核对 | INV-REL-005 | A-REL-009、A-REL-010 | TEST-A-REL-009、TEST-A-REL-010 | EVID-A-REL-009、EVID-A-REL-010 | D5 候选 REQUIRED |
| REQ-REL-006 真实自有与共享查询及撤权 | INV-REL-006 | A-REL-011、A-REL-012 | TEST-A-REL-011、TEST-A-REL-012 | EVID-A-REL-011、EVID-A-REL-012 | D5 候选 REQUIRED |
| REQ-REL-007 三类新增与同文档核验 | INV-REL-007 | A-REL-013、A-REL-014 | TEST-A-REL-013、TEST-A-REL-014 | EVID-A-REL-013、EVID-A-REL-014 | D5 候选 REQUIRED |
| REQ-REL-008 三端原生联调与并发隔离 | INV-REL-008 | A-REL-015、A-REL-016 | TEST-A-REL-015、TEST-A-REL-016 | EVID-A-REL-015、EVID-A-REL-016 | D5 候选 REQUIRED |
| REQ-REL-009 恢复、审计及候选门禁 | INV-REL-009 | A-REL-017、A-REL-018 | TEST-A-REL-017、TEST-A-REL-018 | EVID-A-REL-017、EVID-A-REL-018 | D5 候选 REQUIRED |
| REQ-REL-010 生产上线与 HO-001 双方接收 | INV-REL-010 | A-REL-019、A-REL-020 | TEST-A-REL-019、TEST-A-REL-020 | EVID-A-REL-019、EVID-A-REL-020 | D6 上线及交接 REQUIRED |

# 28. Plan Generation Contract

本卷及所消费原卷已登记为 APPROVED_FOR_PLAN，approval_ref: loudon。可以生成相应正式 .plan.md。批准文档不授权实调，实调许可不授权发布。

## 28.1 Semantic Gap Check

2026-12-19 评审分析已确认下列决定。本卷文件头仍为 1.0，计划准入已批准，approval_ref: loudon。计划准入不授权实调，也不等于验收或发布。真实联调仍停在 H1。

| 决定 | 已确认口径 |
|---|---|
| 本卷定位 | PH-01 总控卷，覆盖 D1 余项至 D6 与 HO-001。原四卷继续管工具行为和 78 条验收 |
| 当前切片 | 只做 REL-001、REL-004、REL-005 的离线与隔离验证，以及 REL-002、REL-003 的模拟覆盖。真实联调停在 H1 |
| 版本阶梯 | 按 SB-WKG@2.2：D1 0.2.0 至 D6 1.0.0。本卷描述最终目标，本轮不发布 1.0.0 |
| DEC-011 | 管理员登录和平台 API Key 只用于独立运维只读核验。业务 MCP 仍只使用空间 Key。平台核验成功不授予空间权限 |
| EXCL-002 | 继续禁止用平台 Key 代办知识操作。独立运维只读核验按 DEC-011 |
| 管理员登录 | `WEKNORA_ADMIN_USERNAME` 按邮箱契约。现场若为 SSO 或字段不同，记差异并暂停 |
| 平台 Key 缺失 | D2 停在 VERIFY_IDENTITY，记 BLOCKED。不用空间 Key 或管理员身份替代 |
| H1 | Agent 在解析真实域名、探测、登录或任何会访问 WeKnora 的动作前停止 |
| 测试库 | `DATABASE_URL` 指向人工指定的专用测试库。当前机器上该库为 `wk_gateway`，pytest 可重置它。运行库另配，且不得使用测试库。测试进程不得加载 `WEKNORA_*` 秘密 |
| DEF-001 | 在当前 master 补齐显式共享、默认库消失、共享超时、取用前取消、取用前超时五条路径。不整支合并冲突中的 `fix/def-001-d1-closure` |
| 取用前取消与超时 | 附件尚未取用时立即隔离并清除本次同域引用，不读正文，上游新增为 0。已取用或已发出的提交保持现有回执与 UNKNOWN 对账，不重发 |
| REL-005 | 先在测试库上完成 wheel 构建、安装、迁移和启动核对。Compose 实跑、运行库部署和上机验证在条件具备前记未测 |
| configure.py | 已有 `.env` 只提示人工追加缺失字段，不覆盖。实例地址来自 `WEKNORA_BASE_URL`。空间 Key 仍只进 registry。管理密码和平台 Key 不写入 registry、业务环境或数据库 |
| A-READ-016 | 采用 §26.2 派生口径。原卷原文和八工具契约不改 |
| 原四卷与 DI | 78 条原验收编号保留。资源管理冲突条款按评审稿 v1.2 覆盖。DI 只登记评审引用，不把评审写成验收或发布 |
| 邮箱开通 | 外部只传已注册员工邮箱。网关查用户、核个人空间，获准后签发或复用专用 Key。禁止等待外部映射 |

现场域名和真实凭证只属于 H1 输入，不属于 PRD 缺漏。

## 28.2 Requirement Coverage Check

将原 26 条与本卷 10 条逐项映射到实际代码差异。已存在能力先复核；缺口按原 REQ 修复，不重复开发。26 条原需求及本卷 10 条都需有验收、测试、失败语义和证据归属。

## 28.3 Side Effect Check

每项任务注明 §11 范围，真实网络动作标记 H1，写入另列授权，生产切换另列批准。禁止把用户配置作为自动生成文件。

## 28.4 State Authority Check

每个持久状态绑定 §7 的写者、读者与覆盖条件。凭证值不进入计划、工单、工具参数和跨 Agent 上下文。

## 28.5 Failure-path Check

覆盖 §21～§23 的失败点。遇 H1 保存已完成项和未执行项，不得用模拟结果回填真实项，不以无限重试等待配置。

# 29. `.plan.md` 输出标准

正式计划每条必须包含 id、requirement_refs、acceptance_refs、files_or_symbols、implementation_goal、preconditions、state_transition、side_effect_scope、failure_cases、verification、status、evidence，附真实连接标识与人工暂停点。planned 表示已排定，implemented 表示已有代码，verified 表示对应真实证据通过，blocked 说明缺失条件。此处仅规定后续计划契约。

| 任务归属 | 首查现有位置 | 输出边界 |
|---|---|---|
| 实例配置、暂停与凭证 | src/scripts/configure.py、enroll.py、src/compose.yaml、wkg/native.py、admin.py | 复用加载与绑定，独立运维检查，不新增 MCP 工具 |
| 数据与清理 | src/tests/conftest.py、test_gateway.py、test_d1.py、scripts/verify_install.py、wkg/write.py、files.py、server.py | 引入 [拒绝复测](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/test_wkg_review.py)，保留现有拒绝 |
| 读取与三端 | wkg/auth.py、context.py、read.py、tools.py、server.py、examples/clients.md | 只补真实差异与必要适配 |
| 发布和证据 | src/scripts/gate.py、src/tests/acceptance、docs/DI-WKG-v2.2.md、src/docs/OPERATIONS.md | 原门禁不变，增加分阶段聚合、手册与交接引用 |

# 30. Code Review Contract

依次核查需求实现、事实源、越界副作用、失败终态、所有权、配置漂移、正反验收、附件真实性、边界及代码质量。重点检查旧 .env 是否被覆盖、任何真实调用能否越过 H1、业务进程是否取得运维秘密、测试是否会误清库、拒绝后有无可复用附件、撤权后旧会话是否失效。代码审查记录需注明 SHA、影响范围、复核人和证据路径。

# 31. PRD Quality Gate

下表是评审清单，未勾选代表尚待责任人复核，不表示代码验证已通过。

- [x] 范围与架构。目标唯一，边界明确，四种上游信息与业务授权分离，Owner 不重叠。
- [x] 状态和语义。配置、现场观察、有效权限、运行事实与证据有唯一来源；默认值、迁移、冲突与摘要均能唯一判定。
- [x] 副作用。全部入口可定位真实请求、数据库与文件变化，未批准路径零出站。
- [x] 失败。各错误、事务、重试、T0、回退失败保留策略和人工恢复均可复核。
- [x] 验收。原 78 项与增量 20 项分开计数，正反例、故障、实际消费者和断言均有映射。
- [x] 证据。命令、版本、附件、退出码和发布决策独立，不以缺测替代通过。
- [x] 计划准入。§28 评审决策已记录，适用原卷和本卷有正式批准，无未解决语义冲突。

# 32. PRD 禁止写法

“连接成功”必须指明哪个身份、何种目标和动作。“完成写入”须区分受理、解析与同 ID 读回。“部署通过”须给出目标、版本和实际探测。“一期完成”要求上线与交接证据。禁止用测试数量、版本号、仓库文件数量、截图或任务勾选推导完成率。

# 33. 推荐 ID 体系

沿用 ITEM-01、EXIT-01、REQ-IAM / READ / WRITE / OPS、A、TEST、EVID、DEF 与 HO-001。本卷使用 REQ-REL-001～010、INV-REL-001～010、A-REL-001～020，TEST- 和 EVID- 后跟完整 A 编号。H1 是本卷人工暂停点，不占用里程碑及原验收号。

# 34. PRD 最小完整结构

§0～§6 定义目的、边界和职责；§7～§10 定义状态、数据与需求；§11～§19 定义副作用、归属、事务、外部契约与保密；§20～§27 定义复验、证据和发布；§28～§36 定义准入、评审和完成条件；附录 A 提供旧验收索引，附录 B 支持交接。任何拆分交付均保留原文版本和引用关系。

# 35. Definition of Done

| 决策 | 完成标准 | 不满足时 |
|---|---|---|
| PRD 可转计划 | §28、§31 全部评审通过；状态及批准引用齐全 | 已满足：APPROVED_FOR_PLAN，approval_ref: loudon |
| D1 工程修正完成 | REL-001、004、005 的离线与隔离验证有证；REL-002、003 模拟覆盖；DEF-001 全路径关闭，旧文档纠偏 | 保留未完成项，H1 前停止 |
| D2 / D3 | H1 通过，实机凭证与真实读验收合格；三类写入另获准且同 ID 读回，零共享写 | 分开记录已验证部分 |
| D4 | 三端真实消费、九格、受限及并发反例完成 | 缺任一端不得结算 |
| D5 | 统一候选、恢复演练、审计、制品、原 78 及增量前 18 全部过门禁，无未解决的阻断缺陷 | 拒绝发布 |
| D6 上线 | 另有生产授权、部署记录、恢复点、线上只读冒烟及运行确认 | 不宣告上线，异常按 §14 |
| HO-001 | 运营和后续研发分别复验签收，交接门禁通过，DI 留存日期及引用 | 已上线但交接未完成 |

# 36. 最终原则

人工决定何时接入、允许操作哪些空间及何时发布。执行器只在批准的对象和范围内行动。业务权限由现有授权与空间凭证共同限制。用可复核证据说明每一步已经发生的事，保留未验证项及其恢复入口。

# 附录 A　原四卷验收入口

以下按固定提交提取。每行链接到原始 Given、When、Then、Oracle、测试命令及证据路径。原结果必须绑定最终交付候选，不沿用历史候选的成功结论。

| 原需求 | 验收 | 场景 |
|---|---|---|
| REQ-IAM-001 | [A-IAM-001](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1115) | 空库初始化与重复运行 |
| REQ-IAM-001 | [A-IAM-002](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1151) | 未知所有者与脚本漂移 |
| REQ-IAM-001 | [A-IAM-003](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1187) | 迁移中断并保全恢复点 |
| REQ-IAM-002 | [A-IAM-004](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1223) | 同名与重复同步 |
| REQ-IAM-002 | [A-IAM-005](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1259) | 禁止冒名绑定 |
| REQ-IAM-002 | [A-IAM-006](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1295) | 并发更新失去版本 |
| REQ-IAM-003 | [A-IAM-007](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1331) | 一人多端独立换发 |
| REQ-IAM-003 | [A-IAM-008](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1367) | 过期、错种类和伪造凭证 |
| REQ-IAM-003 | [A-IAM-009](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1403) | 签发后交付断线 |
| REQ-IAM-004 | [A-IAM-010](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1439) | 两条连接独立解析 |
| REQ-IAM-004 | [A-IAM-011](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1475) | 拒绝平台凭证和归属不明 |
| REQ-IAM-004 | [A-IAM-012](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1511) | 凭据服务失效 |
| REQ-IAM-005 | [A-IAM-013](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1547) | 三层范围交集 |
| REQ-IAM-005 | [A-IAM-014](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1583) | 混合越界与错误配置 |
| REQ-IAM-005 | [A-IAM-015](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1619) | 生效前出现竞争 |
| REQ-IAM-006 | [A-IAM-016](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1655) | 三种原生身份模式 |
| REQ-IAM-006 | [A-IAM-017](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1691) | 禁止身份越界 |
| REQ-IAM-006 | [A-IAM-018](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1727) | 核验中映射丢失 |
| REQ-IAM-007 | [A-IAM-019](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1763) | 分层撤销与独立恢复 |
| REQ-IAM-007 | [A-IAM-020](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1799) | 旧会话与在途拒绝 |
| REQ-IAM-007 | [A-IAM-021](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-01-v1.0.md#L1835) | 生效记录无法读取 |
| REQ-READ-001 | [A-READ-001](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1011) | 三端真实握手与受限调用 |
| REQ-READ-001 | [A-READ-002](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1047) | 错凭证、域名与协议 |
| REQ-READ-001 | [A-READ-003](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1083) | 握手后用户条件消失 |
| REQ-READ-002 | [A-READ-004](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1119) | 双身份交错检索 |
| REQ-READ-002 | [A-READ-005](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1155) | 会话串用 |
| REQ-READ-002 | [A-READ-006](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1191) | 异常或取消后复用执行槽 |
| REQ-READ-003 | [A-READ-007](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1227) | 自有、共享、合并及去重 |
| REQ-READ-003 | [A-READ-008](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1263) | 归属冲突与缺字段 |
| REQ-READ-003 | [A-READ-009](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1299) | 共享超时、拒绝与空列表 |
| REQ-READ-004 | [A-READ-010](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1335) | 仅共享与合法零命中 |
| REQ-READ-004 | [A-READ-011](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1371) | 无效目标不出站 |
| REQ-READ-004 | [A-READ-012](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1407) | 上游返回混入未知来源 |
| REQ-READ-005 | [A-READ-013](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1443) | 不同长度库续页 |
| REQ-READ-005 | [A-READ-014](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1479) | 过期、跨主体及撤销游标 |
| REQ-READ-005 | [A-READ-015](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1515) | 逐库响应部分失败 |
| REQ-READ-006 | [A-READ-016](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1551) | 跨页阅读与 FAQ 引用 |
| REQ-READ-006 | [A-READ-017](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1587) | 旧文档与错误父库 |
| REQ-READ-006 | [A-READ-018](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-02-v1.0.md#L1623) | 读分块中途收窄 |
| REQ-WRITE-001 | [A-WRITE-001](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1073) | 三种选库来源 |
| REQ-WRITE-001 | [A-WRITE-002](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1109) | 共享目标和无效选择 |
| REQ-WRITE-001 | [A-WRITE-003](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1145) | 选库后权限收窄 |
| REQ-WRITE-002 | [A-WRITE-004](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1181) | 同名 Markdown 新增 |
| REQ-WRITE-002 | [A-WRITE-005](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1217) | 空内容或超限 |
| REQ-WRITE-002 | [A-WRITE-006](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1253) | 业务失败仍返回 HTTP 成功 |
| REQ-WRITE-003 | [A-WRITE-007](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1289) | 从各端传递原件 |
| REQ-WRITE-003 | [A-WRITE-008](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1325) | 引用越界或文件伪装 |
| REQ-WRITE-003 | [A-WRITE-009](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1361) | 下载中断与内容漂移 |
| REQ-WRITE-004 | [A-WRITE-010](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1397) | 允许来源的网页 |
| REQ-WRITE-004 | [A-WRITE-011](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1433) | 不允许的地址和策略缺失 |
| REQ-WRITE-004 | [A-WRITE-012](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1469) | 首次接收后发生跳转 |
| REQ-WRITE-005 | [A-WRITE-013](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1505) | 双击与并发重复 |
| REQ-WRITE-005 | [A-WRITE-014](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1541) | 同号更改内容或目标 |
| REQ-WRITE-005 | [A-WRITE-015](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1577) | 请求已发但响应丢失 |
| REQ-WRITE-006 | [A-WRITE-016](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1613) | 状态流转与人工查证 |
| REQ-WRITE-006 | [A-WRITE-017](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1649) | 越权状态与同名歧义 |
| REQ-WRITE-006 | [A-WRITE-018](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1685) | 解析失败、服务撤权或未知枚举 |
| REQ-WRITE-007 | [A-WRITE-019](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1721) | 逐端三类新增闭环 |
| REQ-WRITE-007 | [A-WRITE-020](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1757) | 命中错误文档或读取前撤权 |
| REQ-WRITE-007 | [A-WRITE-021](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-03-v1.0.md#L1793) | 索引暂不可查与观察窗耗尽 |
| REQ-OPS-001 | [A-OPS-001](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L980) | 注册到撤销全链回查 |
| REQ-OPS-001 | [A-OPS-002](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1016) | 事件冲突与伪造操作者 |
| REQ-OPS-001 | [A-OPS-003](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1052) | 必要审计写入不可用 |
| REQ-OPS-002 | [A-OPS-004](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1088) | 区分请求、意图和出站 |
| REQ-OPS-002 | [A-OPS-005](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1124) | 日志和交付证据防泄漏 |
| REQ-OPS-002 | [A-OPS-006](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1160) | 监测接收端不可达 |
| REQ-OPS-003 | [A-OPS-007](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1196) | 共享应用与个人正例 |
| REQ-OPS-003 | [A-OPS-008](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1232) | 自报用户无法扩权 |
| REQ-OPS-003 | [A-OPS-009](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1268) | 多人访问时回收共享授权 |
| REQ-OPS-004 | [A-OPS-010](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1304) | 回退后保留新撤权 |
| REQ-OPS-004 | [A-OPS-011](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1340) | 增量不完整时禁止开放 |
| REQ-OPS-004 | [A-OPS-012](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1376) | 恢复中断和回滚失败 |
| REQ-OPS-005 | [A-OPS-013](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1412) | 三端契约核对 |
| REQ-OPS-005 | [A-OPS-014](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1448) | 未经批准的契约变化 |
| REQ-OPS-005 | [A-OPS-015](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1484) | 候选替换或构建摘要丢失 |
| REQ-OPS-006 | [A-OPS-016](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1520) | 三端真实闭环与接收复核 |
| REQ-OPS-006 | [A-OPS-017](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1556) | 缺测、缺证或人工上传替代 |
| REQ-OPS-006 | [A-OPS-018](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/prd/PRD-WKG-04-v1.0.md#L1592) | 合并途中中断或证据摘要不符 |

# 附录 B　HO-001 接收单及运维所需材料

| 交接内容 | 必填记录或核验动作 |
|---|---|
| 候选身份 | 仓库、完整 SHA、构建清单、wheel 及镜像摘要、实际部署子摘要、发布时间与审批引用 |
| 环境 | 环境代号、WeKnora 版本、网关服务入口代号、数据库版本、运行角色、网络与 CA 责任人。只交无密 .env.example 和配置位置 |
| 配置与凭证 | 空间归属及签发证明引用、有效期、轮换和挂失责任、业务 Key 交付与回收方法。通过管理流程另行交付访问权 |
| 部署与恢复 | 首装、升级、停流、检查点、回退、原主密钥托管和恢复演练引用、撤权增量及未知提交对账 |
| 消费契约 | 8 工具 Schema、错误语义、兼容期、三端配置样例与版本、受限身份与旧授权脱敏样本 |
| 验收证据 | 原 78 项、本卷 20 项、三端九格、只读对照、共享零写、撤权、审计、容量与运行指标 |
| 运营接收 | 责任人、日期、工单引用、独立签发确认和撤销复验、未知提交核对、告警与恢复路径、值班渠道 |
| 后续研发接收 | 责任人、日期、工单引用、隔离复建与三端复验结果、兼容承诺、未关闭事项、二期边界。内部表不作为公共 API |
| 遗留与回退 | 问题编号、影响、级别、责任人、期限、停流与恢复触发条件。阻断项不得以遗留单代替修复 |
| 最终登记 | DI 追加候选、生产部署、运营签收、后续研发签收四个独立引用，记录最后门禁时间和结果。当前 DI 缺对应小节时在原文件补充 |

**首次执行的停止条件**　进入真实联调前如未收到人工确认，交付物只包含已完成的离线工作、剩余任务、配置字段名和 §8.2 的通知。不得在交接单内写“已接通”。
