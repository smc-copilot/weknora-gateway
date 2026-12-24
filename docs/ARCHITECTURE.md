# 架构与源码导航

业务 REST 和 MCP 共享知识服务与授权。管理 REST 使用独立的管理身份和动作范围。部署单元为一个 Python wheel。进程由 [server.py](../src/wkg/server.py) 导出 `wkg.server:app`，[bootstrap.py](../src/wkg/bootstrap.py) 组装依赖。

| 修改目标 | 入口及边界 |
|---|---|
| 新增或调整对外协议 | [业务 REST](../src/wkg/interfaces/rest.py)、[管理 REST](../src/wkg/interfaces/admin.py)、[MCP](../src/wkg/interfaces/mcp.py) 处理传输和鉴权。路由到已有应用服务 |
| 调整操作步骤及重试条件 | [application](../src/wkg/application/) 编排知识访问、员工开通、模型及授权。新协议复用原业务判断 |
| 调整业务约束 | [domain](../src/wkg/domain/) 校验输入、结果、范围、模型和员工策略，保持与 HTTP 细节分离 |
| 上游版本适配 | [weknora](../src/wkg/weknora/) 处理用户、空间、凭证、模型及知识接口。身份和地址由受控连接决定 |
| 调整持久化或审计 | [infrastructure](../src/wkg/infrastructure/) 负责事务、文件、身份、回执、审计及远端操作进度。[SQL](../src/wkg/migrations/) 只追加 |

## A1 入口与会话

需求定位为 PRD-WKG-02 的 REQ-READ-001～002。

- [interfaces/mcp.py](../src/wkg/interfaces/mcp.py) 的 `endpoint` 接收 HTTP，在线程池执行 `process → authenticate → run`。FastAPI 入口负责认证、会话和 JSON-RPC 分派。MCP SDK 提供类型，新增同步 I/O 不阻塞异步入口。
- [interfaces/tools.py](../src/wkg/interfaces/tools.py) 的 `visible` 决定发现清单，`validate` 校验输入。直接调用仍须在业务路径判权。工具层不选凭证、不拼 REST 路径。报文见 [业务接入](API_CONTRACTS.md)。
- [application/knowledge.py](../src/wkg/application/knowledge.py) 的 `bind` 绑定单次调用，`backend` 延迟创建客户端，退出时关闭并复位。取消、异常和并发均不得复用其他主体的上下文。成功返回前再次 `recheck`。

定位用例可选 `test_http`、`test_context_reset`、`test_disable_during_search`。

## A2 身份、授权与凭证

管理端 [两个员工场景](RESOURCE_MANAGEMENT.md) 由 [admin](../src/wkg/interfaces/admin.py) 鉴权，[Management](../src/wkg/application/management.py) 分派，[Personal](../src/wkg/infrastructure/facade.py) 复用账户锁、空间目标锁、用户名与邮箱核验与绑定回读。工号、邮箱与管理身份按实例绑定。未决创建先查原目标，不能盲发。

[实例登记](../src/wkg/infrastructure/instances.py)在 H1 校验后将规范化地址的校验值、稳定的 `target_ref`、启用状态和版本写入既有受完整性保护的控制记录。探测不写登记。仅有地址校验值的早期登记在空站点使用实例标签作为稳定目标。所有路径都保留员工身份、地址与授权范围的幂等检查，禁止依据重试重写已存指纹。

[启动组装](../src/wkg/bootstrap.py)只对 `employee.ensure`、`employee.models` 选择[日常办理许可](../src/wkg/infrastructure/approval.py)。两者按管理身份选择实例，核对地址、登记及启用状态，不合成 H1 批准结果。一次请求复用同一许可快照，写入前重查登记版本、配置与身份。实例在请求中停用再启用也会使原快照失效。实例版本参与请求内检查，独立于跨请求的员工幂等标识。其他受控操作继续核验其 H1。

[个人 Key 托管](../src/wkg/infrastructure/personal_keys.py)在同一事务保存加密副本、摘要、启用的动态授权及员工绑定。密文由主密钥派生的独立密钥保护。仅原受权身份可回读有效 Key。旧低层签发仍独立签收。

[模型编排](../src/wkg/application/employees.py) 独立回读四角色。旧 onboard 只核验已有库。日常 ensure 和 models 均不建库。

需求定位为 PRD-WKG-01 的 REQ-IAM-002～007。资源管理口径见 [一期修订 v1.2](../prd/WKG-PH01-Cursor-Correction-v1.2.md)。

- **登记**　受控命令 `wkg apply` 进入 [application/authorization.py](../src/wkg/application/authorization.py) 的 `apply`，由 [commands.py](../src/wkg/infrastructure/commands.py) 提交。沿用操作标识和版本检查。该命令签发的业务 Key 为 pending，确认后生效，轮换确认时撤销旧 Key。
- **解析**　[infrastructure/identity.py](../src/wkg/infrastructure/identity.py) 的 `resolve` 按摘要查 `business_keys → grants → subjects + connections`，检查启用、过期和运行开关。[registry.py](../src/wkg/infrastructure/registry.py) 的 `bound` 按 `proof_ref` 核对 registry、实例、空间和绑定摘要。
- **资源管理**　[workspace.py](../src/wkg/application/workspace.py) 在管理面核实用户与个人空间。受控的 [registry 来源](../src/wkg/infrastructure/registry_source.py) 和 [本机托管检查](../src/wkg/infrastructure/custody_audit.py) 分别负责选定文件和核验证据。遇到同名但归属、权限、范围、秘密或探测不符合约束的 Key，必须停下，禁止直接另签。
- **管理范围**　[resources.guard](../src/wkg/infrastructure/resources.py) 等检查管理动作与目标范围。实例选择受 [instances.py](../src/wkg/infrastructure/instances.py) 约束。换钥及旧钥退役由 [rotation.py](../src/wkg/infrastructure/rotation.py) 分步处理。启用前先核对连接、版本、批准和远端归属。
- **隔离**　`stamp` 随授权投影和凭证版本变化，用于会话、游标和复核。`domain` 由主体、应用实例、授权、连接决定，用于附件和回执。换 Key 时不要直接用新 Key ID 划分回执，否则同一操作可能重复提交。
- **出站**　仅 `Native._request` 注入空间 Key。tenant、direct、signed 模式来自受控配置，调用方不得指定用户、上游地址或空间。

定位用例可选 `test_rotation`、`test_grant_scope`、`test_key_scope`、`test_identity_mode`。

## A3 目录与读取

PRD-WKG-02 中，目录、检索、列表、正文依次对应 REQ-READ-003～006。

1. `native.catalog` 从自有行的 `id`、直接共享行的 `knowledge_base.id` 取库标识。按来源、授权 allowed、Key limits 取交集。跨来源同 ID 排除并标记不完整，同名不同 ID 分开保留。
2. [application/read.py](../src/wkg/application/read.py) 的 `filtered` 再应用调用方选择。混入越界库则整次拒绝。省略库参数时仍受有效范围限制。检索结果是外部资料，不能触发写入授权。
3. `search` 核对命中库，缺库 ID 时查元数据。`listing` 按库维护页边界。`read_doc` 先由 `meta` 证明文档归属，再返回状态或读取已解析分块。除列库外，`read` 返回前复查原库及来源。

**DEF-002**　已允许共享且共享目录超时时，列库可返回部分结果。显式 `scope=own` 的检索不查共享目录。默认全域检索、按文档 ID 读正文或状态、指定自有库新增仍依赖完整目录，返回 `SCOPE_INCOMPLETE`。仅传库 ID 不等于指定 own。调整前查 [缺陷裁决](archive/DEFECT-WKG-v0.1.0.md)。

定位用例可选 `test_source_failure`、`test_shared_revoke`、`test_paging`、`test_large_text`。

## A4 新增与回执

PRD-WKG-03 中，选库与三类新增对应 REQ-WRITE-001～004，幂等、状态、读回对应 005～007。

- **选库**　[choose](../src/wkg/domain/knowledge.py) 对动态员工要求显式 ID，旧授权保留既有选择逻辑。写请求发送前复核，未知结果先查回执。
- **单次提交**　`write` 在 domain 内加锁查旧回执，复用时核对意图和原目标。首次提交先在同一事务中消费附件（如有）、写 SENDING 回执和预留审计，再复查目录和授权，最多发送一次新增请求。不得把远端提交纳入自动重试。
- **不确定结果**　已发送但结果不明时保留 UNKNOWN。残留 SENDING 超过 4 分钟由 `server.housekeeping` 调用 `sessions.maintain` 转 UNKNOWN。用 `wkg receipt` 核对。ACCEPTED 只证明受理，PARSED 来自解析状态，`inspect_receipt` 的 verify 要求检索和正文命中同一文档、同一标记。
- **附件**　[infrastructure/files.py](../src/wkg/infrastructure/files.py) 的 `stage` 加密暂存，`consume` 按 domain 校验并清空正文。显式目标不可写时先标过期再尝试清除，清除语句失败由维护任务重试。目录失败、默认目标失效可能在此分支之外提前退出，不能据显式拒绝用例断言所有拒绝路径均已即时清理。

定位用例可选 `test_shared_no_post`、`test_unknown`、`test_write_readback`、[test_d1.py](../tests/test_d1.py) 的 `test_rejected_cleanup_retry`。

## A5 存储、运行与验证

授权存储见 PRD-WKG-01 的 REQ-IAM-001。审计与恢复见 PRD-WKG-04 的 REQ-OPS-001～004，制品与交接见 005～006。

Python 3.12、PostgreSQL 16、psycopg 3 显式 SQL。依赖与格式见 [pyproject.toml](../pyproject.toml) 和 [锁文件](../requirements.lock)。沿用现有模块和命名，只格式化相关代码。定向复用边界见 [复用登记](archive/REUSE.md)与[许可原文](../third_party/Dispatch-LICENSE)。

| 涉及内容 | 修改与验证范围 |
|---|---|
| 结构 | [infrastructure/database.py](../src/wkg/infrastructure/database.py) 的 `schema` 校验版本、摘要、结构和主密钥。启动只校验，`wkg migrate` 才迁移。在 007 后连续追加，涉及迁移时验证空库、旧库升级、失败恢复。 |
| 配置 | registry 与 DSN 文件在 POSIX 上拒绝组或其他用户权限。单测文件权限可选 `test_registry_must_be_private`，无需 PostgreSQL。 |
| 运行 | [CLI](../src/wkg/interfaces/cli.py) 调 [ops.gate](../src/wkg/infrastructure/ops.py) 管理关闭、检查点和重开。就绪检查还覆盖已启用连接的本地凭证。上线与日志详见[运维](OPERATIONS.md)。 |
| 数据库用例 | [conftest.py](../tests/conftest.py) 使用 WKG_TEST_DATABASE_URL 和独立可销毁库。夹具会重建 public。保护调试库和运行库，详见[复跑说明](RELEASE.md)。 |

仅在所选验证确需数据库时检查环境。缺少条件就说明一次缺什么、哪项未测，继续其余工作。不借用业务库、不自行安装服务。测试从仓库根运行，可按节点选择，例如 `pytest -q tests/test_gateway.py::test_registry_must_be_private`。

## A6 资源状态与核对依据

| 需要判断什么 | 查哪份记录 | 不能用来替代它的结果 |
|---|---|---|
| 实例是否允许员工办理 | 已登记且启用的实例控制记录，核对规范化地址和请求开始时的版本 | 探针成功、单独设置固定地址或旧业务连接可用 |
| 某员工对应哪个目标 | [工号与邮箱绑定](../src/wkg/infrastructure/facade.py)或[历史目录](../src/wkg/infrastructure/directory.py)中的可信资料加上游用户、个人空间与成员实况 | 一个邮箱字符串或管理员自己的空间 |
| 空间 Key 已托管并能访问该连接 | `workspace_ops`、`connections` 与 registry 中 `proof_ref` 的有效条目，核对原生 Key ID 和绑定 | 只有候选密钥、HTTP 200 或新库空记录 |
| 员工个人 Key 可交付 | [托管记录](../src/wkg/infrastructure/personal_keys.py)、管理身份、员工映射、连接及 Key 现态 | 仅凭邮箱、历史摘要、模型状态 |
| 员工可以调用 | 已启用的身份、授权、Key、连接、绑定和当前上游权限 | 仅有开通回执、模型状态或历史目录 |
| 空间模型已配置 | [模型配置](../src/wkg/application/models.py)、`model_rollouts` 和上游四个角色回读 | 日志中的请求成功或全局供应商密钥 |
| 文件已经进入知识库并可检索 | [receipts.py](../src/wkg/infrastructure/receipts.py)、同库同文档的状态、实际命中与正文标记 | 只看提交响应或解析完成 |
| 撤权已经生效 | 当前授权、会话复核、拒绝响应和上游调用次数 | 旧的工具清单 |

管理操作用 `resource_operations` 记录阶段。跨系统动作与本地事务分别核对，结果不明时保留原号。密钥和正文不进业务日志。[结构化事件](../src/wkg/interfaces/telemetry.py)用于定位请求，[审计链](../src/wkg/infrastructure/audit.py)用于核对操作顺序和恢复检查点。

范围与冲突查[产品基线](PRODUCT.md)，部署查[运维](OPERATIONS.md)，放行查[验证与发布](RELEASE.md)。需要查当时要求时，按 REQ-IAM、REQ-READ、REQ-WRITE、REQ-OPS 回到 [PRD 原文](../prd/)。

## RM05 员工动态权限与数据关系

[007.sql](../src/wkg/migrations/007.sql) 保留原授权。subjects 与 connections 各可对应多条 grants。一个 grant 可以关联多把 business_keys。grants.scope_kind 默认为 legacy。employee_dynamic 要求且只允许一条 employee_grant_binding。其 grant_id 是主键并外键关联 grants.id，删除授权时级联清理。instance_id、space_ref、upstream_user_id 为非空文本，联合索引用于核查。version 为正数，进入会话校验。业务 Key 的 limits 和 grant 的 allowed 始终取交集，NULL 仅表示该层未额外限库。动态策略禁止 default_kb，缺绑定拒绝。

受保护的 resource_operations 保存工号与邮箱关联、策略、密文及迁移前状态。workspace_ops 证明原空间签发及绑定。model_rollouts 独立记录模型进度。知识库目录不落库。动态访问以实际主体、授权、连接、托管 user_id、空间及当前成员关系为准。

[成员核验](../src/wkg/weknora/membership.py) 使用实例管理配置、独立登录与成员查询，限定个人空间内的有效 owner。仅同一次业务请求复用该登录结果，每次目录核验重读成员。知识目录、文档和写入仅使用绑定的空间 Key。上游没有逐库 writable 字段时，本人创建、实时 owner、文档类型和可写业务权限共同作为写入依据，明确禁止优先，上游最终拒绝不重投。

[目录](../src/wkg/application/read.py) 对本空间按 creator_id 筛选。直接共享以目标个人空间的 shared-knowledge-bases 及当前独占 owner 为依据，需 share_id、组织、来源空间、已知权限，显式接收者必须一致。来源为 Agent、跨目标、同一 ID 冲突或成员不明不能授权。共享永不写入。若现场版本无法证明直接共享范围，应暂停该项上线，核对实际响应和成员关系。
