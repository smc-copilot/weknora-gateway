---
title: "WeKnora Gateway 版本创建与代码仓库管理规则"
document_id: WKG-REPO-RULES
version: "1.1"
status: REVIEW
repository: "smc-copilot/weknora-gateway"
default_branch_at_review: master
observed_commit: "546f770eedb3521044b7101b3ab12187c8248669"
review_date: "2026-12-18"
timezone: Asia/Shanghai
approval_ref: null
---

# WeKnora Gateway 版本创建与代码仓库管理规则

**V1.1 · 评审稿**　｜　适用仓库 [smc-copilot/weknora-gateway](https://github.com/smc-copilot/weknora-gateway)　｜　`docs/weknora-gateway-repository-rules.md`

V1.1 在 V1.0 评审稿上补充执行口径，不构成签署。第 4.2 节的人数和合并方式仍是待确认建议。同一交付目标的代码、测试和索引可以放在同一分支；是否拆 PR 看风险和回退边界，不由任务清单自动决定。开发规范正文只在 [BP-WKG-v2.1.md](BP-WKG-v2.1.md) 第 15.2 节。

> **下一次怎么建版本**　沿用 `master`。先在现有交付索引中登记初始提交。D1 按任务从 `master` 切短分支，合并并完成回归后，才创建 `release/0.2.0`。版本准备 PR 合并后，按最终提交构建和核验。批准后可打工程标签 `v0.2.0`，不得据此登记一期已验收或已上线。

| 现在要做的事 | 直接查阅 |
|---|---|
| 确认当前代码与首个标签 | 第 0、5 章 |
| 决定版本号、分支名和 PR 标题 | 第 2、4 章 |
| 处理 D1 四项工作或线上故障 | 第 5、6 章 |
| 创建版本、构建、打标签、发布或回退 | 第 7 章 |
| 核对 Dispatch 来源和外部兼容性 | 第 8、9 章 |
| 复制 PR 和版本登记模板 | 附录 A、B |

**阅读约定**　“已核实”来自固定提交或当时可见的 GitHub 记录。“沿用”来自仓库内已有规则和计划。其余“应、必须、禁止”均为本稿拟定规则，团队批准后生效。示例中的分支、标签、构建、审批和部署均不代表已创建或已执行。

## 0. 制定依据与仓库现状

### 0.1 GitHub 核查结果【已核实】

核查日期为 2026-12-18，北京时间。动态信息以执行当天的远端复核结果为准。

| 对象 | 本次看到的状态 | 对版本创建的影响 |
|---|---|---|
| 远端 | 公开仓库，克隆地址 `https://github.com/smc-copilot/weknora-gateway.git` | 公开提交、PR、附件和日志都要先做信息检查 |
| 默认分支 | [master](https://github.com/smc-copilot/weknora-gateway/tree/master)，分支查询仅返回这一条 | 命令使用 `master`，不要求改名或额外创建 `develop` |
| 初始提交 | [546f770eedb3521044b7101b3ab12187c8248669](https://github.com/smc-copilot/weknora-gateway/commit/546f770eedb3521044b7101b3ab12187c8248669)，提交说明为“建立 WeKnora 网关的初始基线。” | 可作为 D0 追溯起点 |
| 分支保护 | `master` 返回 `protected=false`，本次可见的仓库规则集为空 | 第 4 章是配置建议，尚未在远端实施 |
| 标签与发布 | Git 标签引用及可见 [Releases](https://github.com/smc-copilot/weknora-gateway/releases) 均为空 | 源码中已有版本号，尚无对应发布记录 |
| 自动化 | 固定提交文件树未见 `.github/workflows/`，该提交的 push 工作流运行记录为 0 | 采用可复核的本地检查记录过渡。不能推断组织关闭了 Actions |
| 软件版本 | `src/pyproject.toml`、`src/wkg/__init__.py` 和 `src/compose.yaml` 均对应 `0.1.0`，MCP 初始化读 `__version__` | 初次改版要在同一个版本 PR 中核对这些位置 |
| 验收 | `docs/DI-WKG-v2.2.md` 记载 45 项本地测试通过，78 项正式证据缺失，发布门禁失败 | 当前定位为 D0 工程起点，未取得生产放行 |

### 0.2 需要在下一次 PR 中对齐的记录【已核实】

1. **交付索引仍写“远端提交无”。** 先用文档 PR 补录仓库、`master`、上表的完整 D0 SHA 和已有证据来源。缺少构建摘要就写未绑定。提交本次补录的 PR 链接可另行追加，避免让文件引用包含自身的提交 SHA。
2. **两套 PRD 路径有不同用途。** 本次逐卷比对 `prd/` 与 `src/docs/baseline/`，四对文本的差异均为一行导航链接，第 20 章一致。`src/scripts/gate.py` 读取冻结副本。以后若需求升级，须核对验收编号、断言、证据路径与批准版本，不能只因两个文件同名就判定一致。
3. **旧包摘要与 Git 树分开核对。** `src/SHA256SUMS` 含原交付包的 wheel，当前提交树里没有 `src/dist/` 下的 wheel。不能把缺少旧制品判为本次源码构建失败，也不能拿原包摘要替新制品背书。每次构建另产清单。

### 0.3 与现有工程文件的关系【沿用】

以 [AGENTS.md](https://github.com/smc-copilot/weknora-gateway/blob/546f770eedb3521044b7101b3ab12187c8248669/AGENTS.md) 和 [文档导航](https://github.com/smc-copilot/weknora-gateway/blob/546f770eedb3521044b7101b3ab12187c8248669/docs/README.md) 为入口。本文参考团队 AgentScope 仓库规则的命名、短分支、评审与发布方法。WKG 自主编号，Dispatch 只提供定向移植的代码。

| 要判断的事项 | 依据或写入位置 |
|---|---|
| 产品定位、角色、共享只读等约束 | `docs/BP-WKG-v2.1.md` |
| 实际工程决策 | `docs/BP-WKG-v2.1.1.md` |
| 两期范围、ITEM 与 EXIT | `docs/SB-WKG-v2.1.md` 第 3、6、7 章 |
| 工程现状、D0～D6 与依赖 | `docs/SB-WKG-v2.2.md` |
| 实现、联调、验收、发布进度 | **唯一进度文件** `docs/DI-WKG-v2.2.md` |
| 需求正文、验收判据 | `prd/PRD-WKG-01-v1.0.md` 至 `prd/PRD-WKG-04-v1.0.md` |
| 模块、差额、缺陷与当前实施计划 | `docs/CODE-BASELINE-v0.1.0.md`、`docs/GAP-WKG-v0.1.0.md`、`docs/DEFECT-WKG-v0.1.0.md`、`docs/DEV-PLAN-D1.md` |

## 1. 总体原则

1. **一个产品，一条长期主线。** 以 `master` 为集成主线，在 `src/wkg/` 增量开发。可部署对象必须由确切提交和制品摘要确定，不能直接部署当时最新的分支。
2. **一个版本有一份明确范围。** 动手前写清基准 SHA、目标里程碑、主责 PRD、需求或缺陷、受影响出口、本轮排除项和验证方法。先查现有实现，避免重复开发。
3. **区分六种动作。** 规划目标版本、创建工作分支、合并代码、创建 Git 标签、发布制品、上线签收分别记录。任一前项完成都不自动授予后一项状态。
4. **不让版本号改变权限。** 共享库禁止写入，客户端不得切换空间、取得空间密钥或借管理凭证访问正文。升级失败也不能回退到原生 Key 直传。
5. **历史可复现。** 每次标签只指向一个完整提交。一次构建记录固定依赖、迁移、工具契约、配置版本、证据与摘要。已分发制品不得同名覆盖。

## 2. 仓库、分支与版本命名

### 2.1 仓库与分支

仓库名 `weknora-gateway`，Python 分发名 `weknora-gateway`，导入包与命令均为 `wkg`。组织名只存在于仓库路径。分支使用小写英文、数字及连字符，发布线使用点分版本。禁止增加个人、部门、代理名或 `smc-` 前缀。

| 分支格式 | 从哪里切出 | 合入目标 | 示例 |
|---|---|---|---|
| `feature/<描述>` | 最新已核 `master` | `master` | `feature/ordered-migrations` |
| `fix/<缺陷号>-<描述>` | `master` | `master` | `fix/def-001-clear-rejected-upload` |
| `test/<描述>` | `master` | `master` | `test/compose-loopback` |
| `docs/<描述>` | `master` | `master` | `docs/bind-d0-commit` |
| `chore/<描述>` | `master` | `master` | `chore/check-package-version` |
| `upgrade/<组件>-<目标>` | `master` | `master` | `upgrade/dispatch-a898bcbd553c`，仅为命名示例 |
| `release/X.Y.Z` | 已选定范围的 `master` 提交 | `master` | `release/0.2.0`、`release/1.0.0` |
| `hotfix/<缺陷号>-<描述>` | 实际故障版本的标签或可证明的部署 SHA | `master` 或第 6 章维护线 | `hotfix/def-017-receipt-loss` |
| `maintenance/X.Y` | 仍需维护的已发布旧线 | 仅承接该线补丁，再向主线移植 | `maintenance/1.0`，按需建立 |

一个工作分支对应一个可独立评审和回退的目标。里程碑用 PR 字段或 Issue 记录。避免 `feature/ver0.2.0` 同时装入多项无关改动，也不要为每个版本永久保留一条开发分支。

### 2.2 版本升位与兼容性

| 情况 | 动作 | 示例 |
|---|---|---|
| 只改说明、补证据或测试，无交付物变化 | 走 PR，通常不发软件版本 | 补 D0 远端 SHA |
| 已分发版本的兼容修复 | 修订号加一 | `0.2.0 → 0.2.1` |
| 新增兼容能力，或已决定的 0.x 工程里程碑 | 次版本加一，修订号归零 | `0.1.0 → 0.2.0` |
| 1.0 后改变现有公开契约且不向后兼容 | 主版本加一，先批准迁移与退役窗口 | `1.3.2 → 2.0.0` |
| 0.x 内出现破坏性改动 | 至少升次版本，单列影响与迁移说明 | 禁止藏进补丁发布 |
| 同一目标的候选修订 | 递增 rc 序号 | `v1.0.0-rc.1 → v1.0.0-rc.2` |

D1 包含多个变更和数据库升级，按阶段基线建议目标 `v0.2.0`。若只单独分发 D0 的兼容修补，才另评估 `v0.1.1`。一期、二期是产品交付阶段，不决定主版本号。二期新增兼容管理 API 时无需机械升为 `v2.0.0`。

### 2.3 同一版本在各处的写法

`src/pyproject.toml` 的 `[project].version` 是 Python 包版本的维护入口。当前 `src/wkg/__init__.py` 另存一份值，改版时同步并做一致性检查。正式版号和候选号按下表映射。

| 用途 | Git 标签 | Python 包、运行时、MCP serverInfo | Compose 镜像标签 | wheel 文件示例 |
|---|---|---|---|---|
| D0 可选追溯 | `v0.1.0` | `0.1.0` | `0.1.0` | `weknora_gateway-0.1.0-py3-none-any.whl` |
| D1 工程版 | `v0.2.0` | `0.2.0` | `0.2.0` | `weknora_gateway-0.2.0-py3-none-any.whl` |
| D5 候选版 | `v1.0.0-rc.1` | `1.0.0rc1` | `1.0.0-rc.1` | `weknora_gateway-1.0.0rc1-py3-none-any.whl` |
| D6 正式版 | `v1.0.0` | `1.0.0` | `1.0.0` | `weknora_gateway-1.0.0-py3-none-any.whl` |

- 以 [语义化版本 2.0](https://semver.org/lang/zh-CN/) 管理对外版本，以 [Python 版本规范](https://packaging.python.org/en/latest/specifications/version-specifiers/) 表示包版本。不要沿用 Fork 的 `X.Y.Z-N` 编号。Python 会将 `1.0.0-1` 规范化为 `1.0.0.post1`，候选版明确使用 `rc`。
- 开发验证可在隔离目录按提交 SHA 和构建号存放。需要分发开发包时使用独立的 `0.2.0.dev7` 一类包版本，内部镜像可用 `0.2.0-dev.7`，不创建正式标签。相同版本不得混入不同字节的构建。
- Git 标签保留 `v`，镜像名形如 `weknora-gateway:0.2.0`。部署时另锁镜像 digest。迁移编号、MCP 协议版本、工具 Schema 和管理 API 各自维护，不能用软件版本替代。

### 2.4 提交和 PR 标题

采用 `<type>(<scope>): <简短动作>`。类型使用 `feat`、`fix`、`test`、`docs`、`chore`、`refactor`、`perf`、`build`、`ci` 或 `revert`。scope 使用 `auth`、`mcp`、`write`、`db`、`ops`、`release` 等模块名。英文说明从小写动词开始，中文可直接写动作。破坏性变更标 `!` 并在正文写迁移方案。

```text
fix(write): 清理被拒绝上传的附件密文
feat(db): 支持按编号顺序升级数据库
test(ops): 核对 Compose 网关仅绑定本机
chore(release): prepare 0.2.0
```

正文绑定主责 PRD、REQ、缺陷或决策、受影响 EXIT 和回退方式。纯文档变更标注所维护的基线及章节，不虚构需求号。

## 3. 代码、文档和制品放在哪里

| 位置 | 维护内容 | 版本动作 |
|---|---|---|
| `src/wkg/` | MCP、授权、原生适配、写入、审计与数据库脚本 | 只改任务涉及模块。迁移新增连续编号，不覆盖旧 SQL |
| `src/tests/`、`src/scripts/` | 本地回归、安装验证、证据重放 | 测试用例与改动同 PR。正式证据由受控环境提供 |
| `src/pyproject.toml`、`src/requirements.lock`、`src/compose.yaml`、`src/Dockerfile` | 分发、构建、依赖与部署定义 | 发布前核对直接依赖、锁文件、运行版本与构建环境 |
| `src/docs/tools.json`、`src/docs/REUSE.md`、`src/third_party/` | 工具契约、移植来源、许可 | 契约或复用点变化时同步更新 |
| `docs/`、`prd/` | 当前有效规则、计划、交付状态及需求正文 | 沿用第 0.3 节的归属。版本号先维护在文件头 |
| `docs/archive/` | 被替换的全文与已完成的计划 | D1 完成后将 `DEV-PLAN-D1.md` 归档，再建立 D2 计划并更新导航 |
| `src/docs/baseline/` | v0.1.0 源码包携带的冻结输入 | 不对其进行日常进度修改，不覆盖旧验收断言 |
| 构建输出目录、内部制品库和受控证据库 | wheel、镜像、交付 ZIP、校验文件、证据与批准记录 | 不提交临时环境、真实数据和运行秘密。公开说明只引用已脱敏记录 |

**文档改版规则**　交付进度只在 `docs/DI-WKG-v2.2.md` 更新。缺陷和差额变动回写现有 DEFECT、GAP 的对应条目。工程选择变化更新 BP 2.1.1 决策表。里程碑变化更新 SB 2.2。产品、角色、权限或交付边界变化先评审产品蓝图。仅在原全文获批冻结并移入归档后，才按仓库约定提升相应文档文件名版本。本规则后续修订保留文件名，在文件头和修订记录中维护版本。

## 4. 分支模型与评审职责

### 4.1 主线与短分支

```mermaid
flowchart TD
    M["master 已核提交"] --> W["功能、缺陷或文档分支"]
    W --> P{"PR 评审与回归"}
    P -->|退回| W
    P -->|通过| I["master 集成提交"]
    I --> R["release 分支锁定范围"]
    R --> H{"版本 PR 与范围核对"}
    H -->|补正| R
    H -->|合并| C["固定 master 合并 SHA"]
    C --> Q{"目标级别检查"}
    Q -->|未通过| F["保留失败证据并修复"]
    F --> W
    Q -->|通过| T["在该 SHA 创建附注标签"]
```

默认只保留 `master` 一条长期分支。D2 和 D3 均依赖 D1，可用相互独立的工作分支并行开发。D4 等两者都满足前置条件。若先完成的分支会带入后一个里程碑的未批准范围，推迟合并或调整发布范围并重新评审，不能用里程碑名称推定标签实际内容。

### 4.2 PR 评审与合并规则【建议】

| 改动 | 评审最低要求 | 合并方式 |
|---|---|---|
| 普通功能、测试、文档和修复 | 1 名非作者批准 | 默认 squash，保留 PR 号和需求引用 |
| 权限、密钥、共享范围、跨主体隔离、写入幂等、迁移与恢复 | 2 名非作者，覆盖维护者和相关安全、数据或运行职责 | 普通任务可 squash，明确前后行为及测试证据 |
| 发布、紧急修复、维护线建立与第三方核心代码移植 | 2 名非作者，至少一名维护者，另一名覆盖发布或相关领域职责 | merge commit，保留合并来源和目标提交 |
| 旧线修复回带 | 主线维护者及受影响模块责任人复核 | 独立 PR，注明原修复 SHA，保留关联 |

同一 PR 符合多项时按较高要求执行。新提交若改变已审核差异，应重新评审。Agent 可以出具测试报告和审查意见，不能替代独立批准人。合并后删除不再使用的短分支，保留 PR、提交与发布记录。

### 4.3 GitHub 配置建议

- 保护 `master` 与仍在使用的 `maintenance/*`，要求 PR、评审、解决讨论和通过已配置检查。禁止强推和删除。发布分支只允许负责本轮版本的人员维护。
- 对 `v*` 标签限制创建者，禁止移动、删除和覆盖。创建 Release、推送镜像和部署使用独立权限。
- 先让检查实际运行，确认名称和失败行为，再设为必需。初期无 CI 时，PR 附固定 SHA、环境、命令、退出码和可复核结果。普通 PR 做回归和门禁行为测试，生产放行另验正式证据。
- 启用任何按标签触发的流水线前，核对工程标签、RC 和正式版的触发条件。禁止仅因匹配 `v*` 就向公共包源发布或部署生产。

## 5. 从现有 v0.1.0 创建下一版本

### 5.1 D0 追溯与首次登记

初始源码已在 `master`。第一次执行时先读取远端，不重新初始化 Git，不把本地 ZIP 解压覆盖仓库。本章命令面向 Bash。所有读写动作分段执行，远端变更仅由已获授权的人员操作。

```bash
git clone https://github.com/smc-copilot/weknora-gateway.git
cd weknora-gateway
git remote get-url origin
git fetch origin --prune --tags
git remote show origin
git status --short --branch
git rev-parse origin/master
git ls-remote --heads --tags origin
git show --no-patch --format=fuller 546f770eedb3521044b7101b3ab12187c8248669
```

已有工作副本可跳过前两行。发现本地未提交的用户改动时，保留原工作区，另建干净工作树操作。若默认分支、受保护规则或标签状态与第 0 章不同，先核对实际变更。

**默认采用 SHA 登记 D0。** 如团队确实需要以版本标签检出历史代码，可在确认旧 SHA、版本三处一致、标签未占用、标签触发行为符合预期后，由维护者补打 `v0.1.0`。附注写明“历史工程基线、未验收、未上线”。只指向上述初始提交，不指向后续文档补录提交。若同名标签已存在，核对剥离后的提交，冲突时停下核查，不覆盖。

### 5.2 D1 工作分支与验收边界

依据 [当前 D1 实施计划](https://github.com/smc-copilot/weknora-gateway/blob/546f770eedb3521044b7101b3ab12187c8248669/docs/DEV-PLAN-D1.md)，建议拆为四个可单独回退的任务 PR。

| 任务 | 建议分支 | 合并前至少证明 |
|---|---|---|
| Task 1 · DEF-001 | `fix/def-001-clear-rejected-upload` | 先复现拒绝后留存，再确认当前授权域、当前引用的 payload 立即清空，共享目标 POST 为零，其他合法暂存仍可用 |
| Task 2 · 顺序迁移 | `feature/ordered-migrations` | 新增 `src/wkg/002.sql`，空库与版本 1 库均可到版本 2，重复执行不重复变更，结构漂移继续拒绝，升级失败可恢复 |
| Task 3 · DEF-003 部分 | `fix/def-003-private-config` | registry 与 DSN 文件权限过宽时启动被拒，受控权限可用，错误和日志不含明文。生产密钥托管仍单独跟踪 |
| Task 4 · Compose | `test/compose-loopback` | 默认仅绑定 `127.0.0.1`，断言覆盖端口映射。静态检查与实际容器启动分别留证 |

**D1 不处理 DEF-002。** 共享目录异常时相关路径保持 `SCOPE_INCOMPLETE`。在产品明确可独立证明自有库归属的条件前，不能放宽。现有索引记载 PRD 计划准入仍为 `BLOCKED_FOR_PLAN`。本表沿用仓库已有 D1 修正范围，不得把该范围延伸成新需求已获批、任一 PRD 已通过或可直接上线。

### 5.3 一条任务的执行示例

在干净仓库根目录执行。先查远端同名分支和未完成 PR。已有同一任务时在原工作上接续。

```bash
git fetch origin --prune --tags
git switch --no-track -c fix/def-001-clear-rejected-upload origin/master
git rev-parse HEAD
git status --short
```

按 Task 1 先补失败用例，记录复现，再做最小修复。安装依赖和隔离数据库见第 7.3 节。命令中的新增测试名来自计划，需写入测试后再运行。

```bash
(
  cd src || exit 1
  python -m pytest -q \
    tests/test_gateway.py::test_rejected_upload_clears_payload \
    tests/test_gateway.py::test_files \
    tests/test_gateway.py::test_shared_no_post
)
```

核对差异后，在根目录按实际改动选取路径。以下为示例，不能跳过前一步的失败处理。

```bash
git diff --check
git add -- src/wkg/write.py src/wkg/server.py src/tests/test_gateway.py
git diff --cached --stat
git diff --cached --check
git commit -m "fix(write): 清理被拒绝上传的附件密文" -m "DEF-001 / PRD-WKG-03 / REQ-WRITE-003 / T08 T14"
git push -u origin fix/def-001-clear-rejected-upload
```

从该分支向 `master` 提 PR。合并后在原索引关联实际 PR、合并 SHA 和回归证据。交付索引、差额及缺陷条目可在同一 PR 更新已知事实，只有合并后才产生的 SHA 用后续文档 PR 追加。

## 6. 普通缺陷、紧急修复与旧版本维护

### 6.1 普通修复

已承诺行为未达标时，先登记复现与缺陷，关联原 REQ、A 和 EXIT，修复后以同一输入复验并覆盖正常路径。已合入未分发版本的修复随下一工程版交付，不为每个 PR 单独打标签。已分发且需要单独修复的兼容变更，按修订号发布。

### 6.2 线上紧急修复

先查部署记录中的标签、完整提交和实际制品摘要。若存在误写风险、权限越界或撤权无法证明，先停用受影响入口并保全证据。以下以未来的 `v1.0.0 → v1.0.1` 为例，当前仓库没有这两个标签。

| 现场判断 | 创建与合入路径 | 打标签的提交 |
|---|---|---|
| `master` 与故障版本相同，或仅多出经核实可随补丁一同发布的内容 | 从故障标签切 `hotfix/*`，最小修复和升版经 PR 合入 `master` | 验证通过的最终合并提交 |
| `master` 已包含不能随补丁上线的功能 | 从故障标签创建或核对 `maintenance/1.0`，从故障版本切 `hotfix/*`，PR 合入维护线。已有后续维护提交时先复核累积差异 | 验证通过的维护线合并提交，禁止对当前主线直接打旧线补丁标签 |
| 没有可信的线上提交和制品对应关系 | 保持隔离，先恢复版本证据 | 不猜测分支或标签 |

维护线发版后，基于最新 `master` 创建回带分支，选择修复提交并保留原 SHA 引用，可用 `git cherry-pick -x <修复提交>`。旧线版本号和不适用的迁移脚本不要机械带回。主线及所有仍受影响的维护线必须各自回归。紧急程度可以调整排期，不降低凭证、共享零写、撤权和回退要求。

## 7. 版本创建、验证与发布

### 7.1 里程碑与版本级别

沿用 [阶段基线 V2.2](https://github.com/smc-copilot/weknora-gateway/blob/546f770eedb3521044b7101b3ab12187c8248669/docs/SB-WKG-v2.2.md) 的建议号。除现有 D0 源码版本外，后续编号均待团队冻结。没有达到里程碑目标时继续使用分支和带 SHA 的测试构建。

| 里程碑 | 建议标签 | 用途 | 达到该级别应有的证据 |
|---|---|---|---|
| D0 | `v0.1.0` 可选 | 历史起点 | 固定初始 SHA、原包信息和已知缺口 |
| D1 | `v0.2.0` | 工程修正版 | 四项任务的回归记录、可安装包、迁移与部署检查边界、保留缺口 |
| D2 | `v0.3.0` | 真实读取联调 | 上游实际版本、自有与直接共享目录、检索、正文、授权范围和撤销 |
| D3 | `v0.4.0` | 真实写入联调 | 文本、受控附件、网页分别提交、状态、原文标记同 ID 读回、共享零写、超时不重发 |
| D4 | `v0.5.0` | 三端联合验证 | Octop、Hermes、Dify 版本矩阵，每端独立的读写和受限身份 |
| D5 | `v1.0.0-rc.1` 起 | 候选验收 | 候选可重建、可恢复、可逐项执行正式验收。D5 结案需形成完整证据和判定 |
| D6 | `v1.0.0` | 首次正式发布 | 目标正式制品通过必需验收、证据门禁、发布评审。上线后补冒烟、运营与 HO-001 交接 |

**工程标签、候选标签、正式标签分开管理。** D0～D4 的标签只标识工程快照或联调对象，默认不建正式 GitHub Release。D5 可先标记待测 RC，若创建 GitHub Release 则标为 Pre-release。不能用 RC 标签表示验收通过。D6 才能按批准范围创建正式 Release。发布与部署均不得由打标签自动推定。

### 7.2 以 D1 为例创建版本准备分支

1. 发布负责人检查四个任务的合并 SHA、回归结果、排除项和 `master` 的完整差异。若其中一项未通过，继续原任务，不提前登记 D1 完成。
2. 在干净工作树刷新远端，核对 `release/0.2.0` 与 `v0.2.0` 是否已存在。已有发布分支就检查原负责人和 PR。既有标签已占用时按第 7.5 节处理。
3. 从所选基准创建短期发布分支，准备版本字段、发行说明及必需的契约与配置变更。不在此分支开启新功能。

```bash
git fetch origin --prune --tags
git status --porcelain
git ls-remote origin refs/heads/release/0.2.0 refs/tags/v0.2.0
git log --oneline 546f770eedb3521044b7101b3ab12187c8248669..origin/master
git diff --stat 546f770eedb3521044b7101b3ab12187c8248669..origin/master
```

确认工作树干净、范围完整且分支未占用，再执行下一段。

```bash
git switch --no-track -c release/0.2.0 origin/master
git rev-parse HEAD
```

| D1 改版检查点 | 目标值或操作 |
|---|---|
| `src/pyproject.toml` | 在 `[project]` 下写 `version = "0.2.0"` |
| `src/wkg/__init__.py` | `__version__ = "0.2.0"` |
| `src/compose.yaml` | `services.gateway.image` 使用 `weknora-gateway:0.2.0`。不要误改数据库镜像 |
| `src/wkg/server.py` | 复核 `serverInfo.version` 仍从 `__version__` 读取，不再写一个常量 |
| `src/wkg/*.sql` 和 wheel | 验证历史 `001.sql` 未改、`002.sql` 在包内，脚本顺序、升级和恢复断言通过 |
| 依赖、文档及工具清单 | 依赖有变更才重锁。逐处核对部署命令、wheel 文件名和工具 Schema。历史快照的 0.1.0 如实保留 |
| 交付索引与变更说明 | 按附录 B 写目标、差异、风险及缺口。实际合并 SHA 和制品摘要待构建后登记 |

完成版本字段与发行说明修改后，从仓库根目录提交版本准备 PR。以下路径为必须核对的最小集合，若同步修订了部署说明等文件，逐项核查后显式加入。发布负责人在 PR 中记录基准与目标分支、对应的任务 PR、未解决问题和验证范围。

```bash
git diff --check
git add -- src/pyproject.toml src/wkg/__init__.py src/compose.yaml
git diff --cached --check
git diff --cached --stat
git commit -m "chore(release): prepare 0.2.0"
git push -u origin release/0.2.0
```

在 GitHub 选择 base 为 `master`、compare 为 `release/0.2.0`。试构建和相关评审完成后再合并。保留合并 PR 地址，按 GitHub 返回的实际合并提交锁定构建输入。以下命令在新的构建目录检出指定提交，不切换开发人员当前工作区。

```bash
(
  set -eu
  sha="${WKG_MERGED_SHA:?填写已合并版本 PR 的完整提交 SHA}"
  git fetch origin --prune --tags
  test "$(git rev-parse --verify "$sha^{commit}")" = "$sha"
  git merge-base --is-ancestor "$sha" origin/master
  git worktree add --detach "../wkg-build-$sha" "$sha"
)
```

进入创建的构建目录，再按下节运行检查。认证、迁移、构建或验证任一步失败都应停止后续发布步骤。

### 7.3 三层检查

**第一层，PR 检查。** 在隔离的 Python 3.12 环境和可丢弃的 PostgreSQL 测试实例中运行。命令从仓库根目录开始。`WKG_TEST_DATABASE_URL` 只能指向隔离测试实例，缺失时记录阻塞。不要把连接串提交到脚本、截图或日志。安装验证会使用临时数据库与角色。

```bash
(
  set -eu
  cd src
  : "${WKG_TEST_DATABASE_URL:?请先配置隔离测试数据库}"
  python -m pip install -r requirements.lock
  python -m pip install pytest==9.2.0 ruff==0.17.8
  python -m ruff check wkg scripts tests
  python -m pytest -q
  python -m pytest --collect-only -q tests/acceptance
)
```

默认 pytest 只收集本地测试。收集 78 项只证明重放入口存在。D1 新用例应附修复前失败与修复后通过记录，不能把“至少 45 项通过”当作覆盖充分的标准。

**第二层，版本构建检查。** PR 上先试构建。版本 PR 经评审用 merge commit 合入 `master` 后，在全新工作树精确检出合并 SHA，再构建交付制品。不要把 PR 分支的试构建直接挂到合并提交。以下为 D1 示例，其他版本按第 2.3 节替换包版本。

```bash
(
  set -eu
  cd src
  : "${WKG_TEST_DATABASE_URL:?请先配置隔离测试数据库}"
  export WKG_EXPECTED_VERSION=0.2.0
  python - <<'PY'
import os, tomllib
from pathlib import Path
from wkg import __version__
expected = os.environ["WKG_EXPECTED_VERSION"]
project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
if project["version"] != expected or __version__ != expected:
    raise SystemExit("Python 项目版本与运行时版本不一致")
PY
  mkdir -p dist
  python -m pip wheel --no-deps --no-build-isolation . --wheel-dir dist
  wheel="dist/weknora_gateway-${WKG_EXPECTED_VERSION}-py3-none-any.whl"
  test -f "$wheel"
  python -m pip install --no-deps --force-reinstall "$wheel"
  python -m pip check
  python scripts/verify_install.py
  sha256sum "$wheel" requirements.lock wkg/*.sql
)
```

构建前按第一层安装锁定依赖，包含构建工具。检查 wheel 元数据、迁移文件及 Dispatch 许可。Compose 另在已准备隔离配置的环境执行 `docker compose config --quiet`、`docker compose config --images` 和 `docker compose build gateway`，记录镜像 ID、入库后的 digest、启动与就绪探测结果。合并后重新运行受影响测试。没有实际运行条件时标记未验证，不得声明对应交付形态可部署。

**第三层，正式验收和发布门禁。** 候选和正式版均记录真实消费者、源码、实际制品与验收输入。`scripts/gate.py` 在 `src/` 下运行。证据根目录由受控环境只读挂载，不能指向其他版本的旧报告。

```bash
(
  set -eu
  cd src
  : "${WKG_EVIDENCE_ROOT:?请指定本候选的受控证据根目录}"
  python scripts/gate.py
)
```

| 退出码 | 含义 | 决策 |
|---|---|---|
| 0 | 程序检查通过 | 另从证据文件核对候选身份与待发布 SHA、仓库、制品摘要，复核真实来源、场景覆盖、批准及回退条件 |
| 1 | 缺证、无效证据或候选不一致 | 禁止正式发布。D1 可验证“缺证时返回 1”这一行为，发布状态仍记 FAIL |
| 2 | 脚本内部错误 | 修复检查工具并重新运行，不能按测试通过处理 |

程序校验的是证据集合内部的一致性。发布负责人需从证据记录中独立比对实际候选，不能只看汇总数量。当前版本的 78 条定义按同一候选核对，任何必需项缺失、失败、阻塞或跳过均不得正式放行。T17、T18 保持基线中的建议状态，已存在的强制行为照常执行。

### 7.4 候选与正式版本如何衔接

- 首个 RC 由 `release/1.0.0` 版本 PR 形成，合入后标记实际待测提交。若需修复，先合修复 PR，再从已核主线重新建立版本准备分支，改为 `1.0.0rc2`，产生新 SHA 和 `v1.0.0-rc.2`。每轮保留旧证据。
- 从 `1.0.0rcN` 改为 `1.0.0` 时，软件元数据与制品已变化。通过新的版本 PR 生成正式候选，按最终 SHA 构建一次，锁定制品，在隔离环境验证，从同一制品晋级。不得把 RC 的结果改名、改 SHA 或拼入正式候选。
- 若正式候选失败，尚未对外分发时，将该次构建留在隔离目录，以独立构建号和摘要区分后续尝试。已经对外分发的同版本制品不得替换。发布成品后发现缺陷应升补丁号。
- 若在准备期间 `master` 已混入额外改动，先核对发布范围，重新验证最终差异，必要时延期。不得仅凭 release 分支曾通过就对当前主线打标签。

### 7.5 在核准提交上创建不可变标签

以下是发布负责人的操作示例，**不是文档编制时要执行的动作**。需预先提供已批准的完整合并 SHA。示例仅用于 D1 工程标签，维护线应替换目标分支。正式版还必须满足第 7.3 节第三层检查及发布批准。

```bash
(
  set -eu
  tag=v0.2.0
  sha="${WKG_APPROVED_SHA:?请提供已批准的完整合并提交 SHA}"
  git fetch origin --prune --tags
  test -z "$(git status --porcelain)"
  test "$(git rev-parse --verify "$sha^{commit}")" = "$sha"
  git merge-base --is-ancestor "$sha" origin/master
  git show --no-patch --format=fuller "$sha"
  if git show-ref --verify --quiet "refs/tags/$tag"; then
    echo "本地标签已存在，请核对目标" >&2
    exit 1
  fi
  remote_ref=$(git ls-remote --tags origin "refs/tags/$tag")
  test -z "$remote_ref"
  git tag -a "$tag" "$sha" -m "WKG D1 engineering milestone 0.2.0 | no production approval"
  test "$(git rev-parse "$tag^{commit}")" = "$sha"
  git push origin "refs/tags/$tag:refs/tags/$tag"
  git ls-remote --tags origin "refs/tags/$tag" "refs/tags/$tag^{}"
)
```

使用 [附注标签](https://git-scm.com/docs/git-tag)，团队已有签名体系时可采用签名标签。推送后检查 `^{}` 解引用得到的**提交 SHA**，不要把标签对象 ID 当成提交。远端同名同提交时仅核实原记录，禁止重复打标。同名不同提交时立即停止，保留两端记录，按新版本或新 RC 处理。推送中断先查远端，再决定是否补推同一标签对象。

### 7.6 发布、上线与回退

1. **发布**　发布负责人登记标签、完整提交、制品校验值、配置和兼容性。经批准的渠道才可分发。默认在内部制品库保管 wheel 与镜像，公开 GitHub 不放内部验收原件。
2. **上线**　运维按已批准范围晋级同一制品。记录环境、配置版本、部署单、开始结束时间和灰度范围。复验有效连接、已撤销连接、共享只读及同一文档读回。实际发布与业务签收分列。
3. **止损**　越权、共享误写、凭证泄露或撤销不可核验时先摘流或冻结受影响连接。保全审计、授权版本、最新水位、UNKNOWN 及 SENDING 记录。
4. **恢复**　确认旧应用能读当前 Schema，才能切回上一安全镜像或 wheel。否则在隔离环境按演练方案恢复或前向修复。补齐停用、收窄与撤销，拒绝旧 Key 和旧引用，再核验合法身份。不能靠回退应用自动回删上游文档，不能重发不确定写入。
5. **交接**　按原索引登记回退或成功结果及双方签收。首次上线无安全版本时保持关闭。只有第一阶段必需出口及 HO-001 满足要求后，才进入第二阶段正式交付。

## 8. Dispatch 复用与 WeKnora 升级

WKG 独立维护自己的历史。`origin` 只指向目标仓库。常规开发不配置对 Dispatch 的整仓合并，不运行 `git merge upstream/main`，不把 Dispatch 或 WeKnora 的版本号拼进 WKG 标签。

| 对象 | 当前参考点 | 版本变更时核对 |
|---|---|---|
| [weknora-mcp-dispatch](https://github.com/mwe-support/weknora-mcp-dispatch/tree/a898bcbd553c03f1db96652c59b531090c7180c7) | `a898bcbd553c03f1db96652c59b531090c7180c7` | `src/wkg/dispatch.py` 的请求构造、`src/wkg/context.py` 的请求隔离、回归用例、来源清单与 MIT 许可 |
| [WeKnora](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834) | `1ac70d7ee04e220bb1fd234caf847a00abfb7834`，仅为接口对照 | 实际部署版本、身份头、空间归属、共享目录、检索、分块、上传和解析状态 |
| Python 依赖与基础镜像 | `src/requirements.lock`、Dockerfile 和 Compose | 包版本、基础镜像 digest、构建环境及各自兼容范围 |

**触发条件**　遇到上游修正、目标实例升级、协议变化或明确复用需求时评估。每次版本准备时复核依赖清单，无差异不做机械同步。

1. 固定旧、新参考 SHA，列出影响的文件、符号、请求或响应字段及许可变化。
2. 建 `upgrade/*` 分支，只移植所需差异，记录为何保留或移除本地适配。禁止引回全量工具、静态 Key 回退、任意空间切换和模型指定本机路径。
3. 对照当前支持版本与拟升级版本，验证隔离、可见范围、撤权、分页、共享零写、写入幂等和错误分层。有变更时更新 `src/docs/REUSE.md`、来源摘要和许可。
4. 在 PR 和发布说明留下下表所需信息，未验证的组合明确列为未验证。

| 变更对象 | 旧来源 → 新来源 | 本地文件和符号 | 差异与许可 | 验证环境与结果 | 回退点 | PR 与责任人 |
|---|---|---|---|---|---|---|
| 填组件名称 | 完整 SHA 或锁文件摘要 | 最小改动范围 | 保留、调整或移除理由 | 当前版、目标版分别记录 | 上一安全制品 | 实际记录 |

## 9. 接口扩展与兼容验证

| 变化 | 必查项目 | 放行依据 |
|---|---|---|
| MCP 协议与工具 | 初始化、会话、工具名、权限可见性、必填字段、默认值、空值、错误码、输出结构 | 对比 `src/docs/tools.json`、运行时 `tools/list` 和实际调用。分别测只读、可写、网页受限配置 |
| 知识访问与写入 | 主体、库范围、共享标记、旧游标、提交次数、超时待核、同一 ID 读回 | 锁定 WeKnora 实例版本及受控测试样本。共享写请求须在网关出站前被拦截 |
| 数据库变更 | 空库、前一版本、重复执行、结构漂移、失败与恢复 | 核对所有已应用脚本摘要、数据归属、撤销水位与待核回执 |
| Octop、Hermes、Dify | 实际客户端版本和配置、读写与受限连接分别验证 | 不能用 SDK 探测或某一个客户端通过替代其余客户端 |
| 二期管理 API 与 Portal | 独立平台资源 Key、权限域、OpenAPI、幂等、审计、存量业务调用 | 管理接口独立版本化，与 MCP 共用授权规则。按 PH-02 出口并复测受影响的一期能力 |

当前八项工具是契约上限。只读身份应见 5 项。可写身份在网页抓取策略尚未确认时应见 7 项，具备相应权限并启用网页导入后才验证完整 8 项。不能为凑齐数量而放宽权限或打开未经验证的抓取通道。

## 10. 禁止事项

1. 禁止把当前仓库当作 Dispatch Fork 或从头生成第二套 WKG。
2. 禁止未经评审直接推送长期分支、强推重写历史、删除或移动已发布标签。
3. 禁止把开发分支名、Git 标签、GitHub Release、部署和业务签收合并成一个状态。
4. 禁止用 `latest`、浮动分支或未核验制品作为唯一部署依据。
5. 禁止为降低验收要求改写已冻结 PRD、旧 SQL、历史证据或门禁返回值。
6. 禁止用当前 45 项历史测试数、收集到 78 项或模拟上游响应证明生产验收完成。
7. 禁止提交真实 API Key、Token、DSN、签名材料、`private/`、`.env`、未脱敏日志、正文、附件或真实验收原件。公开 PR、Issue、Actions 日志和 Release 适用相同要求。
8. 禁止未经授权向第三方仓库、公共 PyPI、镜像仓库或生产环境推送或发布。
9. 禁止因工程版本推进而自动复制新的蓝图、阶段基线、PRD、DI 或缺陷册。
10. 禁止在缺少范围裁决时把拒绝逻辑改为默认允许，或在回退时复活已撤销权限、重发未决写入。

## 11. 待团队确认的规则

| 决策 | 本稿建议 | 确认责任 |
|---|---|---|
| 主线与评审 | 保留 `master` 单主线，普通 PR 一人、敏感及版本 PR 两人 | 仓库维护者 |
| 首次追溯 | 先登记 D0 完整 SHA，仅在有历史检出需求时补标签 | 发布负责人 |
| 工程版本 | D1 目标 `v0.2.0`，D0～D4 仅工程标记，D5 为候选，D6 为正式版 | 产品与研发负责人 |
| 标签与发布权限 | 保护 `v*`，仅发布负责人或受限自动化可创建 | 仓库管理员 |
| 制品和证据 | 内部库保管制品，证据独立受控，公开说明脱敏 | 运维和验收负责人 |
| 文档落点 | 本文件放入 `docs/`，由 `docs/README.md` 增加入口 | 文档维护者 |

## 12. 未确认事实与执行前复核

- 实际批准人、分支保护实施时间、允许的合并方式、签名体系和自动化发布权限须按团队配置核实。
- 当前 GitHub 查询未证明 CI 已启用，也未确认是否有仓库外的流水线监听标签。首次补标或发版前，必须先查触发范围。
- 真实 WeKnora、三端、生产 PostgreSQL、制品库和回退环境的准确版本与验证证据不能从源码版本推断。
- 当前阶段基线仍将 D1～D6 版本号列为建议值。若仓库 HEAD 已前进，以最新授权范围、当前索引和实际分支重新核对，不将本稿观察日期当作永久现状。

---

## 附录 A　可复制的 PR 正文

```markdown
### 目标与边界

- 里程碑与候选版本
- 基准分支、完整 SHA、目标分支
- 主责 PRD@版本、REQ、A、EXIT、DEF 或工程决策
- 用户可观察结果、已有实现、本次差异
- 本次明确不处理的事项

### 实现与兼容

- 修改模块、复用来源和许可
- MCP、API、身份、数据库、配置、依赖变化
- 受影响消费者、存量升级与回退方法

### 验证与交接

- 复现命令及修复前后结果
- 测试环境、退出码、脱敏证据位置
- 未执行项、影响、责任人
- 交付索引、缺陷、差额更新位置
- 所需评审角色及实际批准记录
```

## 附录 B　可复制的版本登记与发布核对单

下列模板用于发布 PR、制品说明和现有交付索引的引用。字段为空代表未登记。已批准状态必须附实际记录，不新建另一份进度台账。

```yaml
repository: smc-copilot/weknora-gateway
milestone: D1
target_tag: v0.2.0
classification: engineering
base_commit: "546f770eedb3521044b7101b3ab12187c8248669"
release_branch: release/0.2.0
target_branch: master
release_pr: null
merged_commit: null
peeled_tag_commit: null
scope:
  included: [DEF-001, ordered-migrations, DEF-003-file-permissions, compose-loopback]
  excluded: [DEF-002]
  prd_refs: [PRD-WKG-01@1.0, PRD-WKG-03@1.0, PRD-WKG-04@1.0]
  change_prs: []
artifacts:
  python_version: "0.2.0"
  wheel_sha256: null
  image_digest: null
  source_archive_sha256: null
  dependency_lock_sha256: null
  migration_ids: []
  tool_schema_sha256: null
validation:
  local_regression: null
  installation: null
  real_weknora_version: null
  consumer_versions: {}
  candidate_digest: null
  release_gate_exit: null
  evidence_ref: null
decision:
  reviewers: []
  approval_ref: null
  rollback_ref: null
  deployed_environment: null
  deployed_at: null
  handoff_ref: null
```

- [ ] 主线、基准、实际合并 SHA、标签指向均已核实，目标范围无夹带。
- [ ] 包版本、MCP 报告版本、镜像、wheel、迁移和依赖锁与本次构建一致。
- [ ] 对应级别的检查已执行，未执行项已披露，制品和证据均有固定引用。
- [ ] 经授权创建并复核标签，已按实际状态回填 `docs/DI-WKG-v2.2.md`。
- [ ] 仅正式发布适用。真实验收、门禁、发布批准和回退演练齐备。
- [ ] 仅上线后适用。记录实际部署版本、冒烟、运营确认和交接结果。

## 修订记录

| 规则版本 | 日期 | 状态 | 说明 |
|---|---|---|---|
| 1.0 | 2026-12-18 | REVIEW | 参考 `agentscope-repository-rules(1).md`，结合 WKG 已有主线、版本字段、D1 计划和交付索引制定。未修改远端仓库 |
| 1.1 | 2026-12-19 | REVIEW | 入库并标明人数、合并方式和标签权限仍未签署。允许同一交付目标共用一个分支。不把本文当成批准记录 |
