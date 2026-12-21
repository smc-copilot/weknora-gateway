# WeKnora Gateway 开发入口

从[文档首页](docs/README.md)选择任务。当前产品范围见[统一基线](docs/PRODUCT.md)，实现位置见[架构](docs/ARCHITECTURE.md)。先核对目标分支、已有改动、关联需求与用例，保护使用者工作。测试、构建和脚本从仓库根目录执行。业务代码在 `src/wkg/`。`main.py` 用于本地调试，服务入口为 `wkg.server:app`。

| 任务 | [架构](docs/ARCHITECTURE.md) | 首查模块 |
|---|---|---|
| 接入、会话、工具 | A1 | server、interfaces/mcp、interfaces/tools、application/knowledge |
| 用户、Key、授权、连接 | A2 | interfaces/admin、application/workspace、weknora/credentials、infrastructure/identity |
| 共享、检索、列表、正文 | A3 | application/read、weknora/knowledge |
| 新增、附件、网页、回执、状态 | A4 | application/write、infrastructure/files、application/read |
| 数据库、配置、审计、恢复 | A5 | infrastructure/database、infrastructure/audit、interfaces/cli |
| 员工开通与状态 | A6 | interfaces/admin、application/employees、infrastructure/employee |

业务接入查[下游指南](docs/API_CONTRACTS.md)，管理接入查[资源管理](docs/RESOURCE_MANAGEMENT.md)，服务运行查[运维](docs/OPERATIONS.md)。当前默认交付 wheel 和 systemd 服务。保留 Docker 方案及已有检查，原生部署不要求容器验收。

## 改动边界

- 下游只用业务 Key，不传空间或上游凭证。授权和选库各保留一处。直接共享只读，向共享库发出的新增请求数必须为零。DEF-002 未裁决前保留拒绝行为。
- 不引入 Dispatch 整套工具、静态 Key 回退或任意转发。日志和样例不含凭证或用户正文。迁移追加编号 SQL。保留 `src/docs/baseline/` 冻结输入。

## 验证与交付

按改动验证成功、失败、权限和副作用。涉及资源开通时同时检查重入、并发、冲突与已确认状态。业务侧不引入计费准入。数据库夹具只允许使用可销毁测试库。未经现场授权不连接真实 WeKnora，不读取私有配置，不迁移运行库。

文档改动核对链接、示例和事实。改契约时同步机器契约与适用指南。交付时说明实际执行结果和未测范围。按[验证与发布](docs/RELEASE.md)区分离线检查、现场联调、独立验收和放行。历史归档只用于追溯，不恢复旧规则或复制历史通过状态。不要在 docs 根目录为每次补丁新建一套文件。
