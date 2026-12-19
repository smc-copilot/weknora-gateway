# PRD 与 v0.1.0 差异

**2026-12-18**　｜　需求正文仍是 `prd/PRD-WKG-01`～`04` 的 V1.0　｜　不降低其中的 MUST

状态只用三种：

- **核心路径已有**：本地模拟可以走到该需求的主路径。正式环境和反例证据仍缺。
- **部分实现**：主路径不完整，或已知行为与 PRD 不一致。
- **未开始**：本期源码没有该入口。

| 需求 | 状态 | 源码 | 差额 |
|---|---|---|---|
| REQ-IAM-001 可重建的授权存储 | 部分实现 | `001.sql`、`core.schema` | 已验证 001→002、失败回滚及 D0 备份恢复，生产演练待做 |
| REQ-IAM-002 登记个人与应用 | 部分实现 | `admin.py` subject.sync、`workspace.py` | 无企业身份源和停用事件。邮箱解析已有合成用例，真实 WeKnora 未查 |
| REQ-IAM-003 业务 Key | 核心路径已有 | `admin.py`、`auth.resolve` | 交付落在私有文件。真实接收确认未做 |
| REQ-IAM-004 托管空间连接 | 部分实现 | `native.registry`、`workspace.py` | 合成路径可在无映射时签发或复用专用 Key 并写 registry。真实签发、数据库 `connection.bind` 未做 |
| REQ-IAM-005 生效授权 | 核心路径已有 | grants 与 `catalog` | 真实目录和限库样本未做 |
| REQ-IAM-006 外部主体 | 核心路径已有 | tenant / direct / signed | 三种模式只在模拟上游验证 |
| REQ-IAM-007 撤销与停用 | 核心路径已有 | `admin.py`、`auth` 过期条件 | 无真实旧会话复测 |
| REQ-READ-001 八工具入口 | 核心路径已有 | `tools.py`、`server.py` | 无 Octop、Hermes、Dify |
| REQ-READ-002 请求隔离 | 核心路径已有 | `context.py`、会话表 | 无两把真实 Key 的持续并发 |
| REQ-READ-003 自有与共享目录 | 部分实现 | `native.catalog` | 真实共享关系未做。共享失败时的降级见 DEF-002 |
| REQ-READ-004 多库检索 | 核心路径已有 | `read.search` | 无真实召回和排序 |
| REQ-READ-005 文档列表 | 部分实现 | `read.listing` | 无大目录和真实分页 |
| REQ-READ-006 父库与正文 | 部分实现 | `read.read_doc` | 无真实 PDF、DOCX、FAQ |
| REQ-WRITE-001 唯一自有目标 | 部分实现 | `write.choose` | 共享目录失败时，明确的自有目标也会被拒绝。见 DEF-002 |
| REQ-WRITE-002 新增 Markdown | 核心路径已有 | `dispatch.create_knowledge_from_text` | 无真实文档 ID 与读回 |
| REQ-WRITE-003 附件与清理 | 部分实现 | `files.py`、`server.maintain` | 已验证显式目标拒绝立即清除及单次 SQL 故障补偿。见 DEF-001。三端附件通道未做 |
| REQ-WRITE-004 网页导入 | 部分实现 | `files.checked_url` | 默认关闭。无实际抓取端复核 |
| REQ-WRITE-005 一次提交 | 核心路径已有 | receipts | 无真实超时对账 |
| REQ-WRITE-006 状态与未知提交 | 部分实现 | `write.inspect_receipt` | 无上游解析失败样本 |
| REQ-WRITE-007 写后读回 | 部分实现 | `retrieval_verified` | 标记来自本地回执，不是真实召回 |
| REQ-OPS-001 审计关联 | 部分实现 | events | 无跨系统审批号 |
| REQ-OPS-002 脱敏观测 | 核心路径已有 | `test_audit` | 无生产留存策略 |
| REQ-OPS-003 应用与个人分离 | 核心路径已有 | subject.kind | 无真实共享应用 |
| REQ-OPS-004 恢复不丢撤权 | 部分实现 | 审计链与 schema 摘要 | 已做隔离库升级回退，生产恢复待验 |
| REQ-OPS-005 制品与兼容 | 部分实现 | wheel、`requirements.lock` | 无发布签名和消费者版本 |
| REQ-OPS-006 三端交接 | 未开始 | `scripts/gate.py` 只检查证据是否存在 | 78 项证据缺失，门禁失败 |

第二阶段的管理 REST、平台资源 Key 和 Portal 代办没有实现，不在上表逐条展开。
