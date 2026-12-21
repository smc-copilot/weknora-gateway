---
title: "WeKnora 网关交付索引"
document_type: DELIVERY_INDEX
product: WKG
delivery_index_id: DI-WKG
blueprint_ref: "BP-WKG@2.1.1"
stage_baseline_ref: "SB-WKG@2.2"
review_refs: ["BP-WKG@2.2", "SB-WKG@2.3", "WKG-PH01-Cursor-Correction-v1.2", "PRD-WKG-PH01-REL@2.0", "PRD-WKG-RM-01@1.0"]
version: "2.2"
status: "OPEN"
updated_at: "2026-12-21"
supersedes: "DI-WKG@2.1-r02"
owner: "网关交付负责人"
---

# WeKnora 网关｜交付索引 · V2.2

> 2026-12-20 · RC3 基于 80b0b00 调整目录、打包和本地调试入口。数据库 005、98 条判据不变。离线进度见[验证入口](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/VERIFICATION.md)。真实连接和正式放行仍待核准。以下保留历史台账。


**D0 v0.1.0 → D1 v0.2.0 本地集成验证**　｜　[蓝图修订](BP-WKG-v2.1.1.md) · [阶段基线](SB-WKG-v2.2.md) · 资源管理 [BP-WKG@2.2](BP-WKG-v2.2.md) / [SB-WKG@2.3](SB-WKG-v2.3.md)，计划准入已批准

本册替代 `docs/` 中的 `DI-WKG@2.1-r01`，也替代源码包内冻结的 `DI-WKG@2.1-r02`。r02 已把四份 PRD 的验收编号列全，但实现、联调和发布仍是未登记。本册补上源码判断，不把任何出口改成通过。

## 1. 当前候选

| 项 | 值 |
|---|---|
| 源码 | `src/`，`wkg` 0.2.0，整合 #1～#5 并补充拒绝上传清理失败重试、权限与版本验证。远端合并和标签待核实 |
| 远端提交 | 仓库 `smc-copilot/weknora-gateway`，分支 `master`，D0 SHA `546f770eedb3521044b7101b3ab12187c8248669`。证据来源是该提交的 Git 记录。D0 构建摘要未绑定 |
| 上游复用 | Dispatch `a898bcbd553c03f1db96652c59b531090c7180c7`，见 `third_party/Dispatch-source.sha256` |
| 记录中的自动化 | `docs/validation.txt`：45 通过，安装探测通过。D0 历史记录，D1 结果见第 3 节 |
| 正式验收 | 78 条定义均无 `result.json`。`scripts/gate.py` 应为 FAIL、退出码 1 |
| 发布 | 未签收。Release Gate 失败 |

PRD-WKG-01～04@1.0 仍是需求正文，路径 `prd/`。本卷与原四卷已登记 `APPROVED_FOR_PLAN`，`approval_ref: loudon`。资源管理 [BP-WKG@2.2](BP-WKG-v2.2.md)、[SB-WKG@2.3](SB-WKG-v2.3.md) 已登记 `APPROVED_FOR_PLAN`，`approval_ref: loudon`。[一期修订 v1.2](../../prd/WKG-PH01-Cursor-Correction-v1.2.md) 已登记 `APPROVED_FOR_PLAN`，`approval_ref: loudon`。[空间 Key 托管与新员工开通](../../prd/PRD-WKG-Workspace-Onboarding-v1.0.md) 已登记 `APPROVED_FOR_PLAN`，`approval_ref: loudon`。当前计划是 `docs/DEV-PLAN-PH01.md`。原计划准入为 `PRD-WKG-PH01-REL@2.0` 与历史清单 v2.0。RC2 的修订清单处于 CANDIDATE_REVIEW。D4 改为标准 MCP 客户端验收。计划准入不授权实调或发布。真实 WeKnora 仍停在 H1。

## 2. 第一阶段功能状态

| 交付项 | 实现 | 联调 | 验收 | 发布 | 证据或缺口 |
|---|---|---|---|---|---|
| ITEM-01-001 | 部分实现 | 未登记 | 未登记 | 未登记 | 001 → 002 迁移、失败回滚和隔离库备份恢复已测 |
| ITEM-01-002 | 部分实现 | 未登记 | 未登记 | 未登记 | 本地可登记 person 与 application。邮箱解析有合成用例。无企业身份源，真实 WeKnora 未查 |
| ITEM-01-003 | 部分实现 | 未登记 | 未登记 | 未登记 | 签发、确认后生效、轮换、撤销有本地用例 |
| ITEM-01-004 | 部分实现 | 未登记 | 未登记 | 未登记 | registry 与 DSN 权限已实测。合成路径可按邮箱签发或复用专用 Key。真实签发与生产托管仍开放 |
| ITEM-01-005 | 部分实现 | 未登记 | 未登记 | 未登记 | 交集与越界拒绝有本地用例。DEF-002 待裁决 |
| ITEM-01-006 | 部分实现 | 未登记 | 未登记 | 未登记 | 本地 JSON-RPC。标准 MCP 客户端验收未形成正式证据 |
| ITEM-01-007 | 部分实现 | 未登记 | 未登记 | 未登记 | 模拟自有与共享。lab-1 已列出直接共享库「FAE测试」，只读，写入拒绝。正式验收未登记 |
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
| 原自动化 | 45 项通过 | 见 `docs/validation.txt`。环境为 Python 3.12.16、PostgreSQL 16.2、模拟上游 |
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
| 资源管理修订入库 | 文档已登记 | 2026-12-19。BP-WKG@2.2、SB-WKG@2.3、一期修订 v1.2、17 条路由子集。未改冻结基线 |
| 蓝图与阶段基线计划准入 | 已批准，`approval_ref: loudon` | 2026-12-19。BP-WKG@2.2、SB-WKG@2.3 登记为 `APPROVED_FOR_PLAN`。计划准入不授权实调或发布 |
| 一期修订 v1.2 计划准入 | 已批准，`approval_ref: loudon` | 2026-12-19。WKG-PH01-Cursor-Correction-v1.2 登记为 `APPROVED_FOR_PLAN`。计划准入不授权实调、签发或知识写入 |
| RM-03 Fix1 资源管理与文件接入 | 增量实现，独立发布判定另列 | 2026-12-21。[接入与运维](RM03-Integration.md)、[回归用例](../../tests/test_rm03.py)和[模型边界测试](../../tests/test_model_boundary.py)涵盖员工开通、实例隔离、授权草稿、空间换钥、文件与告警。目标数据库 006。现场手工验证和本轮离线回归分别记录 |
| RM-02 员工读写开通 | 增量实现，离线验证 | 2026-12-21。[员工接口](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/API_CONTRACTS.md#rm02)及[合成员工回归](../../tests/test_employee.py)覆盖个人库办理、旧只读连接定向升级和同一业务 Key 上传、检索、读回。未连接真实实例，未做正式验收或发布 |
| PH-01 邮箱开通离线 | 合成用例通过 | 2026-12-19。`workspace-resolve` / `workspace-ensure-key`、分页、冲突、只读停点、复用与未知提交。18 项相关 pytest 通过。未连接真实 WeKnora。数据库 `connection.bind` 未测 |
| PH-01 网关 MCP | 接口、MCP、附件上传通过 | 2026-12-19。运行库 `wkg_runtime`。`/healthz` `/readyz` 通过。MCP initialize / tools/list 通过，可见 7 工具。`upload_document` 受理文档 `ec8d9129-0b3a-40c1-8e28-972b33ca8d01`，解析 completed，检索命中同一 ID。指定下游产品联调已取消 |
| PH-01 v2.0 计划准入 | 已批准，`approval_ref: loudon` | 2026-12-19。PRD 与验收清单登记为 `APPROVED_FOR_PLAN`。计划准入不授权实调、验收或发布 |
| PH-01 v2.0 离线修订 | 缺陷部分修复 | 2026-12-19。HEAD `3e43bb1`。模拟缺传输拒绝、复用核远端并重探测、签发占位。release_gate 读取 v2.0 清单后仍因 78+18 证据缺失失败。未新开真实 WeKnora，未切换生产 |
| PH-01 v2.0 实施计划 | 已按批准需求重写 | 2026-12-19。`docs/DEV-PLAN-PH01.md` 覆盖 REQ-REL-001～010。当前首项是探测后 `connection.bind`。计划不授权实调或发布 |
| PH-01 离线缺口与标准客户端 | 离线用例通过 | 2026-12-19。`workspace-ensure-key` 在 bind 许可下回读 `connections`。`verify_install` 只读显式 DSN。门禁校验冻结快照。`tests/test_mcp_protocol.py` 独立进程覆盖两协议版本和 5/7/8 工具集。37 项相关 pytest 通过。release_gate 仍因 78+18 证据缺失失败。已打通的真实 WeKnora 连通路径未复测。现场未跑场景等待新的 H1 |
| PH-01 H1 未跑场景 | lab-1 / ph01-c1 已放行并执行 | 2026-12-19。文本新增文档 `54bf0dc7-03b3-4eba-9f23-fcbbd191116e` 解析完成，检索和正文命中同一 ID。PDF 附件此前已同文档读回，本轮未重传。一次性只读 Key 撤销后旧会话 401，原运行 Key 仍可用。两名已注册用户解析到不同 user_id 与 tenant `10005`/`10000`。空间 `10000` 因远端已有未托管 Key 返回 `KEY_RECONCILIATION_REQUIRED`，未接管。空间 `10005` 原生与网关共享目录均为 0，无共享样本。`import_url` 不可见且返回 `URL_DISABLED`。未知目标写入 `TARGET_INVALID`。清理责任人：王冬辉。不是正式验收 |
| PH-01 共享只读 | 现场通过 | 2026-12-19。用户补共享样本后复测。空间 `10005` 原生共享目录 1 条：`FAE测试` / `e53a4b60-0704-4938-bf56-b787fea62827`，来源空间 `10006`，权限 viewer。网关 `scope=shared` 列出同一库，`writable=false`。列表 8 篇，检索命中共享来源，正文和状态可读。向该库 `write_knowledge` 与 `upload_document` 均 `TARGET_INVALID`。不是正式验收 |
| PH-01 双身份隔离 | 现场通过 | 2026-12-19。身份 A 可见 7 工具及自有+共享库。身份 B 只读、不可共享，可见 5 工具且 `scope=shared` 返回 `ACCESS_DENIED`。B 使用 A 的会话返回 404。不是正式验收 |
| PH-01 本机候选 wheel | 已构建，非正式候选 | 2026-12-19。`weknora_gateway-0.2.0-py3-none-any.whl` SHA-256 `e6b174a767967dd9cff669b62fc45340c90b41acffd67c3b4a5d7077c6568b1c`。工作树未提交，不能当作发布候选。Docker 不可用，镜像未测 |
| PH-01 离线回归 | 86 通过，2 跳过 | 2026-12-19。`test_workspace` `test_ph01` `test_mcp_protocol` `test_d1` `test_gateway`。release_gate 仍因 78+18 证据缺失失败 |
| PH-01 生产切换 | 未执行 | 候选 96 项未通过，且无生产发布批准。未切换生产服务 |
| PH-01 验收口径调整 | 已去掉镜像与双部署 | 2026-12-19。用户确认本机无 Docker，A-REL-009 改为只验 wheel 安装。镜像与 Compose 双部署不再作为本轮门禁 |
| PH-01 第二员工 | 未完成绑定 | 2026-12-19。`smc-copilot@smart-core.com` 解析到空间 `10000`。已签发 gateway key_id=20。该空间 API 身份模式为 `signed_token`，租户 Key 探测 401。HMAC 密钥未进入受控 registry，未绑定。未改空间身份模式 |
| PH-01 网页导入 | 保持关闭 | 2026-12-19。原生 URL 导入拒绝 loopback 与 link-local，但接受跳转 URL。抓取策略未完整证明，网关仍 `URL_DISABLED` |
| PH-01 离线增量 | 部分完成，非正式验收 | 2026-12-19。测试库改为只认显式 `WKG_TEST_*`；邮箱开通按批准范围签发、按远端 ID 对账、探测核业务成功。运行库 `wk_gateway` 未清库。同实例另建 `wk_gateway_ph01_test` 后，workspace/gateway/d1/ph01/mcp 共 98 通过、2 项 POSIX 跳过。release_gate 仍失败。未连接真实 WeKnora |
| PH-01 P0 修复 | 本地修复，非正式验收 | 2026-12-20。测试库同连接清理；办理进度以 PostgreSQL 为准；复用核到期/撤销/地址/能力；缺 proof 不确认绑定。隔离库 workspace 34 通过，gateway/d1/ph01/mcp 67 通过、2 项 POSIX 跳过。运行库仍 1 条连接。candidate 门禁失败。未连接真实 WeKnora |
| RM-01 计划准入 | 已批准，`approval_ref: loudon` | 2026-12-20。PRD-WKG-RM-01@1.0 登记为 `APPROVED_FOR_PLAN`。产品与架构负责人均以该引用核准。计划准入不授权实调、开户、签发、绑定或发布。P0-A 与 P0-B 仍待实现和现场证据 |
| RM-01 离线实现 | 离线用例通过，非正式验收 | 2026-12-20。共用 registry 解析、只读 `workspace-audit`、空间 Key `auth/me` 探测、候选隔离和 `workspaces/onboard` 已接通。隔离库 `tests/test_workspace_audit.py` `test_onboard.py` `test_workspace.py` `test_modules.py` `test_h1_offline.py` `test_rest_contract.py` `test_billing.py` `test_mcp_protocol.py` `test_gateway.py` `test_d1.py` `test_ph01.py` 共 215 通过、2 项 POSIX 跳过。联调、现场 C实、H1 后真实 WeKnora 仍停。未登记验收或发布 |
| RM-01 目标机本地核查 | LOCAL_MATCH，非正式验收 | 2026-12-20。`key-10005` 只读 audit 退出 0，`remote_checked=false`，业务链、binding、同一 registry 条目一致。模型未配置、计费路由缺失单列。核查前收紧了 `src/private` 文件 ACL。运行库连接版本未变。H1 后真实 WeKnora 只读与开通仍受阻：工作树未冻结候选摘要，无本轮新批准文件，无管理策略，无样本甲乙受控邮箱 |
| RM-01 增量修复 | 离线复测，未批准发布 | 2026-12-20。基线 ddb97ed。修正本地托管核查、开户互斥、签发回读、绑定确认与状态授权。参考[接入说明](RM01-Integration.md)与[回归用例](../../tests/test_rm01_corrections.py)。历史目标机结果不继承为本版结论。 |
| RM-01 按名称托管空间 Key | 现场绑定通过，非正式验收 | 2026-12-21。`WEKNORA_API_KEY_NAME=wkgateway`。空间 `10003` 保留不同名 Key `octop`，新签 `wkgateway`/`22` 并绑定 `conn-luxingchen`。`luxingchen` 与 `wangdonghui` 列库互不可见对方自有库。相关 workspace/onboard 用例通过。模型协议兼容覆盖仍未下发。 |

完成率不按源码文件数或 45/45 计算。分母仍是 12 个一期交付项各自的必需出口。
