# 验证与发布状态

**首版 1.0 尚未发布。** 本轮增量基于 [master 的 be465e2](https://github.com/smc-copilot/weknora-gateway/commit/be465e2b76825f31e7bdc1346740edadf52fe4df)，软件版本沿用 `0.3.0rc3`，数据库结构沿用 006。范围见[产品蓝图与开发基线](PRODUCT.md)。

## 当前修订 · RM-04 Fix1

2026-12-22 在 Linux 上使用临时 PostgreSQL、合成身份和模拟上游做离线复测。基线 9 项专项中失败 4 项，涉及未登记也能开户、仅探测后改址仍出站、指南策略触发 403，以及旧目标引用切换后重试冲突。修订后运维须先[登记实例](OPERATIONS.md#员工办理前的实例登记)，员工两入口不再逐次核验 H1。标准客户端无需新增请求字段。

| 检查 | 本轮结果 |
|---|---|
| 默认回归 | 473 通过，0 失败，0 跳过。含原 458 项和新增 15 项实例登记与员工办理检查 |
| 独立用例 | 沿用现行 RM-03 Fix1 套件，38 通过。历史原版单列为 34 通过、4 失败，差异见下节 |
| 专项复测 | 9 通过。对照用例使用本版登记、6594777 模拟办理，再切回本版复核同一业务 Key、模型和库。无历史绑定迁移 |
| 契约及员工流程 | 核对 48 条 REST、8 个 MCP 工具的实际响应。两次开通获取同一有效业务 Key，配置四个默认角色，同一 Key 上传 PDF 和 DOCX 后经 REST、MCP 检索和读回 |
| 安装 | wheel 在独立环境安装，CLI 与本地回环 TLS、MCP 冒烟通过 |

本次针对无已开通员工的站点，不引入数据迁移或主动换钥。专项按修订后的文档兼容可省略的目标字段，保留原断言并增加同一 Key 与资源数量核对。两套独立用例、专项原件及差异、执行日志均随同名升级包提供。未连接现场 WeKnora、模型服务或运行库，未在目标机切换 systemd 服务，未核验正式证据或授予发布许可。

## 1. 历史验证结果 · 233ee84

以下为 [233ee84](https://github.com/smc-copilot/weknora-gateway/commit/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0) 的历史记录，保留当时的路由数和员工签收行为。当前员工接口以[管理系统接入指南](RESOURCE_MANAGEMENT.md)第 1 节为准。

2026-12-21，从上述提交的 197 个跟踪文件重新构建并安装测试 wheel。Linux x86_64、Python 3.12.16、临时 PostgreSQL 16.2。上游使用回环 TLS 模拟服务和合成凭证。此次未使用运行库，未连接真实 WeKnora 或模型服务。

| 对象 | 实测结果 | 能说明什么 |
|---|---|---|
| 仓库默认回归 | 413 通过，0 失败，0 跳过 | 含员工 52、资源管理增量 44、模型边界 16。测试集有 1 条弃用警告 |
| 现行独立用例 | 38 通过 | 使用 RM-03 Fix1 修订版。保留原始用例、差异和两套执行结果 |
| 契约一致性 | 655 份实际响应，覆盖 45 条 REST 和 8 个 MCP 工具，校验错误 0 | 业务 REST 8 条，管理 REST 37 条。工具可见性仍随授权变化 |
| 员工全过程 | 同步重试版本不变，创建用户和空间 Key 各一次，4 个模型角色，1 个自有可写库 | 确认前业务请求 401，确认后复查 `BUSINESS_READY`。重查不回传明文 |
| 写入与检索 | 同一 Key 直传 PDF、暂存 DOCX 后用 MCP 提交，经 REST 和 MCP 检索、读回并比对标记 | 原号重放得到同一文档，实际新增 2 份。共享写权限没有开放 |
| 故障与隔离 | 4 个并发工作线程完成 24/24 读取。撤权后 REST、MCP 及重启后均为 401，无上游调用 | 属于小规模功能测试，不能据此估算生产容量 |
| 监控与恢复 | 数据库断开时存活 200、就绪 503、业务 503，恢复后均为 200。上游故障可产生 `SCOPE_INCOMPLETE` | 38/38 个请求号可关联，15/15 条管理结束事件含耗时。样本日志未命中测试秘密或正文 |

**保留的历史差异。** 最初的 38 项脚本原样复跑为 34 通过、4 失败。`wrong_billing_version` 和 `unrelated_model` 依赖已移除的表或旧列结构，`flow` 和 `freeze_replay` 仍断言已取消的费用准入。现行套件验证知识授权、空间模型边界与业务结果。两套结果不能合计、相互替代或把旧版记为全过。

**正式门禁未放行。** 仅源码副本执行 `candidate` 返回退出码 1、`MISSING_OR_INVALID_CANDIDATE`、0/96。未提供正式候选与独立证据目录。这里的 0 是可重放通过数。它不表示 96 个功能测试失败。当前[清单](../prd/WKG-PH01-Acceptance-v2.0.json)为 `CANDIDATE_REVIEW`，`approval_ref` 为空。团队反馈此前已完成现场手工验证，本轮没有核对其正式原件。

## 2. 上线看哪些结果

1. **资源管理可用。** 先验证工号、邮箱开通及个人业务 Key 重复回传，再验证员工 Token 下发、四个默认角色、自有库和同一 Key 的可写范围。复核首次登记、地址变化、失败恢复、重试、冲突、停用与撤权。
2. **下游能接入。** 按[业务契约](API_CONTRACTS.md)用标准客户端验证列库、上传、检索、读回、失败语义与共享只读。无指定品牌或三端联调要求。
3. **服务能运行和恢复。** 默认部署 Linux wheel，按[运维手册](OPERATIONS.md)核对目标机 systemd 自启、重启、探针、日志、故障恢复和数据回退。保留 Dockerfile、Compose、挂载设计以及原有静态检查。镜像构建、容器启动和双部署均不作为原生服务的上线条件。

这三项用于核对交付范围。正式评审仍需核对候选规则、版本、原件、独立复核和发布许可。离线运行的进程测试不能证明目标机已启用服务。

## 3. 复跑与保护测试库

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
```

需具备 OpenSSL CLI 和本地回环端口。离线测试使用本地服务及拦截的原生 HTTP 请求。

独立用例随验证包交付，未包含在仓库默认 pytest 收集范围内。使用对应提交的原始脚本和已记录修订脚本分别运行。文件清单不匹配时先核对版本，不能删去校验来获得通过。

## 4. 正式证据与重放

### 固定候选

在干净的 Git 工作树中，从仓库根目录执行。先在仓库外生成 wheel 或使用交付的 wheel。`WKG_WHEEL` 和 `NEW_MANIFEST` 是实际文件路径，输出文件不能已存在。

```bash
python scripts/candidate.py --wheel "$WKG_WHEEL" --out "$NEW_MANIFEST"
```

脚本检查源码与 wheel 内部文件、SQL 顺序与摘要、锁文件、四卷快照、PRD 登记摘要和 98 条清单规则。候选清单以规范 JSON 输出。`WKG_CANDIDATE_DIGEST` 是该清单的 SHA-256，与 wheel 字节摘要、Git 提交号分别登记。Git 提交、制品或受控输入变更后要重新固定。文件路径放入 `WKG_CANDIDATE_MANIFEST`，摘要由部署方独立固定。不要从审批记录或待验结果反向取值。此动作没有授予任何现场权限。

### 合成配置采集

在已安装本候选 wheel 的 Linux 环境执行。目标必须是新的隔离目录。

```bash
python scripts/collect_evidence.py --out "$NEW_OBSERVATION_DIR"
```

- 001 的 `modes=2` 按已安装 wheel 的 console_scripts 入口和模块入口分别观测。三类地址 × 三种引号 × 两轮 × 两入口共 36 次调用，另观察业务进程导入时的环境投影。每一组地址与入口要全部匹配，得到 6 组。此解释仍待核准。
- 002 运行 §21 的 12 个单变量异常和单独的链接场景。用子进程观察实际退出码、脱敏输出、网络和命令探针。每轮只写新的 observation.json 和 measurements.json。禁止覆盖、自动签署和把这两项外推为 96 项验收通过。
- 该工具专用于这两项的离线采集。其他场景的原件由对应获准的测试执行器提供。已有现场记录不自动转换为正式验收原件。

### 只读重放与独立复核

`WKG_EVIDENCE_ROOT` 指向隔离的正式归档根。每个 `result.json` 路径以 `prd/WKG-PH01-Acceptance-v2.0.json` 为准。关联、状态、来源、命令、判据和附件字段按 PRD §24 执行。命令只比对，不执行。

1. 每项附件清单至少含同目录的 `observation.json`，含 case_id、run_id、environment、candidate_digest、provenance、before、after、actual、refs。pre_digest/post_digest 分别是 before/after 规范 JSON 的 SHA-256。原件与结果实际值一致。迁移引用强制取受控序列 `6`、`[6,6]`。001/002 还要有已安装 wheel 摘要与逐次 runs。协议项附带对应的 protocol_consumer 和脱敏轨迹，019/020 另核验生产引用和双接收原件。
2. 独立复核人确认当前清单、制品与原件后，由受控发布流程提供 `reviewed-index.json`，放在正式归档根。字段为 approved、approval_ref、rules_sha256、candidate_digest 和 results。results 是验收 ID 到已复核 result.json 原始字节 SHA-256 的映射。索引文件本身的 SHA-256 通过独立受控渠道设置为 `WKG_REVIEW_INDEX_SHA256`。采集器和重放器均不会写索引或产生批准。权限依赖部署方保护这些受控输入，程序未实现外部审批系统。
3. 分别执行 `python scripts/gate.py`、`python scripts/release_gate.py --stage candidate`，以及后续按阶段执行 `--stage live`、`--stage handover`。门槛分别为 78、96、97、98。单条 pytest 重放也要求已有原件。缺件、未核准、摘要漂移和拒绝样本不放行，退出 1。错误参数或内部错误退出 2。

### 真实实例停点

下列测试均不需要真实凭证。只有在责任人于目标机配置实例四字段、批准本轮候选、目标、有效期及允许动作后才安排只读核验。写操作独立批准。禁止用运行库跑测试或把生产值发到聊天。

## 5. 分支和版本

当前使用 `master`。原[仓库规则](archive/weknora-gateway-repository-rules.md)标记为 REVIEW。按其中的命名约定，拟在首版范围与发布流程确认后，从明确提交准备 `release/1.0.0`，获准发布后使用 `v1.0.0` 标签。合并前核对最终版本、wheel 摘要及可恢复版本。这里没有创建分支、标签或发布记录。现行文档原位维护，历史版本按 Git 提交查找。
