# 0.3.0rc1 交付验证

**2026-12-20 · 离线回归通过 · 正式发布门禁 FAIL**

| 检查 | 结果 | 适用范围 |
|---|---|---|
| 环境 | Linux，Python 3.12.16，PostgreSQL 16.2 | 独立临时集群和可销毁数据库，合成身份、凭证和内容 |
| 源码回归 | [132 passed，0 跳过，1 warning](checks/pytest.txt) | `src/tests/test_*.py`。Starlette TestClient 对 httpx 的弃用提示。未计入正式验收重放 |
| 旧库升级 | 通过 | 在合成 004 库保留冻结连接、待对账操作，新增归属表为空，重复迁移不改变 schema。未读取线上数据 |
| 安装包 | [通过](checks/installed-wheel.txt) | 已安装 wheel，源目录外启动 Uvicorn，临时 TLS 原生服务、标准 MCP SDK 读写与状态、REST 列库、业务令牌访问管理接口获 401 |
| 依赖与静态检查 | 通过 | `pip check`，锁文件版本比对，Ruff 检查及格式检查覆盖 `wkg`、新增测试、OpenAPI 导出和安装验证脚本 |
| 接口与用例 | 通过 | 两套 REST 认证域、32 条路由及输入 schema 与源文件核对。OpenAPI 响应使用公共封装，详细业务字段见端到端测试 |
| 候选门禁 | [退出 1](checks/release-gate.jsonl) | 原 78 项和增量 18 项均缺正式证据。未修改原门禁、重放器、历史验收清单或冻结输入 |
| 现场 | 未执行 | 未连接真实 WeKnora、真实 LLM 网关或运行库。未验证实际供应商地址、向量维度、视觉能力、账单、轮换计费及 Docker 容器启动 |

## 能复现的行为

- `test_simultaneous_ensure_two_staff` 使用两个并发请求分别为甲和乙办理，各自只出现一个签发 POST 和一条连接。`test_two_processes_issue_once` 另测进程间互斥。
- `test_cross_protocol_concurrent` 检查 MCP 和 REST 同一写入并发时，上游收到一次新增。`test_rest_rejections` 检查文本、附件、网页向共享目标发出的新增次数为零。
- `test_unmatched_usage_route_stops_dispatch` 核对未确认归属时检索和新增均未出站。`test_unmanaged_account_cannot_be_reassigned` 检查存量归属引用的跨主体复用被拒。
- `test_full_management_business_lifecycle` 涵盖员工空间、主体、模型、授权、业务 Key 交付、计费归属、换 Key 后重新确认、冻结恢复与撤权。`test_partial_recovery_rotation_and_drift` 等覆盖模型创建回包丢失、重试、轮换和远端漂移。
- 模拟配置已能确认四个默认字段。回读配置与用户实际消费分开判定。使用记录不包含扣费金额，也不应作为扣费或上线凭据。

## 复跑

在 `src` 目录、已装好候选 wheel 和锁定依赖的 Python 3.12 环境执行。源码测试按本地包导入。安装测试的网关子进程在临时目录内导入已安装的 wheel。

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
python -m scripts.export_openapi
python -m pytest -q -p no:cacheprovider --tb=short tests/test_*.py
python scripts/verify_install.py
python scripts/release_gate.py --stage candidate
```

需具备 OpenSSL CLI 和本地回环端口。离线测试使用本地服务及拦截的原生 HTTP 请求。验证日志省略了运行机绝对路径。门禁使用独立的正式证据，不能用 `checks/` 中的离线日志填充。人工完成 H1 前停止在本地。真实写入与产生费用的操作应按实际授权另行执行。
