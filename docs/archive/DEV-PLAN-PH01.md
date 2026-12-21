# PH-01 一期生产上线实施计划

> 依据已批准的 `prd/PRD-WKG-PH01-Production-Release-v2.0.md`、`prd/WKG-PH01-Acceptance-v2.0.json`、`prd/WKG-PH01-Cursor-Correction-v1.2.md`、`docs/BP-WKG-v2.2.md`、`docs/SB-WKG-v2.3.md`。`approval_ref: loudon`。计划准入不授权真实 WeKnora，也不授权生产切换。

**Goal:** 交付可独立部署、独立验收、可恢复、可运维的一期生产版本。验收使用标准 MCP 客户端。

**已完成、不再当作待验证项:** 网关与真实 WeKnora 的连通路径。上一期已完成邮箱解析、空间 Key 签发、DOCX 上传解析、同文档检索，以及本机 MCP 握手、列库和附件上传。指定下游产品联调取消。现场只补未跑过的场景，并且要新的 H1 放行。

**Architecture:** 在 `src/wkg/` 增量修补。复用邮箱解析、签发、托管、`connection.bind` 和 MCP 入口。`KEY_STORED` 与 `CONNECTION_BOUND` 分开登记。D4 只验协议一致性与权限隔离。

**Tech Stack:** Python 3.12、PostgreSQL 16、现有 wheel / Compose、标准 MCP HTTP 客户端。

## Global Constraints

- 生效规则：v2.0 本卷及同版清单 → 一期修订 v1.2 → 原四卷非冲突要求 → 旧计划和记录。
- 保留 `src/docs/baseline/` 与原 78 条验收编号。禁止伪造 `result.json`。
- 指定下游应用强制联调取消。标准客户端必须从独立进程打真实 HTTP，不得调用网关内部函数充当黑盒结果。
- 真实 WeKnora 请求前执行 H1。过往放行不自动沿用。
- 未经生产发布批准不得切换生产服务。
- 测试库与运行库隔离。禁止用生产 DSN 做破坏性测试。
- 下游只用业务 Key。直接共享只读。向共享库发出的新增请求数必须为零。DEF-002 未裁决前保持拒绝。
- 超级管理员可用 Admin JWT 为指定用户签发空间 Key。员工仍须是个人空间 active Owner。
- 进度只更新 `docs/DI-WKG-v2.2.md`。
- 状态只用 `planned`、`implemented`、`verified`、`blocked`。只有正式证据通过才标 `verified`。

## 28.1 语义缺口

本轮无 `SPEC_SEMANTIC_GAP`。PRD v2.0、验收清单 v2.0、蓝图 2.2、阶段基线 2.3、一期修订 v1.2 均已 `APPROVED_FOR_PLAN`。DEF-002 保持现拒绝行为，不阻塞本计划。

## 差距摘要

核对基准：Git HEAD `3e43bb10112c5b73e8a5bd669fa854195fcbc064`，另有未提交工作树。工作树已含模拟缺传输拒绝、复用核远端并重探测、签发占位、`release_gate.py` 读取 v2.0 清单。这些改动尚未形成正式证据，不得标 `verified`。

| 需求 | 已有 | 缺口 | 状态 |
|---|---|---|---|
| REQ-REL-001 | 四字段解析、无 registry 的 `config-check`、`test_a_rel_001/002` | `tests/acceptance/ph01/test_release.py` 未导出这两条；正式证据未采集 | implemented |
| REQ-REL-002 | H1 停点；工作树模拟缺传输返回 `SIMULATION_TRANSPORT_REQUIRED` | 缺 `test_a_rel_003/004` 与正式证据 | implemented |
| REQ-REL-003 | 探测后可 `connection.bind` 并回读 DB | 正式 A-REL-005/006 未采集 | implemented |
| REQ-REL-004 | 测试库名保护、显式 DSN、拒绝附件清理 | 正式 A-REL-007/008 未采集 | implemented |
| REQ-REL-005 | 本机 wheel 已构建 | 本轮验收改为只验 wheel，不再要求镜像和双部署 | planned |
| REQ-REL-006 | 共享只读、撤权、双身份隔离已有现场记录 | 正式 A-REL-011/012 未采集 | implemented |
| REQ-REL-007 | 文本/PDF/DOCX 同文档读回已有现场记录 | 网页导入仍缺抓取策略。正式证据未采集 | implemented |
| REQ-REL-008 | 标准客户端套件覆盖两协议版本和 5/7/8 工具集 | 正式 A-REL-015/016 未采集 | implemented |
| REQ-REL-009 | 门禁校验快照、缺证失败 | 78+18 正式证据缺失 | implemented |
| REQ-REL-010 | 无 | 无生产批准，不切换 | blocked |

## 文件落点

| 路径 | 本轮职责 |
|---|---|
| `src/wkg/workspace.py` | 探测成功后申请绑定；只在 DB 回读成功后返回 `CONNECTION_BOUND` |
| `src/wkg/admin.py` | 继续作为唯一 `connection.bind` / `connection.resume` 写库入口 |
| `src/wkg/cli.py` | 绑定所需的 connection id、subject 由受控参数传入，不从邮箱推断业务授权 |
| `src/scripts/verify_install.py` | 只接受显式测试 DSN，不加载管理秘密 |
| `src/scripts/gate.py`、`src/scripts/release_gate.py` | 校验冻结快照摘要、清单 oracle、附件摘要和失败结果 |
| `src/tests/acceptance/ph01/test_release.py` | 20 条 A-REL 重放入口 |
| `src/tests/test_workspace.py`、`src/tests/test_ph01.py` | 离线正反例 |
| `docs/API_CONTRACTS.md`、`src/docs/tools.json` | 标准客户端合同，不写指定下游产品名 |

## Tasks

### Task 1: REQ-REL-003 探测后绑定

- id: T-REL-003
- requirement_refs: REQ-REL-003, INV-REL-003, REQ-IAM-004
- acceptance_refs: A-REL-005, A-REL-006
- files_or_symbols: `workspace.ensure_workspace_key`, `workspace._ensure_locked`, `admin.apply` 的 `connection.bind`, `cli.py` 的 `workspace-ensure-key`
- implementation_goal: 只读返回已核实 ID 且资源写为零。获准签发或复用后先探测，再调用已有 `connection.bind` 或满足条件的 `resume`，回读 `connections`。未绑定不得声称开通。不自动签发业务 Key。
- preconditions: 配置有效。只读只需 `read`。新签发另需 `provision`。激活另需 `bind` 与测试库。离线用合成传输和 `DATABASE_URL` 指向 `wk_gateway`。
- state_transition: `WORKSPACE_RESOLVED → KEY_STORED|KEY_REUSED → PROBED → CONNECTION_BOUND`
- side_effect_scope: 目标 registry 条目、受管 issuing/pending 文件、目标 connection 行。其他主体不变。
- failure_cases: 无 `provision` → `WAIT_PROVISION_APPROVAL`。远端不一致 → `KEY_RECONCILIATION_REQUIRED`。未知提交 → `PROVISION_UNKNOWN`，重发为零。探测失败 → `WAIT_SECRET_BINDING`，保留旧生效版本。无 `bind` 许可时写库为零。
- verification: `pytest -q tests/test_workspace.py tests/test_ph01.py::test_space_ensure_reuse_and_wait`；新增断言：成功路径 DB 有对应 connection，失败路径 `connections` 无新行。
- status: implemented
- evidence: 离线 `tests/test_workspace.py` 已覆盖无 bind 不写库、有 bind 回读连接。正式 `EVID-A-REL-005/006` 未采集。

### Task 2: REQ-REL-001 / 002 验收重放入口

- id: T-REL-001-002
- requirement_refs: REQ-REL-001, REQ-REL-002
- acceptance_refs: A-REL-001, A-REL-002, A-REL-003, A-REL-004
- files_or_symbols: `opsenv.py`, `cli.py` `config-check`, `instance.py`, `workspace.py`, `tests/acceptance/ph01/test_release.py`
- implementation_goal: 把已有配置与 H1/模拟用例接到清单规定的 pytest 入口。重放只读已采集证据，不自己造 `result.json`。
- preconditions: 仅离线夹具。不读现场真实秘密。
- state_transition: `UNCHECKED → CONFIG_VALID`；`WAIT_MANUAL_CONFIG → AUTHORIZED`
- side_effect_scope: 用户配置只读。模拟零出站。
- failure_cases: 非法配置 `CONFIG_INVALID` 退出 3。缺模拟传输 `SIMULATION_TRANSPORT_REQUIRED`。缺批准 `WAIT_MANUAL_CONFIG`。越范围 `SCOPE_NOT_APPROVED`。
- verification: `python -m pytest -q tests/acceptance/ph01/test_release.py::test_a_rel_001 tests/acceptance/ph01/test_release.py::test_a_rel_002 tests/test_workspace.py::test_simulate_requires_transport tests/test_ph01.py::test_h1_blocks_without_approval`
- status: implemented
- evidence: 本地用例可跑。正式证据缺失，门禁必须失败。

### Task 3: REQ-REL-004 测试库与安装探测隔离

- id: T-REL-004
- requirement_refs: REQ-REL-004, INV-REL-004
- acceptance_refs: A-REL-007, A-REL-008
- files_or_symbols: `tests/conftest.py`, `scripts/verify_install.py`, `files.py`, `write.py`, `server.py`
- implementation_goal: 破坏性测试只接受显式专用 DSN。安装探测不从真实 `.env` 加载管理秘密。拒绝、取消、超时后的附件密文清除保持现行为。
- preconditions: 测试负责人指定可销毁库。运行库 `wkg_runtime` 不在测试授权内。
- state_transition: `UNVERIFIED → TEST_DB_VERIFIED`；`STAGED → CLEARED|QUARANTINED`
- side_effect_scope: 仅获准临时库及同域精确附件。
- failure_cases: 目标不符 `TEST_DB_UNSAFE`，DDL 为零。清理失败 `CLEANUP_FAILED`，60 秒内复查。
- verification: `pytest -q tests/test_ph01.py::test_a_rel_007_dbname_guard tests/test_ph01.py::test_verify_install_reads_only_explicit_dsn tests/test_ph01.py::test_rejected_file_is_cleared tests/test_d1.py::test_rejected_cleanup_retry`
- status: implemented
- evidence: 正式 A-REL-007/008 未采集。

### Task 4: REQ-REL-008 标准 MCP 客户端套件

- id: T-REL-008
- requirement_refs: REQ-REL-008, INV-REL-008
- acceptance_refs: A-REL-015, A-REL-016
- files_or_symbols: `docs/API_CONTRACTS.md`, `src/docs/tools.json`, `server.py`, `tools.py`, 新建标准测试套件，`gate.py`
- implementation_goal: 独立进程访问运行中的候选，覆盖 initialize、tools/list、5/7/8 工具集、错误、并发、取消、重放与撤权。客户端身份用通用 `protocol_consumer`。
- preconditions: 可用模拟上游启动候选。不要求 Octop、Hermes、Dify。
- state_transition: `CONTRACT_LOADED → EXERCISED → PROTOCOL_VERIFIED`
- side_effect_scope: 仅测试会话与受管合同。
- failure_cases: 不合约 `CONTRACT_DRIFT`。漏场景 `EVIDENCE_INVALID`。
- verification: `pytest -q tests/test_mcp_protocol.py`。独立进程访问本机候选，覆盖两协议版本和 5/7/8 工具集。
- status: implemented
- evidence: 离线套件已通过。正式 A-REL-015/016 证据未采集。已打通的握手连通不再复测。

### Task 5: REQ-REL-009 门禁校验清单与快照

- id: T-REL-009
- requirement_refs: REQ-REL-009, INV-REL-009
- acceptance_refs: A-REL-017, A-REL-018
- files_or_symbols: `scripts/gate.py`, `scripts/release_gate.py`, `prd/WKG-PH01-Acceptance-v2.0.json`, `src/docs/baseline/`
- implementation_goal: 加载后校验四份冻结 PRD 的 SHA-256。78 条按附录 A 映射后的有效 oracle 判定。增量 18 条拒绝缺证、空文件、失败结果和自报预期。不执行证据内命令。
- preconditions: 候选、规则和证据根明确。
- state_transition: `COLLECTED → CANDIDATE_PASS|FAIL`
- side_effect_scope: 只读证据与报告。
- failure_cases: 无效证据 `EVIDENCE_INVALID`。当前无证据时必须 FAIL、退出 1。
- verification: `python scripts/release_gate.py --stage candidate` 期望退出 1，且输出 missing 含 78+18。`check_snapshots` 校验四份冻结 PRD 摘要。
- status: implemented
- evidence: 门禁失败是当前正确结果，不得填空结果让它通过。

### Task 6: REQ-REL-005 候选构建

- id: T-REL-005
- requirement_refs: REQ-REL-005, INV-REL-005
- acceptance_refs: A-REL-009, A-REL-010
- files_or_symbols: `pyproject.toml`, `requirements.lock`, `Dockerfile`, `compose.yaml`, `core.py`, `scripts/verify_install.py`
- implementation_goal: 同一提交产出 wheel；环境允许时再验证镜像。隔离库安装、健康检查、协议冒烟。保留 001/002 迁移。
- preconditions: 净工作树或明确记录未提交差异。隔离测试库。
- state_transition: `BUILT → INSTALL_VERIFIED → CANDIDATE_IDENTIFIED`
- side_effect_scope: 制品和获准测试库。
- failure_cases: 摘要不一致 `BUILD_UNBOUND`。结构冲突 `SCHEMA_DRIFT`。Docker 不可用时记未测，不假装通过。
- verification: 现有 wheel 构建与 `verify_install.py`。Compose 实跑不具备则保持未测。
- status: planned
- evidence: 本机 wheel SHA-256 `e6b174a767967dd9cff669b62fc45340c90b41acffd67c3b4a5d7077c6568b1c`。工作树未提交，Docker 不可用。历史 D1 摘要不能替代本候选。

### Task 7: H1 停点

- id: T-REL-H1
- requirement_refs: REQ-REL-002, REQ-REL-003, REQ-REL-006, REQ-REL-007
- acceptance_refs: A-REL-003, A-REL-004
- files_or_symbols: 无代码。执行停点。
- implementation_goal: 离线任务完成后，首次真实 DNS/TCP/TLS/HTTP 前停止。等待现场人员确认环境代号、候选代号和动作范围。
- preconditions: Task 1～5 的离线验证已记录。
- state_transition: `WAIT_MANUAL_CONFIG → AUTHORIZED` 仅在新的书面放行后。
- side_effect_scope: 零真实请求。
- failure_cases: 未放行即出站，本任务失败。
- verification: 会话中出现停点记录。不向对话索要秘密。
- status: implemented
- evidence: 2026-12-19 用户确认允许 lab-1 / ph01-c1 执行未跑现场场景。

### Task 8: REQ-REL-006 / 007 现场读写

- id: T-REL-006-007
- requirement_refs: REQ-REL-006, REQ-REL-007
- acceptance_refs: A-REL-011, A-REL-012, A-REL-013, A-REL-014
- files_or_symbols: `auth.py`, `read.py`, `write.py`, `files.py`, `native.py`
- implementation_goal: 新 H1 放行后，只补未跑过的现场场景：双身份读取、直接共享只读、撤权、文本与 PDF 同文档读回。网页新增另需抓取策略证明。已打通的邮箱开通、DOCX 上传和 MCP 握手不再复测。
- preconditions: Task 7 放行。知识写入另需独立许可。DEF-002 保持拒绝。
- state_transition: 读 `AUTHORIZED → RESOLVED → RETURNED|DENIED`；写 `SENDING → ACCEPTED → verified`
- side_effect_scope: 仅审批范围内的测试文档。共享库 POST 为零。
- failure_cases: 越界 `ACCESS_DENIED`。来源不完整 `SCOPE_INCOMPLETE`。未知提交不重发。
- verification: 按清单命令采集原始轨迹。现场样本不得直接改名为正式通过。
- status: implemented
- evidence: 文本同文档读回、共享只读、撤权、双身份隔离已完成。PDF/DOCX 沿用当日已有读回。第二空间因未托管 Key 停止对账。网页导入保持关闭。正式 A-REL 证据未采集。

### Task 9: 正式证据采集与候选门禁

- id: T-REL-EVID
- requirement_refs: REQ-REL-001～009
- acceptance_refs: 原 78 条 + A-REL-001～018
- files_or_symbols: `evidence/`, `scripts/gate.py`, `scripts/release_gate.py`, `tests/acceptance/`
- implementation_goal: 由获准采集器写入 96 条候选证据。重放器只判定，不造证。
- preconditions: 对应实现已在同一候选。真实项已过 H1。
- state_transition: `COLLECTED → CANDIDATE_PASS|FAIL`
- side_effect_scope: 证据目录。不改冻结快照。
- failure_cases: 任一缺失或非 PASS，候选失败。
- verification: `python scripts/release_gate.py --stage candidate`
- status: planned
- evidence: 当前 96 项均无有效 `result.json`。

### Task 10: REQ-REL-010 生产切换与 HO-001

- id: T-REL-010
- requirement_refs: REQ-REL-010, INV-REL-010
- acceptance_refs: A-REL-019, A-REL-020
- files_or_symbols: 附录 B 接收单，运维交接材料
- implementation_goal: 仅在候选 96 项通过且另获生产发布批准后，按窗口切换、只读冒烟、双接收。
- preconditions: 生产环境单独确认。恢复演练通过。
- state_transition: 未批准保持关闭。
- side_effect_scope: 未批准时生产变更为零。
- failure_cases: 未批准切换、摘要不符、冒烟失败均阻断并保留恢复点。
- verification: 无生产批准则本任务保持 blocked。
- status: blocked
- evidence: 无

## 执行顺序

1. Task 1、Task 3、Task 4、Task 5 可并行，都只做离线。
2. Task 2 在 Task 1 的离线用例稳定后补重放入口。
3. Task 6 在工作树可定位后做。
4. Task 7 等待人工 H1。
5. Task 8、Task 9 仅在放行后采集。
6. Task 10 等待生产发布批准。

先验证现有实现，再补差距。不重做已有邮箱解析、MCP 入口或八工具。
