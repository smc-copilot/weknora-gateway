# WeKnora Gateway｜本地 Codex 执行任务书 · D1 → v0.2.0

将本文件作为完整任务指令执行。工作目录为 [smc-copilot/weknora-gateway](https://github.com/smc-copilot/weknora-gateway) 的本地克隆。首次执行从第 1 节开始，后续运行先核实已有成果，从首个未完成步骤继续。本文件已纳入《WeKnora Gateway 版本创建与代码仓库管理规则》V1.0 的相关要求，无需将提示词或规则副本提交进仓库。

## 1. 执行目标和授权

你是本轮工程交付负责人。请直接检查、修改、测试、提交并核对结果。先用几行说明起点和推进顺序，然后开始执行。不要只生成开发计划或代码片段。遇到可独立推进的工作，继续完成，不因某一个 PR 等待评审而停掉其他任务。

| 项目 | 本轮约定 |
|---|---|
| 远端 | `https://github.com/smc-copilot/weknora-gateway.git`，允许指向同仓库的 SSH 地址 |
| 主线 | `origin/master`。以执行时重新获取并核过的 SHA 为实际基准 |
| 已核 D0 | [546f770eedb3521044b7101b3ab12187c8248669](https://github.com/smc-copilot/weknora-gateway/commit/546f770eedb3521044b7101b3ab12187c8248669)，源码位于 `src/`，版本 `0.1.0`。不依赖同名标签 |
| 里程碑 | PH-01 / D1，四项工程修正，目标 `v0.2.0` |
| 提交目标 | D0 登记 PR、四个任务 PR、版本准备 PR，最后补录真实合并与构建结果 |
| 版本分支 | `release/0.2.0`，仅在四项已进入主线并通过集成回归后创建 |
| 交付边界 | 工程版本提交、合并后复验与追溯。正式验收、生产发布和上线不在本次范围 |

执行本指令时，可在目标仓库创建本轮短分支、提交、推送这些分支并创建或更新对应 PR。按第 6 节取得真实评审且当前账号有合并授权时，执行合并。没有权限时保留本地提交和可直接使用的 PR 正文。不得代替评审人批准，不直接推送 `master`，不合并无关 PR，不更改仓库保护或账号权限。提交版本与创建标签分别处理，标签条件见第 9 节。

**禁止越界**。沿用现有独立网关和八工具契约。下游使用网关业务 Key，不传空间 ID，不接触 WeKnora 空间 Key。共享仅查询和阅读，上游共享写请求必须为零。保留撤权、审计、幂等和未知提交不重放。不得修改 DEF-002 的拒绝语义，不恢复 Dispatch 的完整工具集，不加入新身份源、密钥平台、Portal、管理 API、D2～D6 研发或生产变更。禁止改写历史、强推、覆盖标签、删除用户文件或使用真实业务数据验证。

## 2. 检出与基线核验

### 2.1 先读后写

已有克隆从仓库根目录执行。若当前目录没有项目，先查工作区中是否已有克隆。确无克隆时在空位置执行 `git clone https://github.com/smc-copilot/weknora-gateway.git`。不要初始化第二个仓库，不用 ZIP 覆盖 Git 历史。下面使用 Bash，Windows 可使用 WSL2 和 Linux 文件系统，或使用语义相同的本地命令。

1. 用 `git rev-parse --show-toplevel`、`git status --short --branch`、`git worktree list` 和 `git remote get-url origin` 核对工作区与目标。只报告脱敏后的远端地址。核查适用的 `AGENTS.md`。若有用户改动，原地保留，在独立工作树执行，禁止替用户 stash、reset 或 clean。
2. 确认 origin 后运行以下只读核验及抓取，记录输出。检查 Git 身份、GitHub 身份、可用的 PR 工具、分支规则、未完成及已合并 PR、标签和自动化触发条件。优先使用可用的 GitHub 接口，也可用 `gh`。不打印 token。

```bash
git fetch origin --prune --tags
git ls-remote --symref origin HEAD
git ls-remote --heads --tags origin
git branch --all --verbose --no-abbrev
D0=546f770eedb3521044b7101b3ab12187c8248669
BASE=$(git rev-parse --verify 'origin/master^{commit}')
git show -s --format='%H %s' "$BASE"
git merge-base --is-ancestor "$D0" "$BASE"
git log --oneline "$D0..$BASE"
git diff --stat "$D0" "$BASE"
git show "${BASE}:src/pyproject.toml"
git show "${BASE}:src/wkg/__init__.py"
git show "${BASE}:src/compose.yaml"
```

逐项判断退出码。浅克隆先补所需历史。确认三处版本、默认分支和 D0 祖先关系。若主线已有新提交，检查差异并沿用已完成工作，不回退到旧提交重做。若版本已推进，先查 `release/0.2.0`、对应 PR、合并提交和 `v0.2.0` 解引用。已完成则复核和补缺，不重复提版。若仓库、主线、版本归属或任务范围冲突，暂停受影响写入，报告实际差异和所需裁决。

### 2.2 固定任务输入

阅读实际基线上的以下文件。比较计划、实现、测试、已提交记录，再决定最小改动。若仓库还没有版本规则文件，执行本指令中的分支、评审和版本规则。

| 阅读顺序 | 输入与用途 |
|---|---|
| 1 | `AGENTS.md`、`docs/README.md`、如已入库的 `docs/weknora-gateway-repository-rules.md` |
| 2 | `docs/SB-WKG-v2.2.md`、`docs/DI-WKG-v2.2.md`、`docs/CODE-BASELINE-v0.1.0.md`、`docs/GAP-WKG-v0.1.0.md`、`docs/DEFECT-WKG-v0.1.0.md`、`docs/DEV-PLAN-D1.md` |
| 3 | `docs/BP-WKG-v2.1.md`、`docs/BP-WKG-v2.1.1.md`、`docs/SB-WKG-v2.1.md` 第 3、6、7 章，核对 ITEM、EXIT 和工程决策 |
| 4 | `prd/PRD-WKG-01-v1.0.md` 至 `prd/PRD-WKG-04-v1.0.md`。主责 01、03、04，02 用于核对共享和回归约束 |
| 5 | `src/README.md`、`src/docs/OPERATIONS.md`、`src/docs/VERIFICATION.md`、`src/docs/tools.json`、相关源码、SQL、脚本与测试 |

原索引中 PRD 为 `BLOCKED_FOR_PLAN` 时，沿用已列明的 D1 修正范围继续工作，禁止自行改变审批状态。不要改 `src/docs/baseline/`、历史验证记录、历史包摘要或 PRD 验收断言。若 D1 计划已归档，读取归档与索引核实是否已经交付。

## 3. 分支、环境和 D0 追溯

### 3.1 一个目标一个短分支

| 顺序 | 分支 | 建议提交标题 | 非作者评审 |
|---|---|---|---|
| 0 | `docs/bind-d0-commit` | `docs(baseline): 登记 D0 远端源码基准` | 1 人 |
| 1 | `fix/def-001-clear-rejected-upload` | `fix(write): 清理被拒绝上传的附件密文` | 2 人，维护与安全 |
| 2 | `feature/ordered-migrations` | `feat(db): 支持按编号顺序升级数据库` | 2 人，维护与数据恢复 |
| 3 | `fix/def-003-private-config` | `fix(auth): 拒绝权限过宽的网关配置文件` | 2 人，维护与安全 |
| 4 | `test/compose-loopback` | `test(ops): 核对 Compose 网关仅绑定本机` | 纯测试 1 人，涉及敏感改动按更高要求 |
| 5 | `release/0.2.0` | `chore(release): prepare 0.2.0` | 2 人，维护与发布 |
| 6 | `docs/bind-d1-release` | `docs(delivery): 补录 D1 合并提交与构建证据` | 1 人 |

先发 D0 文档 PR。将唯一索引中的“远端提交无”改成仓库、`master`、完整历史 D0 SHA 和证据来源，保留当时 45 项记录、缺证与未签收状态。旧包摘要无法绑定则写“未绑定”。如果已有正确记录，跳过空 PR。不要补打 `v0.1.0`。

每项任务从当时最新已核的 `origin/master` 切出。先查同名本地分支、远端分支、工作树和 PR。已有本次工作则接续，禁止覆盖他人分支。新建示例如下，其他任务替换分支和目录。

```bash
git fetch origin --prune --tags
git worktree add --no-track -b fix/def-001-clear-rejected-upload ../wkg-d1-t1 origin/master
git -C ../wkg-d1-t1 rev-parse HEAD
git -C ../wkg-d1-t1 status --porcelain
```

优先顺序集成。评审等待期间可从已核主线独立完成其他任务。多个任务修改同一测试文件时分开提交，合并前同步最新主线、处理冲突并复跑。必要时在临时 detached 工作树合入四个确切任务提交做联合预检，结果单列，不向远端推临时集成历史，不从它切版本分支。

### 3.2 准备独立测试环境并复跑基线

- 使用 Python 3.12、独立虚拟环境、OpenSSL、PostgreSQL 16。优先核对现有 `WKG_TEST_DATABASE_URL` 确为可丢弃测试实例。未配置或用途不明时，优先用已有 Docker 或本地 PostgreSQL 工具创建本次专属、仅回环可达的临时实例并设置该变量。禁止借用业务库、生产库、WeKnora 库或默认 DSN。
- 检查 `src/tests/conftest.py` 和 `src/scripts/verify_install.py` 的建库、建角色和清理要求。用临时测试管理员，应用仍以受限角色验证。隔离继承的 `WKG_*_FILE`、上游凭证和 `PYTHONPATH`，避免读到真实配置。多工作树各用独立环境、临时库名和端口。
- 不修改全局 Python、系统服务、防火墙或生产配置。不打印环境变量全集，不启用命令回显泄密。证据与构建产物保存在仓库外按 SHA 分隔的私有目录，报告使用脱敏摘要。

以下命令在选定工作树的 `src/` 内、激活独立环境后执行。数据库未就绪时先完成不依赖它的检查，不得把未执行项算作通过。

```bash
python -V
python -m pip install -r requirements.lock
python -m pip install pytest==9.2.0 ruff==0.17.8
python -m pip check
python -m ruff check wkg scripts tests
python -m pytest --collect-only -q tests/acceptance
```

核实测试库后执行 `python -m pytest -q`。按第 5 节验证缺证门禁。记录基线 SHA、实际工具版本、用例清单、命令、退出码、失败原因。历史 45 项仅供比对，识别本轮新增、原有失败与回归。不要擅自升级依赖来消除错误。

## 4. 按四项任务实施

每项先核查现有路径，添加有区分力的测试，保留修复前失败原因，再最小改动、定向复测、全量回归、检查差异、提交并提 PR。若当前已满足要求，保留实测证明，不制造失败或重复实现。下面的测试命令从 `src/` 运行，新测试先写入再运行。

### T1 · DEF-001 · 拒绝上传立即清除密文

对应 ITEM-01-010、REQ-WRITE-003、A-WRITE-008/009、T08/T14。检查 `wkg/write.py` 的 `write`、`wkg/files.py` 的 `stage/consume`、`wkg/server.py` 的 `maintain` 和现有测试。

1. 在 `tests/test_gateway.py` 用现有夹具暂存合法 PDF。确认初始 payload 非空。显式向共享库 `s` 上传，断言 `TARGET_INVALID`、`upstream.posts == 0`。在调用清理任务前，用独立数据库连接断言该行仍在且 `payload IS NULL`。先复现原实现该断言失败。
2. 仅处理本次拒绝上传的引用。使用服务端已验证的 `domain` 与 `attachment_ref` 双条件、参数化 SQL。先让清除事务成功提交，再返回拒绝，避免异常引发清理回滚。不得解密、调用 `consume`、改投默认库或发写请求。保留原有拒绝与幂等语义。
3. 重复拒绝和执行 `maintain()` 后仍为空。以另一授权域的有效引用做反例，证明不能清除他人附件，且同域另一合法暂存仍可用。证明正常上传只写一次、过期照常清理。不要提前清空全部未过期附件。
4. 核对缺陷册的清理失败隔离及 60 秒重试要求。若需补偿，优先复用已有过期标记和维护周期，测试注入一次清除失败，验证无法再消费及后续清除。按计划限定范围，禁止为此引入新业务表或后台系统。不能证明的失败场景在缺陷册保留，禁止仅凭二次查询空值宣称已验证失败重试。

```bash
python -m pytest -q tests/test_gateway.py::test_rejected_upload_clears_payload
python -m pytest -q tests/test_gateway.py::test_files tests/test_gateway.py::test_shared_no_post
```

### T2 · 顺序迁移与失败恢复

对应 ITEM-01-001、REQ-IAM-001、REQ-OPS-004、T11/T16。T17 保持建议状态。修改 `wkg/core.py` 及必要测试，新增 `wkg/002.sql`。禁止修改 `001.sql`。新增 SQL 按计划只建立升级标记。

```sql
CREATE TABLE schema_upgrades(
    version int PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO schema_upgrades(version) VALUES (2);
```

- 在现有 `migration` 事务锁内按连续编号执行。只允许显式迁移写结构。空库执行 001、002。真实 v1 库先验旧版本、摘要、结构和主密钥，再仅执行 002。已达 v2 重跑无新增副作用。普通 `schema()`、服务启动不得隐式升级。
- `wkg_schema` 保持单行，版本 2、摘要对应 002 文件实际字节，结构值为迁移完成后的 `shape(c)`。核对 `master_check` 与 `live()`、`ops.gate` 一致，避免把现有密钥校验常量机械地随版本递增。新库默认关闭，已关闭库不可因升级自动开放。异常不得留下半升级状态。
- **必须创建独立真实 v1 样本**。`tests/conftest.py` 的 session 夹具会自动调用 `schema(True)`，不能用该夹具已升到 v2 的库冒充旧库。用 D0 代码独立进程初始化隔离库，或用未改的 001 和真实 v1 元数据构造等价库。升级前断言版本 1 且无标记表。不要只把 v2 库的版本字段改回 1。
- 覆盖空库、v1→v2、重复和并发迁移、普通检查不改库、摘要错误、结构漂移、错误主密钥、未来版本、脚本断号及异常回滚。漂移不得被新摘要覆盖。注入中途失败，证明版本、标记表和业务数据一致回滚，排除故障后可重试。
- 用合成主体、授权、已撤销 Key、回执和审计记录核对升级前后状态。至少演练一次隔离库关闸、检查点、备份、迁移、恢复和复核。用旧代码验证恢复出的旧库，用新代码验证升级库。严格遵循 `wkg close`、`wkg checkpoint` 和 `wkg open --checkpoint` 的实际语义，保留原主密钥，验证撤权不复活、未决写不重发。不得在 v2 库直接运行旧版，或用空库重建冒充恢复。区分事务回滚、备份恢复和生产恢复证明。

```bash
python -m pytest -q tests/test_gateway.py::test_schema tests/test_gateway.py::test_schema_upgrades_from_version_1 tests/test_gateway.py::test_checkpoint_gap
```

### T3 · DEF-003 · 文件权限与启动拒绝

对应 ITEM-01-004、REQ-IAM-004、DEC-007、T13/T16。检查 `wkg/core.py` 的 `setting/db`、`wkg/native.py` 的 `registry` 和 `wkg/server.py` 的 `lifespan`。

1. 在 POSIX 上对已配置的 `WKG_REGISTRY` 与 `WKG_DATABASE_URL_FILE` 采用统一权限判断。按计划要求 `mode & 0o077 == 0`。验证可读的 0600、0400 通过，0644、0640、0604 等宽松模式被拒，使用一致的 `PRIVATE_FILE` 或计划允许的错误码。不可读取时不得通过其他配置绕开失败。
2. 同时验证启动路径和实际读取路径。D0 的 registry 按需读取，只在 `registry()` 里加检查无法证明启动拒绝。为两种文件分别构造启动失败用例，确认服务未进入就绪状态。测试合法启动后权限变宽再读取的行为。保留合法环境变量模式及原有 CLI 用途。不要把检查扩展到所有挂载文件。
3. 检查 `tests/conftest.py`、`scripts/verify_install.py` 的临时 registry 创建方式。必要时显式以受限权限创建合成配置。测试用例自己设置目标权限，验证不依赖调用者 umask。不得跳过生产检查、全局替换操作系统行为或修改用户实际文件来消除测试失败。
4. POSIX 上实际执行文件权限和启动测试。Windows 原生逻辑模拟单列，不能替代 POSIX 实测。核对 `scripts/configure.py`、Compose 挂载与运行 UID/GID。不要将 PostgreSQL 容器专用 secret 文件和网关应用文件混为一类。日志、响应、审计、异常不得含测试哨兵密钥或 DSN。
5. 缺陷册仅更新 D1 的文件权限子项。生产密钥托管仍开放。

```bash
python -m pytest -q tests/test_gateway.py::test_registry_must_be_private tests/test_gateway.py::test_audit
python -m pytest -q -k 'private or registry or dsn or startup'
```

### T4 · Compose 默认绑定本机

对应 REQ-OPS-005。先检查 `compose.yaml` 的 `services.gateway.ports`，在 `tests/test_gateway.py` 增加 `test_compose_binds_loopback`。

- 默认映射仅 `127.0.0.1:${WKG_PORT:-8765}:8080`。校验默认端口和自定义端口均保留回环地址，不能有第二条公开映射、无地址绑定、IPv6 全地址或 host 网络绕行。断言聚焦 gateway，不能仅靠注释中出现字符串通过。
- 当前配置符合时只加回归。用内存样本或临时副本证明测试能识别公开映射，不实际启动开放端口的容器。不要误改容器内 Uvicorn 的监听地址。静态测试无需 Docker，不为此新增运行时依赖。
- 执行 `python -m pytest -q tests/test_gateway.py::test_compose_binds_loopback`。真实 Compose 构建和就绪验证按第 7 节单独记录。

## 5. 统一验证和证据规则

所有任务分支跑定向测试和完整本地回归。四项集成主线、版本 PR 头和最终合并提交分别复跑。每次先核实工作树和依赖环境，再在 `src/` 下执行。

```bash
python -m pip check
python -m ruff check wkg scripts tests
python -m pytest -q -ra
python -m pytest --collect-only -q tests/acceptance
```

比较基线与本轮的用例 ID，报告实际通过、失败、错误、跳过和预期失败。检查授权、共享写零请求、跨主体、撤权、重复提交、未知回执、审计与 MCP SDK 回归，禁止通过跳过原用例或修改预期掩盖问题。没有真实证据时只收集 78 条正式验收入口。下面用临时空目录独立验证门禁的拒绝行为，不污染正式证据目录。

```bash
python - <<'PY'
import json, os, subprocess, sys, tempfile
with tempfile.TemporaryDirectory() as empty:
    run = subprocess.run(
        [sys.executable, "scripts/gate.py"],
        env={**os.environ, "WKG_EVIDENCE_ROOT": empty},
        capture_output=True, text=True,
    )
    print("empty evidence gate exit", run.returncode)
    if run.returncode != 1:
        raise SystemExit("unexpected gate exit")
    data = json.loads(run.stdout)
    print("gate", data["gate"], "missing", len(data["missing"]))
    if not (data["gate"] == "FAIL" and data["required"] == 78
            and len(set(data["missing"])) == 78
            and not data["invalid"] and data["candidates"] == 0):
        raise SystemExit("unexpected empty-evidence result")
PY
```

外层检查成功只证明门禁能拒绝缺证。单独登记内部结果 `FAIL / exit 1`。空目录测试不能证明真实证据目录的当前状态。若提供了对应候选的受控证据，另以真实只读路径运行 `python scripts/gate.py` 并核对候选身份。未提供时注明“本轮正式验收未执行，沿用上次记录，未放行”。退出码 2 为脚本错误，必须排查。严禁写虚假 `result.json`、复用其他版本证据、改门禁条件或把 78 条收集成功算作正式通过。

**每个检查留证**。至少包含运行时间和时区、任务、源码 SHA、是否有未提交差异、命令、环境、退出码、用例数量、关键断言、失败原文的脱敏片段与证据位置。红测记录以基准 SHA 加测试差异摘要标识，提交后在干净工作树复验。证据保留在私有目录，公开 PR 仅给可复核的安全摘要及引用。禁止提交凭证、个人信息、原始业务数据、临时数据库、虚拟环境、构建包或含密钥的日志。

## 6. 任务提交与 PR 合并

每完成一项就检查 `git status --short`、`git diff --check`、`git diff` 和新增文件。逐个显式 `git add -- <已核文件>`，执行 `git diff --cached --check`、`git diff --cached --stat`、完整暂存差异和敏感信息核查。禁止全量盲加。只在确有目标差异时提交。提交正文绑定实际 PRD、REQ、DEF、相关 EXIT、测试与回退。

以任务 1 为例，以下命令在该工作树根目录执行。已提交、已推送或已有 PR 时先核实再决定下一步。使用现有 GitHub 接口或等价命令，不能因缺少 `gh` 直接判定远端无权限。

```bash
git commit -m "fix(write): 清理被拒绝上传的附件密文" \
  -m "D1 / DEF-001 / PRD-WKG-03@1.0 / REQ-WRITE-003 / T08 T14" \
  -m "${WKG_TEST_AND_ROLLBACK:?填写实测摘要与回退方式}"
git rev-parse HEAD
git push -u origin HEAD:refs/heads/fix/def-001-clear-rejected-upload
gh pr create --repo smc-copilot/weknora-gateway --base master \
  --head fix/def-001-clear-rejected-upload \
  --title "fix(write): 清理被拒绝上传的附件密文" \
  --body-file "${WKG_PR_BODY:?填写已核对的脱敏 PR 正文路径}"
```

每个 PR 正文至少覆盖以下六项，使用实际结果替换说明。

| 字段 | 必填内容 |
|---|---|
| 目标与范围 | D1 / v0.2.0，基准 SHA、分支、目标 master、PRD/REQ/DEF/ITEM/EXIT，排除项 |
| 实现 | 原行为、改动、影响模块、权限和兼容性、数据迁移或文件权限影响 |
| 验证 | 红测与绿测、完整回归、环境与退出码、脱敏证据、未执行项 |
| 风险与回退 | 如何撤销代码，涉及数据时如何恢复，哪些行为绝不能回退 |
| 交付 | 对应 DI、GAP、DEFECT 条目及待补记录，正式验收与发布真实状态 |
| 评审 | 所需角色、当前 head SHA、已取得的批准、仍缺少的条件 |

普通任务和文档 PR 默认 squash 合并。版本 PR 用 merge commit。合并前核对 base/head、最新差异、有效非作者批准人数与职责、讨论和必需检查。确认当前授权允许合并，锁定实际已审 head SHA，禁止管理员绕过。任一实质变动后重新验证及评审。合并后获取实际 merge SHA，验证已进入 `origin/master`。squash 后应验证合并结果，不能拿原分支 SHA 的祖先关系替代。

若等待外部批准，先完成全部独立任务、PR、联合预检和脱敏交付摘要。可在仓库外准备索引待回填片段，不得虚构主线已合并。只有剩余动作确实依赖审批时才暂停，列出 PR 链接、缺少的批准角色和续跑起点。

## 7. 创建 v0.2.0 版本提交

### 7.1 进入条件

逐个复核 D0 已登记、四个任务均已进入 master，记录对应 PR、合并 SHA 与验证证据。刷新远端，在干净检出上执行第 5 节集成回归。核对 D0 到当前主线的完整变化，不夹带 D2 或未批准范围。检查本地与远端同名分支、标签及 PR。若有冲突不得覆盖。保留 D1 工程检查与正式验收门禁各自的结果，缺少正式 A 证据本身不阻止提交 D1 工程版。

```bash
git fetch origin --prune --tags
git log --oneline 546f770eedb3521044b7101b3ab12187c8248669..origin/master
git diff --stat 546f770eedb3521044b7101b3ab12187c8248669..origin/master
git ls-remote origin refs/heads/release/0.2.0 refs/tags/v0.2.0 'refs/tags/v0.2.0^{}'
```

仅在上述条件满足且分支未占用时，锁定已测主线完整 SHA，核对远端未漂移，再运行 `git worktree add --no-track -b release/0.2.0 ../wkg-release-0.2.0 <已测主线完整SHA>`。后续改版仅在这一工作树进行。

### 7.2 版本字段与文档

| 位置 | 要求 |
|---|---|
| `src/pyproject.toml` | `[project].version = "0.2.0"`，分发名不变 |
| `src/wkg/__init__.py` | `__version__ = "0.2.0"` |
| `src/compose.yaml` | 仅网关镜像为 `weknora-gateway:0.2.0`，保留数据库镜像、宿主回环端口与其他隔离设置 |
| `src/wkg/server.py` | 保留读取 `__version__`，实测 MCP initialize 的 `serverInfo.version` 为 `0.2.0`，不要改协议版本 |
| `src/README.md`、`src/docs/OPERATIONS.md` 等当前说明 | 同步安装、升级前关闸、检查点、旧库备份、启动权限、验证、失败恢复和版本说明。保留历史版本和已知限制 |
| 交付与缺陷文档 | 在同一版本 PR 按第 8 节写入已有事实。未发生的合并、标签、构建结果留待补录 |

用 `git grep -n -F '0.1.0'` 逐处分类，禁止全局替换。核对依赖锁、第三方许可、工具 Schema、历史 001 文件未发生非预期变化。无依赖变化不重锁。版本分支不承接新功能，发现功能缺陷回到对应任务分支流程，修复合入后重新核定范围。

### 7.3 版本试构建与合并后复验

版本 PR 头和最终合并 SHA **各自独立执行一次**。使用干净工作树、独立 Python 3.12 环境和全新仓库外制品目录。先运行第 5 节。以下从 `src/` 执行，变量 `WKG_OUT` 由你设置为本次 SHA 对应的新建绝对路径，确保其中无旧 wheel。

```bash
(
  set -eu
  : "${WKG_TEST_DATABASE_URL:?需要可丢弃的隔离测试数据库}"
  : "${WKG_OUT:?需要独立的绝对输出目录}"
  python -m pip wheel --no-deps --no-build-isolation . --wheel-dir "$WKG_OUT"
  wheel="$WKG_OUT/weknora_gateway-0.2.0-py3-none-any.whl"
  test -s "$wheel"
  python - "$wheel" <<'PY'
import email, pathlib, sys, tomllib, zipfile
from wkg import __version__
p = pathlib.Path
expected = "0.2.0"
if tomllib.loads(p("pyproject.toml").read_text())["project"]["version"] != expected or __version__ != expected:
    raise SystemExit("version mismatch")
with zipfile.ZipFile(sys.argv[1]) as z:
    names = z.namelist()
    metadata = email.message_from_bytes(z.read(next(n for n in names if n.endswith(".dist-info/METADATA"))))
    if metadata["Version"] != expected or metadata["Name"] != "weknora-gateway":
        raise SystemExit("wrong wheel metadata")
    for n in ("wkg/001.sql", "wkg/002.sql"):
        if z.read(n) != p(n).read_bytes():
            raise SystemExit("SQL mismatch " + n)
    license_path = next((n for n in names if n.endswith("/Dispatch-LICENSE")), None)
    if not license_path:
        raise SystemExit("missing Dispatch-LICENSE")
    if z.read(license_path) != p("third_party/Dispatch-LICENSE").read_bytes():
        raise SystemExit("license mismatch")
PY
  python -m pip install --no-deps --force-reinstall "$wheel"
  python -m pip check
  python -I -c 'import importlib.metadata as m, wkg, sys; print(wkg.__file__); sys.exit(0 if m.version("weknora-gateway") == wkg.__version__ == "0.2.0" else 1)'
  python scripts/verify_install.py
  sha256sum "$wheel" requirements.lock wkg/*.sql docs/tools.json > "$WKG_OUT/SHA256SUMS"
  sha256sum -c "$WKG_OUT/SHA256SUMS"
)
```

确认隔离导入路径指向已安装包。根据现有 SDK 测试补上真实握手版本断言。安装冒烟使用本地 TLS 模拟上游，只能证明已安装 wheel 的路径。不得将 D0 的 `src/SHA256SUMS` 当作新构建清单，或把试构建摘要归给最终提交。

**Compose 分层核验**。静态测试是 T4 的必做项。若本机具备 Docker Compose v2，使用独立项目名、临时合成配置、独立卷与空闲回环端口，核对现有同名镜像，避免覆盖用户镜像。依次验证 `docker compose config --quiet`、`docker compose config --images`、`docker compose build gateway`、独立 db 启动、`wkg migrate`、首次空库 `wkg open`、网关启动、实际端口、`/healthz` 与 `/readyz`。每条命令均使用同一本次专属项目名。仅清理本次创建的资源，不得对默认项目或已有卷执行销毁操作。记录本地 image ID，未入库时 registry digest 留空。缺 Docker 时标记容器未验证，不能声称可部署。已发现的真实启动失败须定位和处理，禁止用静态测试覆盖失败。

### 7.4 提交、合并和固定构建输入

在版本工作树按第 6 节显式暂存和审查。提交 `chore(release): prepare 0.2.0`，在提交正文关联四个实际任务 PR、验证结果、风险及回退。针对该确切提交完成试构建与检查，通过后推送 `release/0.2.0`，创建以 `master` 为 base 的版本 PR，附工程变更说明和证据。若存在待解决问题则保留为草稿，不能标为可合并。

版本 PR 经两名合格非作者批准、必需检查通过且获授权后用 merge commit 合并。取得 GitHub 返回的实际合并 SHA，检查其父提交、版本 PR head 和最终差异，切勿用后来移动的 `master` 顶端代替。以下在仓库根目录运行。

```bash
(
  set -eu
  sha="${WKG_MERGED_SHA:?填写已核实的版本 PR 合并完整 SHA}"
  git fetch origin --prune --tags
  test "$(git rev-parse --verify "$sha^{commit}")" = "$sha"
  git merge-base --is-ancestor "$sha" origin/master
  git show -s --format='%H %P %s' "$sha"
  git worktree add --detach "../wkg-build-$sha" "$sha"
)
```

若已有同 SHA 的干净构建工作树，核验后复用。进入该工作树重新执行第 5 节和第 7.3 节，记录最终 SHA、wheel SHA-256 和其他实际制品摘要。若失败，保留真实合并事实、失败类型和证据，阻止标签，用独立修复 PR 处理，重新确定可核准提交，不改写历史。

## 8. 交付索引及文档同步

按事实发生顺序写入。D0 文档 PR 补历史，任务 PR 记录对应缺陷和测试事实，版本 PR 汇总已合并任务及已知结果，合并复验后以 `docs/bind-d1-release` 从最新主线补最终事实。已有文档 PR 可更新同一份，避免重复开单。

| 文件 | 必须同步的内容 |
|---|---|
| `docs/DI-WKG-v2.2.md` | 保持唯一进度文件与版本 2.2，更新日期、标题、当前候选、工程验证记录。保留 D0 历史。记录 D1 各 PR 和真实合并 SHA、版本提交、最终制品摘要、证据引用、缺口、标签与发布状态 |
| 同一索引第 2 节 | 核对 ITEM-01-001 迁移与恢复、004 凭证权限、010 附件清理、012 审计与交接。005 仍有 DEF-002。分开填写实现、联调、验收、发布。不得把本地修复写成真实联调通过 |
| 同一索引第 3 节 | 对照 D0 与 D1，分别列基线、定向红绿测试、最终全量、Ruff、wheel、安装、数据库、Compose 静态与实跑、78 条收集、空证据负测、正式门禁及未执行原因 |
| `docs/GAP-WKG-v0.1.0.md` | 原地更新 REQ-IAM-001/004、REQ-WRITE-003、REQ-OPS-004/005 等受影响条目，沿用三种状态并列明剩余差额 |
| `docs/DEFECT-WKG-v0.1.0.md` | DEF-001 标明已验证路径和剩余项，DEF-002 保持待裁决，DEF-003 仅记录文件权限部分，关联测试与对应 PR |
| `docs/CODE-BASELINE-v0.1.0.md` | 在原文件补迁移、启动与清理的真实变化，保留 D0 背景。不要批量复制新版本文档 |
| 计划及导航 | 四项实际完成、主线复验后，将 `docs/DEV-PLAN-D1.md` 移入 `docs/archive/`，标记实际完成项，修复相对链接。按仓库约定新建 `docs/DEV-PLAN-D2.md`，仅列真实自有与直接共享目录、检索、阅读、撤销的计划、前提及待提供样本，不实施 D2。同步 `docs/README.md`、`AGENTS.md` 和其他仍指向旧计划的当前入口，保留历史事实 |

回填时保留实际 PR URL、各层 SHA 和日期。不要让提交引用自身尚未生成的 SHA。补录文档提交与版本合并提交分开，最终制品始终绑定实际构建的版本合并提交。检查 Markdown 链接、文件路径、表格、文档版本、状态、测试总数和真实 Git 记录一致。禁止新增第二份 DI、复制蓝图或调整 PRD 审批。

## 9. 工程标签和交付报告

**版本提交为本次目标。** 只有另有明确的工程标签授权、核准的完整合并 SHA、已通过目标级别检查和已核实的标签触发行为时，才可由获授权执行者打标。无此授权时按“版本已提交 / 标签未创建”如实交付，不因缺标签撤销或扣留版本提交。禁止创建正式 GitHub Release、上传 PyPI、推送镜像、部署或生产签收。

若已获授权，分别核对本地和远端 `refs/tags/v0.2.0`。已有同目标附注标签仅复核，冲突即停，不覆盖。仅在两端均不存在时，对已复验且已批准的版本合并 SHA 创建附注标签，**不能标到后续文档提交**。

```bash
(
  set -eu
  tag=v0.2.0
  sha="${WKG_APPROVED_SHA:?需要已核准的版本合并 SHA}"
  test "$sha" = "${WKG_MERGED_SHA:?需要实际合并 SHA}"
  git fetch origin --prune --tags
  test -z "$(git status --porcelain)"
  test "$(git rev-parse --verify "$sha^{commit}")" = "$sha"
  git merge-base --is-ancestor "$sha" origin/master
  if git show-ref --verify --quiet "refs/tags/$tag"; then exit 1; fi
  remote_ref=$(git ls-remote --tags origin "refs/tags/$tag")
  test -z "$remote_ref"
  git tag -a "$tag" "$sha" -m "WKG D1 engineering milestone 0.2.0 | no production approval"
  test "$(git rev-parse "$tag^{commit}")" = "$sha"
  git push origin "refs/tags/$tag:refs/tags/$tag"
  remote_peeled=$(git ls-remote --tags origin "refs/tags/$tag^{}")
  test "$(printf '%s\n' "$remote_peeled" | cut -f1)" = "$sha"
)
```

推送中断先查询远端，保留同一标签对象，不重建。实际打标后在索引补录解引用提交。缺发布权限、评审或外部条件时，完成其余工作，只指出仍需的最小操作，不要请求提供明文凭证。

### 最终回复格式

使用中文，第一行说明**本轮到达的实际节点**，随后提供以下可核验记录。不可用“已完成”笼统代替分支已提交、远端已推送、PR 已合并、工程标签已创建等不同状态。

1. **Git 交付表**。列出 D0、四项任务、版本准备和索引回填的分支、完整提交 SHA、推送状态、PR URL、评审结果、实际合并 SHA。
2. **四项验收表**。逐项给出原行为、实际修改、关键断言、结果、证据路径、剩余风险。单列 DEF-002、DEF-003 余项与未验证的清理补偿。
3. **验证表**。列明基线和最终回归数量、失败和跳过原因、迁移与恢复、权限、Compose、wheel 安装、MCP 握手、78 条收集、缺证门禁退出码及正式验收状态。
4. **版本与制品**。列出版本提交 SHA、最终构建 SHA、wheel 路径及 SHA-256、依赖/迁移/工具摘要、镜像实际状态、标签有无及指向。只列真实生成的制品。
5. **交付文档**。提供唯一 DI、缺陷、差额、计划归档与导航的实际链接或本地路径，注明哪些修改仅在本地或 PR 中。逐项说明回退方法。
6. **未完成项与续跑**。如有阻塞，列明失败命令、退出码、脱敏后的关键报错、已经完成的独立工作、所需权限或材料、下一条可执行操作。若只需评审，按 PR 逐个列出谁需要审什么。

最后核实工作树、远端引用、PR 状态和制品摘要，清理本次自建临时资源，保留待审分支、可复验制品及安全证据。重新收到同一任务时，依据远端、索引、工作树和现有证据接续执行，不重复建分支、建 PR、迁移或打标。
