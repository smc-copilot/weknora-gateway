# WeKnora Gateway 开发入口

> 0.3.0rc3 代码的模块映射、空间模型配置与升级路径见[交付入口](README.md)。新增 REST 请求参数见[业务和管理接口](docs/rest-v1.openapi.json)。


在仓库根运行测试、构建和脚本。开发调试使用 src/wkg/main.py，服务导出 wkg.server:app。只在 src/wkg/ 下按层改动应用代码。先看任务和已有改动，保留用户工作。问题已定位时直接读相关函数和用例。需要背景时从下表选一行，按二级标题截取，信息够用即停。无需通读蓝图、阶段基线、PRD 或历史计划。

| 任务 | [架构](docs/ARCHITECTURE.md) | 首查模块 |
|---|---|---|
| 接入、会话、工具 | A1 | server、interfaces/mcp、interfaces/tools、application/knowledge |
| 用户、Key、授权、连接 | A2 | interfaces/admin、application/workspace、weknora/credentials、infrastructure/identity |
| 共享、检索、列表、正文 | A3 | application/read、weknora/knowledge |
| 新增、附件、网页、回执、状态 | A4 | application/write、infrastructure/files、application/read |
| 数据库、配置、审计、恢复 | A5 | infrastructure/database、infrastructure/audit、interfaces/cli |
| 新需求、进度、交付 | A6 | 只查对应条目 |

改字段、错误码或上游请求，按工具名查 [接口](docs/API_CONTRACTS.md)。需求有疑义时，按 A6 找到对应 PRD，从目标 REQ 读到下一个二级标题。资源管理冲突条款先看 `prd/WKG-PH01-Cursor-Correction-v1.2.md`。一期上线与验收冲突条款先看 `prd/PRD-WKG-PH01-Production-Release-v2.0.md` 附录 A。

## 改动边界

- 下游只用业务 Key，不传空间或上游凭证。授权和选库各保留一处。直接共享只读，向共享库发出的新增请求数必须为零。DEF-002 未裁决前保留拒绝行为。
- 不引入 Dispatch 整套工具、静态 Key 回退或任意转发。日志和样例不含凭证或用户正文。迁移追加编号 SQL。保留 `src/docs/baseline/` 冻结输入。

## 验证与交付

文档只核对引用与事实。代码按改动选择能证明结果的最小用例，修复后只复测失败项和受影响路径。相关代码、输入和环境未变且证据适用时直接复用。数据库条件见 A5。日常不默认全量回归、构建、部署或跑正式验收。

说明行为变化、验证结果和未验证项。进度变化只更新 [交付索引](docs/DI-WKG-v2.2.md) 对应项。实现、联调、验收、发布分别记录。职责或契约变更时同步对应小节。模块发展到需要独立维护时再拆文档，原处只留摘要和链接。
