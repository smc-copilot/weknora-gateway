---
title: "WeKnora 网关交付索引"
document_type: DELIVERY_INDEX
product: WKG
delivery_index_id: DI-WKG
blueprint_ref: "BP-WKG@2.1.1"
stage_baseline_ref: "SB-WKG@2.2"
review_refs: ["BP-WKG@2.2", "SB-WKG@2.3", "WKG-PH01-Cursor-Correction-v1.2"]
version: "2.2"
status: "OPEN"
updated_at: "2026-12-19"
supersedes: "DI-WKG@2.1-r02"
owner: "网关交付负责人"
---

# WeKnora 网关｜交付索引 · V2.2

**D0 v0.1.0 → D1 v0.2.0 本地集成验证**　｜　[蓝图修订](BP-WKG-v2.1.1.md) · [阶段基线](SB-WKG-v2.2.md) · 资源管理评审 [BP-WKG@2.2](BP-WKG-v2.2.md) / [SB-WKG@2.3](SB-WKG-v2.3.md)

本册替代 `docs/` 中的 `DI-WKG@2.1-r01`，也替代源码包内冻结的 `DI-WKG@2.1-r02`。r02 已把四份 PRD 的验收编号列全，但实现、联调和发布仍是未登记。本册补上源码判断，不把任何出口改成通过。

## 1. 当前候选

| 项 | 值 |
|---|---|
| 源码 | `src/`，`wkg` 0.2.0，整合 #1～#5 并补充拒绝上传清理失败重试、权限与版本验证。远端合并和标签待核实 |
| 远端提交 | 仓库 `smc-copilot/weknora-gateway`，分支 `master`，D0 SHA `546f770eedb3521044b7101b3ab12187c8248669`。证据来源是该提交的 Git 记录。D0 构建摘要未绑定 |
| 上游复用 | Dispatch `a898bcbd553c03f1db96652c59b531090c7180c7`，见 `src/third_party/Dispatch-source.sha256` |
| 记录中的自动化 | `src/docs/validation.txt`：45 通过，安装探测通过。D0 历史记录，D1 结果见第 3 节 |
| 正式验收 | 78 条定义均无 `result.json`。`scripts/gate.py` 应为 FAIL、退出码 1 |
| 发布 | 未签收。Release Gate 失败 |

PRD-WKG-01～04@1.0 仍是需求正文，路径 `prd/`。本卷与原四卷已登记 `APPROVED_FOR_PLAN`，`approval_ref: loudon`。资源管理修订 [BP-WKG@2.2](BP-WKG-v2.2.md)、[SB-WKG@2.3](SB-WKG-v2.3.md)、[一期修订 v1.2](../prd/WKG-PH01-Cursor-Correction-v1.2.md) 为 `REVIEW`，`approval_ref: null`。当前计划是 `docs/DEV-PLAN-PH01.md`。真实 WeKnora 仍停在 H1。

## 2. 第一阶段功能状态

| 交付项 | 实现 | 联调 | 验收 | 发布 | 证据或缺口 |
|---|---|---|---|---|---|
| ITEM-01-001 | 部分实现 | 未登记 | 未登记 | 未登记 | 001 → 002 迁移、失败回滚和隔离库备份恢复已测 |
| ITEM-01-002 | 部分实现 | 未登记 | 未登记 | 未登记 | 本地可登记 person 与 application。邮箱解析有合成用例。无企业身份源，真实 WeKnora 未查 |
| ITEM-01-003 | 部分实现 | 未登记 | 未登记 | 未登记 | 签发、确认后生效、轮换、撤销有本地用例 |
| ITEM-01-004 | 部分实现 | 未登记 | 未登记 | 未登记 | registry 与 DSN 权限已实测。合成路径可按邮箱签发或复用专用 Key。真实签发与生产托管仍开放 |
| ITEM-01-005 | 部分实现 | 未登记 | 未登记 | 未登记 | 交集与越界拒绝有本地用例。DEF-002 待裁决 |
| ITEM-01-006 | 部分实现 | 未登记 | 未登记 | 未登记 | 本地 JSON-RPC。无三端 |
| ITEM-01-007 | 部分实现 | 未登记 | 未登记 | 未登记 | 模拟自有与共享。无真实共享样本 |
| ITEM-01-008 | 部分实现 | 未登记 | 未登记 | 未登记 | 模拟多库检索。无真实召回 |
| ITEM-01-009 | 部分实现 | 未登记 | 未登记 | 未登记 | 模拟分页、截断、旧游标。无真实文档 |
| ITEM-01-010 | 部分实现 | 未登记 | 未登记 | 未登记 | 显式目标拒绝即清除，语句失败时标记过期并由维护任务重试。共享写 POST 为 0 |
| ITEM-01-011 | 部分实现 | 未登记 | 未登记 | 未登记 | 本地回执与未知状态。无真实读回 |
| ITEM-01-012 | 部分实现 | 未登记 | 未登记 | 未登记 | 审计脱敏有本地用例。78 项证据缺失 |

二期九个 PRD 编号和 ITEM-02-001～010 保持未关联、未登记。

## 3. 验收执行

| 检查 | 结果 | 日期与范围 |
|---|---|---|
| 包内文件摘要 | 评估记录为 53 项一致 | 2026-12-18，评估方复测。本索引未重新计算 |
| 原自动化 | 45 项通过 | 见 `src/docs/validation.txt`。环境为 Python 3.12.16、PostgreSQL 16.2、模拟上游 |
| D0 行为观察 | 1 项执行完成 | 共享上传拒绝且 POST 为 0；清理后密文仍在；共享目录超时下的四条可用性结果。见缺陷单 |
| 正式 A | 78 项缺失 | gate FAIL，退出码 1 |
| D1 本地集成 | 54 通过，2 条依赖弃用警告 | Python 3.12.16、PostgreSQL 16.2、Linux、模拟上游。Ruff 通过 |
| D1 wheel | 安装与 MCP 冒烟通过 | 已安装包返回版本 0.2.0。SHA-256 `2f8cffb3c78faacd4f82ea3b738e43d1c05860e05fb153148abff6027ad3ffa8` |
| D1 部署 | Compose 静态检查通过 | Docker 实跑、真实 WeKnora 和三端联调未执行。正式验收未放行 |
| PH-01 D1 离线 | 本地回归通过 | 2026-12-19。配置检查、五条附件清理路径、H1 模拟停点、wheel 构建。测试库 `wk_gateway`。不是正式验收 |
| PH-01 配置与空间 Key 修订 | 离线验证通过 | 2026-12-19。双引号与无 registry 的 config-check、分阶段 instance-check、合成 space-ensure。未连接真实 WeKnora |
| PH-01 D2～D6 | 网关 MCP 与附件上传已通 | lab-1 / ph01-c1。本机 `127.0.0.1:8765` 健康检查、MCP 握手、列库、附件暂存和 `upload_document` 已通。未测 Octop/Hermes/Dify。不是正式验收 |
| PH-01 H1 只读 | lab-1 / ph01-c1 已放行 | 2026-12-19。配置 CONFIG_VALID。管理员身份通过。受控邮箱解析得到已核实空间 |
| PH-01 空间 Key 签发 | KEY_STORED | 2026-12-19。超级管理员 Admin JWT 签发。key_id=19，proof_ref=proof-10005。后按写入许可把能力更新为 retrieve/ingest/manage_kbs，未轮换密钥 |
| PH-01 建库与 DOCX 上传 | 解析完成，读回命中同一文档 | 2026-12-19。空间 10005 库「技术指南」已绑定 Embedding `qwen3-vl-embedding`。文档 `f0edcfdd-c2c1-44bd-a4c7-a6b93918eff5` 重解析后 completed。列表含该文档，检索命中同一 ID。清理责任人：王冬辉。不是正式验收 |
| 资源管理修订入库 | 文档已登记，评审未批准 | 2026-12-19。BP-WKG@2.2、SB-WKG@2.3、一期修订 v1.2、17 条路由子集。未改冻结基线 |
| PH-01 邮箱开通离线 | 合成用例通过 | 2026-12-19。`workspace-resolve` / `workspace-ensure-key`、分页、冲突、只读停点、复用与未知提交。18 项相关 pytest 通过。未连接真实 WeKnora。数据库 `connection.bind` 未测 |
| PH-01 网关 MCP | 接口、MCP、附件上传通过 | 2026-12-19。运行库 `wkg_runtime`。`/healthz` `/readyz` 通过。MCP initialize / tools/list 通过，可见 7 工具。`upload_document` 受理文档 `ec8d9129-0b3a-40c1-8e28-972b33ca8d01`，解析 completed，检索命中同一 ID。未测三端客户端 |

完成率不按源码文件数或 45/45 计算。分母仍是 12 个一期交付项各自的必需出口。
