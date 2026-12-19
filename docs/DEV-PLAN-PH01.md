# PH-01 一期上线与交接实施计划

> 执行前按任务拆开。批准文档不授权实调，实调许可不授权发布。评审稿未批准前，资源管理冲突条款按评审口径执行离线实现，不写成验收或发布通过。

**Goal:** 在现有 `wkg` 0.2.0 上完成实例配置、从注册邮箱开通连接的离线实现、H1 停点，并在人工放行后完成真实联调、三端、候选门禁、生产切换和 HO-001。

**Architecture:** 继续增量修改 `src/wkg/`。实例地址与运维秘密只由独立加载器读取。首次查询用户使用管理员客户端，不走需要已绑定空间 Key 的 `Native`。业务 MCP 仍只使用空间 Key。测试只使用人工指定的 `DATABASE_URL` 专用库。原 `gate.py` 保持 78 条，本卷增量由独立 `release_gate.py` 聚合。

**Tech Stack:** Python 3.12、pytest、psycopg 3、PostgreSQL 16、现有 FastAPI / HTTPX / MCP 入口。

## Global Constraints

- 需求正文：`prd/PRD-WKG-PH01-Release-Handover-v1.0.md`，`APPROVED_FOR_PLAN`，`approval_ref: loudon`。
- 资源管理冲突条款以评审稿 `prd/WKG-PH01-Cursor-Correction-v1.2.md`、`docs/BP-WKG-v2.2.md`、`docs/SB-WKG-v2.3.md` 为准，当前 `REVIEW`，未批准。外部只传注册邮箱，不再等待外部映射。
- 原四卷继续管工具行为和 78 条验收。本卷新增 REQ-REL-001～010、A-REL-001～020。
- 业务链禁止管理员 JWT、平台 Key、空间选择参数。`DEC-011` 只允许独立运维进程做只读核验。
- 共享库新增请求数为 0。`DEF-002` 保持 `SCOPE_INCOMPLETE`。
- 测试库是人工指定的 `DATABASE_URL`。当前机器上该库为 `wk_gateway`。运行库另配，不得使用测试库。
- 测试进程不得加载 `WEKNORA_*` 秘密。日志、样例、证据不含凭证或用户正文。
- 迁移只追加编号 SQL。保留 `src/docs/baseline/`。
- 真实 WeKnora 的 DNS、TCP、TLS、HTTP、登录、探测一律先停在 H1。
- 进度只更新 `docs/DI-WKG-v2.2.md` 对应项。实现、联调、验收、发布分开记。
- 不整支合并冲突中的 `fix/def-001-d1-closure`。
- 三种许可分开：只读、资源初始化、知识写入。签发许可不批准知识写入。
- 配置的超级管理员可用 Admin JWT 签发指定用户的空间 Key。非超级管理员且非 Owner 时记 `WAIT_OWNER`，POST 为 0。
- 查无用户不隐式开户。一期首次开通不靠 `POST /tenants` 补个人空间。`resource-handoff` 不再作为首次开通路径。

D1 不依赖真实 WeKnora。D2 起每进入真实目标前重新执行 H1。D3 另需写入许可。D6 另需生产批准。

---

### Task 1: REL-001 单一实例配置与分离加载

- id: PH01-T1
- requirement_refs: REQ-REL-001
- acceptance_refs: A-REL-001, A-REL-002
- files_or_symbols: `src/.env.example`, `src/wkg/opsenv.py`, `src/wkg/cli.py`, `src/scripts/configure.py`, `src/wkg/native.py`, `src/compose.yaml`
- implementation_goal: 人工只维护一份实例配置。加载器只读。地址归一后比对获准实例。
- preconditions: 离线使用合成配置。人工确认后才读取真实值。
- state_transition: 未配置 → 本地解析 → 可用或拒绝
- side_effect_scope: 生成无密示例、非敏感地址投影及脱敏检查记录。零出站。
- failure_cases: CONFIG_INVALID / CONFIG_DRIFT
- verification: `pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_001 tests/acceptance/ph01/test_release.py::test_a_rel_002`
- status: planned
- evidence: EVID-A-REL-001, EVID-A-REL-002
- H1: 本任务不读取现场真实 `.env`

### Task 2: REL-004 测试库保护与附件清理

- id: PH01-T2
- requirement_refs: REQ-REL-004
- acceptance_refs: A-REL-007, A-REL-008
- files_or_symbols: `src/tests/conftest.py`, `src/scripts/verify_install.py`, `src/wkg/write.py`, `src/wkg/files.py`, `src/wkg/server.py`
- implementation_goal: 测试只使用指定专用库。五条拒绝路径立即清除本次密文。
- preconditions: 运行库与测试库分离。验证前核对连接实际库名、主机及角色。
- state_transition: 预检 → 隔离测试 → 断言清理或拒绝执行
- side_effect_scope: 仅批准的测试库可重置。仅本次同域附件可以过期及清除。
- failure_cases: TEST_DB_UNSAFE / CLEANUP_PENDING
- verification: 受影响清理与测试库用例，数据库用 `wk_gateway`
- status: planned
- evidence: EVID-A-REL-007, EVID-A-REL-008
- H1: 本任务不访问真实 WeKnora

### Task 3: REL-002 / REL-003 的 D1 模拟覆盖

- id: PH01-T3
- requirement_refs: REQ-REL-002, REQ-REL-003
- acceptance_refs: A-REL-003, A-REL-004, A-REL-006
- files_or_symbols: `src/wkg/cli.py`, `src/wkg/opsenv.py`, `src/wkg/instance.py`
- implementation_goal: 未放行时退出 3 且零出站。合成上游覆盖管理员身份及失败组。管理员身份通过后，缺邮箱记 `WAIT_USER_EMAIL`，不得再把 `WAIT_TARGET_SPACE` 当作终态。
- preconditions: 离线任务已完成或下一步依赖现场。
- state_transition: OFFLINE → WAIT_MANUAL_CONFIG → LOCAL_CHECK → VERIFY_IDENTITY
- side_effect_scope: 保存当前进度与不含秘密的恢复入口。
- failure_cases: WAIT_MANUAL_CONFIG / SCOPE_NOT_APPROVED / ADMIN_AUTH_FAILED / WAIT_USER_EMAIL / PLATFORM_CHECK_FAILED
- verification: A-REL-003、A-REL-004、A-REL-006 的离线用例
- status: planned
- evidence: EVID-A-REL-003, EVID-A-REL-004, EVID-A-REL-006
- H1: 本任务只用合成上游

### Task 4: REL-005 构建、迁移与启动核对

- id: PH01-T4
- requirement_refs: REQ-REL-005
- acceptance_refs: A-REL-009, A-REL-010
- files_or_symbols: `src/pyproject.toml`, `src/wkg/core.py`, `src/scripts/verify_install.py`, `src/README.md`, `src/docs/OPERATIONS.md`
- implementation_goal: 同一提交能在测试库上独立安装、迁移并启动。
- preconditions: 代码与依赖来源固定。
- state_transition: 构建 → 安装 → 迁移 → 校验 → 受控开放
- side_effect_scope: 创建候选制品，按批准范围迁移专用测试库、验证并启动。
- failure_cases: BUILD_UNBOUND / SCHEMA_DRIFT / ROLLBACK_FAILED
- verification: 受影响安装与迁移用例。Compose 实跑、运行库部署、Docker 上机在条件不具备时记未测。
- status: planned
- evidence: EVID-A-REL-009, EVID-A-REL-010
- H1: `/readyz` 不得被写成上游已通

### Task 5: 离线资源管理，从注册邮箱到绑定

- id: PH01-T5
- requirement_refs: REQ-IAM-002, REQ-IAM-004, REQ-REL-003
- acceptance_refs: A-REL-003, A-REL-004, A-REL-005, A-REL-006 的邮箱解析增补
- files_or_symbols: `src/wkg/workspace.py`, `src/wkg/instance.py`, `src/wkg/provision.py`, `src/wkg/cli.py`, `src/tests/test_workspace.py`, `src/tests/test_ph01.py`
- implementation_goal: 无映射、无 registry 时，受控入口只收注册邮箱，Admin JWT 分页查用户并核验个人空间。获准后创建或复用专用 Key，托管并探测。`space_ref`、`proof_ref` 由网关生成。
- preconditions: 合成上游。不读取真实 `.env`，不访问真实 WeKnora。
- state_transition: WAIT_USER_EMAIL → RESOLVING_USER → 空间已核验 → WAIT_PROVISION_APPROVAL / WAIT_OWNER / KEY_STORED
- side_effect_scope: 只读查询用户、成员、Key 元数据。资源写许可下才 POST Key 并写 registry。知识新增为 0。
- failure_cases: WAIT_USER_EMAIL / USER_NOT_FOUND / USER_AMBIGUOUS / EMAIL_CASE_MISMATCH / USER_DISABLED / USER_HOME_SPACE_MISSING / PERSONAL_SPACE_CONFLICT / ADMIN_TARGET_DENIED / WAIT_OWNER / WAIT_PROVISION_APPROVAL / KEY_RECONCILIATION_REQUIRED / PROVISION_UNKNOWN
- verification: `pytest -q tests/test_workspace.py tests/test_ph01.py::test_simulated_identity_and_failures tests/test_ph01.py::test_space_ensure_reuse_and_wait`
- status: offline-done
- evidence: 离线合成记录。不得登记为现场成功。
- H1: 本任务只用合成上游。不得调用 `Native` 做首次用户查询。
- 入口: `wkg workspace-resolve` 只读；`wkg workspace-ensure-key` 需资源初始化许可。标准输入只收 `{"email":"..."}`。已有映射只做一致性核对。

### Task 6: H1 停点

- id: PH01-T6
- requirement_refs: REQ-REL-002
- acceptance_refs: A-REL-003, A-REL-004
- files_or_symbols: 执行记录、§8.2 通知
- implementation_goal: D1 离线工作与 Task 5 完成后，首次真实 WeKnora 访问前停止。
- preconditions: D1 离线项已完成或下一步依赖现场。
- state_transition: OFFLINE → WAIT_MANUAL_CONFIG
- side_effect_scope: 输出通知并保存非敏感进度。零真实目标请求。
- failure_cases: WAIT_MANUAL_CONFIG
- verification: 退出 3，真实目标请求数为 0
- status: done
- evidence: 用户确认“已配置，允许 lab-1 ph01-c1 只读联调”。运行号 `ph01-lab1-ro-20261219`。
- H1: 必须停止，直到人工回复匹配当前环境与候选的只读放行。通知只要求四字段、实例和动作范围。不要求空间 ID、签发记录、独立空间 Key 或映射表。员工邮箱经受控入口传入，不进对话，不进 `.env`。

### Task 7: D2 查询

- id: PH01-T7
- requirement_refs: REQ-REL-003, REQ-IAM-002
- acceptance_refs: A-REL-005, A-REL-006
- files_or_symbols: `src/wkg/workspace.py`, `src/wkg/instance.py`
- implementation_goal: 只读放行后，按注册邮箱解析用户并核验个人空间，再独立做平台目标核验。
- preconditions: H1 只读放行。四字段由人工写在目标机。邮箱经受控入口传入。
- state_transition: LOCAL_CHECK → VERIFY_IDENTITY → RESOLVING_USER → 空间已核验
- side_effect_scope: 登录与只读查询。新增 Key、写绑定、知识新增均为 0。
- failure_cases: ADMIN_AUTH_FAILED / WAIT_USER_EMAIL / USER_NOT_FOUND / PERSONAL_SPACE_CONFLICT / PLATFORM_CHECK_FAILED
- verification: 真实只读证据。失败即停，不换身份，不回退到等待外部映射。
- status: blocked
- evidence: EVID-A-REL-005, EVID-A-REL-006
- H1: 未获只读放行不得开始
- 真实连接标识: lab-1 / ph01-c1。邮箱解析与个人空间核验通过。超级管理员签发资格待只读复核。签发仍需资源写许可。

### Task 8: D2 资源初始化

- id: PH01-T8
- requirement_refs: REQ-IAM-004, REQ-REL-003
- acceptance_refs: A-REL-005
- files_or_symbols: `src/wkg/provision.py`, `src/wkg/workspace.py`
- implementation_goal: 目标明确、签发资格满足且另有资源写许可后，复用或创建专用 Key，托管并探测绑定。
- preconditions: Task 7 已核实用户与空间。资源初始化许可独立于只读许可。
- state_transition: 空间已核验 → WAIT_OWNER / WAIT_PROVISION_APPROVAL → KEY_STORED → CONNECTION_BOUND
- side_effect_scope: 仅目标空间专用 Key 与对应 registry 条目。知识新增为 0。
- failure_cases: WAIT_OWNER / WAIT_PROVISION_APPROVAL / ADMIN_KEY_DENIED / KEY_RECONCILIATION_REQUIRED / PROVISION_UNKNOWN
- verification: 只读许可下 POST 为 0。获准后同目的只创建 1 把。未知提交不重发。
- status: done
- evidence: lab-1 / ph01-c1。key_id=19，proof_ref=proof-10005。知识新增为 0。
- H1: 只读许可不得签发

### Task 9: D2 知识只读验收

- id: PH01-T9
- requirement_refs: REQ-REL-006
- acceptance_refs: A-REL-011, A-REL-012
- files_or_symbols: `src/wkg/native.py`, `src/wkg/read.py`
- implementation_goal: 用已绑定空间 Key 验证真实自有与共享读取及撤权。三种上游身份无混用。
- preconditions: Task 8 连接已绑定。只读放行仍有效。
- state_transition: READ_TEST → READ_VERIFIED
- side_effect_scope: 只读知识请求。
- failure_cases: CREDENTIAL_SCOPE_INVALID / SCOPE_INCOMPLETE
- verification: 真实只读证据。不清空白名单来获得共享结果。
- status: blocked
- evidence: EVID-A-REL-011, EVID-A-REL-012
- H1: 未获只读放行不得开始

### Task 10: D3 三类新增与同文档读回

- id: PH01-T10
- requirement_refs: REQ-REL-007
- acceptance_refs: A-REL-013, A-REL-014
- files_or_symbols: `src/wkg/write.py`, `src/wkg/files.py`
- implementation_goal: 区分受理、解析、可检索和同文档读回。
- preconditions: Task 9 只读通过，且另有限定写许可。
- state_transition: 预留 → SENDING → ACCEPTED / REJECTED / UNKNOWN
- side_effect_scope: 仅批准目标的单次新增、回执、审计及清理。
- failure_cases: SUBMISSION_UNKNOWN / TARGET_INVALID / READBACK_UNVERIFIED
- verification: 三条成功读回与拒绝 / 断连反例
- status: blocked
- evidence: EVID-A-REL-013, EVID-A-REL-014
- H1: 写入许可独立于只读许可和资源初始化许可

### Task 11: D4 三端实调

- id: PH01-T11
- requirement_refs: REQ-REL-008
- acceptance_refs: A-REL-015, A-REL-016
- files_or_symbols: `src/examples/clients.md`, 三端实际客户端
- implementation_goal: 证明真实应用可用并隔离。
- preconditions: Task 9、Task 10 已验证。Octop、Hermes Agent、Dify 实际版本可用。
- state_transition: 待联调 → 逐格验证 → 三端完成或阻断
- side_effect_scope: 写测试配置、独立测试凭证与获批测试资料。
- failure_cases: CONSUMER_BLOCKED / CLIENT_ISOLATION_FAILED
- verification: 三端九格、受限反例、并发隔离
- status: blocked
- evidence: EVID-A-REL-015, EVID-A-REL-016
- H1: 缺一端则本阶段不结算

### Task 12: D5 恢复、审计与候选门禁

- id: PH01-T12
- requirement_refs: REQ-REL-009
- acceptance_refs: A-REL-017, A-REL-018
- files_or_symbols: `src/scripts/gate.py`, `src/scripts/release_gate.py`, `src/tests/acceptance/ph01/test_release.py`
- implementation_goal: 验证故障后权限和提交状态，并阻断缺证候选。
- preconditions: 隔离恢复目标且接收方可独立复验。原 78 份证据与本卷前 18 项绑定同一候选。Task 7～11 的真实证据按阶段具备。
- state_transition: 恢复关闭 → 对账 → 验证 → 候选裁定
- side_effect_scope: 隔离还原、对账、追加脱敏证据。
- failure_cases: EVIDENCE_INVALID / RECOVERY_BLOCKED
- verification: 缺证时门禁退出非 0。不把本地 pytest 通过数写成验收通过。单个邮箱成功不代表上线。
- status: planned
- evidence: EVID-A-REL-017, EVID-A-REL-018
- H1: 没有现场许可时不为通过门禁触发真实请求

### Task 13: D6 生产切换与 HO-001

- id: PH01-T13
- requirement_refs: REQ-REL-010
- acceptance_refs: A-REL-019, A-REL-020
- files_or_symbols: `docs/DI-WKG-v2.2.md`, 发布记录、交接单
- implementation_goal: 使运营和后续团队能独立使用、复验及回退。
- preconditions: Task 12 候选门禁通过。生产 H1。生产发布批准。恢复点齐全。
- state_transition: 待发布 → 已切换待验 → LIVE → HANDED_OVER
- side_effect_scope: 仅在批准窗口变更生产网关、路由及登记。
- failure_cases: RELEASE_NOT_APPROVED / SMOKE_FAILED / HANDOFF_PENDING
- verification: 生产只读冒烟与双方签收
- status: blocked
- evidence: EVID-A-REL-019, EVID-A-REL-020
- H1: 生产切换不由测试许可授予

## 验证原则

- 代码改动只跑能证明该任务的最小用例
- 数据库用例使用 `wk_gateway`
- 正式 78 条与本卷 20 条分开计数
- 每完成一个里程碑，只更新 DI 对应行，并写明未验证项
- 旧用例若仍断言无映射即 `WAIT_TARGET_SPACE`，必须先改判据再继续测试
