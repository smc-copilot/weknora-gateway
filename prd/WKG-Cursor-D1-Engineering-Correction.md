# WeKnora Gateway｜Cursor 执行任务书 · 研发规范入库与 D1 缺陷收尾

请在本地 Cursor Agent 模式执行本文件全篇。直接核查、修改、测试、提交并报告结果。附录 A 是可落库的版本规则修订稿，附录 B 是执行入口正文，附录 C 是可运行的复现测试。只需这一份文件。不要把整份任务书当作仓库规则提交。

## 1. 本次要交付什么

在 [smc-copilot/weknora-gateway](https://github.com/smc-copilot/weknora-gateway) 的当前主线上完成一次 D1 修正。用现有蓝图的开发规范约束实际代码变更，用 DEF-001 检验从需求到测试的覆盖是否完整。

| 交付项 | 可检查的完成条件 |
|---|---|
| 规范入库 | 从仓库根目录能找到原有 ENG-001～016、版本规则、适用范围与评审状态。各文件指向同一份原文 |
| Agent 执行入口 | 根目录 `AGENTS.md` 不再写死旧版本或下一轮，能区分存量修复、新需求、版本提交、正式验收和上线 |
| DEF-001 修复 | 显式共享目标、默认库失效、共享目录超时三条路径在正常存储条件下立即清空本次附件密文。原拒绝码保留，零上游写入，无误清理。失败隔离和重试有回归 |
| 需求与测试覆盖 | 原 D1 计划中记录受影响的 PRD 条款、代码路径、测试、实际结果及缺口。其他 D1 任务核查已有证据，避免重做 |
| 交付索引 | 在原 DI、DEFECT 和 GAP 中回填新事实。提交可追溯，修复与工程规则能一起评审，未做的验收和发布如实保留 |

**范围决定**　当前任务授权处理已登记 D1 工程修正、上述文档及相关测试。保留 D0～D6、PH-01/PH-02、原蓝图与四份 PRD。D2 仍做真实读取，D3 仍做真实写入和同一文档读回。不得合并阶段、扩展业务接口、修改 PRD 审批状态、放宽 DEF-002、引入门户或二期管理 API。不得重做 D0、机械重放旧 PR 或从压缩包覆盖主线。

**版本边界**　本次交付修复提交与验证结果。基于 0.2.0，不擅自升至 0.2.1 或 0.3.0，不补标签、创建 Release、发布包、部署或推送 master。如需试构建，在仓库外按源码 SHA 隔离保存，不替换已有 0.2.0 制品。若用户另行要求分发补丁版，再按版本规则处理。

## 2. 先锁定真实起点

2026-12-19 核对到的主线为 [a31d7a35190a7f788c54e089132ef4d3f626b0b6](https://github.com/smc-copilot/weknora-gateway/commit/a31d7a35190a7f788c54e089132ef4d3f626b0b6)，提交说明为 `patch`。D0 为 `546f770eedb3521044b7101b3ab12187c8248669`。主线已有 0.2.0、002.sql、权限检查、显式目标清理和 Compose 测试。PR #1～#5 当时仍开放，未见 Git 标签。执行时重新查证，不能用这些观察替代本地检查。

1. 先读适用的 `AGENTS.md`、现有 Cursor 项目规则和 `docs/README.md`。在目标克隆运行 `git rev-parse --show-toplevel`、`git status --short --branch`、`git worktree list`、`git remote get-url origin`。脱敏核对仓库身份，禁止输出凭证。若工作区有用户改动，保留原工作区，使用独立干净工作树。未克隆时只在空位置克隆目标仓库。
2. 运行 `git fetch origin --prune --tags`、`git rev-parse origin/master`、`git ls-remote --symref origin HEAD`、`git ls-remote --heads --tags origin`。记录实际完整基准 SHA。用 GitHub 接口或已登录的 gh 核对 PR、保护与必需检查。接口不可读时标明未知，不推定没有限制。
3. 如果 HEAD 前进，检查与上述提交的差异，重点核对 `src/wkg/write.py`、测试、版本字段、现有规则与索引。用内容和测试判断是否已修复。避免回退到旧 SHA、重复应用补丁或重复建 PR。若远端分支和历史不符合预期，只暂停有冲突的写入，继续可验证的审查。
4. **本轮围绕同一 D1 交付目标使用一条工作分支**，建议 `fix/def-001-d1-closure`。如已有对应任务则先核对并接续。首次可在干净克隆执行 `git switch --no-track -c fix/def-001-d1-closure origin/master`。规则与代码可分为几个逻辑提交，使用同一个 PR 展示完整结果。遵守已生效的项目约定与真实保护，若存在明确冲突就说明条款和适用动作。不要为了文档、红测、索引或复验再拆多个待审分支。
5. 先输出一小段本次基准、存量、需修差异及明确排除项，随即执行。避免停在计划、分支创建、首次提交或等待评审。评审尚未完成时继续本地全部授权工作。

## 3. 查原始规范，再修执行入口

按下表读取相关章节，不以旧会话提示词或其他项目规则代替仓库事实。

| 目的 | 仓库依据 |
|---|---|
| 统一开发规范 | `docs/BP-WKG-v2.1.md` §0.2、§12、§15.2～15.4、§17。核对 ENG-001～016 各唯一一行，尤其 ENG-001、006、008、009、012、015、016 |
| 工程事实 | `docs/BP-WKG-v2.1.1.md` §2、§3，`docs/CODE-BASELINE-v0.1.0.md` |
| 计划准入、阶段和发布 | `docs/SB-WKG-v2.1.md` §6、§7.4、§9、§11、§12，`docs/SB-WKG-v2.2.md` §3、§4 |
| 当前任务与状态 | `docs/DEV-PLAN-D1.md`、`docs/DI-WKG-v2.2.md`、`docs/GAP-WKG-v0.1.0.md`、`docs/DEFECT-WKG-v0.1.0.md` |
| 附件与拒绝 | `prd/PRD-WKG-03-v1.0.md` §9.3、REQ-WRITE-001/003、A-WRITE-002/007/008/009、事务和补偿条款。涉及审计时核对 PRD-WKG-04 |
| 共享和权限 | `prd/PRD-WKG-01-v1.0.md` 和 `prd/PRD-WKG-02-v1.0.md` 的授权、共享、A-READ-009、A-READ-016。核对四卷的状态和第 28、31、35 章 |

按以下方式落库。

- **开发规范已经入库**。保留 BP §15 为唯一正文，修 `docs/README.md` 和 `sitemap.md` 的导航，在开发规范入口明确指向 ENG-001～016。不要复制出第二份内容会漂移的开发规范，也不要把目录的历史版本名称批量替换。
- **版本规则**。目标 `docs/weknora-gateway-repository-rules.md`。若仓库尚无该文件，使用附录 A 正文。若已有正式文本，优先基于它最小修订，保留已批准条款、原有历史、专业复核、维护线和回退要求。如本地同时有此前同名 V1.0 评审稿，可用作对照，保留仍适用的细则和范例。无需寻找额外附件。新提的流程变化明确标为评审建议，禁止擅自签署、倒填批准人或把历史建议当成已生效条件。
- **执行入口**。以附录 B 为根目录 `AGENTS.md` 的修订正文。核对并保留本地新增的有效约束。若已有 `.cursor/rules`，只检查是否存在重复或冲突。确有相反指令才最小修订对应文件并说明依据，不添加第二份独立规章，不改全局 Cursor 配置。
- **修导航**。去掉把 0.1.0 固定为当前版本和要求重做 D1 的表述。蓝图和阶段基线中的历史源码快照继续保留。仅当当前计划链接因归档而失效，修订该导航引用，禁止借此改阶段目标、版本承诺或批准状态。

## 4. 让覆盖检查真正落到 DEF-001

先在现有 `docs/DEV-PLAN-D1.md` 追加“D1 差额复核”小节，保留初始计划历史。用一张表承接本轮实际修改，字段为 **ENG / ITEM / REQ / A 或 EXIT、触发条件、预期返回与禁止副作用、涉及函数、测试 ID、执行结果或缺口**。执行后回填测试名和证据引用，动态进度只在原 DI 中维护。

不得只复测原计划列出的显式目标。对照以下最小检查清单，复用已有断言，缺少的才补。A 编号表示关联范围，局部单元测试不代替正式 A。

| 触发条件 | 必须证明 | 对应依据 |
|---|---|---|
| 明确指定共享或禁止写入的库 | 保留 TARGET_INVALID，不取正文，不写上游，当前密文立即为空 | REQ-WRITE-001/003、A-WRITE-002/008、T08/T14 |
| **原来合法的默认库后来消失，调用不传库 ID** | TARGET_INVALID，不回退到其他库，密文立即为空，原授权域其他有效暂存不变 | 同上，补第一条遗漏 |
| **有共享读取权限，明确指定自有库，取共享目录超时** | SCOPE_INCOMPLETE，不强制降级为 own，不发写请求，仍要清理当前临时副本 | ENG-012、REQ-WRITE-003、DEF-002，补第二条遗漏 |
| 无唯一目标、选择失败、消费时内容漂移、预留事务取消或回滚 | 按现有契约逐项核查，区分终止与继续。已确认终止且具有可信归属时清理，拒绝前不试写。对同一清理问题补测试和最小修复 | REQ-WRITE-001/003、A-WRITE-002/009、T08/T10/T14 |
| 一次清除 SQL 失败 | 引用立即不可再消费、仅一次脱敏失败记录、60 秒内发起复查、清理后无残留。区分主动调用维护函数与实际定时执行 | ENG-008/012、A-WRITE-009 |
| 其他授权域引用、同一授权域另一附件、无效引用 | 无误清理、无未授权取件、不泄露引用是否存在。正常合法上传仍可完成 | A-WRITE-007/008、T14 |
| 成功、重复同一操作、超时未知 | 同一意图只写一次，成功或未知后不留正文，已有回执不丢、不重发 | ENG-009、REQ-WRITE-005/006、T09/T10 |
| D1 其他三项 | 复跑顺序迁移及失败回滚、文件权限、Compose 回环静态测试，引用已有测试名。没有实际容器测试不得写已验证部署 | ENG-007/010/015/016、原计划 Task 2～4 |

## 5. 先复现，再修复

### 5.1 测试条件与红测

使用已有独立 Python 3.12 环境、锁定依赖和 PostgreSQL 16。Windows 可用已配置的 WSL 或本机工具。Bash 片段在 PowerShell 下改用等价命令，内嵌 Python 可写到仓库外临时文件再从 src/ 运行。已有环境可用则不重复安装。所有 Python 命令从 `src/` 运行。若缺依赖，在独立虚拟环境中执行 `python -m pip install -r requirements.lock` 和 `python -m pip install pytest==9.2.0 ruff==0.17.8`。不要改系统 Python、服务、防火墙或为了测试升级项目依赖。

检查 `tests/conftest.py`。只允许 `WKG_TEST_DATABASE_URL` 指向专属可丢弃测试 PostgreSQL。隔离真实 WKG 配置、生产连接和凭证。若未配置，优先用已有工具启动独立回环临时实例并设置该变量。pytest 需建临时库，安装探测还需建临时角色及 OpenSSL。若无法取得隔离数据库，继续文档、静态检查、测试编写和可完成的代码工作，明确动态验证阻塞。禁止使用业务库、生产数据或在输出中打印连接串。

1. 在未改实现的基准上先执行 `python -m pytest -q -ra`，记录本机实际结果。参考基准为 Linux 54 项通过，Windows 可能跳过 POSIX 权限测试。该数字不得当作完成标准。
2. 将附录 C 写入 `src/tests/test_attachment_cleanup.py` 或按当前夹具等价并入已有测试。若已有相同用例，先比对再增量补充，不重复加入。运行以下命令。

```bash
python -m pytest -q tests/test_attachment_cleanup.py --tb=short
```

3. 在本任务固定基准上，三组预期为显式共享目标通过，默认库消失和共享目录超时失败。失败点应为 `cleared=False, expired=False`，两组均为零写入。如果失败源于环境、夹具或已存在其他修复，按实际情况定位，不强行制造红测。记录代码与输入的真实差异。
4. 先在原缺陷册保留历史记录并标明 DEF-001 显式路径已修、两条遗漏待复核。不要建立另一个重复缺陷。

### 5.2 实现约束

核对 `src/wkg/write.py` 的 `write()`、`choose()`、`_clear_rejected()`，再读 `files.py` 的 `stage/consume`、`auth.py` 的 `resolve/recheck`、`core.py` 的 `db/audit` 及 `server.py` 的 `maintain/housekeeping`。已核版本中，首次 `catalog(..., "all")` 在显式目标清理之前可能失败，默认库无效则在后续 `choose()` 抛错，绕过现有清理。

- 优先在写入模块抽取共用的终止清理逻辑。仅对已可信认证、已确定当前授权域、当前 `upload_document` 的本次引用操作。以服务端 `p["domain"]` 和 `attachment_ref` 双条件更新，参数化 SQL。不得通过只读凭证或陌生引用误删，不读取、解密或消费被拒绝的附件，不清理用户原件。
- 清理必须在原失败事务已退出、行锁释放之后可靠提交。不得在随后会回滚的同一事务内写 NULL 再抛错。保留已有“先标记过期、再在保存点内清空 payload”的隔离行为。单次清除失败不得让外层过期标记随之回滚。
- 保留 `_clear_rejected` 的故障注入能力，或提供等价真实 SQL 失败测试。核查 PRD-03 的 `cleanup_failed_event=1`。已核版本的 SQL 异常分支未见明确清理失败事件，先实测。如果缺失，用现有审计机制记录一次脱敏清理失败事件，验证事件与请求可关联且无密钥、正文、附件数据。审计失败不得冒充清理成功。不得引入新表、后台平台或第二套审计机制。
- 复用已有约 30 秒维护循环。测试一次清除失败后的不可消费、定时复查和最终清空，保留现有主动维护测试。用受控时钟或独立限时实跑验证调度，说明验证方式。整个数据库不可用或无法提交隔离标记时如实报告恢复风险，不宣称满足了未测故障。
- 保留原目标选择优先级、共享零写、权限复核、幂等预留和 UNKNOWN 不重放。目录超时时保持 SCOPE_INCOMPLETE。不能把所有异常统一视为可删除引用或允许重新提交，不能无条件在 finally 扫表。不得为本次修复引入新的 MCP 字段、改变默认库语义、扩展上游 API 或放松权限。
- 对代码中与本次临时副本清理无关的差异，只记入原 GAP 或 DEFECT。A-READ-016 的末页字段口径和 DEF-002 的产品裁决均不在本轮修改。

## 6. 回归、记录和提交

### 6.1 按实际环境核验

修复后先重跑附录 C 与补充场景，再从 `src/` 执行下列命令。若已并入其他文件，替换实际测试路径。逐个记录原始退出码。

```bash
python -m pytest -q tests/test_attachment_cleanup.py tests/test_d1.py
python -m pytest -q tests/test_gateway.py -k "files or shared_no_post or unknown or source_failure or dedup_after_default_change or audit"
python -m ruff check wkg scripts tests
python -m pip check
python -m pytest -q -ra
python -m pytest --collect-only -q tests/acceptance
```

重跑正式门禁的缺证负测。以下命令创建空临时目录，不向生产证据库写入任何内容。外层成功只代表门禁按预期拒绝，内部正式门禁结果仍是 FAIL。

```bash
python - <<'PY'
import json, os, subprocess, sys, tempfile

with tempfile.TemporaryDirectory() as empty:
    result = subprocess.run(
        [sys.executable, "scripts/gate.py"], capture_output=True, text=True,
        env={**os.environ, "WKG_EVIDENCE_ROOT": empty},
    )
    print("gate exit", result.returncode)
    if result.returncode != 1:
        raise SystemExit("Unexpected gate exit. Inspect the script and stderr.")
    data = json.loads(result.stdout)
    print(data["gate"], len(data["missing"]), "missing")
    if (data["gate"] != "FAIL" or data["required"] != 78
            or len(set(data["missing"])) != 78 or data["invalid"] or data["candidates"]):
        raise SystemExit("Unexpected empty-evidence result")
PY
```

未提供正式证据时，不执行假验收，不伪造 result.json，不删除旧断言。真实验收结果与本轮负测单列。缺少 78 项正式证据阻止正式发布，不应阻止已授权的 D1 缺陷修复和本地提交。缺少 Docker 时继续其他检查，Compose 静态结果不能标为容器部署通过。

具备条件时，在独立环境对修复后代码试构建 wheel，安装后执行 `python scripts/verify_install.py`。使用仓库外空目录，按实际测试提交隔离标识。记录构建摘要和模拟上游范围。不得拿历史 wheel 结果替换本轮结果，也不要求为完成工程修复发布新包。

### 6.2 写入事实并检查交接

| 文件 | 应写内容 |
|---|---|
| `docs/DI-WKG-v2.2.md` | 继续唯一索引。保留 D0，在第 1 节补 D1 主线完整 SHA、来源和实际版本。单列本轮分支、基准、已知代码提交 SHA、测试范围。第 2 节更新 ITEM-01-010，按影响核对 005、011、012。第 3 节追加红测、绿测、回归、跳过、负测和真实缺口。日期用实际北京时间 |
| `docs/DEFECT-WKG-v0.1.0.md` | 原 DEF-001 下记录两条遗漏、原因、修复范围、隔离补偿、测试证据和未测条件。按证据标部分修复或本地回归通过。DEF-002 仍待裁决，DEF-003 生产托管保留 |
| `docs/GAP-WKG-v0.1.0.md` | 原 REQ-WRITE-003 行更新实际清理覆盖。保留真实上游、三端通道等缺口。其他相关行仅改有新证据的事实 |
| `docs/CODE-BASELINE-v0.1.0.md` | 若清理职责和函数发生改变，更新对应模块说明。名称保留 |
| `docs/DEV-PLAN-D1.md` 与导航 | 保留原计划与本轮复核关系。不要将旧任务全部重新执行或批量勾选。达到 D1 收尾条件后依原规则归档，修正所有当前引用。若仍有强制失败或待确认的完成条件，保留原计划并明确剩余项 |

**计划准入**　D1 原已登记修复可按本任务继续。若 D1 已满足归档条件，而 D2 的 PRD-01/02 仍为 REVIEW / BLOCKED_FOR_PLAN，则导航写明“D2 待准入”并指向现有 SB、DI 和 PRD 缺口，不生成未经批准的正式开发计划，不以改文件名绕过准入。若已有批准记录，仅按实际记录更新导航，本轮不启动 D2。

**核对结果**　检查所有改动的 Markdown 相对链接、表格和当前计划引用。核对 ENG-001～016 均能定位，旧版本与当前版本表述分开，D1 修复有代码、测试及索引对应，现有 PRD、冻结输入、旧 SQL、门禁脚本和历史摘要无越界修改。禁止以正式验收通过、已发布或已上线描述本轮结果。

### 6.3 Git 与最终回复

1. 按目标检查未跟踪文件、差异和敏感数据。执行 `git diff --check`，显式暂存核过的文件，再执行 `git diff --cached --check`、`git diff --cached --stat` 和完整暂存差异审查。不得提交本提示词、真实配置、密钥、临时数据、构建包或未脱敏证据。
2. 在同一工作分支按需提交。例如先提交 `fix(write): 补齐默认库失效与目录超时的附件清理`，再提交 `docs(governance): 统一执行入口并回填 D1 修复证据`。第一条含实现与测试，第二条可引用已产生的第一条 SHA。只记录实际已发生的提交和验证，不让提交自引用，也不预填未来合并 SHA。若分支有多条提交且要合并为一条，后续按真实结果核对索引。
3. 用户要求的规范入库至少落到本地 Git 提交。在当前会话或团队既有授权覆盖目标远端推送与提 PR 时，推送该工作分支并创建或复用一个指向 master 的 PR，附功能、证据、风险和回退方法。没有对应授权或凭据时保留本地提交及可复制的 PR 正文。不得擅自合并、关闭旧 PR、变更保护、打标或部署。原 #1～#5 的开放状态不能作为重新合入的理由。
4. 若受环境限制，先完成独立工作。测试失败不要标记修复完成或创建可合并的 PR。保留脱敏复现、实际改动与明确阻塞。需要外部动作时只报告最小未满足条件及其依据。
5. 最终用中文简报。首行写明到达的实际节点。列出实际分支和 SHA、变更文件、三种拒绝路径修复前后、隔离重试与防误删、全量回归和未测项、索引位置、PR 实际状态。另列审批与发布边界。不要再次输出整份计划。

---

## 附录 A　版本规则建议正文

下方围栏内的 Markdown 可直接作为缺失的 `docs/weknora-gateway-repository-rules.md` 初稿。版本号为规则文档版本。现有更高版本或已批准文件优先保留，按差异修订。

```markdown
---
title: "WeKnora Gateway 版本创建与代码仓库管理规则"
document_id: WKG-REPO-RULES
version: "1.1"
status: REVIEW
repository: smc-copilot/weknora-gateway
approval_ref: null
---

# WeKnora Gateway 版本创建与代码仓库管理规则

适用于独立 WKG 工程。V1.1 为原 V1.0 评审稿的执行修订建议。已确认的产品边界、项目指令与已生效团队规则继续适用。本文入库不构成正式签署。批准时登记批准人、日期、适用版本、范围和可核验记录。

## 1. 规则归属

[产品蓝图](../docs/archive/BP-WKG-v2.1.md) 第 12、15、17 章维护资产、ENG-001～016 和变更原则。[工程决策](../docs/archive/BP-WKG-v2.1.1.md) 记录技术选型。[阶段基线](../docs/archive/SB-WKG-v2.2.md) 分配 D0～D6，[原阶段基线](../docs/archive/SB-WKG-v2.1.md) 保存出口、准入和发布判据。需求与断言以仓库 prd 目录适用版本为准。[交付索引](../docs/archive/DI-WKG-v2.2.md) 是唯一进度记录。本文负责代码变更和版本动作，根目录 AGENTS.md 负责引导执行。

变更先绑定实际仓库、基准 SHA、目标、PRD@版本、REQ、ITEM、EXIT、缺陷或决策及排除项。以实际代码和证据识别复用、修复、扩展与新增。纯文档引用所属条款即可。禁止修改历史事实或验收标准来使测试通过。

## 2. 分支、提交和评审

沿用 master 主线。短分支从核对后的主线切出。feature/描述、fix/缺陷号-描述、test/描述、docs/描述、chore/描述、upgrade/组件-目标用于相应工作。名称使用小写英文、数字与连字符。release/X.Y.Z 用于范围已确定后的独立版本准备。hotfix/缺陷号-描述从已验证部署标签或 SHA 切出，必要时进入 maintenance/X.Y。

建议以一个可独立验证和回退的目标组织工作。与同一修复配套的测试、说明和索引可以同分支提交。按独立风险、回退边界和负责人决定是否拆 PR。任务清单不自动决定分支数量。允许对固定分支 SHA 或清楚记录来源的临时集成结果先行试构建。只有最终核准提交的构建可以作为对应发布制品。

提交格式为 type(scope): 简短动作，正文写关联编号、前后行为、兼容性、验证和回退。避免夹带无关重构。合并前核查实际差异、目标、最新提交、自动化和讨论。权限、凭证、跨主体、迁移及恢复由相应责任岗复核。Agent 不能替代责任人批准。禁止直接强推、未经授权改主线或绕过保护。

V1.0 §4.2 的人数与合并方式保留为待确认建议。普通 PR 建议 1 名非作者，敏感及版本 PR 建议 2 名非作者并覆盖维护者和相应专业岗。普通变更建议 squash，版本准备、紧急修复和维护线建议 merge commit。执行时核对已经采纳的规则与实际保护，采用更严格的有效要求。不得凭评审稿自设审批，也不得因平台未启用保护而取消项目要求。待审期间继续不依赖批准的验证工作。

## 3. 版本号与制品

- WKG 采用独立的 X.Y.Z。已分发版本的兼容修复升修订号，兼容新增或批准的 0.x 里程碑升次版本，1.0 之后的破坏性变更升主版本并先评审迁移与退役。0.x 破坏性变更至少升次版本并明确影响。按授权分发，单次提交不自动触发发版。
- Git 标签为 vX.Y.Z，Python 包、运行时、MCP serverInfo.version 为 X.Y.Z，Compose 网关镜像为 weknora-gateway:X.Y.Z。候选示例为 v1.0.0-rc.1、1.0.0rc1 和 1.0.0-rc.1。迁移、MCP 协议、工具契约及管理 API 独立维护。
- 核对 src/pyproject.toml、src/wkg/__init__.py、src/compose.yaml、服务初始化、安装探测、版本断言、部署说明和 wheel 元数据。历史快照不得批量改号。依赖有变化才重锁。新 SQL 连续编号，保留历史文件。校验 wheel 内脚本和第三方许可。
- D0～D4 为工程或联调阶段，D5 为候选验收，D6 为首次正式发布与交接。目标号和依赖沿用阶段基线。计划目标、已提交、已合并、已打标、已发布、已上线和已签收分别记录。

## 4. 每个动作的判据

| 动作 | 应完成的核对 | 未满足时的边界 |
|---|---|---|
| 开发修复 | 原条款、失败样本、当前实现、可回归断言、禁止副作用 | 契约不变按缺陷处理。新需求依原 PRD 准入，未裁决的权限变化不实施 |
| 提交和合并 | 功能与反例、受影响回归、差异和脱敏检查、实际所需专业复核、兼容与回退 | 未解决的强制失败不能标可合并。未批准合并不妨碍独立测试 |
| 版本准备 | 锁定范围和主线 SHA，必要时建立 release 分支，核对版本字段、说明、风险、升级和试构建 | 未进入目标提交的内容不能宣称已交付 |
| 工程标签 | 获得打标授权，核准最终 SHA、目标级别验证与标签触发范围。先查同名引用 | 只创建不可变附注或签名标签。核对远端解引用提交，同名冲突即停。不得覆盖或移动标签 |
| 候选和正式发布 | 在干净工作树检出实际核准 SHA，构建并记录摘要。核对同一候选、真实环境、正式证据、回退与授权 | 缺必需证据不得正式放行。RC 转正式后按新 SHA 和新制品重新验证，不挪用旧结果 |
| 上线与交接 | 同一获批制品晋级，记录环境、配置、冒烟、撤权复验和签收 | 生产动作需独立授权，PH-01 必需出口和 HO-001 按基线执行 |

本地检查在 src 下使用项目锁定环境与隔离数据库。至少核对适用的静态检查、pytest 回归、安装及迁移验证。Compose 静态、镜像构建和容器就绪分别记录。当前 78 项验收入口为证据重放。scripts/gate.py 退出 0 仍需核对候选身份，退出 1 为缺证或无效，退出 2 为工具异常。三端真实联验不得由模拟接口或 SDK 代替。工程标签不触发默认生产发布。

## 5. 来源、兼容与回退

WKG 独立维护历史。Dispatch 只定向复用，固定来源 SHA、符号、差异与许可，参照 src/docs/REUSE.md 和 src/third_party/。禁止整仓合并或引回静态 Key、空间切换与旧工具集。上游或依赖升级记录旧新版本、兼容覆盖、实际实例与回退点。验证身份、工具可见性、共享只读、分页、撤权、幂等、错误码与数据迁移。未经授权不得修改上游。

线上故障先核对实际部署 SHA 和制品。主线混有不可发布内容时从故障版本建立维护线，经复核修复后向主线回带并保留来源。回退前保全撤销记录、审计、未决回执和恢复点。确认旧程序兼容结构，否则按已演练方案恢复或前向修复。先验旧授权拒绝，再验合法业务。不重发 UNKNOWN，不回删上游文档，无安全版本时隔离受影响入口。

## 6. 最低记录与修订

PR 正文写目标与排除项、基准及实际提交、涉及条款、改动和契约差异、前后验证、未执行项、证据、风险、回退及真实复核。版本登记在原 DI 引用主线 SHA、相关 PR、标签解引用 SHA、wheel 与镜像摘要、锁文件、迁移和工具契约摘要、运行环境、证据、批准及部署状态。未发生的动作留空或明确未执行。公开内容不得含真实 Key、DSN、用户正文、附件、未脱敏日志和受控验收原件。

V1.1 修订重点为区分开发验证、合并、标签和发布条件，保留专业复核与版本追溯，允许同一交付目标下合并组织代码、回归和文档。评审人数、合并方式、标签权限和自动化发布触发范围按实际决议登记，未确认项不伪造批准。
```

## 附录 B　根目录 AGENTS.md 建议正文

```markdown
# WeKnora Gateway 工程执行约定

## 开始工作

先读 [文档导航](../docs/README.md)、[产品蓝图](../docs/archive/BP-WKG-v2.1.md) 第 12、15、17 章、[工程决策](../docs/archive/BP-WKG-v2.1.1.md) 和 [版本规则](../docs/archive/weknora-gateway-repository-rules.md)。核对分支、工作树、远端完整 SHA、相关 PR 的真实差异与软件版本。历史快照不代表当前主线。

按 [阶段基线](../docs/archive/SB-WKG-v2.2.md) 确定里程碑，按 [原阶段基线](../docs/archive/SB-WKG-v2.1.md) 查 ITEM、EXIT、计划准入和交接。进度只查和更新 [交付索引](../docs/archive/DI-WKG-v2.2.md)。从当前导航找到有效计划，结合 [模块](../docs/archive/CODE-BASELINE-v0.1.0.md)、[差额](../docs/archive/GAP-WKG-v0.1.0.md)、[缺陷](../docs/archive/DEFECT-WKG-v0.1.0.md) 和 prd/ 对应卷核对存量，不能把开放 PR 当成未实现，也不能以版本号判断已发布。

## 确定范围

1. 沿用蓝图 ENG-001～016。区分沿用、缺陷修复、差量扩展、新能力与范围外事项。按实际影响引用 ENG、ITEM、PRD@版本、REQ、A 与 EXIT。已有实现先复现和补差。
2. 变更权限和产品边界先回蓝图。变更阶段范围、依赖和出口先回阶段基线。字段、错误码和验收口径变更先回对应 PRD。契约不变的缺陷回原缺陷、计划和测试。仅进度变动更新原 DI。
3. 新需求正式计划按 SB 第 7.4 节和 PRD 第 28、31、35 章核验。未经批准不得自行转状态或换文件名规避准入。当前任务明确授权的存量修复依原约束执行，不外推到新范围。
4. 发现冲突时列出原文位置、影响动作、需要的证据和责任角色。只暂停受影响动作，继续其余已授权工作。不得自设或取消分支要求、评审人数、里程碑和放行条件。

## 实现与验证

在 src/wkg/ 增量修改。统一判权，工具层不拼接上游 URL、不读取空间 Key。下游只持网关业务 Key，无工具参数切换空间。共享只读，拒绝路径上游写请求必须为零。DEF-002 在产品裁决前保持 SCOPE_INCOMPLETE，不以放宽目录完整性换取测试通过。禁止恢复 Dispatch 全工具集、静态 Key 回退或创建第二套网关。

针对受影响条款逐项记录触发条件、成功与异常结果、禁止副作用、代码、测试和证据。重点检查所有失败出口、事务回滚、跨主体、取消、超时和清理，已有测试未覆盖的强制行为要补测。先复现再最小修复。写入状态不明不重发。结构变更新增连续编号 SQL，保留旧脚本并验证空库、存量升级、失败恢复和撤权不复活。

在 src/ 下使用隔离环境运行适用检查。不得借生产库执行测试。区分静态、单元、集成、真实消费者、验收及发布结果。src/docs/baseline/ 为冻结输入，不覆盖。正式证据缺失时 scripts/gate.py 必须失败。不能以测试数量、入口收集或模拟上游替代正式验收。

## 提交与交接

按已采纳的版本规则和真实保护执行。只提交同一目标的必要差异，保留用户工作区。权限、凭证、迁移和恢复按职责复核。待审时继续独立验证。标签、分发、部署需对应授权。公开记录不得含秘密或业务原件。

在原缺陷、差额和 DI 回填实际执行情况，必要时同步模块说明。核对强制路径、真实 SHA、证据和未决条件后才能宣布该范围完成。完成的计划归档并更新导航，新阶段仍按准入推进。汇报实际可用功能、测试和缺口、提交位置及下一项真实依赖。
```

## 附录 C　经基准复现的附件回归用例

目标文件为 `src/tests/test_attachment_cleanup.py`。以下用例在固定基准上应为 1 通过、2 失败。修复后应全部通过。第 4 节中的隔离、失败复查与幂等测试需要另行复用或补充。

```python
import io

import httpx
import pytest
from conftest import Peer, cmd
from pypdf import PdfWriter

from wkg import write
from wkg.core import db, one
from wkg.files import stage


@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("explicit_shared", "TARGET_INVALID"),
        ("default_disappears", "TARGET_INVALID"),
        ("shared_timeout", "SCOPE_INCOMPLETE"),
    ],
)
def test_rejected_file_is_cleared(peer, upstream, monkeypatch, case, expected):
    account = peer.account
    if case == "default_disappears":
        cmd("grant.publish", account["g"], 1, **account["policy"], default_write_kb_id="a")
        peer = Peer(peer.client, account)
    data = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.write(data)

    def upload_ref(name):
        return stage(account["k"], name, data.getvalue(), "qa")["attachment_ref"]

    ref = upload_ref("probe.pdf")
    unrelated = upload_ref("unrelated.pdf")

    def state(key):
        with db() as c:
            return one(
                c,
                "SELECT payload IS NULL AS cleared, expires <= now() AS expired "
                "FROM attachments WHERE ref=%s",
                key,
            )

    initial = {"cleared": False, "expired": False}
    assert state(ref) == initial
    if case == "default_disappears":
        original = upstream.handle

        def no_own_bases(request):
            if request.url.path == "/api/v1/knowledge-bases":
                return httpx.Response(200, json={"success": True, "data": []})
            return original(request)

        monkeypatch.setattr(upstream, "handle", no_own_bases)
        args = {}
    elif case == "shared_timeout":
        upstream.fail_shared = True
        args = {"knowledge_base_id": "a"}
    else:
        args = {"knowledge_base_id": "s"}

    def forbid_consume(*args, **kwargs):
        pytest.fail("a rejected target must not read the file")

    monkeypatch.setattr(write, "consume", forbid_consume)
    out = peer.call("upload_document", attachment_ref=ref, **args)
    assert out["code"] == expected
    assert upstream.posts == 0
    assert state(unrelated) == initial
    current = state(ref)
    assert current is not None and current["cleared"], current
```
