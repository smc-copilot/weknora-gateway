# 文档怎么往下走

`docs/` 根目录只放当前要读的文件。被替换的全文放进 `archive/`。不要为同一次进度更新再复制一份带新版本号的文件。

## 现在读哪份

| 问题 | 文件 | 不要用它做的事 |
|---|---|---|
| 创建需求前 | [软件工程流程申诉.md](软件工程流程申诉.md) | 不另建测试库名，不把环境缺口写成需求 |
| 产品做什么、谁不能做 | [BP-WKG-v2.2.md](BP-WKG-v2.2.md) 的资源管理修订，`REVIEW` | 不要把评审稿写成已批准。已批准历史正文是 [BP-WKG-v2.1.md](BP-WKG-v2.1.md) |
| 已经选定的技术 | [BP-WKG-v2.1.1.md](BP-WKG-v2.1.1.md) | 不要再写 2.1.2 来补一句决策 |
| 两期怎么分、出口编号 | [SB-WKG-v2.1.md](SB-WKG-v2.1.md) 第 3、6、7 章 | 不要用它判断代码做到哪 |
| 源码现状和 D0～D6 | [SB-WKG-v2.2.md](SB-WKG-v2.2.md)；开通口径看 [SB-WKG-v2.3.md](SB-WKG-v2.3.md)，`REVIEW` | 不要把出口表再抄一遍 |
| 实现、测试、验收、发布 | [DI-WKG-v2.2.md](DI-WKG-v2.2.md) | 这是唯一进度文件 |
| 代码在哪个模块 | [CODE-BASELINE-v0.1.0.md](CODE-BASELINE-v0.1.0.md) | 模块搬家时改这一份 |
| 需求还差什么 | [GAP-WKG-v0.1.0.md](GAP-WKG-v0.1.0.md) | 差额变化时改这一份 |
| 已知缺陷 | [DEFECT-WKG-v0.1.0.md](DEFECT-WKG-v0.1.0.md) | 修复后改状态，不另开缺陷册 |
| 一期上线与交接 | [PRD-WKG-PH01-Release-Handover-v1.0.md](../prd/PRD-WKG-PH01-Release-Handover-v1.0.md) | 不替代原四卷的工具行为和 78 条验收 |
| 邮箱解析与空间 Key 初始化 | [WKG-PH01-Cursor-Correction-v1.2.md](../prd/WKG-PH01-Cursor-Correction-v1.2.md)，`REVIEW` | 不授权真实签发或知识写入 |
| 资源管理相关上游路由 | [WeKnora-RM-routes-v1.1.json](contracts/WeKnora-RM-routes-v1.1.json) | 不把静态矩阵当成现场已核验 |
| 这一轮写什么代码 | [DEV-PLAN-PH01.md](DEV-PLAN-PH01.md) | 不把计划准入写成验收或发布通过 |

需求正文仍以 `prd/PRD-WKG-01`～`04` 为准。资源管理冲突条款以评审稿 [WKG-PH01-Cursor-Correction-v1.2.md](../prd/WKG-PH01-Cursor-Correction-v1.2.md) 覆盖。PH-01 上线与交接看 [PRD-WKG-PH01-Release-Handover-v1.0.md](../prd/PRD-WKG-PH01-Release-Handover-v1.0.md)。`src/docs/baseline/` 是打进源码包的冻结副本，不随这里的进度改。

## 每次迭代改什么

| 发生的事 | 改哪里 | 禁止 |
|---|---|---|
| 功能做完、测试跑过、证据补上、缺陷关闭 | 只改 `DI-WKG-v2.2.md` 的对应行，并改 `GAP`、`DEFECT` 的状态 | 不新建 `DI-WKG-v2.3.md` |
| 这一轮的计划做完 | 把 `DEV-PLAN-D1.md` 移到 `archive/`，新写 `DEV-PLAN-D2.md` | 不保留两份都像“当前计划”的文件 |
| 技术选择变了，能力边界没变 | 把变化写进 `BP-WKG-v2.1.1.md` 的决策表 | 不新增 `BP-WKG-v2.1.2.md` |
| 能力、角色、禁止事项或两阶段路线变了 | 先写可单独阅读的修订稿。批准冻结时，把旧文件移入 `archive/`，新文件必须单独读得懂 | 未批准前把评审稿标成 `APPROVED_FOR_PLAN` |
| 里程碑划分变了 | 改当前阶段基线。出口编号仍查 `SB-WKG-v2.1.md`。资源管理开通口径的评审稿是 `SB-WKG-v2.3.md` | 不把 V2.1 的出口表再抄进新文件 |
| 需求语义变了 | 改对应 PRD。批准冻结后才升 PRD 版本 | 不因为代码还没做就改验收标准 |

版本号写在文件头里。文件名里的版本只在整份被冻结并移走时才增加。

## 下一轮具体就是

按 [DEV-PLAN-PH01.md](DEV-PLAN-PH01.md) 推进。资源管理按 [BP-WKG@2.2](BP-WKG-v2.2.md)、[SB-WKG@2.3](SB-WKG-v2.3.md) 和 [一期修订 v1.2](../prd/WKG-PH01-Cursor-Correction-v1.2.md) 评审，当前均为 `REVIEW`。离线邮箱解析已有合成用例。真实 WeKnora 停在 H1。计划准入不授权实调，也不等于验收或发布。
