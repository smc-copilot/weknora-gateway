# 源码工程基线 v0.1.0

**WKG**　｜　2026-12-18　｜　开发起点，不是发布版本

独立包位于 `src/`。入口命令是 `wkg`。运行栈是 Python 3.12、FastAPI、MCP SDK 类型、HTTPX、psycopg 3、PostgreSQL 16。业务规则以 `prd/PRD-WKG-01`～`04` 为准。本文只说明代码现在在哪里。

## 1. 模块

| 路径 | 职责 | 不要在这里做的事 |
|---|---|---|
| `wkg/server.py` | HTTP、会话、JSON-RPC、认证头拒绝、 housekeeping | 不判库范围，不拼 WeKnora URL |
| `wkg/tools.py` | 八个工具的 Schema。只读 5 个；可写增加文本和附件；网页取决于连接策略 | 不接受 `tenant_id`、路径或上游密钥 |
| `wkg/auth.py` | 业务 Key 摘要定位主体、授权、连接 | 不读取空间 Key |
| `wkg/admin.py` | 受控命令：主体、连接、授权、签发、确认、轮换、撤销 | 不是第二阶段管理 REST |
| `wkg/native.py` | 唯一持有空间 Key 的适配器。目录合并与空间归属核对 | 不把空间 Key 回给工具结果 |
| `wkg/dispatch.py` | 从 Dispatch 固定提交移植的请求构造 | 不写授权策略 |
| `wkg/read.py` | 检索、列表、正文、状态 | 缺省范围失败时不要悄悄改成只查自有库 |
| `wkg/write.py` | 目标选择、一次提交、回执 | 共享目标不得 POST |
| `wkg/files.py` | PDF/DOCX 核验、短时加密暂存、URL 主机核验 | 不接受服务器路径 |
| `wkg/core.py` | 连接、迁移锁定、审计链 | D1 显式迁移 001→002，启动不自动升级 |
| `wkg/ops.py` | 检查点、指标、事件外送确认 | 不提供管理查询 API |
| `wkg/context.py` | 请求级客户端绑定与释放 | 不保存上一请求的结果 |
| `wkg/cli.py` | `migrate`、`open`、`apply` 等受控命令 | 密钥不进命令历史 |
| `wkg/opsenv.py`、`wkg/instance.py` | 四字段配置检查与管理员、平台身份核验 | 不把空间 Key 当配置前置 |
| `wkg/workspace.py` | 按注册邮箱解析用户、核验个人空间、签发或复用专用 Key | 不走 `Native`，不把映射文件当外部必填 |
| `wkg/resource.py`、`wkg/mapping.py`、`wkg/provision.py` | 映射一致性核对与旧 `space-ensure` 辅助 | 首次开通走 `workspace-resolve` / `workspace-ensure-key` |
| `tests/test_gateway.py` | 本地行为回归 | 不是 78 条正式验收 |
| `tests/acceptance/` | 证据到齐后的重放 | 缺文件时必须失败 |
| `scripts/gate.py` | 汇总 78 条证据 | 缺证退出码 1 |

## 2. 复用边界

保留的是 Dispatch 提交 `a898bcbd553c03f1db96652c59b531090c7180c7` 中的双目录、文本、URL、单库分页、文档详情、分块分页，以及请求隔离思路。许可在 `src/third_party/Dispatch-LICENSE`。

没有带入的行为：30 个原工具、静态 API Key 回退、`X-Tenant-ID`、工具参数选空间、服务器本地路径上传、stdio 生产入口。

## 3. 数据

`wkg/001.sql` 建立 subjects、connections、grants、business_keys、commands、sessions、receipts、attachments、events。空间 API Key 不在这些表里，而在部署侧 `registry.json`。附件正文以主密钥加密放在 `attachments.payload`，成功消费后置空。D1 显式目标拒绝时按授权域和引用置空，单次清除 SQL 失败时保留过期标记。到期清理在 `server.maintain()`。

## 4. 后续增量的约束

- 新行为加在现有模块，或按已有边界加文件。不要新建第二套判权。
- 结构变更用新的编号 SQL，并让已有版本 1 的库升级到新版本。
- 测试使用人工指定的 `DATABASE_URL` 专用测试库和模拟上游。pytest 可重置该库，不创建随机库名。正式证据仍走 `scripts/gate.py`。
