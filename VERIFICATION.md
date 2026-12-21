# WeKnora Gateway 0.3.0rc3 验证入口

> 当前增量见下方 RM-03 Fix1。此前报告按历史版本保留。

**2026-12-20 · 80b0b00 增量修复 · 本地回归通过，正式候选门禁未放行，真实连接停在 H1。** 原 `checks/` 中的记录属于 RC1。本次候选摘要、测试结果与原始诊断见增量包 `verification/`，不要归入正式证据。

| 项目 | RC3 实测范围 |
|---|---|
| 测试 | 268 项通过，零跳过。原 253 项之外新增 15 项结构、端口、调试配置及契约校验。1 条 Starlette TestClient 弃用提示 |
| 安装 | Python 3.12/Linux，wheel 安装验证、回环 TLS 模拟上游、标准 SDK 读写与状态、业务 REST、管理隔离通过 |
| 迁移 | PostgreSQL 16.2 隔离集群。空库及 2、4 到 5，4 版本备份在另一空库恢复，撤权、冻结、未决操作与检查点保留。RC2 与 RC3 双向切换沿用 005，保留同一个连接、授权、业务 Key 及归属记录 |
| H1 | 缺有效期或批准 URL 与配置不同时，管理员登录前退出 3。锁后、POST 前复核。若 POST 已成功而许可变化，凭证留在候选区，未激活，续办先核对和探测再复用 |
| 现场 | 未访问运行库、真实 WeKnora 或 LLM 网关。未做真实账户、空间、模型和扣费验证。正式签署及 HO-001 未完成 |

项目在 Linux 下用 pdb 按共享配置的工作目录验证了源码启动和断点。未实际操作 Windows、PyCharm 图形界面或构建 Docker 镜像。MCP、REST 和 TLS 测试都使用模拟上游。

## RM-03 Fix1 增量

本页旧运行结果对应各自的历史版本。对本次升级使用包内 `verify.py` 及独立回环 PostgreSQL，重新构建并安装 wheel，使用合成上游验证业务 REST 直传、REST 暂存、MCP 提交以及故障恢复。默认回归外分别执行原版 38 项和按当前接口修订的 38 项。原版含两处旧数据库依赖和两处已取消的拒绝预期，原版失败逐项列出。新套件要求 38 项全部通过。源码清单和脱敏报告保留在增量包。离线通过、真实实例放行及正式重放是三项独立结论。

## 固定候选

在干净的 Git 工作树中，从仓库根目录执行。先在仓库外生成 wheel 或使用交付的 wheel。`WKG_WHEEL` 和 `NEW_MANIFEST` 是实际文件路径，输出文件不能已存在。

```bash
python scripts/candidate.py --wheel "$WKG_WHEEL" --out "$NEW_MANIFEST"
```

脚本检查源码与 wheel 内部文件、SQL 顺序与摘要、锁文件、四卷快照、PRD 登记摘要和 98 条清单规则。候选清单以规范 JSON 输出。`WKG_CANDIDATE_DIGEST` 是该清单的 SHA-256，与 wheel 字节摘要、Git 提交号分别登记。Git 提交、制品或受控输入变更后要重新固定。文件路径放入 `WKG_CANDIDATE_MANIFEST`，摘要由部署方独立固定。不要从审批记录或待验结果反向取值。此动作没有授予任何现场权限。

## 合成配置采集

在已安装本候选 wheel 的 Linux 环境执行。目标必须是新的隔离目录。

```bash
python scripts/collect_evidence.py --out "$NEW_OBSERVATION_DIR"
```

- 001 的 `modes=2` 按已安装 wheel 的 console_scripts 入口和模块入口分别观测。三类地址 × 三种引号 × 两轮 × 两入口共 36 次调用，另观察业务进程导入时的环境投影。每一组地址与入口要全部匹配，得到 6 组。此解释仍待核准。
- 002 运行 §21 的 12 个单变量异常和单独的链接场景。用子进程观察实际退出码、脱敏输出、网络和命令探针。每轮只写新的 observation.json 和 measurements.json。禁止覆盖、自动签署和把这两项外推为 96 项验收通过。
- 该工具专用于这两项的离线采集。其他场景的原件由对应获准的测试执行器提供。已有现场记录不自动转换为正式验收原件。

## 只读重放与独立复核

`WKG_EVIDENCE_ROOT` 指向隔离的正式归档根。每个 `result.json` 路径以 `prd/WKG-PH01-Acceptance-v2.0.json` 为准。关联、状态、来源、命令、判据和附件字段按 PRD §24 执行。命令只比对，不执行。

1. 每项附件清单至少含同目录的 `observation.json`，含 case_id、run_id、environment、candidate_digest、provenance、before、after、actual、refs。pre_digest/post_digest 分别是 before/after 规范 JSON 的 SHA-256。原件与结果实际值一致。迁移引用强制取受控序列 5、[5,5]。001/002 还要有已安装 wheel 摘要与逐次 runs。协议项附带对应的 protocol_consumer 和脱敏轨迹，019/020 另核验生产引用和双接收原件。
2. 独立复核人确认当前清单、制品与原件后，由受控发布流程提供 `reviewed-index.json`，放在正式归档根。字段为 approved、approval_ref、rules_sha256、candidate_digest 和 results。results 是验收 ID 到已复核 result.json 原始字节 SHA-256 的映射。索引文件本身的 SHA-256 通过独立受控渠道设置为 `WKG_REVIEW_INDEX_SHA256`。采集器和重放器均不会写索引或产生批准。权限依赖部署方保护这些受控输入，程序未实现外部审批系统。
3. 分别执行 `python scripts/gate.py`、`python scripts/release_gate.py --stage candidate`，以及后续按阶段执行 `--stage live`、`--stage handover`。门槛分别为 78、96、97、98。单条 pytest 重放也要求已有原件。缺件、未核准、摘要漂移和拒绝样本不放行，退出 1。错误参数或内部错误退出 2。

## 真实实例停点

下列测试均不需要真实凭证。只有在责任人于目标机配置实例四字段、批准本轮候选、目标、有效期及允许动作后才安排只读核验。写操作独立批准。禁止用运行库跑测试或把生产值发到聊天。

## 复跑

在项目根目录、已装好候选 wheel 和锁定依赖的 Python 3.12 环境执行。源码测试按本地包导入。安装测试的网关子进程在临时目录内导入已安装的 wheel。

**注意，数据库测试和安装验证会删除并重建测试库的 public schema。** 必须为测试单独提供可销毁的 PostgreSQL 数据库，最好使用无法访问运行库的独立角色和集群。缺库时部分测试会跳过，不能据此声称全套通过。切勿将生产 DSN 或生产库名填到测试变量。

| 变量 | 需要的值 |
|---|---|
| `WKG_TEST_DATABASE_URL` | 仅指向可销毁库的 DSN，私下设置 |
| `WKG_TEST_DBNAME`、`WKG_TEST_ROLE`、`WKG_TEST_CLUSTER` | 必须与 DSN 的库名、账号和 host 一致 |
| `WKG_RUNTIME_DBNAME` | 受保护的运行库名，必须不同于测试库 |
| `WKG_TEST_CLUSTER_ID` | 可选，用实际测试集群的 cluster_name 校验 |
| `WKG_TEST_DISPOSABLE` | 仅在核实可销毁后明确设为 `1` |
| `WKG_INSTALL_DBNAME` | 安装验证的可销毁库名，需与本次测试库一致 |

```bash
python -m pip install pytest==9.2.0 ruff==0.17.8
ruff check --no-cache src/wkg scripts tests
python -m pytest -q -p no:cacheprovider --tb=short tests/test_*.py
python scripts/verify_install.py
python scripts/release_gate.py --stage candidate
```

需具备 OpenSSL CLI 和本地回环端口。离线测试使用本地服务及拦截的原生 HTTP 请求。验证日志省略了运行机绝对路径。门禁使用独立的正式证据，不能用 `checks/` 中的离线日志填充。人工完成 H1 前停止在本地。真实写入与产生费用的操作应按实际授权另行执行。
