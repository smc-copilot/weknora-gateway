---
title: "WeKnora 网关开发阶段基线"
document_type: PRODUCT_STAGE_BASELINE
product: "WKG"
stage_baseline_id: "SB-WKG"
blueprint_ref: "BP-WKG@2.1.1"
version: "2.2"
status: APPROVED_FOR_PLAN
owner: "网关交付负责人"
created_at: "2026-12-18"
updated_at: "2026-12-19"
supersedes: "SB-WKG@2.1"
related_docs: ["BP-WKG@2.1", "BP-WKG@2.1.1", "DI-WKG@2.2", "src/ v0.1.0"]
approval_ref: loudon
---

# WeKnora 网关｜开发阶段基线 V2.2

**在 v0.1.0 上增量开发**　｜　`SB-WKG@2.2`　｜　计划准入已批准

P1-02、P1-04 与 D1～D2 的资源管理修订见 [SB-WKG@2.3](SB-WKG-v2.3.md)，`REVIEW`，未批准。本文保留源码现状与 D0～D6 编号。

[V2.1](SB-WKG-v2.1.md) 定下的两期目标、12+10 个交付项和出口编号继续有效。本文替换其中“仓库未绑定、实现待核查”的工程事实，并加入第一阶段内部里程碑 D0～D6。

> 第一阶段仍然是：三个应用用网关业务 Key 完成授权范围内的读写，撤权后旧引用失效。第二阶段仍然是：Portal 等系统用独立管理凭证运营这些访问权。

## 1. 现在的工程事实

| 对象 | 位置与版本 | 可以证明 | 不能证明 |
|---|---|---|---|
| 网关源码 | `src/`，`wkg` 0.1.0 | 独立 MCP 服务、PostgreSQL 结构、八工具契约、本地模拟上游测试 | 正式验收、生产部署、三端实调 |
| 冻结输入 | `src/docs/baseline/` | 打包时的蓝图、阶段基线、交付索引 r02 和四份 PRD | 它不替代本文和 `docs/DI-WKG-v2.2.md` |
| 复用 | `src/docs/REUSE.md`，`src/third_party/` | Dispatch 固定提交的移植范围和 MIT 许可 | 上游仓库其余文件不在本包内 |
| 本地测试记录 | `src/docs/validation.txt` | 记录中的 45 项通过、安装探测通过、78 项证据缺失导致门禁失败 | 本机未再跑通这 45 项。通过数不是完成率 |
| 正式证据 | `scripts/gate.py` | 缺 78 个 `result.json` 时必须退出 1 | 不能据此关闭任一 EXIT |

后续开发改 `src/wkg/` 及其测试。已有模块先复用。行为不符合 PRD 时记缺陷。新的产品行为才改蓝图。不要另起一个网关。

## 2. 第一阶段功能盘点

判断来自源码和已有自动化测试，不是业务验收。实现栏使用“部分实现”，因为没有一项具备正式证据。

| 交付项 | 功能 | 源码判断 | 主要位置 | 下一步 |
|---|---|---|---|---|
| ITEM-01-001 / P1-01 | 数据库与迁移 | 部分实现。只有 001.sql | `wkg/001.sql`、`wkg/core.py` | D1 顺序升级与恢复 |
| ITEM-01-002 / P1-02 | 个人与应用身份 | 核心路径已有 | `wkg/admin.py` subjects | D2 核对真实身份源 |
| ITEM-01-003 / P1-03 | 业务 Key | 核心路径已有 | `wkg/admin.py`、`wkg/auth.py` | D1 交付与保管，D5 生命周期证据 |
| ITEM-01-004 / P1-04 | 空间凭证托管 | 部分实现。明文配置文件 | `wkg/native.py` registry | D1 文件权限与主密钥 |
| ITEM-01-005 / P1-05 | 授权与范围 | 核心路径已有 | `wkg/auth.py`、`wkg/native.py` catalog | D2 真实权限；DEF-002 待裁决 |
| ITEM-01-006 / P1-06 | MCP 接入 | 核心路径已有 | `wkg/server.py`、`wkg/tools.py` | D4 三端握手 |
| ITEM-01-007 / P1-07 | 自有与共享目录 | 部分实现 | `wkg/native.py` catalog | D2 真实共享样本 |
| ITEM-01-008 / P1-08 | 多库检索 | 核心路径已有 | `wkg/read.py` search | D2 真实召回 |
| ITEM-01-009 / P1-09 | 列表与正文 | 部分实现 | `wkg/read.py` | D2 分页与父库 |
| ITEM-01-010 / P1-10 | 三种新增 | 部分实现 | `wkg/write.py`、`wkg/files.py` | D1 清理缺陷；D3 附件与网页 |
| ITEM-01-011 / P1-11 | 回执与读回 | 部分实现 | `wkg/write.py` receipts | D3 未知提交与真实读回 |
| ITEM-01-012 / P1-12 | 审计与交接 | 部分实现 | `wkg/core.py`、`wkg/ops.py`、`scripts/gate.py` | D5 证据与恢复 |

PH-02 的 ITEM-02-001～010 仍无管理 HTTP API，保持未开始。

## 3. 第一阶段里程碑

两期边界不变。版本号是建议，尚未冻结。

| 里程碑 | 建议版本 | 目标 | PRD |
|---|---|---|---|
| D0 | v0.1.0 | 已有独立工程。当前起点 | 01～04 |
| D1 | v0.2.0 | 修正已确认缺陷，补凭证文件保护、顺序迁移和部署核对 | 01、03、04 |
| D2 | v0.3.0 | 接通真实 WeKnora，核对自有与直接共享的发现、检索和阅读 | 01、02 |
| D3 | v0.4.0 | 文本、附件、网页新增和同一文档读回 | 03 |
| D4 | v0.5.0 | Octop、Hermes、Dify 各自实调 | 02～04 |
| D5 | v1.0.0-rc.1 | 权限、审计、恢复、故障和 78 条证据 | 01～04 |
| D6 | v1.0.0 | 第一阶段上线与 HO-001 交接 | 01～04 |

D2 与 D3 都依赖 D1。D4 依赖 D2 和 D3。第二阶段可以先评审接口，交付仍等 HO-001。

## 4. 继承的验收

V2.1 第 6 章的 EXIT-01-001～018、EXIT-02-001～011 和 T/M 短号继续使用。正式结论只来自 [DI-WKG@2.2](DI-WKG-v2.2.md)。本地 45 项测试可以回归，不能关闭出口。

差异与缺陷：[GAP-WKG-v0.1.0](GAP-WKG-v0.1.0.md)、[DEFECT-WKG-v0.1.0](DEFECT-WKG-v0.1.0.md)。当前实施计划：[DEV-PLAN-PH01](DEV-PLAN-PH01.md)。
