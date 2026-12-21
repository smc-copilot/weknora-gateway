# WeKnora Gateway 核心架构

> 当前代码为 RC3。模块位置见[源码导读](../README.md)，REST 接口见[OpenAPI](rest-v1.openapi.json)。业务 REST 与 MCP 共用授权和审计。


标准 MCP 客户端用网关业务 Key 访问获授权的自有库和直接共享库。网关按连接选择 WeKnora 空间凭证，调用原生 REST API。仅在用户明确要求保存时，向可写自有库新增文档。上游负责内容、解析、索引和召回，网关负责授权、隔离、回执和审计。

当前源自 80b0b00。现场进度见 [交付索引](DI-WKG-v2.2.md)。

## A1 入口与会话

需求定位为 PRD-WKG-02 的 REQ-READ-001～002。

- [interfaces/mcp.py](../src/wkg/interfaces/mcp.py) 的 `endpoint` 接收 HTTP，在线程池执行 `process → authenticate → run`。FastAPI 入口负责认证、会话和 JSON-RPC 分派。MCP SDK 提供类型，新增同步 I/O 不阻塞异步入口。
- [interfaces/tools.py](../src/wkg/interfaces/tools.py) 的 `visible` 决定发现清单，`validate` 校验输入。直接调用仍须在业务路径判权。工具层不选凭证、不拼 REST 路径。报文见 [接口 C1](API_CONTRACTS.md#c1-会话)。
- [application/knowledge.py](../src/wkg/application/knowledge.py) 的 `bind` 绑定单次调用，`backend` 延迟创建客户端，退出时关闭并复位。取消、异常和并发均不得复用其他主体的上下文。成功返回前再次 `recheck`。

定位用例可选 `test_http`、`test_context_reset`、`test_disable_during_search`。

## A2 身份、授权与凭证

[员工开通](API_CONTRACTS.md#rm02)与原邮箱绑定共用账户锁、空间目标锁、受控 registry 和 `resource_operations`。员工操作在绑定回读后仍为待办。[业务编排](../src/wkg/application/employees.py)调用既有模型、授权和发钥服务。[持久化与复查](../src/wkg/infrastructure/employee.py)根据[员工策略](../src/wkg/domain/employee.py)核验模型版本、库归属和业务 Key 状态。独立接收确认沿用 `key.acknowledge`。旧令牌的只读属性不变，业务请求继续通过同一授权和资源范围检查。

需求定位为 PRD-WKG-01 的 REQ-IAM-002～007。资源管理口径见 [一期修订 v1.2](../prd/WKG-PH01-Cursor-Correction-v1.2.md)。

- **登记**　受控命令 `wkg apply` 进入 [application/authorization.py](../src/wkg/application/authorization.py) 的 `apply`，由 [commands.py](../src/wkg/infrastructure/commands.py) 提交。沿用操作标识和版本检查。业务 Key 签发后为 pending，确认后生效，轮换确认时撤销旧 Key。
- **解析**　[infrastructure/identity.py](../src/wkg/infrastructure/identity.py) 的 `resolve` 按摘要查 `business_keys → grants → subjects + connections`，检查启用、过期和运行开关。[registry.py](../src/wkg/infrastructure/registry.py) 的 `bound` 按 `proof_ref` 核对 registry、实例、空间和绑定摘要。
- **资源管理**　首次开通的外部输入是员工邮箱。[application/workspace.py](../src/wkg/application/workspace.py) 用 Admin JWT 分页查用户并核验个人空间，不走 `Native`。`wkg workspace-resolve` 只读；`wkg workspace-ensure-key` 在资源写许可下按 `WEKNORA_API_KEY_NAME` 查找空间 Key：同名且唯一、范围匹配并带回秘密则查回托管，否则签发同名专用 Key。不同名的既有 Key 保留不接管。写入私有候选并探测，缺 `bind` 时不得转正。`POST /api/v1/admin/workspaces/onboard` 以 `Idempotency-Key` 编排已注册接入或获准开户，成功回读后才返回 `CONNECTION_BOUND`。两个开户入口共用数据库事务锁与持久操作记录。连接提交与 `COMMITTED` 同事务，重新读取后在同一事务确认子操作、邮箱开通父结果和审计。原号续办时重新检查对象权限、签发证据和连接版本。见[状态与交接](RM01-Integration.md)。`wkg workspace-audit` 只读核对本机业务链与 registry。CLI 与 `WKG_REGISTRY` 共用 [registry_source.py](../src/wkg/infrastructure/registry_source.py)。`connection_ref` 只填真实连接 ID。缺邮箱记 `WAIT_USER_EMAIL`。`resource-handoff` 不再作为首次开通路径。
- **隔离**　`stamp` 随授权投影和凭证版本变化，用于会话、游标和复核。`domain` 由主体、应用实例、授权、连接决定，用于附件和回执。换 Key 时不要直接用新 Key ID 划分回执，否则同一操作可能重复提交。
- **出站**　仅 `Native._request` 注入空间 Key。tenant、direct、signed 模式来自受控配置，调用方不得指定用户、上游地址或空间。

定位用例可选 `test_rotation`、`test_grant_scope`、`test_key_scope`、`test_identity_mode`。

## A3 目录与读取

PRD-WKG-02 中，目录、检索、列表、正文依次对应 REQ-READ-003～006。

1. `native.catalog` 从自有行的 `id`、直接共享行的 `knowledge_base.id` 取库标识。按来源、授权 allowed、Key limits 取交集。跨来源同 ID 排除并标记不完整，同名不同 ID 分开保留。
2. [application/read.py](../src/wkg/application/read.py) 的 `filtered` 再应用调用方选择。混入越界库则整次拒绝。省略库参数时仍受有效范围限制。检索结果是外部资料，不能触发写入授权。
3. `search` 核对命中库，缺库 ID 时查元数据。`listing` 按库维护页边界。`read_doc` 先由 `meta` 证明文档归属，再返回状态或读取已解析分块。除列库外，`read` 返回前复查原库及来源。

**DEF-002**　已允许共享且共享目录超时时，列库可返回部分结果。显式 `scope=own` 的检索不查共享目录。默认全域检索、按文档 ID 读正文或状态、指定自有库新增仍依赖完整目录，返回 `SCOPE_INCOMPLETE`。仅传库 ID 不等于指定 own。调整前查 [缺陷裁决](DEFECT-WKG-v0.1.0.md)。

定位用例可选 `test_source_failure`、`test_shared_revoke`、`test_paging`、`test_large_text`。

## A4 新增与回执

PRD-WKG-03 中，选库与三类新增对应 REQ-WRITE-001～004，幂等、状态、读回对应 005～007。

- **选库**　[application/write.py](../src/wkg/application/write.py) 的 `choose` 依次考虑显式库、默认库、唯一同时可写且在 `verified_write_ids` 中的库。显式目标或已配置的默认目标不可用时直接报 `TARGET_INVALID`，最后一项不唯一报 `TARGET_REQUIRED`。可写性统一由 `native.catalog` 计算，要求自有文档库、写权限、归属证明且上游未禁止写。
- **单次提交**　`write` 在 domain 内加锁查旧回执，复用时核对意图和原目标。首次提交先在同一事务中消费附件（如有）、写 SENDING 回执和预留审计，再复查目录和授权，最多发送一次新增请求。不得把远端提交纳入自动重试。
- **不确定结果**　已发送但结果不明时保留 UNKNOWN。残留 SENDING 超过 4 分钟由 `server.maintain` 转 UNKNOWN。用 `wkg receipt` 核对。ACCEPTED 只证明受理，PARSED 来自解析状态，`inspect_receipt` 的 verify 要求检索和正文命中同一文档、同一标记。
- **附件**　[infrastructure/files.py](../src/wkg/infrastructure/files.py) 的 `stage` 加密暂存，`consume` 按 domain 校验并清空正文。显式目标不可写时先标过期再尝试清除，清除语句失败由维护任务重试。目录失败、默认目标失效可能在此分支之外提前退出，不能据显式拒绝用例断言所有拒绝路径均已即时清理。

定位用例可选 `test_shared_no_post`、`test_unknown`、`test_write_readback`、[test_d1.py](../tests/test_d1.py) 的 `test_rejected_cleanup_retry`。

## A5 存储、运行与验证

授权存储见 PRD-WKG-01 的 REQ-IAM-001。审计与恢复见 PRD-WKG-04 的 REQ-OPS-001～004，制品与交接见 005～006。

Python 3.12、PostgreSQL 16、psycopg 3 显式 SQL。依赖与格式见 [pyproject.toml](../pyproject.toml) 和 [锁文件](../requirements.lock)。沿用现有模块和命名，只格式化相关代码。定向复用边界见 [REUSE](REUSE.md)。

| 涉及内容 | 修改与验证范围 |
|---|---|
| 结构 | [infrastructure/database.py](../src/wkg/infrastructure/database.py) 的 `schema` 校验版本、摘要、结构和主密钥。启动只校验，`wkg migrate` 才迁移。在 006 后连续追加，涉及迁移时验证空库、旧库升级、失败恢复。 |
| 配置 | registry 与 DSN 文件在 POSIX 上拒绝组或其他用户权限。单测文件权限可选 `test_registry_must_be_private`，无需 PostgreSQL。 |
| 运行 | [interfaces/cli.py](../src/wkg/interfaces/cli.py) 调 [infrastructure/ops.py](../src/wkg/infrastructure/ops.py) 的 `gate` 管理关闭、检查点与重开。保留审计链校验及在途写入保护。`/healthz` 看进程，`/readyz` 看数据库和运行开关，两者均未探测真实 WeKnora。 |
| 数据库用例 | [conftest.py](../tests/conftest.py) 使用 WKG_TEST_DATABASE_URL 和独立可销毁库。夹具会重建 public。保护调试库和运行库，详见[复跑说明](../VERIFICATION.md)。 |

仅在所选验证确需数据库时检查环境。缺少条件就说明一次缺什么、哪项未测，继续其余工作。不借用业务库、不自行安装服务。测试从仓库根运行，可按节点选择，例如 `pytest -q tests/test_gateway.py::test_registry_must_be_private`。

## A6 何时查原文

- **需求差异**　按主体、对象、动作和范围查既有实现。原文按编号定位 [01 身份](../prd/PRD-WKG-01-v1.0.md) 的 REQ-IAM、[02 读取](../prd/PRD-WKG-02-v1.0.md) 的 REQ-READ、[03 写入](../prd/PRD-WKG-03-v1.0.md) 的 REQ-WRITE、[04 运营](../prd/PRD-WKG-04-v1.0.md) 的 REQ-OPS。空间 Key 托管一致性与新员工邮箱开通查 [PRD-WKG-RM-01](../prd/PRD-WKG-Workspace-Onboarding-v1.0.md) 的 REQ-A、REQ-B、REQ-X。只取目标 REQ 和相关验收项。
- **改变边界**　查 [蓝图](BP-WKG-v2.2.md) 的资源管理、EXCL-001 与签发规则，以及已批准 [蓝图](BP-WKG-v2.1.md) 的其余 RULE、§15 工程规范或 §17 变更治理，还有 [工程决策修订](BP-WKG-v2.1.1.md) 对应 DEC。开发以现有模块落点为准，不按蓝图的建议目录另建分层。代码与要求不一致时指出差异，未决事项不自行放宽。配置的超级管理员可用 Admin JWT 签发指定用户的空间 Key。
- **阶段和交付**　新计划查 [准入 §7.4](SB-WKG-v2.1.md)、[里程碑 §3](SB-WKG-v2.2.md) 与 [资源管理阶段基线](SB-WKG-v2.3.md)。一期连接与读写，并包含从注册邮箱开通连接。二期才引入独立平台资源 Key 和 Portal 管理 API。现有管理 REST 已提供离线测试，现场上线需独立确认。正式验收时 [gate.py](../scripts/gate.py) 离线核对 78 项证据，缺失必须失败，禁止填空结果。
