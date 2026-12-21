# 第一阶段实现与验证记录

> 本页仅为 0.1.0 历史记录。当前结果见[0.3.0rc2 验证记录](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/VERIFICATION.md)。


版本 0.1.0 · 2026-12-18 · 独立源码交付候选。无远端仓库提交、发布标签或生产签收。本包中的 BP、SB、DI 和 PRD 是冻结输入，未修改原审批状态。代码对应关系按当前源码路径记录，正式交接时补仓库、完整提交号、环境、构建摘要、实际用户端版本和签收人。

## 1. 已完成的本地验证

| 对象 | 结果与范围 |
|---|---|
| 上游快照 | 28 个源文件与源校验表一致。7 个移植方法的可执行语句与原方法逐一比对 |
| Python | 3.12.16，独立环境从 requirements.lock 安装。构建 wheel、安装、pip check 通过。包中带 001.sql 与 Dispatch 许可 |
| 自动化 | 45 项通过，0 项失败。两条依赖弃用警告涉及测试框架的 AnyIO 插件和 Starlette TestClient。未隐藏警告 |
| 数据库 | 临时 PostgreSQL 16.2，真实建库、重复迁移、结构偏移、撤权、并发、回执和检查点。未触碰生产数据库 |
| 进程验证 | 在工程目录外运行已安装 wheel。真实 SDK 通过本地 TCP 接入 Uvicorn，网关通过受信临时证书连接 HTTPS 模拟 WeKnora。非超级用户执行迁移、发放确认、握手、列库、发布文本和状态查询 |
| 容器 | 本环境无 Docker。只做 YAML、脚本语法和路径检查，未构建镜像或启动 Compose |
| 发布证据 | 78 个验收定义均有重放入口，当前无正式实测文件。门禁应返回 FAIL、退出 1，无上线结论 |

测试输出摘录在 [验证记录](validation.txt)。模拟 API 验证了网关在约定响应下的行为，无法替代上游实际身份、共享路由、附件通道或真实召回效果。

## 2. 开发对应关系

| 输入 | 主要实现 | 本地用例与待补实测 |
|---|---|---|
| [PRD-WKG-01](../../src/docs/baseline/PRD-WKG-01-v1.0.md) IAM 001～007 | wkg/001.sql、core、admin、auth、native、cli | 身份三模式、受限凭证、撤权、轮换和缺证拒绝。需上游空间归属、身份源、真实交付端与运维权限验证 |
| [PRD-WKG-02](../../src/docs/baseline/PRD-WKG-02-v1.0.md) READ 001～006 | server、context、tools、native、dispatch、read | MCP、越界混选、旧 ID、交错会话、游标和目录缺失。需三端原生握手、解析结果、非空知识库及大目录性能实测 |
| [PRD-WKG-03](../../src/docs/baseline/PRD-WKG-03-v1.0.md) WRITE 001～007 | files、write、read、cli | 三种写入口、共享零提交、超时、重试、恢复和标记核验。需真实文件交接、上游抓取出口、解析与召回验证 |
| [PRD-WKG-04](../../src/docs/baseline/PRD-WKG-04-v1.0.md) OPS 001～006 | core、ops、server、scripts/gate.py、tests/acceptance | 审计、摘要、串号和停用反例。需另做跨版本升级恢复、负载、实际归档、三端验收、制品兼容比对及 HO-001 签收 |

当前单实例单进程。连接使用受控文件和数据库映射，现场可接入密钥管理系统。没有内置统一身份登录、管理网页或第二阶段资源 API。页面抓取需上游执行出站限制，初始为关闭状态。附件通过受控 CLI 导入，未提供 Octop、Hermes、Dify 的专属附件插件。三套目标客户端是否均能传输附件引用尚待验证。应用必须把保存动作绑定到用户意图，服务端不会从对话中猜测是否允许写入。

## 3. 可复现测试

安装 wheel 和依赖后在工程根目录运行。`DATABASE_URL` 指向已提供的 PostgreSQL 测试库。测试在该库上按正式表名初始化结构。安装验证使用同一连接。运行机器要有 OpenSSL。所有自动化使用合成身份，真实 API Key 不应写入测试环境。

```bash
python -m pip install pytest==9.2.0 ruff==0.17.8
python -m ruff check wkg scripts tests
python -m pytest -q
python scripts/verify_install.py
python -m pytest --collect-only -q tests/acceptance
python scripts/gate.py
```

默认 pytest 收集 tests/test_*.py。本地测试和正式验收命令分离。最后一条命令在缺证时必须失败。

## 4. 如何重放正式证据

- 设置 `WKG_EVIDENCE_ROOT` 为受控根目录。脚本按各 PRD 第 20 章给定相对路径定位 result.json，例如 `evidence/PRD-WKG-01/EVID-A-IAM-001/result.json`。
- 实测记录遵循第 24 章。`oracle.actual` 使用扁平字段名，含点的名称按完整字符串取值。`oracle.refs` 存同次受控预备值。`oracle.expected` 使用第 20 章的完整 JSON。另需 code_ref、change_ref，实际三端用例附 consumer_versions，包含 octop、hermes、dify。evidence_files 逐一填写非空相对路径、字节数、SHA-256、采集时间和访问级别。
- 每个测试入口校验对应证据的命令、版本、身份引用、字段、退出码、摘要和断言。`scripts/gate.py` 再检查 78 个条目是否指向同一候选。缺失或无效退出 1，内部异常退出 2。它不自动操作三个真实客户端，不能代替对证据来源真实性、样本覆盖和签收授权的复核。
- 交付前还要将真实场景单独登记。每端一读写身份和一受限身份，读写端各执行 Markdown、PDF 或 DOCX、URL 三类新增。核对原件、目标库、同一 ID、唯一标记和状态。原只读身份禁止临时放宽权限。共享目标、旧分页、撤销、未知提交和恢复反例分别留痕。
