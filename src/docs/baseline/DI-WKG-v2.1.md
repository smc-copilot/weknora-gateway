---
title: "WeKnora 网关开发阶段基线附册 · 交付索引"
document_type: DELIVERY_INDEX
product: WKG
delivery_index_id: DI-WKG
blueprint_ref: "BP-WKG@2.1"
stage_baseline_ref: "SB-WKG@2.1"
version: "2.1-r02"
status: "OPEN"
updated_at: "2026-12-18"
supersedes: "DI-WKG@2.1-r01"
owner: "网关交付负责人"
---

# WeKnora 网关｜交付索引 · V2.1-r02

**开发阶段基线执行附册**　｜　[产品蓝图](BP-WKG-v2.1.md) · [开发阶段基线](SB-WKG-v2.1.md)

> **每天更新本册即可。** 先查功能是否已有主责和实现，再登记版本、测试与上线证据。执行进度不改动获批范围。交付负责人维护当前有效修订号，按候选构建和发布批次归档快照。

## 1. 阶段总览与使用规则

**本次修订　2026-12-18**　一期 12 项功能已关联四份独立 PRD V1.0 评审稿，共 26 条需求、78 条必需验收定义。T01～T16 全部有对应验收，T17、T18 单列为建议出口。每份 PRD 均为 REVIEW，未批准计划，未登记实现、执行、签收或生产放行。本修订仅更新需求与验证设计，不能作为功能已完成的依据。

| 需求文件 | 功能项 | 需求数 | 验收定义数 | 计划准入 | 目标构建及实测 |
|---|---|---|---|---|---|
| [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | P1-01、P1-02、P1-03、P1-04、P1-05 | 7 | 21 | 未批准 | 未绑定，无运行结果 |
| [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | P1-06、P1-07、P1-08、P1-09 | 6 | 18 | 未批准 | 未绑定，无运行结果 |
| [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | P1-10、P1-11 | 7 | 21 | 未批准 | 未绑定，无运行结果 |
| [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | P1-12 | 6 | 18 | 未批准 | 未绑定，无运行结果 |

**统计口径**　同一 A 可同时证明不同阶段出口。按 PRD@版本和 A 去重得到 78 条定义，每条含适用消费者和子样本，实际运行次数另计。04 的组合验证允许引用同一候选的底层证据，不重复计算各端实际新增量。PH-02 的五个编号仍保留为预分配。

| 阶段 | 目标 | 主责 PRD 范围 | 当前候选与环境 | 当前阻碍及下一步 | 确认责任 |
|---|---|---|---|---|---|
| PH-01 | 三端真实读写与受限验证 | PRD-WKG-01～04 | 未绑定 | IN-001～007、010。四卷进入评审。补齐仓库、现行凭证、目标端版本和受控通道证据 | 网关交付负责人 |
| PH-02 | 管理 API 与 Portal 发放、变更、回收 | PRD-WKG-05～09 | 未绑定 | IN-008、009。可先比对存量 Portal 资源入口，正式集成需首期交接 | 资源与 Portal 负责人 |

| 想确认的问题 | 直接查阅 | 必要动作 |
|---|---|---|
| 是否重复开发 | 第 3 节搜能力、标题、MCP 工具名或管理路径，回查第 2 节 | 确定现有版本、真实差异和主责后，登记第 8 节 |
| 是否可以出开发计划 | 第 2 节 PRD@版本及批准索引 | 按 SB 7.4 核原模板准入，不能拿分配号代替 |
| 做完多少、还有什么缺口 | 第 3 节逐项看实现、联调、验收和发布 | 只按相同候选与环境统计。分母按 ITEM 去重，不按方法数折算完成率 |
| 能否验收、上线 | 第 4～7 节核正式 A、运行、发布门禁、实际发布及交接 | 需有真实编号、结果、原始证据与签收。阶段和发布分别判定 |

**记录规则**　初次绑定时锁定原文件、仓库、SHA 和环境。对已有 PRD 优先登记真实 ID，预分配号保留作别名。换候选或 PRD 版本时，先封存上一版，再增加新修订并记录 `supersedes`。表内“未登记”只代表未找到可供本次结算的记录。敏感材料只填受控位置与摘要。原有离线查阅页可通过“载入交付索引”读取本修订的 PRD 和功能状态，权威进度保留在本册。

## 2. PRD 登记及计划准入

| 预分配编号 | 主题 | 阶段与负责角色 | 消费方 | 真实 PRD@版本及链接 | PRD 状态 | 批准与计划依据 | 仓库、构建、提交或 PR |
|---|---|---|---|---|---|---|---|
| PRD-WKG-01 | 业务主体、凭证与资源授权 | PH-01 网关身份负责人 | 受控运维命令 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | REVIEW | 无批准，见该卷 28.1 | 未绑定，不推定已实现 |
| PRD-WKG-02 | 三端连接、发现与知识阅读 | PH-01 检索负责人 | 三端个人与应用连接 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | REVIEW | 无批准，见该卷 28.1 | 未绑定，不推定已实现 |
| PRD-WKG-03 | 三种新增与状态核对 | PH-01 写入负责人 | 三端明确保存任务 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | REVIEW | 无批准，见该卷 28.1 | 未绑定，不推定已实现 |
| PRD-WKG-04 | 审计恢复与三端交付 | PH-01 验收负责人 | 三端、值班运维 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | REVIEW | 无批准，见该卷 28.1 | 未绑定，不推定已实现 |
| PRD-WKG-05 | 管理身份、主体与业务 Key API | PH-02 管理鉴权负责人 | 受信管理客户端 | 未关联 | 未登记 | 未登记 | 未绑定 |
| PRD-WKG-06 | 实例、空间连接与凭证轮换 | PH-02 资源负责人 | 资源运维客户端 | 未关联 | 未登记 | 未登记 | 未绑定 |
| PRD-WKG-07 | 授权预览、发布与撤销 | PH-02 授权负责人 | 授权管理员 | 未关联 | 未登记 | 未登记 | 未绑定 |
| PRD-WKG-08 | 用量、健康与审计查询 | PH-02 运营负责人 | 受限审计客户端 | 未关联 | 未登记 | 未登记 | 未绑定 |
| PRD-WKG-09 | Portal 接入及跨版本验证 | PH-02 Portal 负责人 | NocoBase Portal 与三端 | 未关联 | 未登记 | 未登记 | 未绑定 |

一期固定评审稿的 SHA-256 见第 9 节。PRD 版本登记格式为 `真实 PRD ID@版本 + 文件或仓库固定链接`。审批记录对应固定版本，实施字段记录 `repository / branch / SHA / plan / PR`。PRD 状态沿用原模板，未绑定时不预设 DRAFT。每次评审保留结论、审批人、时间与依据。

## 3. 功能状态与查重

### 3.1 功能登记簿

| 交付项 | 功能与旧号 | 能力 | 主责分配号 | 实现 | 联调 | 验收 | 发布 | 关联出口 | 版本、证据或缺口 | 负责角色 |
|---|---|---|---|---|---|---|---|---|---|---|
| ITEM-01-001 | P1-01 网关数据库与迁移 | CAP-016 | PRD-WKG-01 | 待核查 | 未登记 | 未登记 | 未登记 | T11、T16、T17 | 需求 V1.0 评审中。SCOPE-001 → REQ-IAM-001。未绑定实现或运行证据 | 网关身份负责人 |
| ITEM-01-002 | P1-02 个人与应用身份 | CAP-001 | PRD-WKG-01 | 待核查 | 未登记 | 未登记 | 未登记 | T11、T12、T15 | 需求 V1.0 评审中。SCOPE-002 → REQ-IAM-002、REQ-IAM-006。未绑定实现或运行证据 | 网关身份负责人 |
| ITEM-01-003 | P1-03 业务 Key 签发与校验 | CAP-002 | PRD-WKG-01 | 待核查 | 未登记 | 未登记 | 未登记 | T01、T11、T12 | 需求 V1.0 评审中。SCOPE-003 → REQ-IAM-003。未绑定实现或运行证据 | 网关身份负责人 |
| ITEM-01-004 | P1-04 空间凭证托管与映射 | CAP-003 | PRD-WKG-01 | 待核查 | 未登记 | 未登记 | 未登记 | T02、T11、T13 | 需求 V1.0 评审中。SCOPE-004 → REQ-IAM-004、REQ-IAM-006。未绑定实现或运行证据 | 网关身份负责人 |
| ITEM-01-005 | P1-05 授权与范围决策 | CAP-004 | PRD-WKG-01 | 待核查 | 未登记 | 未登记 | 未登记 | T03、T04、T07、T08、T12 | 需求 V1.0 评审中。SCOPE-005 → REQ-IAM-005、REQ-IAM-006、REQ-IAM-007。未绑定实现或运行证据 | 网关身份负责人 |
| ITEM-01-006 | P1-06 MCP 接入 | CAP-005 | PRD-WKG-02 | 待核查 | 未登记 | 未登记 | 未登记 | T01、T02、T03、T13、T17、T18 | 需求 V1.0 评审中。SCOPE-006 → REQ-READ-001、REQ-READ-002。未绑定实现或运行证据 | 检索负责人 |
| ITEM-01-007 | P1-07 自有与共享目录 | CAP-006 | PRD-WKG-02 | 待核查 | 未登记 | 未登记 | 未登记 | T03、T04、T05、T06、T18 | 需求 V1.0 评审中。SCOPE-007 → REQ-READ-003。未绑定实现或运行证据 | 检索负责人 |
| ITEM-01-008 | P1-08 多库统一检索 | CAP-007 | PRD-WKG-02 | 待核查 | 未登记 | 未登记 | 未登记 | T02、T03、T04、T05、T18 | 需求 V1.0 评审中。SCOPE-008 → REQ-READ-004。未绑定实现或运行证据 | 检索负责人 |
| ITEM-01-009 | P1-09 文档列表与正文 | CAP-008 | PRD-WKG-02 | 待核查 | 未登记 | 未登记 | 未登记 | T03、T04、T06、T07、T12、T18 | 需求 V1.0 评审中。SCOPE-009 → REQ-READ-005、REQ-READ-006。未绑定实现或运行证据 | 检索负责人 |
| ITEM-01-010 | P1-10 文本、附件、网页新增 | CAP-009 | PRD-WKG-03 | 待核查 | 未登记 | 未登记 | 未登记 | T08、T09、T10、T14、T18 | 需求 V1.0 评审中。SCOPE-010 → REQ-WRITE-001、REQ-WRITE-002、REQ-WRITE-003、REQ-WRITE-004、REQ-WRITE-005。未绑定实现或运行证据 | 写入负责人 |
| ITEM-01-011 | P1-11 状态、回执与复核 | CAP-010 | PRD-WKG-03 | 待核查 | 未登记 | 未登记 | 未登记 | T07、T09、T10、T18 | 需求 V1.0 评审中。SCOPE-011 → REQ-WRITE-006、REQ-WRITE-007。未绑定实现或运行证据 | 写入负责人 |
| ITEM-01-012 | P1-12 基础审计与三端验收 | CAP-011、CAP-016 | PRD-WKG-04 | 待核查 | 未登记 | 未登记 | 未登记 | T01、T15、T16、T17、T18 | 需求 V1.0 评审中。SCOPE-012 → REQ-OPS-001、REQ-OPS-002、REQ-OPS-003、REQ-OPS-004、REQ-OPS-005、REQ-OPS-006。未绑定实现或运行证据 | 验收负责人 |
| ITEM-02-001 | P2-01 平台资源 Key 管理 | CAP-012 | PRD-WKG-05 | 待核查 | 未登记 | 未登记 | 未登记 | M01、M02、M11 | 待绑定存量实现与交付证据 | 管理鉴权负责人 |
| ITEM-02-002 | P2-02 用户管理 API | CAP-001 | PRD-WKG-05 | 待核查 | 未登记 | 未登记 | 未登记 | M02、M03、M10 | 待绑定存量实现与交付证据 | 管理鉴权负责人 |
| ITEM-02-003 | P2-03 业务 Key 生命周期 | CAP-002 | PRD-WKG-05 | 待核查 | 未登记 | 未登记 | 未登记 | M02、M04、M10 | 待绑定存量实现与交付证据 | 管理鉴权负责人 |
| ITEM-02-004 | P2-04 WeKnora 实例管理 | CAP-003、CAP-013 | PRD-WKG-06 | 待核查 | 未登记 | 未登记 | 未登记 | M05、M11 | 待绑定存量实现与交付证据 | 资源负责人 |
| ITEM-02-005 | P2-05 空间连接管理 | CAP-003、CAP-013 | PRD-WKG-06 | 待核查 | 未登记 | 未登记 | 未登记 | M05、M06、M08、M10 | 待绑定存量实现与交付证据 | 资源负责人 |
| ITEM-02-006 | P2-06 资源授权管理 | CAP-004、CAP-014 | PRD-WKG-07 | 待核查 | 未登记 | 未登记 | 未登记 | M02、M07、M08、M10、M11 | 待绑定存量实现与交付证据 | 授权负责人 |
| ITEM-02-007 | P2-07 库范围与有效权限 | CAP-004、CAP-006、CAP-014 | PRD-WKG-07 | 待核查 | 未登记 | 未登记 | 未登记 | M06、M07、M08、M10 | 待绑定存量实现与交付证据 | 授权负责人 |
| ITEM-02-008 | P2-08 上游凭证轮换 | CAP-003、CAP-013、CAP-016 | PRD-WKG-06 | 待核查 | 未登记 | 未登记 | 未登记 | M05、M08、M11 | 待绑定存量实现与交付证据 | 资源负责人 |
| ITEM-02-009 | P2-09 用量、健康与审计 | CAP-011 | PRD-WKG-08 | 待核查 | 未登记 | 未登记 | 未登记 | M02、M09 | 待绑定存量实现与交付证据 | 运营负责人 |
| ITEM-02-010 | P2-10 NocoBase Portal 接入 | CAP-015、CAP-016 | PRD-WKG-09 | 待核查 | 未登记 | 未登记 | 未登记 | M09、M10、M11 | 待绑定存量实现与交付证据 | Portal 负责人 |

**只更新发生变化的列。** 实现待核查时，先登记查到的源码、分支、构建和适用范围。若部分工具已可用，按 3.2 的入口分别登记差异，整项保留“部分实现”。集成成功不自动修改业务验收，发布版本以真实部署记录为准。

| 进度维度 | 允许记录与判断 | 更新所需资料 | 维护人 |
|---|---|---|---|
| 存量与实现 | 待核查、确认缺失、待开发、开发中、部分实现、已实现、阻塞、待修复 | 存量比对、仓库路径、提交与构建。确认缺失须说明检查范围 | 研发 |
| 接入与联调 | 未登记、待联调、联调中、通过、失败、阻塞 | 对端版本、执行时间、请求号、结果和缺口 | 双方接入岗 |
| 业务验收进度 | 未登记、待验收、验收中、已通过、未通过、受阻 | 按本项全部必需出口的验收明细汇总，绑定消费方 | 测试和业务 |
| 实际发布 | 未登记、待发布、灰度中、已上线、已回退、已下线 | 发布单、版本、环境、范围、时间、冒烟和回退状态 | 发布与运营 |
| 复用决策 | 待比对、直接复用、配置接入、修复、差量开发、新建、范围外 | 原有行为、目标差异、决定和负责人。填在第 8 节 | 产品与技术负责人 |

### 3.2 按具体入口反查

下列 8 个工具与 31 个管理方法属于蓝图候选契约。查到的主责对应首次提供该接口的交付项。除下表单独登记的差异外，沿用第 3.1 节对应功能状态。三端握手另查 P1-06，回执与状态另查 P1-11。独立平台资源 Key 生命周期由 P2-01 的受控运维入口管理。P2-10 负责消费管理契约。

| 工具或相对管理路径 | 用途 | 主责功能 | 拟议 PRD | 关联出口 | 差异、构建与证据 |
|---|---|---|---|---|---|
| `list_knowledge_bases` | 自有与共享目录 | ITEM-01-007 | PRD-WKG-02 | T03、T04、T05、T06、T18 | 无独立记录 |
| `search_knowledge` | 多库检索 | ITEM-01-008 | PRD-WKG-02 | T02、T03、T04、T05、T18 | 无独立记录 |
| `list_documents` | 文档列表 | ITEM-01-009 | PRD-WKG-02 | T03、T04、T06、T07、T12、T18 | 无独立记录 |
| `read_document` | 正文阅读 | ITEM-01-009 | PRD-WKG-02 | T03、T04、T06、T07、T12、T18 | 无独立记录 |
| `get_document_status` | 处理状态 | ITEM-01-011 | PRD-WKG-03 | T07、T09、T10、T18 | 无独立记录 |
| `write_knowledge` | 文本新增 | ITEM-01-010 | PRD-WKG-03 | T08、T09、T10、T14、T18 | 无独立记录 |
| `upload_document` | 受控附件 | ITEM-01-010 | PRD-WKG-03 | T08、T09、T10、T14、T18 | 无独立记录 |
| `import_url` | 网页导入 | ITEM-01-010 | PRD-WKG-03 | T08、T09、T10、T14、T18 | 无独立记录 |
| `POST /users` | 用户与应用主体 | ITEM-02-002 | PRD-WKG-05 | M02、M03、M10 | 无独立记录 |
| `GET /users` | 用户与应用主体 | ITEM-02-002 | PRD-WKG-05 | M02、M03、M10 | 无独立记录 |
| `GET /users/{id}` | 用户与应用主体 | ITEM-02-002 | PRD-WKG-05 | M02、M03、M10 | 无独立记录 |
| `PATCH /users/{id}` | 用户与应用主体 | ITEM-02-002 | PRD-WKG-05 | M02、M03、M10 | 无独立记录 |
| `POST /users/{id}/disable` | 启停 | ITEM-02-002 | PRD-WKG-05 | M02、M03、M10 | 无独立记录 |
| `POST /users/{id}/enable` | 启停 | ITEM-02-002 | PRD-WKG-05 | M02、M03、M10 | 无独立记录 |
| `POST /users/{id}/api-keys` | 业务凭证 | ITEM-02-003 | PRD-WKG-05 | M02、M04、M10 | 无独立记录 |
| `GET /users/{id}/api-keys` | 业务凭证 | ITEM-02-003 | PRD-WKG-05 | M02、M04、M10 | 无独立记录 |
| `POST /api-keys/{id}/rotate` | 轮换与撤销 | ITEM-02-003 | PRD-WKG-05 | M02、M04、M10 | 无独立记录 |
| `POST /api-keys/{id}/revoke` | 轮换与撤销 | ITEM-02-003 | PRD-WKG-05 | M02、M04、M10 | 无独立记录 |
| `POST /instances` | 服务实例 | ITEM-02-004 | PRD-WKG-06 | M05、M11 | 无独立记录 |
| `GET /instances` | 服务实例 | ITEM-02-004 | PRD-WKG-06 | M05、M11 | 无独立记录 |
| `PATCH /instances/{id}` | 服务实例 | ITEM-02-004 | PRD-WKG-06 | M05、M11 | 无独立记录 |
| `POST /connections` | 空间连接 | ITEM-02-005 | PRD-WKG-06 | M05、M06、M08、M10 | 无独立记录 |
| `GET /connections` | 空间连接 | ITEM-02-005 | PRD-WKG-06 | M05、M06、M08、M10 | 无独立记录 |
| `POST /connections/{id}/test` | 空间连接 | ITEM-02-005 | PRD-WKG-06 | M05、M06、M08、M10 | 无独立记录 |
| `GET /connections/{id}/knowledge-bases` | 目录与上游凭证 | ITEM-02-005 | PRD-WKG-06 | M05、M06、M08、M10 | 无独立记录 |
| `PUT /connections/{id}/credential` | 目录与上游凭证 | ITEM-02-008 | PRD-WKG-06 | M05、M08、M11 | 无独立记录 |
| `POST /connections/{id}/disable` | 目录与上游凭证 | ITEM-02-005 | PRD-WKG-06 | M05、M06、M08、M10 | 无独立记录 |
| `POST /grants` | 授权草稿 | ITEM-02-006 | PRD-WKG-07 | M02、M07、M08、M10、M11 | 无独立记录 |
| `GET /users/{id}/grants` | 授权草稿 | ITEM-02-006 | PRD-WKG-07 | M02、M07、M08、M10、M11 | 无独立记录 |
| `PATCH /grants/{id}` | 授权草稿 | ITEM-02-006 | PRD-WKG-07 | M02、M07、M08、M10、M11 | 无独立记录 |
| `POST /grants/{id}/validate` | 校验与发布 | ITEM-02-006 | PRD-WKG-07 | M02、M07、M08、M10、M11 | 无独立记录 |
| `POST /grants/{id}/publish` | 校验与发布 | ITEM-02-006 | PRD-WKG-07 | M02、M07、M08、M10、M11 | 无独立记录 |
| `POST /grants/{id}/revoke` | 校验与发布 | ITEM-02-006 | PRD-WKG-07 | M02、M07、M08、M10、M11 | 无独立记录 |
| `GET /grants/{id}/effective-permissions` | 权限预览 | ITEM-02-007 | PRD-WKG-07 | M06、M07、M08、M10 | 无独立记录 |
| `GET /audit/access-logs` | 运营与审计 | ITEM-02-009 | PRD-WKG-08 | M02、M09 | 无独立记录 |
| `GET /audit/management-logs` | 运营与审计 | ITEM-02-009 | PRD-WKG-08 | M02、M09 | 无独立记录 |
| `GET /usage/users` | 运营与审计 | ITEM-02-009 | PRD-WKG-08 | M02、M09 | 无独立记录 |
| `GET /usage/applications` | 运营与审计 | ITEM-02-009 | PRD-WKG-08 | M02、M09 | 无独立记录 |
| `GET /health/connections` | 运营与审计 | ITEM-02-009 | PRD-WKG-08 | M02、M09 | 无独立记录 |

### 3.3 分端覆盖

每个格填写“结果与执行号”。表中保存入口的实际使用证据，具体运行细节见第 5 节。同一应用的个人、共享、受限、可写身份分行留证。只有受限样例时只能确认相应的拒绝或只读路径。

| 客户端与身份 | T01 握手 | T03、T06 共享与正文 | T08、T09 三类新增及拒绝 | T07、T12 旧引用与撤权 | 入口版本、附件方式、执行号 |
|---|---|---|---|---|---|
| Octop · 独立读写 | 未登记 | 未登记 | 未登记 | 未登记 | 待绑定 |
| Octop · 受限只读 | 未登记 | 未登记 | 仅验拒绝，未登记 | 未登记 | 待绑定 |
| Hermes Agent · 独立读写 | 未登记 | 未登记 | 未登记 | 未登记 | 待绑定 |
| Hermes Agent · 受限只读 | 未登记 | 未登记 | 仅验拒绝，未登记 | 未登记 | 待绑定 |
| Dify · 独立读写 | 未登记 | 未登记 | 未登记 | 未登记 | 待绑定 |
| Dify · 受限只读 | 未登记 | 未登记 | 仅验拒绝，未登记 | 未登记 | 待绑定 |

| 入口与受限环境 | 对应验收 ID | 执行状态 |
|---|---|---|
| Octop、Hermes Agent、Dify 的独立身份，各端分别测 | A-READ-001、A-READ-007、A-READ-013、A-READ-016、A-OPS-016 | 未登记，端版本单列 |
| 三端的独立读写授权，三类各一次 | A-WRITE-004、A-WRITE-007、A-WRITE-010、A-WRITE-019、A-OPS-016 | 未登记，9 个正向组合逐格验 |
| 共享只读与个人范围隔离 | A-IAM-019、A-READ-017、A-WRITE-002、A-OPS-007～009 | 未登记，不能临时扩大 G03 |
| 受控运维与恢复环境 | A-IAM-001～003、A-OPS-010～012、A-OPS-018 | 未登记，独立验证恢复点 |

## 4. 双向追溯索引（SB 7.3）

固定引用分别省略 `BP-WKG@2.1#` 和 `SB-WKG@2.1#`。实际引用由列名、版本和表内 ID 组合。每一条 A 对应第 5 节运行记录，正式执行须按消费者和场景展开。跨卷组合验收由牵头 PRD 汇总，原有范围和主责不变。

### 4.1 第一阶段出口与责任

| 出口 | 业务结果 | 牵头 PRD | 协作 PRD | 关联 A 数 | 结算依据 |
|---|---|---|---|---|---|
| EXIT-01-001 / T01 | 三端接入 | PRD-WKG-02 | PRD-WKG-01、PRD-WKG-04 | 11 | 既有必需，尚无实测 |
| EXIT-01-002 / T02 | 并发隔离 | PRD-WKG-02 | PRD-WKG-01 | 7 | 既有必需，尚无实测 |
| EXIT-01-003 / T03 | 自有和共享 | PRD-WKG-02 | PRD-WKG-01 | 6 | 既有必需，尚无实测 |
| EXIT-01-004 / T04 | 范围交集 | PRD-WKG-01 | PRD-WKG-02 | 10 | 既有必需，尚无实测 |
| EXIT-01-005 / T05 | 空与异常 | PRD-WKG-02 | 无跨卷协作 | 5 | 既有必需，尚无实测 |
| EXIT-01-006 / T06 | 原文引用 | PRD-WKG-02 | 无跨卷协作 | 4 | 既有必需，尚无实测 |
| EXIT-01-007 / T07 | 共享撤销 | PRD-WKG-02 | PRD-WKG-01、PRD-WKG-03 | 12 | 既有必需，尚无实测 |
| EXIT-01-008 / T08 | 禁止误写 | PRD-WKG-03 | PRD-WKG-01 | 9 | 既有必需，尚无实测 |
| EXIT-01-009 / T09 | 三类读回 | PRD-WKG-03 | 无跨卷协作 | 11 | 既有必需，尚无实测 |
| EXIT-01-010 / T10 | 不确定与失败 | PRD-WKG-03 | 无跨卷协作 | 11 | 既有必需，尚无实测 |
| EXIT-01-011 / T11 | 稳定主体 | PRD-WKG-01 | 无跨卷协作 | 8 | 既有必需，尚无实测 |
| EXIT-01-012 / T12 | 停用与过期 | PRD-WKG-01 | PRD-WKG-02 | 11 | 既有必需，尚无实测 |
| EXIT-01-013 / T13 | 身份条件 | PRD-WKG-01 | PRD-WKG-02 | 8 | 既有必需，尚无实测 |
| EXIT-01-014 / T14 | 附件与网页 | PRD-WKG-03 | 无跨卷协作 | 6 | 既有必需，尚无实测 |
| EXIT-01-015 / T15 | 共享应用 | PRD-WKG-04 | PRD-WKG-01 | 9 | 既有必需，尚无实测 |
| EXIT-01-016 / T16 | 审计与恢复 | PRD-WKG-04 | PRD-WKG-01 | 16 | 既有必需，尚无实测 |
| EXIT-01-017 / T17 | 构建与兼容 | PRD-WKG-04 | PRD-WKG-01、PRD-WKG-02 | 10 | 增列建议，未裁决 |
| EXIT-01-018 / T18 | 三端联验 | PRD-WKG-04 | PRD-WKG-02、PRD-WKG-03 | 15 | 增列建议，未裁决 |

### 4.2 一期固定需求映射

| 固定蓝图引用 | 固定阶段基线引用 | PRD ID@版本 | Scope | Requirement | Acceptance | 证据索引或缺口 |
|---|---|---|---|---|---|---|
| CAP-016。RULE-010、RULE-015 | PH-01 ITEM-01-001。EXIT-01-011、EXIT-01-017 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-001 | REQ-IAM-001 | A-IAM-001 空库初始化与重复运行 | EVID-A-IAM-001 未采集 |
| CAP-016。RULE-010、RULE-015 | PH-01 ITEM-01-001。EXIT-01-011、EXIT-01-017 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-001 | REQ-IAM-001 | A-IAM-002 未知所有者与脚本漂移 | EVID-A-IAM-002 未采集 |
| CAP-016。RULE-010、RULE-015 | PH-01 ITEM-01-001。EXIT-01-016、EXIT-01-017 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-001 | REQ-IAM-001 | A-IAM-003 迁移中断并保全恢复点 | EVID-A-IAM-003 未采集 |
| CAP-001。RULE-003、RULE-010 | PH-01 ITEM-01-002。EXIT-01-011、EXIT-01-015 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-002 | REQ-IAM-002 | A-IAM-004 同名与重复同步 | EVID-A-IAM-004 未采集 |
| CAP-001。RULE-003、RULE-010 | PH-01 ITEM-01-002。EXIT-01-011、EXIT-01-015 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-002 | REQ-IAM-002 | A-IAM-005 禁止冒名绑定 | EVID-A-IAM-005 未采集 |
| CAP-001。RULE-003、RULE-010 | PH-01 ITEM-01-002。EXIT-01-011、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-002 | REQ-IAM-002 | A-IAM-006 并发更新失去版本 | EVID-A-IAM-006 未采集 |
| CAP-002。RULE-001、RULE-002、RULE-013 | PH-01 ITEM-01-003。EXIT-01-001、EXIT-01-011、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-003 | REQ-IAM-003 | A-IAM-007 一人多端独立换发 | EVID-A-IAM-007 未采集 |
| CAP-002。RULE-001、RULE-002、RULE-013 | PH-01 ITEM-01-003。EXIT-01-001、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-003 | REQ-IAM-003 | A-IAM-008 过期、错种类和伪造凭证 | EVID-A-IAM-008 未采集 |
| CAP-002。RULE-001、RULE-002、RULE-013 | PH-01 ITEM-01-003。EXIT-01-011、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-003 | REQ-IAM-003 | A-IAM-009 签发后交付断线 | EVID-A-IAM-009 未采集 |
| CAP-003。RULE-002、RULE-012、RULE-013 | PH-01 ITEM-01-004。EXIT-01-002、EXIT-01-011、EXIT-01-013 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-004 | REQ-IAM-004 | A-IAM-010 两条连接独立解析 | EVID-A-IAM-010 未采集 |
| CAP-003。RULE-002、RULE-012、RULE-013 | PH-01 ITEM-01-004。EXIT-01-013 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-004 | REQ-IAM-004 | A-IAM-011 拒绝平台凭证和归属不明 | EVID-A-IAM-011 未采集 |
| CAP-003。RULE-002、RULE-012、RULE-013 | PH-01 ITEM-01-004。EXIT-01-002、EXIT-01-013 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-004 | REQ-IAM-004 | A-IAM-012 凭据服务失效 | EVID-A-IAM-012 未采集 |
| CAP-004。RULE-004、RULE-005、RULE-006、RULE-010 | PH-01 ITEM-01-005。EXIT-01-003、EXIT-01-004 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-005 | REQ-IAM-005 | A-IAM-013 三层范围交集 | EVID-A-IAM-013 未采集 |
| CAP-004。RULE-004、RULE-005、RULE-006、RULE-010 | PH-01 ITEM-01-005。EXIT-01-004、EXIT-01-008 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-005 | REQ-IAM-005 | A-IAM-014 混合越界与错误配置 | EVID-A-IAM-014 未采集 |
| CAP-004。RULE-004、RULE-005、RULE-006、RULE-010 | PH-01 ITEM-01-005。EXIT-01-004、EXIT-01-007、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-005 | REQ-IAM-005 | A-IAM-015 生效前出现竞争 | EVID-A-IAM-015 未采集 |
| CAP-003、CAP-004。RULE-002、RULE-004、RULE-005、RULE-006、RULE-010、RULE-012、RULE-013 | PH-01 ITEM-01-004、ITEM-01-005。EXIT-01-004、EXIT-01-013 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-004、SCOPE-005 | REQ-IAM-006 | A-IAM-016 三种原生身份模式 | EVID-A-IAM-016 未采集 |
| CAP-001、CAP-003、CAP-004。RULE-002、RULE-003、RULE-004、RULE-005、RULE-006、RULE-010、RULE-012、RULE-013 | PH-01 ITEM-01-002、ITEM-01-004、ITEM-01-005。EXIT-01-004、EXIT-01-007、EXIT-01-013、EXIT-01-015 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-002、SCOPE-004、SCOPE-005 | REQ-IAM-006 | A-IAM-017 禁止身份越界 | EVID-A-IAM-017 未采集 |
| CAP-003、CAP-004。RULE-002、RULE-004、RULE-005、RULE-006、RULE-010、RULE-012、RULE-013 | PH-01 ITEM-01-004、ITEM-01-005。EXIT-01-004、EXIT-01-013 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-004、SCOPE-005 | REQ-IAM-006 | A-IAM-018 核验中映射丢失 | EVID-A-IAM-018 未采集 |
| CAP-004。RULE-004、RULE-005、RULE-006、RULE-010 | PH-01 ITEM-01-005。EXIT-01-007、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-005 | REQ-IAM-007 | A-IAM-019 分层撤销与独立恢复 | EVID-A-IAM-019 未采集 |
| CAP-004。RULE-004、RULE-005、RULE-006、RULE-010 | PH-01 ITEM-01-005。EXIT-01-007、EXIT-01-008、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-005 | REQ-IAM-007 | A-IAM-020 旧会话与在途拒绝 | EVID-A-IAM-020 未采集 |
| CAP-004。RULE-004、RULE-005、RULE-006、RULE-010 | PH-01 ITEM-01-005。EXIT-01-007、EXIT-01-012 | [PRD-WKG-01@1.0](PRD-WKG-01-v1.0.md) | SCOPE-005 | REQ-IAM-007 | A-IAM-021 生效记录无法读取 | EVID-A-IAM-021 未采集 |
| CAP-005。RULE-001、RULE-016 | PH-01 ITEM-01-006。EXIT-01-001、EXIT-01-003、EXIT-01-018 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-006 | REQ-READ-001 | A-READ-001 三端真实握手与受限调用 | EVID-A-READ-001 未采集 |
| CAP-005。RULE-001、RULE-016 | PH-01 ITEM-01-006。EXIT-01-001、EXIT-01-013、EXIT-01-017 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-006 | REQ-READ-001 | A-READ-002 错凭证、域名与协议 | EVID-A-READ-002 未采集 |
| CAP-005。RULE-001、RULE-016 | PH-01 ITEM-01-006。EXIT-01-001、EXIT-01-013 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-006 | REQ-READ-001 | A-READ-003 握手后用户条件消失 | EVID-A-READ-003 未采集 |
| CAP-005。RULE-001、RULE-016 | PH-01 ITEM-01-006。EXIT-01-002 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-006 | REQ-READ-002 | A-READ-004 双身份交错检索 | EVID-A-READ-004 未采集 |
| CAP-005。RULE-001、RULE-016 | PH-01 ITEM-01-006。EXIT-01-002 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-006 | REQ-READ-002 | A-READ-005 会话串用 | EVID-A-READ-005 未采集 |
| CAP-005。RULE-001、RULE-016 | PH-01 ITEM-01-006。EXIT-01-002 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-006 | REQ-READ-002 | A-READ-006 异常或取消后复用执行槽 | EVID-A-READ-006 未采集 |
| CAP-006。RULE-004、RULE-005、RULE-014 | PH-01 ITEM-01-007。EXIT-01-003、EXIT-01-006、EXIT-01-018 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-007 | REQ-READ-003 | A-READ-007 自有、共享、合并及去重 | EVID-A-READ-007 未采集 |
| CAP-006。RULE-004、RULE-005、RULE-014 | PH-01 ITEM-01-007。EXIT-01-004、EXIT-01-005 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-007 | REQ-READ-003 | A-READ-008 归属冲突与缺字段 | EVID-A-READ-008 未采集 |
| CAP-006。RULE-004、RULE-005、RULE-014 | PH-01 ITEM-01-007。EXIT-01-005 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-007 | REQ-READ-003 | A-READ-009 共享超时、拒绝与空列表 | EVID-A-READ-009 未采集 |
| CAP-007。RULE-004、RULE-014 | PH-01 ITEM-01-008。EXIT-01-002、EXIT-01-003、EXIT-01-005、EXIT-01-018 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-008 | REQ-READ-004 | A-READ-010 仅共享与合法零命中 | EVID-A-READ-010 未采集 |
| CAP-007。RULE-004、RULE-014 | PH-01 ITEM-01-008。EXIT-01-004、EXIT-01-005 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-008 | REQ-READ-004 | A-READ-011 无效目标不出站 | EVID-A-READ-011 未采集 |
| CAP-007。RULE-004、RULE-014 | PH-01 ITEM-01-008。EXIT-01-002、EXIT-01-005 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-008 | REQ-READ-004 | A-READ-012 上游返回混入未知来源 | EVID-A-READ-012 未采集 |
| CAP-008。RULE-006、RULE-010 | PH-01 ITEM-01-009。EXIT-01-003、EXIT-01-006、EXIT-01-018 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-009 | REQ-READ-005 | A-READ-013 不同长度库续页 | EVID-A-READ-013 未采集 |
| CAP-008。RULE-006、RULE-010 | PH-01 ITEM-01-009。EXIT-01-004、EXIT-01-007、EXIT-01-012 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-009 | REQ-READ-005 | A-READ-014 过期、跨主体及撤销游标 | EVID-A-READ-014 未采集 |
| CAP-008。RULE-006、RULE-010 | PH-01 ITEM-01-009。EXIT-01-006、EXIT-01-007 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-009 | REQ-READ-005 | A-READ-015 逐库响应部分失败 | EVID-A-READ-015 未采集 |
| CAP-008。RULE-006、RULE-010 | PH-01 ITEM-01-009。EXIT-01-003、EXIT-01-006、EXIT-01-018 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-009 | REQ-READ-006 | A-READ-016 跨页阅读与 FAQ 引用 | EVID-A-READ-016 未采集 |
| CAP-008。RULE-006、RULE-010 | PH-01 ITEM-01-009。EXIT-01-004、EXIT-01-007、EXIT-01-012 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-009 | REQ-READ-006 | A-READ-017 旧文档与错误父库 | EVID-A-READ-017 未采集 |
| CAP-008。RULE-006、RULE-010 | PH-01 ITEM-01-009。EXIT-01-007、EXIT-01-012 | [PRD-WKG-02@1.0](PRD-WKG-02-v1.0.md) | SCOPE-009 | REQ-READ-006 | A-READ-018 读分块中途收窄 | EVID-A-READ-018 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008、EXIT-01-009、EXIT-01-018 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-001 | A-WRITE-001 三种选库来源 | EVID-A-WRITE-001 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-001 | A-WRITE-002 共享目标和无效选择 | EVID-A-WRITE-002 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-001 | A-WRITE-003 选库后权限收窄 | EVID-A-WRITE-003 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-009、EXIT-01-018 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-002 | A-WRITE-004 同名 Markdown 新增 | EVID-A-WRITE-004 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008、EXIT-01-009 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-002 | A-WRITE-005 空内容或超限 | EVID-A-WRITE-005 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-009、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-002 | A-WRITE-006 业务失败仍返回 HTTP 成功 | EVID-A-WRITE-006 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-009、EXIT-01-014、EXIT-01-018 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-003 | A-WRITE-007 从各端传递原件 | EVID-A-WRITE-007 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008、EXIT-01-014 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-003 | A-WRITE-008 引用越界或文件伪装 | EVID-A-WRITE-008 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-010、EXIT-01-014 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-003 | A-WRITE-009 下载中断与内容漂移 | EVID-A-WRITE-009 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-009、EXIT-01-014、EXIT-01-018 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-004 | A-WRITE-010 允许来源的网页 | EVID-A-WRITE-010 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008、EXIT-01-014 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-004 | A-WRITE-011 不允许的地址和策略缺失 | EVID-A-WRITE-011 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-010、EXIT-01-014 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-004 | A-WRITE-012 首次接收后发生跳转 | EVID-A-WRITE-012 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-009、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-005 | A-WRITE-013 双击与并发重复 | EVID-A-WRITE-013 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-008、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-005 | A-WRITE-014 同号更改内容或目标 | EVID-A-WRITE-014 未采集 |
| CAP-009。RULE-005、RULE-007、RULE-008 | PH-01 ITEM-01-010。EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-010 | REQ-WRITE-005 | A-WRITE-015 请求已发但响应丢失 | EVID-A-WRITE-015 未采集 |
| CAP-010。RULE-006、RULE-009 | PH-01 ITEM-01-011。EXIT-01-009、EXIT-01-010、EXIT-01-018 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-011 | REQ-WRITE-006 | A-WRITE-016 状态流转与人工查证 | EVID-A-WRITE-016 未采集 |
| CAP-010。RULE-006、RULE-009 | PH-01 ITEM-01-011。EXIT-01-007、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-011 | REQ-WRITE-006 | A-WRITE-017 越权状态与同名歧义 | EVID-A-WRITE-017 未采集 |
| CAP-010。RULE-006、RULE-009 | PH-01 ITEM-01-011。EXIT-01-007、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-011 | REQ-WRITE-006 | A-WRITE-018 解析失败、服务撤权或未知枚举 | EVID-A-WRITE-018 未采集 |
| CAP-010。RULE-006、RULE-009 | PH-01 ITEM-01-011。EXIT-01-009、EXIT-01-018 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-011 | REQ-WRITE-007 | A-WRITE-019 逐端三类新增闭环 | EVID-A-WRITE-019 未采集 |
| CAP-010。RULE-006、RULE-009 | PH-01 ITEM-01-011。EXIT-01-007、EXIT-01-009 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-011 | REQ-WRITE-007 | A-WRITE-020 命中错误文档或读取前撤权 | EVID-A-WRITE-020 未采集 |
| CAP-010。RULE-006、RULE-009 | PH-01 ITEM-01-011。EXIT-01-009、EXIT-01-010 | [PRD-WKG-03@1.0](PRD-WKG-03-v1.0.md) | SCOPE-011 | REQ-WRITE-007 | A-WRITE-021 索引暂不可查与观察窗耗尽 | EVID-A-WRITE-021 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-001、EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-001 | A-OPS-001 注册到撤销全链回查 | EVID-A-OPS-001 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-015、EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-001 | A-OPS-002 事件冲突与伪造操作者 | EVID-A-OPS-002 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-001 | A-OPS-003 必要审计写入不可用 | EVID-A-OPS-003 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-002 | A-OPS-004 区分请求、意图和出站 | EVID-A-OPS-004 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-015、EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-002 | A-OPS-005 日志和交付证据防泄漏 | EVID-A-OPS-005 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-002 | A-OPS-006 监测接收端不可达 | EVID-A-OPS-006 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-001、EXIT-01-015、EXIT-01-018 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-003 | A-OPS-007 共享应用与个人正例 | EVID-A-OPS-007 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-015 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-003 | A-OPS-008 自报用户无法扩权 | EVID-A-OPS-008 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-015、EXIT-01-016 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-003 | A-OPS-009 多人访问时回收共享授权 | EVID-A-OPS-009 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016、EXIT-01-017 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-004 | A-OPS-010 回退后保留新撤权 | EVID-A-OPS-010 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016、EXIT-01-017 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-004 | A-OPS-011 增量不完整时禁止开放 | EVID-A-OPS-011 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016、EXIT-01-017 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-004 | A-OPS-012 恢复中断和回滚失败 | EVID-A-OPS-012 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-001、EXIT-01-016、EXIT-01-017 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-005 | A-OPS-013 三端契约核对 | EVID-A-OPS-013 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-001、EXIT-01-017 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-005 | A-OPS-014 未经批准的契约变化 | EVID-A-OPS-014 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016、EXIT-01-017 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-005 | A-OPS-015 候选替换或构建摘要丢失 | EVID-A-OPS-015 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-001、EXIT-01-015、EXIT-01-016、EXIT-01-018 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-006 | A-OPS-016 三端真实闭环与接收复核 | EVID-A-OPS-016 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-001、EXIT-01-016、EXIT-01-018 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-006 | A-OPS-017 缺测、缺证或人工上传替代 | EVID-A-OPS-017 未采集 |
| CAP-011、CAP-016。RULE-010、RULE-013、RULE-015 | PH-01 ITEM-01-012。EXIT-01-016、EXIT-01-018 | [PRD-WKG-04@1.0](PRD-WKG-04-v1.0.md) | SCOPE-012 | REQ-OPS-006 | A-OPS-018 合并途中中断或证据摘要不符 | EVID-A-OPS-018 未采集 |

### 4.3 第二阶段预分配

| 固定蓝图引用 | 固定阶段基线引用 | PRD ID@版本 | Scope | Requirement | Acceptance | 证据索引或缺口 |
|---|---|---|---|---|---|---|
| CAP-012。RULE-001、RULE-011 QLT-001、QLT-009 | PH-02 ITEM-02-001 EXIT-02-001 / M01 | PRD-WKG-05，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-001、CAP-002、CAP-004、CAP-011、CAP-012、CAP-014。RULE-011、RULE-013 EXCL-005、EXCL-007 QLT-009 | PH-02 ITEM-02-001、ITEM-02-002、ITEM-02-003、ITEM-02-006、ITEM-02-009 EXIT-02-002 / M02 | PRD-WKG-05，协作 07、08，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-001。RULE-003、RULE-010 EXCL-001 QLT-007、QLT-009 | PH-02 ITEM-02-002 EXIT-02-003 / M03 | PRD-WKG-05，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-002。RULE-001、RULE-009、RULE-013 QLT-006、QLT-009 | PH-02 ITEM-02-003 EXIT-02-004 / M04 | PRD-WKG-05，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-003、CAP-013、CAP-016。RULE-002、RULE-012 EXCL-002 QLT-001、QLT-009 | PH-02 ITEM-02-004、ITEM-02-005、ITEM-02-008 EXIT-02-005 / M05 | PRD-WKG-06，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-003、CAP-004、CAP-006、CAP-013、CAP-014。RULE-004、RULE-005 EXCL-003 QLT-002、QLT-009 | PH-02 ITEM-02-005、ITEM-02-007 EXIT-02-006 / M06 | PRD-WKG-07，协作 06，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-004、CAP-006、CAP-014。RULE-010、RULE-012 QLT-007、QLT-009 | PH-02 ITEM-02-006、ITEM-02-007 EXIT-02-007 / M07 | PRD-WKG-07，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-003、CAP-004、CAP-006、CAP-013、CAP-014、CAP-016。RULE-002、RULE-012、RULE-013 QLT-007、QLT-009 | PH-02 ITEM-02-005、ITEM-02-006、ITEM-02-007、ITEM-02-008 EXIT-02-008 / M08 | PRD-WKG-06，协作 07，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-011、CAP-015、CAP-016。RULE-013、RULE-015 EXCL-007 QLT-006、QLT-008 | PH-02 ITEM-02-009、ITEM-02-010 EXIT-02-009 / M09 | PRD-WKG-08，协作 09，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-001、CAP-002、CAP-003、CAP-004、CAP-006、CAP-013、CAP-014、CAP-015、CAP-016。RULE-011、RULE-015 EXCL-001、EXCL-006 QLT-005、QLT-009 | PH-02 ITEM-02-002、ITEM-02-003、ITEM-02-005、ITEM-02-006、ITEM-02-007、ITEM-02-010 EXIT-02-010 / M10 | PRD-WKG-09，协作 05、06、07，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 无结果，见第 5 节 |
| CAP-003、CAP-004、CAP-012、CAP-013、CAP-014、CAP-015、CAP-016。RULE-010、RULE-012、RULE-015 EXCL-006 QLT-007、QLT-010 | PH-02 ITEM-02-001、ITEM-02-004、ITEM-02-006、ITEM-02-008、ITEM-02-010 EXIT-02-011 / M11 | PRD-WKG-09，协作 05、06、07，版本未绑定 | 待分配 | 待绑定 | 待绑定 | 新增建议，待裁决 |

### 4.4 第 27 章六列矩阵汇总

下表按四卷第 27 章的原始编号合并。TEST 与 EVID 均为预分配标识，不是已经存在的测试文件或执行证据。

| Requirement | Invariant | Acceptance | Test | Evidence | Release Gate |
|---|---|---|---|---|---|
| REQ-IAM-001 | INV-IAM-001 | A-IAM-001 | TEST-A-IAM-001 | EVID-A-IAM-001 | REQUIRED |
| REQ-IAM-001 | INV-IAM-001 | A-IAM-002 | TEST-A-IAM-002 | EVID-A-IAM-002 | REQUIRED |
| REQ-IAM-001 | INV-IAM-001 | A-IAM-003 | TEST-A-IAM-003 | EVID-A-IAM-003 | REQUIRED |
| REQ-IAM-002 | INV-IAM-002 | A-IAM-004 | TEST-A-IAM-004 | EVID-A-IAM-004 | REQUIRED |
| REQ-IAM-002 | INV-IAM-002 | A-IAM-005 | TEST-A-IAM-005 | EVID-A-IAM-005 | REQUIRED |
| REQ-IAM-002 | INV-IAM-002 | A-IAM-006 | TEST-A-IAM-006 | EVID-A-IAM-006 | REQUIRED |
| REQ-IAM-003 | INV-IAM-003 | A-IAM-007 | TEST-A-IAM-007 | EVID-A-IAM-007 | REQUIRED |
| REQ-IAM-003 | INV-IAM-003 | A-IAM-008 | TEST-A-IAM-008 | EVID-A-IAM-008 | REQUIRED |
| REQ-IAM-003 | INV-IAM-003 | A-IAM-009 | TEST-A-IAM-009 | EVID-A-IAM-009 | REQUIRED |
| REQ-IAM-004 | INV-IAM-004 | A-IAM-010 | TEST-A-IAM-010 | EVID-A-IAM-010 | REQUIRED |
| REQ-IAM-004 | INV-IAM-004 | A-IAM-011 | TEST-A-IAM-011 | EVID-A-IAM-011 | REQUIRED |
| REQ-IAM-004 | INV-IAM-004 | A-IAM-012 | TEST-A-IAM-012 | EVID-A-IAM-012 | REQUIRED |
| REQ-IAM-005 | INV-IAM-005 | A-IAM-013 | TEST-A-IAM-013 | EVID-A-IAM-013 | REQUIRED |
| REQ-IAM-005 | INV-IAM-005 | A-IAM-014 | TEST-A-IAM-014 | EVID-A-IAM-014 | REQUIRED |
| REQ-IAM-005 | INV-IAM-005 | A-IAM-015 | TEST-A-IAM-015 | EVID-A-IAM-015 | REQUIRED |
| REQ-IAM-006 | INV-IAM-006 | A-IAM-016 | TEST-A-IAM-016 | EVID-A-IAM-016 | REQUIRED |
| REQ-IAM-006 | INV-IAM-006 | A-IAM-017 | TEST-A-IAM-017 | EVID-A-IAM-017 | REQUIRED |
| REQ-IAM-006 | INV-IAM-006 | A-IAM-018 | TEST-A-IAM-018 | EVID-A-IAM-018 | REQUIRED |
| REQ-IAM-007 | INV-IAM-007 | A-IAM-019 | TEST-A-IAM-019 | EVID-A-IAM-019 | REQUIRED |
| REQ-IAM-007 | INV-IAM-007 | A-IAM-020 | TEST-A-IAM-020 | EVID-A-IAM-020 | REQUIRED |
| REQ-IAM-007 | INV-IAM-007 | A-IAM-021 | TEST-A-IAM-021 | EVID-A-IAM-021 | REQUIRED |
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

必测项不得通过拆分改成可选。一个 A 服务多个出口时保存所有引用，运行统计按“版本、环境、消费方、验收实例”去重。`EVID` 能反查同一构建的 `TEST → A → REQ → PRD@版本 → EXIT → ITEM → CAP` 后方可纳入汇总。

## 5. 验收执行记录（SB 8.2）

第 5.1 节已按一期 78 条验收定义建立初始行。当前没有任何运行记录、实测值或退出码。追加执行时以唯一 RUN 号区分环境、候选、消费方、子样本和轮次。保存历史失败和复验，引用对应 PRD 第 20、24 章的命令与证据规范。

### 5.1 第一期验收执行清单

| EXIT 与 A | TEST 与 EVID | 环境、版本、时间 | 输入及操作 | Oracle 预期与实测 | 原始证据、摘要 | 结果、复核人 |
|---|---|---|---|---|---|---|
| T11、T17 / A-IAM-001 | TEST-A-IAM-001 / EVID-A-IAM-001 | 未绑定 | 空库初始化与重复运行，见 PRD-WKG-01 第 20 章 | version=1 && duplicate_versions=0 && second_ddl=0 && after_restart=before_restart && U01.A2=allow && U02.A2=deny。实测未登记 | 迁移号、DDL 统计与关系投影，摘要未采集 | 未登记，复核人未签署 |
| T11、T17 / A-IAM-002 | TEST-A-IAM-002 / EVID-A-IAM-002 | 未绑定 | 未知所有者与脚本漂移，见 PRD-WKG-01 第 20 章 | code=MIGRATION_DRIFT && ddl_count=0 && managed_after=T0 && foreign_after=foreign_before。实测未登记 | 对象清单和差异，摘要未采集 | 未登记，复核人未签署 |
| T16、T17 / A-IAM-003 | TEST-A-IAM-003 / EVID-A-IAM-003 | 未绑定 | 迁移中断并保全恢复点，见 PRD-WKG-01 第 20 章 | first.code=TX_ABORTED && first.after=T0 && second.code=RECOVERY_REQUIRED && backup_exists=true && serving=false。实测未登记 | 事务日志、恢复点摘要和服务状态，摘要未采集 | 未登记，复核人未签署 |
| T11、T15 / A-IAM-004 | TEST-A-IAM-004 / EVID-A-IAM-004 | 未绑定 | 同名与重复同步，见 PRD-WKG-01 第 20 章 | unique_subjects=3 && count_per_tuple=1 && upstream_account_delta=0 && app.type=application。实测未登记 | 主体三元组脱敏对照和上游账户摘要，摘要未采集 | 未登记，复核人未签署 |
| T11、T15 / A-IAM-005 | TEST-A-IAM-005 / EVID-A-IAM-005 | 未绑定 | 禁止冒名绑定，见 PRD-WKG-01 第 20 章 | code=SUBJECT_MISMATCH && binding_delta=0 && original_type=application && exposed_private_fields=0。实测未登记 | 拒绝事件及绑定关系前后摘要，摘要未采集 | 未登记，复核人未签署 |
| T11、T12 / A-IAM-006 | TEST-A-IAM-006 / EVID-A-IAM-006 | 未绑定 | 并发更新失去版本，见 PRD-WKG-01 第 20 章 | second.code=VERSION_CONFLICT && version=4 && winner=first && enabled=false && mutation_events=1。实测未登记 | 版本序列和提交顺序，摘要未采集 | 未登记，复核人未签署 |
| T01、T11、T12 / A-IAM-007 | TEST-A-IAM-007 / EVID-A-IAM-007 | 未绑定 | 一人多端独立换发，见 PRD-WKG-01 第 20 章 | issued_rows=3 && active_rows=2 && list_secrets=0 && old_U02_http=401 && U01_http=200 && new_U02_http=200。实测未登记 | 发放回执、脱敏 Key ID 和认证响应，摘要未采集 | 未登记，复核人未签署 |
| T01、T12 / A-IAM-008 | TEST-A-IAM-008 / EVID-A-IAM-008 | 未绑定 | 过期、错种类和伪造凭证，见 PRD-WKG-01 第 20 章 | all_http=401 && authenticated=0 && outbound_count=0 && secret_echo=0。实测未登记 | 分类计数和上游访问轨迹，摘要未采集 | 未登记，复核人未签署 |
| T11、T12 / A-IAM-009 | TEST-A-IAM-009 / EVID-A-IAM-009 | 未绑定 | 签发后交付断线，见 PRD-WKG-01 第 20 章 | code=DELIVERY_UNKNOWN && issue_rows=1 && replay_plaintext=0 && usable_pending=0 && revoked_usable=0。实测未登记 | 回执与密钥状态时间线，摘要未采集 | 未登记，复核人未签署 |
| T02、T11、T13 / A-IAM-010 | TEST-A-IAM-010 / EVID-A-IAM-010 | 未绑定 | 两条连接独立解析，见 PRD-WKG-01 第 20 章 | requests=20 && wrong_reference=0 && wrong_instance=0 && plain_storage_hits=0 && restored_version=initial_version。实测未登记 | 引用代号、目的实例和重启摘要，摘要未采集 | 未登记，复核人未签署 |
| T13 / A-IAM-011 | TEST-A-IAM-011 / EVID-A-IAM-011 | 未绑定 | 拒绝平台凭证和归属不明，见 PRD-WKG-01 第 20 章 | code=CREDENTIAL_SCOPE_INVALID && activation_count=0 && candidate_business_calls=0 && active_ref_after=active_ref_before。实测未登记 | 签发归属证明的脱敏摘要与拒绝事件，摘要未采集 | 未登记，复核人未签署 |
| T02、T13 / A-IAM-012 | TEST-A-IAM-012 / EVID-A-IAM-012 | 未绑定 | 凭据服务失效，见 PRD-WKG-01 第 20 章 | codes=[CREDENTIAL_MISSING,CREDENTIAL_UNAVAILABLE,UPSTREAM_DENIED] && outbound_by_case=[0,0,1] && fallback_calls=0。实测未登记 | 故障点、实际目标、分类错误，摘要未采集 | 未登记，复核人未签署 |
| T03、T04 / A-IAM-013 | TEST-A-IAM-013 / EVID-A-IAM-013 | 未绑定 | 三层范围交集，见 PRD-WKG-01 第 20 章 | U01.all={A1,A2,B1} && U02.own={A1} && U02.shared={B1} && U03.write={} && restricted.all={A1}。实测未登记 | 逐层范围、默认库和有效版本对照，摘要未采集 | 未登记，复核人未签署 |
| T04、T08 / A-IAM-014 | TEST-A-IAM-014 / EVID-A-IAM-014 | 未绑定 | 混合越界与错误配置，见 PRD-WKG-01 第 20 章 | denied=all_requests && search_posts=0 && shared_write_posts=0 && leaked_fields=0 && publish_delta=0 && config_code=GRANT_INVALID。实测未登记 | 策略前后摘要与出站计数，摘要未采集 | 未登记，复核人未签署 |
| T04、T07、T12 / A-IAM-015 | TEST-A-IAM-015 / EVID-A-IAM-015 | 未绑定 | 生效前出现竞争，见 PRD-WKG-01 第 20 章 | update_code=VERSION_CONFLICT && active_version=9 && old_ref=ACCESS_DENIED && payload_bytes=0。实测未登记 | 策略版本、旧引用与复查时间，摘要未采集 | 未登记，复核人未签署 |
| T04、T13 / A-IAM-016 | TEST-A-IAM-016 / EVID-A-IAM-016 | 未绑定 | 三种原生身份模式，见 PRD-WKG-01 第 20 章 | extra_identity_headers=[0,1,1] && signature_valid=true && wrong_tenant=0 && client_header_forwarded=0。实测未登记 | 身份绑定及签名验证布尔结果，不保存令牌，摘要未采集 | 未登记，复核人未签署 |
| T04、T07、T13、T15 / A-IAM-017 | TEST-A-IAM-017 / EVID-A-IAM-017 | 未绑定 | 禁止身份越界，见 PRD-WKG-01 第 20 章 | foreign_identity_calls=0 && forbidden_metadata=0 && app_scope_subset={B1} && released_bytes=0。实测未登记 | 上下文来源与授权决策摘要，摘要未采集 | 未登记，复核人未签署 |
| T04、T13 / A-IAM-018 | TEST-A-IAM-018 / EVID-A-IAM-018 | 未绑定 | 核验中映射丢失，见 PRD-WKG-01 第 20 章 | code=IDENTITY_REQUIRED && upstream_calls=0 && fallback_count=0。实测未登记 | 故障点与无出站记录，摘要未采集 | 未登记，复核人未签署 |
| T07、T12 / A-IAM-019 | TEST-A-IAM-019 / EVID-A-IAM-019 | 未绑定 | 分层撤销与独立恢复，见 PRD-WKG-01 第 20 章 | post_cutover_success=0 && other_connection_denials=0 && revived_keys=0 && duplicate_revocations=0。实测未登记 | 生效点与各端正反例，摘要未采集 | 未登记，复核人未签署 |
| T07、T08、T12 / A-IAM-020 | TEST-A-IAM-020 / EVID-A-IAM-020 | 未绑定 | 旧会话与在途拒绝，见 PRD-WKG-01 第 20 章 | code=ACCESS_DENIED && leaked_bytes=0 && new_write_posts=0 && allowed_U01=true。实测未登记 | 并发时序和最后校验记录，摘要未采集 | 未登记，复核人未签署 |
| T07、T12 / A-IAM-021 | TEST-A-IAM-021 / EVID-A-IAM-021 | 未绑定 | 生效记录无法读取，见 PRD-WKG-01 第 20 章 | code=AUTHORITY_UNAVAILABLE && privileged_responses=0 && stale_grants_used=0 && after_restore_revoked_denied=true。实测未登记 | 断连时点、缓存命中否定与恢复复测，摘要未采集 | 未登记，复核人未签署 |
| T01、T03、T18 / A-READ-001 | TEST-A-READ-001 / EVID-A-READ-001 | 未绑定 | 三端真实握手与受限调用，见 PRD-WKG-02 第 20 章 | clients=3 && initialized=6 && rw_names={list_knowledge_bases,search_knowledge,list_documents,read_document,get_document_status,write_knowledge,upload_document,import_url} && ro_names={list_knowledge_bases,search_knowledge,list_documents,read_document,get_document_status} && forbidden_input_fields=0 && directory_success=6。实测未登记 | 三端版本、协议协商和工具 Schema，摘要未采集 | 未登记，复核人未签署 |
| T01、T13、T17 / A-READ-002 | TEST-A-READ-002 / EVID-A-READ-002 | 未绑定 | 错凭证、域名与协议，见 PRD-WKG-02 第 20 章 | http_first4=[401,401,401,403] && rpc_unknown=-32602 && rpc_field=-32602 && hidden_write_denied=true && upstream_calls=0。实测未登记 | 逐例 HTTP、协议或工具错误与出站表，摘要未采集 | 未登记，复核人未签署 |
| T01、T13 / A-READ-003 | TEST-A-READ-003 / EVID-A-READ-003 | 未绑定 | 握手后用户条件消失，见 PRD-WKG-02 第 20 章 | first.code=IDENTITY_REQUIRED && second.http=401 && old_data_bytes=0 && fallback_count=0。实测未登记 | 前后两次授权版本和响应分类，摘要未采集 | 未登记，复核人未签署 |
| T02 / A-READ-004 | TEST-A-READ-004 / EVID-A-READ-004 | 未绑定 | 双身份交错检索，见 PRD-WKG-02 第 20 章 | completed=100 && subject_mismatch=0 && result_leak=0 && jwt_or_key_in_log=0。实测未登记 | 100 条按请求配对的脱敏轨迹，摘要未采集 | 未登记，复核人未签署 |
| T02 / A-READ-005 | TEST-A-READ-005 / EVID-A-READ-005 | 未绑定 | 会话串用，见 PRD-WKG-02 第 20 章 | http=404 && code=SESSION_INVALID && upstream_calls=0 && disclosed_fields=0。实测未登记 | 会话代号与拒绝轨迹，摘要未采集 | 未登记，复核人未签署 |
| T02 / A-READ-006 | TEST-A-READ-006 / EVID-A-READ-006 | 未绑定 | 异常或取消后复用执行槽，见 PRD-WKG-02 第 20 章 | first_status_in={UPSTREAM_TIMEOUT,CANCELLED} && leaked_contexts=0 && next.marker=beta && active_slots_after=baseline。实测未登记 | 取消时序、资源计数和第二次标记，摘要未采集 | 未登记，复核人未签署 |
| T03、T06、T18 / A-READ-007 | TEST-A-READ-007 / EVID-A-READ-007 | 未绑定 | 自有、共享、合并及去重，见 PRD-WKG-02 第 20 章 | own={A1,A2} && shared={B1} && all={A1,A2,B1} && default={A1,A2,B1} && shared_only={B1} && count_B1=1 && B2_absent=true。实测未登记 | 双目录快照、去重键和输出清单，摘要未采集 | 未登记，复核人未签署 |
| T04、T05 / A-READ-008 | TEST-A-READ-008 / EVID-A-READ-008 | 未绑定 | 归属冲突与缺字段，见 PRD-WKG-02 第 20 章 | code=SCOPE_INCOMPLETE && contested_ids=0 && content_calls=0 && share_ids_used=0。实测未登记 | 异常行标记和空目标对照，摘要未采集 | 未登记，复核人未签署 |
| T05 / A-READ-009 | TEST-A-READ-009 / EVID-A-READ-009 | 未绑定 | 共享超时、拒绝与空列表，见 PRD-WKG-02 第 20 章 | all_timeout=SCOPE_INCOMPLETE && shared_denied=UPSTREAM_DENIED && shared_empty=NO_AVAILABLE_KB && own_ids={A1,A2} && own_shared_calls=0。实测未登记 | 各轮来源状态、调用次数与错误码，摘要未采集 | 未登记，复核人未签署 |
| T02、T03、T05、T18 / A-READ-010 | TEST-A-READ-010 / EVID-A-READ-010 | 未绑定 | 仅共享与合法零命中，见 PRD-WKG-02 第 20 章 | targets_1={A1,B1} && hits_2.ids={B1} && hit_marker=policy && result_3=NO_MATCH && posts_3=1 && result_4=NO_AVAILABLE_KB && posts_4=0。实测未登记 | 检索请求投影和引用标记，摘要未采集 | 未登记，复核人未签署 |
| T04、T05 / A-READ-011 | TEST-A-READ-011 / EVID-A-READ-011 | 未绑定 | 无效目标不出站，见 PRD-WKG-02 第 20 章 | denied_codes={ACCESS_DENIED} && invalid_rpc=-32602 && search_posts=0 && unauthorized_names=0。实测未登记 | 逐请求断言和无搜索计数，摘要未采集 | 未登记，复核人未签署 |
| T02、T05 / A-READ-012 | TEST-A-READ-012 / EVID-A-READ-012 | 未绑定 | 上游返回混入未知来源，见 PRD-WKG-02 第 20 章 | codes=[SCOPE_INCOMPLETE,SCOPE_INCOMPLETE,UPSTREAM_ERROR] && released_hits=0 && hidden_text_bytes=0。实测未登记 | 原生分类及两个输出通道的脱敏差异，摘要未采集 | 未登记，复核人未签署 |
| T03、T06、T18 / A-READ-013 | TEST-A-READ-013 / EVID-A-READ-013 | 未绑定 | 不同长度库续页，见 PRD-WKG-02 第 20 章 | p1_counts=[2,1] && p2_counts=[1,0] && distinct_docs=4 && final_cursor=null。实测未登记 | 页号、父库和受控文档标记，摘要未采集 | 未登记，复核人未签署 |
| T04、T07、T12 / A-READ-014 | TEST-A-READ-014 / EVID-A-READ-014 | 未绑定 | 过期、跨主体及撤销游标，见 PRD-WKG-02 第 20 章 | all_codes_in={CURSOR_INVALID,ACCESS_DENIED} && protected_fields=0 && B1_list_calls_after_denial=0。实测未登记 | 游标验证原因与撤权前后对照，摘要未采集 | 未登记，复核人未签署 |
| T06、T07 / A-READ-015 | TEST-A-READ-015 / EVID-A-READ-015 | 未绑定 | 逐库响应部分失败，见 PRD-WKG-02 第 20 章 | code=SCOPE_INCOMPLETE && complete=false && B1_advance=0 && A1_repeated_docs=0 && retry_B1_page=1。实测未登记 | 分库状态、续页与失败注入时点，摘要未采集 | 未登记，复核人未签署 |
| T03、T06、T18 / A-READ-016 | TEST-A-READ-016 / EVID-A-READ-016 | 未绑定 | 跨页阅读与 FAQ 引用，见 PRD-WKG-02 第 20 章 | per_doc_marks=[m1,m2,m3] && page1.truncated=true && page2.has_more=false && invented_pages=0 && faq.code=DOCUMENT_NOT_READY。实测未登记 | 来源 ID、分块顺序和截断标志，摘要未采集 | 未登记，复核人未签署 |
| T04、T07、T12 / A-READ-017 | TEST-A-READ-017 / EVID-A-READ-017 | 未绑定 | 旧文档与错误父库，见 PRD-WKG-02 第 20 章 | B1_visible_fields=0 && B1_chunk_calls=0 && A1.mark=m1 && prior_hits_reused=0。实测未登记 | 撤权生效点、元数据和分块出站记录，摘要未采集 | 未登记，复核人未签署 |
| T07、T12 / A-READ-018 | TEST-A-READ-018 / EVID-A-READ-018 | 未绑定 | 读分块中途收窄，见 PRD-WKG-02 第 20 章 | code=ACCESS_DENIED && content_bytes=0 && old_cursor_accepted=false && leaked_title_count=0。实测未登记 | 最终重验时序与对端实际接收长度，摘要未采集 | 未登记，复核人未签署 |
| T08、T09、T18 / A-WRITE-001 | TEST-A-WRITE-001 / EVID-A-WRITE-001 | 未绑定 | 三种选库来源，见 PRD-WKG-03 第 20 章 | resolved=[A2,A1,A1] && decisions=[explicit,default,unique] && attempts_per_operation=1 && shared_posts=0。实测未登记 | 三组目标、选择原因和原生请求，摘要未采集 | 未登记，复核人未签署 |
| T08 / A-WRITE-002 | TEST-A-WRITE-002 / EVID-A-WRITE-002 | 未绑定 | 共享目标和无效选择，见 PRD-WKG-03 第 20 章 | shared_posts=0 && denied_posts=0 && attachment_fetches=0 && url_fetches=0 && target_fallbacks=0 && other_kb_after=T0。实测未登记 | 三种入口逐目标计数和全部分库摘要，摘要未采集 | 未登记，复核人未签署 |
| T08、T10 / A-WRITE-003 | TEST-A-WRITE-003 / EVID-A-WRITE-003 | 未绑定 | 选库后权限收窄，见 PRD-WKG-03 第 20 章 | code=ACCESS_DENIED && post_count=0 && fallback_count=0 && source_after=T0。实测未登记 | 授权时点与写出记录，摘要未采集 | 未登记，复核人未签署 |
| T09、T18 / A-WRITE-004 | TEST-A-WRITE-004 / EVID-A-WRITE-004 | 未绑定 | 同名 Markdown 新增，见 PRD-WKG-03 第 20 章 | manual_posts=1 && request.status=publish && new_id!=old_id && hit_id=new_id && read_id=new_id && old_hash_after=old_hash_before。实测未登记 | 发布请求字段、原生 ID 和同名文档摘要，摘要未采集 | 未登记，复核人未签署 |
| T08、T09 / A-WRITE-005 | TEST-A-WRITE-005 / EVID-A-WRITE-005 | 未绑定 | 空内容或超限，见 PRD-WKG-03 第 20 章 | rpc=-32602 && manual_posts=0 && update_delete_calls=0 && business_after=T0。实测未登记 | 输入长度边界和方法计数，摘要未采集 | 未登记，复核人未签署 |
| T09、T10 / A-WRITE-006 | TEST-A-WRITE-006 / EVID-A-WRITE-006 | 未绑定 | 业务失败仍返回 HTTP 成功，见 PRD-WKG-03 第 20 章 | state=UNKNOWN && code=SUBMISSION_UNKNOWN && causes=[UPSTREAM_ERROR,INVALID_RECEIPT] && verified_count=0 && resend_count=0。实测未登记 | 原生响应分类与回执状态，摘要未采集 | 未登记，复核人未签署 |
| T09、T14、T18 / A-WRITE-007 | TEST-A-WRITE-007 / EVID-A-WRITE-007 | 未绑定 | 从各端传递原件，见 PRD-WKG-03 第 20 章 | clients=3 && valid_uploads=6 && bytes_hash_equal=true && all_readbacks=true && residue_after_cleanup=0 && originals_changed=0。实测未登记 | 端到端引用链、原件摘要、临时目录计数，摘要未采集 | 未登记，复核人未签署 |
| T08、T14 / A-WRITE-008 | TEST-A-WRITE-008 / EVID-A-WRITE-008 | 未绑定 | 引用越界或文件伪装，见 PRD-WKG-03 第 20 章 | file_posts=0 && symlinks_followed=0 && path_escape=0 && headers_leaked=0 && unauthorized_fetches=0。实测未登记 | 引用校验分类、网络与受控目录差异，摘要未采集 | 未登记，复核人未签署 |
| T10、T14 / A-WRITE-009 | TEST-A-WRITE-009 / EVID-A-WRITE-009 | 未绑定 | 下载中断与内容漂移，见 PRD-WKG-03 第 20 章 | file_posts=0 && cleanup_failed_event=1 && quarantined_readable=false && residue_after_retry=0。实测未登记 | 下载终止、隔离和清理确认时间，摘要未采集 | 未登记，复核人未签署 |
| T09、T14、T18 / A-WRITE-010 | TEST-A-WRITE-010 / EVID-A-WRITE-010 | 未绑定 | 允许来源的网页，见 PRD-WKG-03 第 20 章 | clients=3 && url_posts=3 && per_operation=1 && external_auth_headers=0 && verified_docs=3。实测未登记 | 受控站点脱敏请求、导入 ID 和读回，摘要未采集 | 未登记，复核人未签署 |
| T08、T14 / A-WRITE-011 | TEST-A-WRITE-011 / EVID-A-WRITE-011 | 未绑定 | 不允许的地址和策略缺失，见 PRD-WKG-03 第 20 章 | url_posts=0 && unauthorized_fetches=0 && codes_subset={URL_DENIED,FETCH_POLICY_MISSING} && source_after=T0。实测未登记 | 目标分类与提交计数，摘要未采集 | 未登记，复核人未签署 |
| T10、T14 / A-WRITE-012 | TEST-A-WRITE-012 / EVID-A-WRITE-012 | 未绑定 | 首次接收后发生跳转，见 PRD-WKG-03 第 20 章 | url_posts=1 && disallowed_fetch_count=0 && retrieval_verified=false && repeat_posts=0 && outcome_in={PROCESSING,FAILED,UNKNOWN}。实测未登记 | 抓取策略追踪、任务 ID 或未知回执，摘要未采集 | 未登记，复核人未签署 |
| T09、T10 / A-WRITE-013 | TEST-A-WRITE-013 / EVID-A-WRITE-013 | 未绑定 | 双击与并发重复，见 PRD-WKG-03 第 20 章 | op_rows=1 && posts=1 && distinct_accepted_ids=1 && final_doc_id=original_id && retried_after_restart=0。实测未登记 | 竞争时间线、唯一键结果及原生提交数，摘要未采集 | 未登记，复核人未签署 |
| T08、T10 / A-WRITE-014 | TEST-A-WRITE-014 / EVID-A-WRITE-014 | 未绑定 | 同号更改内容或目标，见 PRD-WKG-03 第 20 章 | conflict=IDEMPOTENCY_CONFLICT && other_subject=ACCESS_DENIED && additional_posts=0 && old_receipt_unchanged=true。实测未登记 | 摘要差异代号及增量调用数，摘要未采集 | 未登记，复核人未签署 |
| T10 / A-WRITE-015 | TEST-A-WRITE-015 / EVID-A-WRITE-015 | 未绑定 | 请求已发但响应丢失，见 PRD-WKG-03 第 20 章 | states=[UNKNOWN,UNKNOWN,ACCEPTED] && posts_each=1 && recovery_resends=0 && first_two_code=SUBMISSION_UNKNOWN。实测未登记 | 发送权、断点、重启和上游条数，摘要未采集 | 未登记，复核人未签署 |
| T09、T10、T18 / A-WRITE-016 | TEST-A-WRITE-016 / EVID-A-WRITE-016 | 未绑定 | 状态流转与人工查证，见 PRD-WKG-03 第 20 章 | mapped=[PROCESSING,PROCESSING,PROCESSING,PARSED] && verified_before_read=false && reconciled_count=1 && new_posts=0。实测未登记 | 原生状态、关联证明与运维事件，摘要未采集 | 未登记，复核人未签署 |
| T07、T10 / A-WRITE-017 | TEST-A-WRITE-017 / EVID-A-WRITE-017 | 未绑定 | 越权状态与同名歧义，见 PRD-WKG-03 第 20 章 | B1_fields=0 && B1_spans_calls=0 && reconciled_count=0 && state=UNKNOWN && retry_posts=0。实测未登记 | 授权对照、候选数量与待核原因，摘要未采集 | 未登记，复核人未签署 |
| T07、T10 / A-WRITE-018 | TEST-A-WRITE-018 / EVID-A-WRITE-018 | 未绑定 | 解析失败、服务撤权或未知枚举，见 PRD-WKG-03 第 20 章 | states=[FAILED,DENIED,UNRECOGNIZED] && verified_count=0 && return_on_revoke_bytes=0 && posts=0。实测未登记 | 原生错误分类、脱敏状态与请求数，摘要未采集 | 未登记，复核人未签署 |
| T09、T18 / A-WRITE-019 | TEST-A-WRITE-019 / EVID-A-WRITE-019 | 未绑定 | 逐端三类新增闭环，见 PRD-WKG-03 第 20 章 | matrix_cells=9 && verified=9 && all_same_id=true && wrong_kb=0 && verification_delta_A2=0 && verification_delta_B1=0。实测未登记 | 逐端逐类型操作表及目标与对照库快照，摘要未采集 | 未登记，复核人未签署 |
| T07、T09 / A-WRITE-020 | TEST-A-WRITE-020 / EVID-A-WRITE-020 | 未绑定 | 命中错误文档或读取前撤权，见 PRD-WKG-03 第 20 章 | false_verifications=0 && wrong_id_rejected=true && revoked_bytes=0 && write_posts=0。实测未登记 | 命中、实际父库与正文核对的布尔断言，摘要未采集 | 未登记，复核人未签署 |
| T09、T10 / A-WRITE-021 | TEST-A-WRITE-021 / EVID-A-WRITE-021 | 未绑定 | 索引暂不可查与观察窗耗尽，见 PRD-WKG-03 第 20 章 | at_deadline=UNVERIFIED && later=VERIFIED && additional_posts=0 && verify_after_revoke=false。实测未登记 | 观察时间线、调用次数及补证记录，摘要未采集 | 未登记，复核人未签署 |
| T01、T16 / A-OPS-001 | TEST-A-OPS-001 / EVID-A-OPS-001 | 未绑定 | 注册到撤销全链回查，见 PRD-WKG-04 第 20 章 | orphan_mutations=0 && missing_terminal=0 && duplicates=0 && denied.grant_version=published_version。实测未登记 | 管理事件、业务事件及关联查询投影，摘要未采集 | 未登记，复核人未签署 |
| T15、T16 / A-OPS-002 | TEST-A-OPS-002 / EVID-A-OPS-002 | 未绑定 | 事件冲突与伪造操作者，见 PRD-WKG-04 第 20 章 | conflict=AUDIT_CONFLICT && overwritten=0 && trusted_impersonations=0 && high_risk_mutations=0。实测未登记 | 不变摘要、冲突记录和拒绝结果，摘要未采集 | 未登记，复核人未签署 |
| T16 / A-OPS-003 | TEST-A-OPS-003 / EVID-A-OPS-003 | 未绑定 | 必要审计写入不可用，见 PRD-WKG-04 第 20 章 | local_fail_mutations=0 && local_fail_posts=0 && outbox_pending_before=1 && events_after_replay=1 && duplicate_events=0。实测未登记 | 同事务回滚和补送前后记录，摘要未采集 | 未登记，复核人未签署 |
| T16 / A-OPS-004 | TEST-A-OPS-004 / EVID-A-OPS-004 | 未绑定 | 区分请求、意图和出站，见 PRD-WKG-04 第 20 章 | requests=4 && unique_writes=1 && write_posts=1 && denied=1 && duplicate_increment=0 && missing_duration=0。实测未登记 | 样本条件与手工复算、时延观测表，摘要未采集 | 未登记，复核人未签署 |
| T15、T16 / A-OPS-005 | TEST-A-OPS-005 / EVID-A-OPS-005 | 未绑定 | 日志和交付证据防泄漏，见 PRD-WKG-04 第 20 章 | secret_hits=0 && raw_body_hits=0 && forbidden_label_count=0 && rejected_evidence=1。实测未登记 | 合成标记扫描结果与受限字段清单，摘要未采集 | 未登记，复核人未签署 |
| T16 / A-OPS-006 | TEST-A-OPS-006 / EVID-A-OPS-006 | 未绑定 | 监测接收端不可达，见 PRD-WKG-04 第 20 章 | audit_rows=1 && missing_window_marked=true && replayed_count=1 && final_total=1 && repeated_business=0。实测未登记 | 采集缺口、补送水位与去重计数，摘要未采集 | 未登记，复核人未签署 |
| T01、T15、T18 / A-OPS-007 | TEST-A-OPS-007 / EVID-A-OPS-007 | 未绑定 | 共享应用与个人正例，见 PRD-WKG-04 第 20 章 | dify_sets=[{B1},{B1}] && dify_principals={app-policy} && U01.A2=true && U02.A2=false && unattributed=0。实测未登记 | 真实应用入口、匿名操作记录及授权投影，摘要未采集 | 未登记，复核人未签署 |
| T15 / A-OPS-008 | TEST-A-OPS-008 / EVID-A-OPS-008 | 未绑定 | 自报用户无法扩权，见 PRD-WKG-04 第 20 章 | A2_content=0 && supplied_identity_applied=0 && forged_attribution=0 && raw_token_hits=0。实测未登记 | 两次业务请求、拒绝和可信主体来源，摘要未采集 | 未登记，复核人未签署 |
| T15、T16 / A-OPS-009 | TEST-A-OPS-009 / EVID-A-OPS-009 | 未绑定 | 多人访问时回收共享授权，见 PRD-WKG-04 第 20 章 | post_revoke_accepted=0 && post_revoke_bytes=0 && unaffected_personal_success=2 && missing_audit_links=0。实测未登记 | 撤销时序和三端复测记录，摘要未采集 | 未登记，复核人未签署 |
| T16、T17 / A-OPS-010 | TEST-A-OPS-010 / EVID-A-OPS-010 | 未绑定 | 回退后保留新撤权，见 PRD-WKG-04 第 20 章 | revived=0 && U01_read=true && U02_read=false && unknown_resends=0 && replay2_changes=0 && watermark=expected。实测未登记 | 备份、水位、旧引用和写入计数，摘要未采集 | 未登记，复核人未签署 |
| T16、T17 / A-OPS-011 | TEST-A-OPS-011 / EVID-A-OPS-011 | 未绑定 | 增量不完整时禁止开放，见 PRD-WKG-04 第 20 章 | code=RECOVERY_INCOMPLETE && serving=false && backed_up=true && old_access_success=0。实测未登记 | 缺口位置、阻断记录及未开放证明，摘要未采集 | 未登记，复核人未签署 |
| T16、T17 / A-OPS-012 | TEST-A-OPS-012 / EVID-A-OPS-012 | 未绑定 | 恢复中断和回滚失败，见 PRD-WKG-04 第 20 章 | code=RECOVERY_REQUIRED && recovery_target_open=false && deleted_backups=0 && old_live_delta=0 && recovery_case_count=1。实测未登记 | 受控故障记录、快照校验和接管工单，摘要未采集 | 未登记，复核人未签署 |
| T01、T16、T17 / A-OPS-013 | TEST-A-OPS-013 / EVID-A-OPS-013 | 未绑定 | 三端契约核对，见 PRD-WKG-04 第 20 章 | clients=3 && rw_tools=8 && ro_tools=5 && unapproved_changes=0 && unpinned_git=0 && build_id_count=1。实测未登记 | 候选摘要、逐端契约及依赖比对，摘要未采集 | 未登记，复核人未签署 |
| T01、T17 / A-OPS-014 | TEST-A-OPS-014 / EVID-A-OPS-014 | 未绑定 | 未经批准的契约变化，见 PRD-WKG-04 第 20 章 | code=CONTRACT_DRIFT && rejected_variants=3 && deployed_delta=0 && promoted=0。实测未登记 | 字段差异、依赖来源及发布拒绝记录，摘要未采集 | 未登记，复核人未签署 |
| T16、T17 / A-OPS-015 | TEST-A-OPS-015 / EVID-A-OPS-015 | 未绑定 | 候选替换或构建摘要丢失，见 PRD-WKG-04 第 20 章 | code=BUILD_UNBOUND && reused_cross_build=0 && gate_exit!=0 && previous_records_retained=true。实测未登记 | 候选身份和证据版本差异，摘要未采集 | 未登记，复核人未签署 |
| T01、T15、T16、T18 / A-OPS-016 | TEST-A-OPS-016 / EVID-A-OPS-016 | 未绑定 | 三端真实闭环与接收复核，见 PRD-WKG-04 第 20 章 | clients=3 && rw_cells=9 && verified_cells=9 && denied_shared_posts=0 && old_page_success=0 && verified_file_clients=3 && handoff_replay=true。实测未登记 | 逐端矩阵、复现轨迹和交接包摘要，摘要未采集 | 未登记，复核人未签署 |
| T01、T16、T18 / A-OPS-017 | TEST-A-OPS-017 / EVID-A-OPS-017 | 未绑定 | 缺测、缺证或人工上传替代，见 PRD-WKG-04 第 20 章 | invalid_fixtures=5 && rejected_fixtures=5 && nonzero_exits=5 && false_pass=0 && live_index_delta=0。实测未登记 | 隔离门禁输出、缺口清单与进程码，摘要未采集 | 未登记，复核人未签署 |
| T16、T18 / A-OPS-018 | TEST-A-OPS-018 / EVID-A-OPS-018 | 未绑定 | 合并途中中断或证据摘要不符，见 PRD-WKG-04 第 20 章 | code=EVIDENCE_INVALID && published_index_hash=T0 && gate_exit!=0 && records_lost=0 && duplicate_count=0。实测未登记 | 索引差异、摘要验证和重算报告，摘要未采集 | 未登记，复核人未签署 |

### 5.2 第二期预置出口

| EXIT 与 A | TEST 与 EVID | 环境、版本、时间 | 输入及操作 | Oracle 预期与实测 | 原始证据、摘要 | 结果、复核人 |
|---|---|---|---|---|---|---|
| EXIT-02-001 / M01，A 待绑定 | 未登记 | 未绑定 | 管理入口隔离，见 SB 6.2 D | 错误入口被拒。撤销一个管理系统不影响另一系统和合法业务连接。实测未登记 | 待取 两套管理凭证、互换入口与独立回收 | 无记录，安全岗待复核 |
| EXIT-02-002 / M02，A 待绑定 | 未登记 | 未绑定 | 管理越权，见 SB 6.2 D | 未授权操作无状态变化并留审计。高影响动作可追到受信操作身份。实测未登记 | 待取 职责范围、受信主体与零变更审计 | 无记录，安全岗待复核 |
| EXIT-02-003 / M03，A 待绑定 | 未登记 | 未绑定 | 用户同步，见 SB 6.2 D | 稳定 ID 唯一，重复不新建。停用后关联访问受阻，启用不恢复已撤销的权限。实测未登记 | 待取 重复前后主体 ID、启停及上游账号不变 | 无记录，身份管理员待复核 |
| EXIT-02-004 / M04，A 待绑定 | 未登记 | 未绑定 | 安全交付，见 SB 6.2 D | 获取列表无法读回密钥。重试不增发未知 Key，旧 Key 不能继续使用。实测未登记 | 待取 凭证数量、脱敏列表、轮换与撤销结果 | 无记录，密钥保管岗待复核 |
| EXIT-02-005 / M05，A 待绑定 | 未登记 | 未绑定 | 跨实例隔离，见 SB 6.2 D | 归属与缓存不混用，异常不切到另一实例。关联影响清晰。实测未登记 | 待取 同名库不同实例、连接和缓存对照 | 无记录，资源管理员待复核 |
| EXIT-02-006 / M06，A 待绑定 | 未登记 | 未绑定 | 有效范围预览，见 SB 6.2 D | 预览显示范围差异及原因，无越权元数据。非法默认或空配置不能发布。实测未登记 | 待取 受限目录、不可用原因与发布拒绝记录 | 无记录，授权管理员待复核 |
| EXIT-02-007 / M07，A 待绑定 | 未登记 | 未绑定 | 版本发布，见 SB 6.2 D | 草稿不生效，过期版本不覆盖，发布后及时收窄。撤销凭证不复活。实测未登记 | 待取 并发版本、冲突响应、现行策略及撤销历史 | 无记录，授权管理员待复核 |
| EXIT-02-008 / M08，A 待绑定 | 未登记 | 未绑定 | 空间凭证轮换，见 SB 6.2 D | 同空间合法切换后业务 Key 不变。归属不符拒绝，扩权需明确授权，失败不破坏仍有效的旧连接。实测未登记 | 待取 归属依据、影响预览及新旧映射摘要 | 无记录，上游资源岗待复核 |
| EXIT-02-009 / M09，A 待绑定 | 未登记 | 未绑定 | 审计与统计，见 SB 6.2 D | 可按请求和版本关联，指标与调用记录一致，日志及导出不含密钥、非必要正文。实测未登记 | 待取 手工对账、事件 ID、监控指标和脱敏扫描 | 无记录，审计岗待复核 |
| EXIT-02-010 / M10，A 待绑定 | 未登记 | 未绑定 | Portal 业务验收，见 SB 6.2 D | 全程经管理 API。三端继续使用原工具契约。回收后旧请求不能取数，未涉及连接保持可用。实测未登记 | 待取 操作者、请求与交接、真实回收及旧连接复测 | 无记录，Portal 业务代表待复核 |
| EXIT-02-011 / M11，A 待绑定 | 未登记 | 未绑定 | 升级与回退，见 SB 6.2 D | 同空间已有业务配置不变。合法调用可用，失效权限不复活，旧应用与数据版本兼容，管理故障不扩大业务权限。实测未登记 | 待取 升级回退前后、管理停机、三端回归和反向用例 | 待裁决，运营与三端代表待复核 |

### 5.3 通用受控证据登记

**受控证据登记**　每次真实执行以 RUN 号关联上表，以下长字段可放受控证据库。登记 URI 时禁止附带授权参数。

| 运行号、重跑来源 | PRD、REQ、A、TEST | 仓库、分支、SHA、工作区 | 构建、依赖、配置、端版本 | 命令或操作步骤、退出码、时间 | 预期、实际与前后差异 | EVID、文件摘要与受控路径 | 复核人和日期 |
|---|---|---|---|---|---|---|---|
| 暂无执行记录 | 未绑定 | 未绑定 | 未绑定 | 未执行，无退出码 | 无实测 | 无 | 待复核 |

## 6. 阶段结算、门禁与上线（SB 9.2）

### 6.1 阶段验收单

| 基线、阶段与候选版本 | 必需 A 总数及 PASS、FAIL、BLOCKED、SKIPPED、未测数量 | 未通过或未测清单 | 阶段结论 | PRD 门禁与退出码 | 证据、验收人、日期 |
|---|---|---|---|---|---|
| SB-WKG@2.1 / PH-01 / 未绑定 | 评审版 78 条定义，已登记执行结果 0 条，正式分母待批准 | 78 条无运行记录，T17～18 的出口设置待裁决 | 未结算 | 未执行 | 无归档 |
| SB-WKG@2.1 / PH-02 / 未绑定 | 正式分母待绑定，各结果尚未统计 | M01～M10 无绑定结果，M11 待裁决，首期复测未登记 | 未结算 | 未执行 | 无归档 |

正式分母未知时不填 0 或 100%。未完成必需反例时不得放行。实际结算依 SB 第 9 章，确认强制失败优先，其次判定必要条件缺失。无实际命令不得补写退出码。

### 6.2 按 PRD 登记发布门禁

| 分配号 | PRD@版本与候选版 | 牵头出口短号 | 必需验收和未通过项 | 执行结果与退出码 | 证据及复核 |
|---|---|---|---|---|---|
| PRD-WKG-01 | PRD-WKG-01@1.0，候选未绑定 | T04、T11、T12、T13 | 21 项定义，实测未登记 | 未执行，无退出码 | 第 5 节仅预编，未复核 |
| PRD-WKG-02 | PRD-WKG-02@1.0，候选未绑定 | T01、T02、T03、T05、T06、T07 | 18 项定义，实测未登记 | 未执行，无退出码 | 第 5 节仅预编，未复核 |
| PRD-WKG-03 | PRD-WKG-03@1.0，候选未绑定 | T08、T09、T10、T14 | 21 项定义，实测未登记 | 未执行，无退出码 | 第 5 节仅预编，未复核 |
| PRD-WKG-04 | PRD-WKG-04@1.0，候选未绑定 | T15、T16、T17、T18 | 18 项定义，实测未登记 | 未执行，无退出码 | 第 5 节仅预编，未复核 |
| PRD-WKG-05 | 未绑定 | M01、M02、M03、M04 | 未统计 | 未执行，无退出码 | 未登记 |
| PRD-WKG-06 | 未绑定 | M05、M08 | 未统计 | 未执行，无退出码 | 未登记 |
| PRD-WKG-07 | 未绑定 | M06、M07 | 未统计 | 未执行，无退出码 | 未登记 |
| PRD-WKG-08 | 未绑定 | M09 | 未统计 | 未执行，无退出码 | 未登记 |
| PRD-WKG-09 | 未绑定 | M10、M11 | 未统计 | 未执行，无退出码 | 未登记 |

### 6.3 发布与恢复记录

| 发布批次与阶段 | 目标、构建与部署范围 | 批准人、单号及窗口 | 迁移、恢复点与旧安全版 | 实际版本、时间与冒烟 | 监测、异常与回退 | 运营确认 |
|---|---|---|---|---|---|---|
| PH-01 未绑定 | 未登记 | 未登记 | 待核 | 未登记 | 未登记 | 未签收 |
| PH-02 未绑定 | 未登记 | 未登记 | 待核 | 未登记 | 未登记 | 未签收 |

## 7. 交接与遗留

| 交接与接收方 | 必需出口和范围 | 快照、版本和位置 | 待复核动作 | 例外、回退和到期 | 双方确认及日期 |
|---|---|---|---|---|---|
| HO-001 一期运营 | SB 6.1、10 | 未绑定 | 受控发放、三端复验、回收和恢复 | 待核 | 未签收 |
| HO-001 二期研发 | SB 6.1、10 | 未绑定 | 复用服务和数据，不重建身份、授权和审计 | 待核 | 未签收 |
| HO-002 平台运营与 Portal | SB 6.2、10 | 未绑定 | 全程代办、变更、回收及既有连接复验 | 待核 | 未签收 |

| 问题或缺口 | 影响出口 | 现状与最小解除条件 | 主责及复查时点 | 关闭证据 |
|---|---|---|---|---|
| 一期已关联四份 PRD，实际工程未绑定 | 两期 | 核对四卷第 28.1 节，绑定现有仓库、分支与实现差异，独立审批 | 研发负责人，立项前 | 待补 |
| 共享来源与上游权限 | T03～T07、M06 | 对照实际构建，提供仅共享、受限和撤权样本 | 上游负责人，联调前 | 待补 |
| 真实三端与受控附件 | T01、T09、T14、T18 | 锁定各端版本和文件路径，分别比对直传与人工中转 | 应用负责人，联验前 | 待补 |
| 归属、恢复和撤销时点 | T12、T16、M07、M08、M11 | 同异空间证明、恢复点和失效后正反测试 | 安全运维，候选前 | 待补 |
| Portal 代办与密钥交付 | M01～M04、M10 | 锁定管理身份、范围、可信操作者和交付记录 | Portal 负责人，联验前 | 待补 |
| 增列出口 | T17、T18、M11 | 评审决定纳入方式，保留既有必需约束 | 交付负责人，范围批准前 | 待裁决 |

## 8. 新需求查重与变更登记

**登记顺序**　先查 `主体 + 对象 + 动作 + 范围 + 期望结果`。命中既有 ITEM 时记录旧版能力与实际差异。未核明实现先保留待比对。以下为查重示例，不代表新建了示例中的需求或已派单。

| 收到的请求 | 查重命中 | 如何分流 | 要求的证据 |
|---|---|---|---|
| “只搜共享空间制度” | CAP-006、007，P1-07、08，PRD-WKG-02，T03 | 原范围。先核 scope 与共享连接，已实现则配置或修复 | 核 shared 目标，只有共享库也可返回 B1 |
| “给 Portal 加一个判断可写库的接口” | CAP-004、014，P1-05、P2-07，PRD-WKG-07，M06 | 首期范围服务负责判定，二期复用预览接口，只补确有差异的字段 | 预览与实际拒绝对照 |
| “个人停用以后老链接还能读” | RULE-006、010，P1-09，T07、T12 | 若原验收已承诺，按缺陷复现并回归 | 旧链接拒绝与未受影响用户对照 |
| “共享制度库允许保存修订” | RULE-005、EXCL-003 | 先提蓝图变更，原限制继续生效 | 正式裁决和更新后的范围，不能当普通缺陷 |

| 需求或缺陷单 | 主体、对象、动作和差异 | CAP、ITEM、原 PRD、现有版本 | 复用位置与证据 | 决定、主责与新增工作 | 出口与复验 | 审批或关闭 |
|---|---|---|---|---|---|---|
| 暂无实际登记 | — | — | — | — | — | — |

## 9. 版本登记

| 索引修订 | 引用基线 | 日期 | 本次变更 | 登记角色 |
|---|---|---|---|---|
| 2.1-r01 | BP-WKG@2.1、SB-WKG@2.1 | 2026-12-18 | 分配、入口查重及验收索引首版。无实际结算 | 网关交付负责人负责后续维护 |
| 2.1-r02 | BP-WKG@2.1、SB-WKG@2.1、PRD-WKG-01～04@1.0 | 2026-12-18 | 一期四卷及 12 项功能建立需求、验收和证据编号关联。此前 r01 按历史版本保留。无新增代码、实测、审批或发布结论 | 交付负责人，待评审 |

### 9.1 固定版本内容摘要

| 文件 | SHA-256 | 适用性 |
|---|---|---|
| BP-WKG-v2.1.md | `f3e6cc055e9d2fed3a9370dbd7aab4173792eb015c20b29b37148ee74ad5926d` | 上游蓝图评审版 |
| SB-WKG-v2.1.md | `735f8b6679df9f41e1b8215f1a8ed9cc6d9e22f43d4d9e38dff08662d8e7d7fc` | 上游阶段基线评审版 |
| DI-WKG-v2.1.md | `70cfb7830d388ad84c050b334a3e782d9b86a7afda133398feb1824ec703220b` | 前版 r01，下游更新沿用原文件标识 |
| PRD-WKG-01-v1.0.md | `821ae387070adcf943705a0a4898a3ec223ba0297e3d63db6b87e33bdd280e22` | PRD-WKG-01@1.0 REVIEW |
| PRD-WKG-02-v1.0.md | `92b3b2ba33d7822033d7ccfe1284b183bbd847ee8d556326144124dca7c6349e` | PRD-WKG-02@1.0 REVIEW |
| PRD-WKG-03-v1.0.md | `def55bc0606f673f11041eb00a5d9bf801d03e8eb9fe9e30e03cedef7b8b3550` | PRD-WKG-03@1.0 REVIEW |
| PRD-WKG-04-v1.0.md | `7190e6641a2a49a4eadd459ad178d2c90073fac1d859829d60347c68796ae142` | PRD-WKG-04@1.0 REVIEW |
