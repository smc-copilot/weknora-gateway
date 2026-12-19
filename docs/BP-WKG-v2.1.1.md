---
title: "WeKnora 网关产品蓝图工程决策修订"
document_type: PRODUCT_BLUEPRINT
product: "WKG"
blueprint_id: "BP-WKG"
version: "2.1.1"
status: APPROVED_FOR_PLAN
owner: "网关产品负责人"
created_at: "2026-12-18"
updated_at: "2026-12-19"
supersedes: "BP-WKG@2.1"
related_docs: ["docs/BP-WKG-v2.1.md", "docs/SB-WKG-v2.2.md", "docs/DI-WKG-v2.2.md", "docs/CODE-BASELINE-v0.1.0.md"]
approval_ref: loudon
---

# WeKnora 网关｜产品蓝图工程决策修订 V2.1.1

**工程决策补记**　｜　`BP-WKG@2.1.1`　｜　计划准入已批准

本修订只补充已经落地的技术选择。产品定位、角色、能力编号、权限规则、八个工具、禁止事项和两阶段路线仍以 [BP-WKG@2.1](BP-WKG-v2.1.md) 为准。能力 ID、规则 ID 和非目标编号不改、不重排。资源管理范围的评审修订见 [BP-WKG@2.2](BP-WKG-v2.2.md)，未批准前不把跨空间代管写成已生效规则。

> **产品主张保持不变。** 员工或应用用一把网关业务 Key 查阅被授权的自有与共享资料，只把明确要求保存的成果新增到自有库。运维系统用另一把平台资源 Key 分配、验证和回收这些权利。网关托管 WeKnora 空间凭证。

## 1. 仍然有效的产品决定

- 独立网关工程、独立数据库。下游只持网关业务 Key。
- 调用不传空间 ID。库参数可选，有效范围由网关计算。
- 直接共享库只读。覆盖、删除和写共享库仍排除。
- 第一阶段是连接与读写。第二阶段是资源配置管理和 Portal 消费。
- 自动化测试通过不等于验收通过。78 条正式验收仍须各自留证。

## 2. 对照 v0.1.0 后的工程决定

源码在仓库 `src/`，包名 `wkg`，版本 0.1.0。它是第一阶段的开发起点，不是已验收发布。

| 决策 ID | 事项 | V2.1 写法 | v0.1.0 事实 | 本修订 |
|---|---|---|---|---|
| DEC-003 | 工程来源 | 独立工程，定向复用 | 已是独立包。只移植 Dispatch `a898bcbd553c03f1db96652c59b531090c7180c7` 的目录、若干 REST 构造和请求隔离思路 | 维持。复用点见 `src/docs/REUSE.md` 与 `src/third_party/` |
| DEC-004 | 运行栈 | 建议 FastAPI、MCP SDK、SQLAlchemy、PostgreSQL | FastAPI 自行分派 JSON-RPC；MCP SDK 提供工具类型和客户端；PostgreSQL 16；数据访问是 psycopg 3 与显式 SQL | 数据访问改为 psycopg 与显式 SQL。SQLAlchemy 不再作为本期前提 |
| DEC-006 | 协议维护 | MCP SDK | 会话、HTTP 头和 JSON-RPC 分派在 `wkg/server.py`。SDK 负责 Tool 类型与探测客户端 | 网关团队维护这层分派，并随锁定的 MCP 协议版本回归 |
| DEC-007 | 空间凭证保管 | 密钥引用或受控加密 | 空间 API Key 在受控 `registry.json`。附件正文用主密钥加密后入库 | 生产启用前补齐文件权限、主密钥保管和轮换。外部密钥管理系统可以替换文件，不改变凭证种类 |
| DEC-008 | 迁移 | 统一迁移 | 仅 `wkg/001.sql`，`schema()` 锁定版本 1 和结构摘要 | 后续结构变更用后续编号 SQL 顺序升级。禁止手改已发布结构 |
| DEC-009 | 请求隔离 | 参考 Dispatch | `wkg/context.py` 按请求绑定授权投影，结束时关闭客户端并复位 | 登记为已改造的复用。原 30 工具、静态 Key 和空间切换没有进入本包 |
| DEC-010 | 部署形态 | 待定 | Compose 只把网关绑到 `127.0.0.1`，另有 wheel 与锁文件 | 两种形态都要做部署核对。未构建镜像、未做三端联调前不记为已部署 |

## 3. 不在本修订里改变的行为

共享目录失败时，列库可以返回不完整；检索、阅读、状态和新增目前失败即拒绝。这是保守行为。是否允许在已经独立证明自有库归属后继续操作，须单独裁决。本修订不放宽 RULE-005、RULE-014。

被拒绝的附件引用在到期前仍可能留有加密正文。这与 PRD-WKG-03 的即时清理要求不一致，按缺陷修复，不改验收标准。见 [DEFECT-WKG-v0.1.0](DEFECT-WKG-v0.1.0.md)。

## 4. 变更记录

| 变更 ID | 来源 → 目标 | 差异 | 不受影响的条目 |
|---|---|---|---|
| CHG-004 | BP-WKG@2.1 → BP-WKG@2.1.1 | 用 v0.1.0 核对 DEC-003、DEC-004，并补 DEC-006～010 | CAP-001～016、RULE-001～016、EXCL-001～007、PH-01、PH-02 |

计划准入已批准，approval_ref: loudon。阶段分配见 [SB-WKG@2.2](SB-WKG-v2.2.md)，实现与证据见 [DI-WKG@2.2](DI-WKG-v2.2.md)。
