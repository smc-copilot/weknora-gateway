# WeKnora 产品架构与二次开发入口

资料库 v1.2 · 2026-12-22 · 本次沿用 0.9.1 相同提交。下方原稿的日期与版本号保留用于追溯。

**接入架构补充**　区分空间 Key 的持久库限制和检索请求的单次库选择。员工独立空间使用本空间身份读取授权共享内容，保留原始调用人，只有授权解析后才使用库的执行空间。详见第 07 节及同包个人库与组织共享库接入指南。

**Work Knowledge · 架构研究底稿 v1.0**　|　2026-12-18（北京时间）　|　适用对象：产品、架构与后续开发人员

## 01　先确定研究基线

**结论**　当前 fork 保持了腾讯上游的应用代码。企业系统可以从现有 REST、内置 MCP、Agent Skill 等接口接入。需要改变文档如何被理解、召回如何融合或原生页面如何交互时，再进入相应源码模块。

| 核对项 | 结果 |
|---|---|
| 研究对象 | [smc-copilot/WeKnora · main](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834) · `1ac70d7ee04e220bb1fd234caf847a00abfb7834` |
| 上游对照 | [Tencent/WeKnora · main](https://github.com/Tencent/WeKnora/tree/9934eb99935cae283c988a4abb340e0244b4f8a3) · `9934eb99935cae283c988a4abb340e0244b4f8a3` |
| 提交差异 | [以腾讯提交为基准的 GitHub 比较](https://github.com/smc-copilot/WeKnora/compare/9934eb99935cae283c988a4abb340e0244b4f8a3...1ac70d7ee04e220bb1fd234caf847a00abfb7834) 显示 ahead 3、behind 0。净新增 12 个文件，其中 `deploy-docs/` 7 个、`octop-handoff/` 5 个。没有应用源码差异。此结论限上述两次提交。 |
| 版本证据 | [版本文件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/VERSION) 为 `0.9.1`。[部署说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/deploy-docs/DEPLOYMENT.md#L5) 与 [Octop 交接](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/octop-handoff/README.md#L3) 记录的是 2026 年 10 月的 `0.8.3-dev.e1f9a616`。两者均不能证明当前在线实例版本。 |
| 文档证据 | [官网入口](https://weknora.weixin.qq.com/docs/06-development/01-dev-guide) 本次未能直接读取，采用腾讯仓库维护的同路径 [开发指南](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/06-development/01-dev-guide.md)、[扩展点](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/06-development/03-extension-points.md) 和架构文档，与具体实现交叉核对。 |
| 证据范围 | GitHub 只读静态分析。未编译、部署、请求内网 API、执行测试、改动分支或配置。下文的“验证”均为后续用例，代码中有相应能力不代表实例已启用。 |

**阅读方法**　正文链接固定到研究提交，点击可定位源码。先看第 02–03 节理解产品与数据，再按目标选择第 04–08 节。第 09–11 节提供扩展点、验证样例和交接索引。

## 02　产品能力与运行边界

从使用者角度，WeKnora 有三种独立价值。知识管理员把来源资料转成可维护、可检索的内容。员工或外部应用可以直接取得原文证据，也可以委托平台生成答案。Agent 在授权范围内进一步调用工具、使用技能并处理会话任务。**是否把答案生成和工具执行交给 WeKnora，是接入时最先要做的选择。**

| 产品域 | 用户在做什么 | 主要代码入口 |
|---|---|---|
| 空间、成员与共享 | 切换工作空间、管理成员、共享库和 Agent | [身份与空间路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L70) · [组织与分享](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L104) · [授权策略](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/README.md) |
| 知识生产 | 文件、URL、手工内容、FAQ、外部数据源同步 | [知识路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L70) · [连接器与同步](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/datasource_service.go#L702) |
| 知识组织 | 标签、分块、父子关系、图片、Wiki 页面、知识图谱 | [分块类型](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/chunk.go#L17) · [Wiki 生成](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/wiki_ingest.go#L767) · [图谱查询](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/graph_search.go#L30) |
| 检索与问答 | 独立检索、知识问答、流式输出、引用追溯 | [检索与对话路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L151) · [会话编排](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L25) |
| Agent 与工作空间 | 选择知识范围、工具、MCP、Skill、沙箱，保存产物 | [引擎装配](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/agent_service.go#L336) · [会话执行](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_agent_qa.go#L310) · [产物接口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L137) |
| 分发与集成 | Web 嵌入、IM、程序调用、MCP 客户端、DSH | [嵌入与 IM](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L250) · [MCP 服务端](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/server.go#L118) · [DSH 插件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/README_CN.md#L71) |
| 平台管理 | 模型、存储、检索实例、评估、并发与观测 | [资源路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L21) · [任务分派](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/task.go#L383) · [审计与 Langfuse](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router.go#L226) |
| 持续任务 | 自动化定义、触发与运行记录、记忆管理 | [自动化](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_automation.go#L18) · [记忆](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_memory.go#L15) |

### 2.1　组件关系

下图描述服务职责。方框代表逻辑组件，实际进程数、后端选型和可用性依部署决定。

```mermaid
flowchart TD
    UI["Vue 工作台 / 外部业务系统"] --> API["Gin REST / SSE"]
    EXT["外部 MCP 客户端"] --> EP["内置 MCP Endpoint"]
    API --> S["Go 应用服务与访问策略"]
    EP --> S
    S --> K["入库与任务调度"]
    S --> R["检索与问答流水线"]
    S --> A["Agent 引擎"]
    S --> DB["关系库与文件存储"]
    K --> P["Go 解析引擎 / Python DocReader"]
    K --> I["索引与检索引擎"]
    R --> I
    K --> M["模型运行时"]
    R --> M
    A --> M
    A --> T["内置工具 / 外部 MCP / 沙箱技能"]
    T --> I
```

**架构判断**　按启动和依赖关系，主应用适合按模块化单体理解。Go 进程装配业务服务、路由、任务、模型和检索适配器。Python DocReader 可以独立运行，模型、存储与沙箱可以跨进程。无需把每个 Go 包都当作可独立部署的服务。

| 层次 | 技术与职责 | 首读位置 |
|---|---|---|
| Web 工作台 | Vue 3、TypeScript、Vite、TDesign、Pinia、Vue Router。页面、API 封装和流式消费分开 | [依赖](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/package.json#L37) · [路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/router/index.ts#L96) · [请求拦截器](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/utils/request.ts#L72) |
| Go 服务 | `go.mod` 声明 Go 1.26.0，使用 Gin、Dig、GORM、Asynq。`main` 构建依赖容器，路由按领域注册 | [依赖](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/go.mod#L3) · [启动](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/cmd/server/main.go#L79) · [BuildContainer](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L123) · [路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router.go#L238) |
| 应用与持久化 | Handler 处理请求和响应。Service 编排业务。Repository 实现读写。`internal/types` 与 `interfaces` 定义数据和契约 | [文件 Handler](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L358) · [创建服务](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_create.go#L28) · [索引发布仓储](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication.go#L513) |
| 任务 | `REDIS_ADDR` 非空时选择 Asynq，未配置时使用进程内 `SyncTaskExecutor`。后者也使用 goroutine，不能按函数名假设请求会等待处理结束 | [选择条件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L536) · [进程内执行](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/sync_task.go#L196) · [任务映射](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/task.go#L387) |
| 文档解析 | Go 侧选择引擎。远程 DocReader 支持 gRPC 和 HTTP(S)，默认传输为 gRPC。Python 项目声明 ≥3.10.18 | [引擎](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/docparser/engines.go#L32) · [传输](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L2049) · [Python 依赖](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/docreader/pyproject.toml#L6) |
| 主库、文件、索引 | 主库分 PostgreSQL 与 SQLite 路径。文件后端与检索后端分别选择。Compose 默认主库和检索驱动均为 postgres | [主库初始化](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L1060) · [Compose](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/docker-compose.yml#L153) · [文件工厂](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/file/factory.go#L16) · [检索工厂](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/engine_factory.go#L56) |

**部署判读**　[Compose 清单](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/docker-compose.yml) 包含多种可选服务。代码包含 Neo4j、Qdrant、Milvus、OpenSearch、Langfuse 或 Docker 沙箱，均不能推出现场正在运行它们。主库驱动、检索实例、原文件后端和沙箱配置应分项核实。

## 03　数据与权限对象怎样关联

```mermaid
flowchart TD
    U["用户"] --> M["工作空间成员与角色"]
    M --> T["Tenant 工作空间"]
    T --> K["KnowledgeBase 知识库"]
    K --> D["Knowledge 文档或知识记录"]
    D --> C["Chunk 可检索片段"]
    C --> X["索引条目"]
    K --> W["WikiPage 页面"]
    T --> S["Session 会话及主体"]
    S --> G["Message 消息"]
    G -. 引用 .-> C
    B["数据源及同步游标"] --> K
```

这是业务关系图，不表示所有箭头均有数据库外键。

| 对象 | 应保留的含义 | 二开时的约束 |
|---|---|---|
| [KnowledgeBase](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledgebase.go#L58) | `TenantID`、`CreatorID`、类型、切分、图像、Embedding、摘要、VLM、ASR、文件与向量实例 | `document / faq / wiki` 是类型。向量、关键词、Wiki、图谱和 FAQ 能力另由 [Capabilities](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledgebase.go#L944) 计算，页面应读能力字段。 |
| [Knowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledge.go#L195) | 文件哈希、路径、来源、解析状态、启用状态、摘要状态 | 文件已保存、可检索、增强完成为不同里程碑。状态不能压缩成单个布尔值。 |
| [Chunk](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/chunk.go#L177) | 原文、父块、图像 OCR、描述、图像向量、FAQ、摘要、Wiki 等类型及来源定位 | 重解析会更换分块 ID。业务记录保留文档 ID 和版本或内容指纹，引用再携带分块 ID 与来源定位。 |
| [DataSource / FetchedItem](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/datasource.go#L80) | 目标知识库、同步游标、上游 `ExternalID`、变化时间与删除信号 | 外部系统需定义稳定的资源标识、更新和删除语义。仅凭标题匹配会混淆重名与改名。 |
| [Session](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/session.go#L97) / [Message](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/message.go#L477) | 会话有空间与所有者范围，消息保存引用与 Agent 步骤 | 接入端应按主体映射会话。会话 ID 只是定位符，授权仍由服务端判断。 |
| [WikiPage](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/wiki_page.go#L155) | 草稿、发布、归档，有独立页面和修订入口 | 业务 Wiki 同步应先区分直接维护页面、还是导入资料后由系统生成。 |

**关键区别**　原件从文件后端读取，关系库保存知识记录和元数据，召回由检索引擎完成。[VectorStoreID](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledgebase.go#L91) 在创建时绑定，空值走环境驱动。该字段有 GORM 创建限定。变更已有库的索引位置需要单独研究迁移和重建，不能假定更新一个配置项即可搬迁数据。

## 04　文档从上传到可检索

### 4.1　以文件上传为主线

| 阶段 | 实际执行 | 扩展或排查入口 |
|---|---|---|
| 1. 接收 | `POST /api/v1/knowledge-bases/:id/knowledge/file`。校验路由权限、目标库写权限，读取 multipart 字段 `file` 与处理选项 | [前端上传](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/api/knowledge-base/index.ts#L519) · [路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L73) · [Handler](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L389) |
| 2. 创建 | 查重，构造 `pending + disabled` 记录，解析本次覆盖项，先保存原件，再写知识记录并提交处理任务 | [查重](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_create.go#L118) · [文件与状态](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_create.go#L193) · [写库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_create.go#L220) · [入队](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_create.go#L280) |
| 3. 准备 | `TypeDocumentProcess` 对应 `ProcessDocument`。按库配置和文档覆盖项确定处理方式 | [任务注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/task.go#L387) · [执行器](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L1558) · [配置合成](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process_config.go#L56) |
| 4. 转换 | `convert` 和 `resolveDocReader` 选择具体引擎，得到正文和相关信息。已有 Go 内置引擎，也有远程解析路径 | [转换](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L2110) · [选择 Reader](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L2343) · [引擎工厂](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/docparser/engine_registry.go#L69) |
| 5. 切分 | 普通切分调用 `Split`。父子切分调用 `SplitParentChild`，建立片段与父块关联 | [分支](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L2042) · [策略](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/chunker/strategy.go#L34) · [校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/chunker/validator.go#L19) |
| 6. 索引 | `processChunks` 生成索引输入，按配置分批 `BatchIndex`。向量和关键词索引均关闭时有跳过路径 | [构造内容](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L625) · [写索引](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L673) · [混合索引实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/retriever/keywords_vector_hybrid_indexer.go#L101) |
| 7. 发布 | SQL 路径核对当前解析任务、状态和片段归属，切换旧、新片段并保存后续任务。先前写入的外部索引与 SQL 事务有各自的失败处理 | [应用层](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_publication.go#L119) · [事务与归属](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication.go#L510) · [待处理操作](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication.go#L563) |
| 8. 增强 | 按配置分派图片、摘要、问题生成、图谱抽取和 Wiki 工作。存在后处理计数与完成状态 | [任务表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/task.go#L397) · [后处理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_post_process.go#L336) · [Wiki 触发](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_post_process.go#L482) |

**判断完成的依据**　[状态定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledge.go#L48) 包括 `pending / processing / finalizing / completed / failed / deleting / cancelled`。[索引完成时的状态赋值](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L108) 允许 `enable_status=enabled` 与 `parse_status=processing` 同时出现。对接程序最好分别记录“已受理”“已能用固定原句检出”“解析终态”“所需增强已就绪”。是否可检出取决于索引配置和实际结果，不能仅凭状态承诺。

**重解析的影响**　[ReparseKnowledge](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L884) 会推进新的处理尝试。[发布仓储](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication.go#L510) 在索引窗口完成后切换 UUID。自定义连接器应调用服务或业务 API，避免直接写 chunk 表或向量库而遗漏发布、旧索引清理、权限和异步处理。

### 4.2　来源不同，入口也不同

- **文件、URL、手工内容** 共享知识库路径前缀，末段分别为 `/file`、`/url`、`/manual`。手工更新有单独的 [ProcessManualUpdate](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L1452)，不能假定每个入口都经过 Python。
- **外部系统同步** 从 [数据源路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L324) 进入。[ProcessSync](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/datasource_service.go#L702) 处理全量、增量和游标，[Connector](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/datasource/connector.go#L11) 定义认证、资源选择、祖先解析与抓取，流式接口支持逐项发送和进度检查点。对接 OA 时，检查上游撤权、移动、删除是否能在下次同步后反映到库中。当前静态分析没有证明第三方 ACL 自动等价映射。
- **FAQ** 提供标准问题、相似问法、批量条目操作及专用搜索。见 [FAQ 路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L181)、[创建条目](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_faq.go#L115)。已有标准答案的制度问答可单独评估此入口。
- **Wiki 与图谱** 有独立能力判断和查询路径。Wiki 使用单数路径 `/api/v1/knowledgebase/:kb_id/wiki/pages`，图谱是 `POST /api/v1/knowledge-bases/:id/graph-search`。见 [Wiki 路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L358)、[图谱路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_graph.go#L16)。仅启用 Wiki 或图谱的库不应只用向量召回作验收。

## 05　一次查询究竟由谁执行

### 5.1　接口的产品语义

以下 REST 路径均以 `/api/v1` 开头。权限列描述受限 API Key 的对应能力，仍须满足具体资源和调用主体约束。

| 接口 | 返回与副作用 | 适用目标 | 能力 |
|---|---|---|---|
| [POST /knowledge-bases/:id/hybrid-search](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L355) | 单库向量及关键词召回，默认不重排，可明确开启 | 排查原始候选及阈值 | `retrieve` |
| [POST /knowledge-search](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L938) | 无需会话，返回 `data`、`meta`，不生成聊天答案 | Octop 或其他 Agent 获取证据、自行回答 | `retrieve` |
| [POST /knowledge-chat/:session_id](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1164) | 会话问答、消息、流式输出。没有检索范围且不开联网时可走纯聊天 | 希望 WeKnora 负责回答 | `chat` |
| [POST /agent-chat/:session_id](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1194) | 检查 Agent 模式与绑定，可能进入工具循环，也可能转普通问答 | 委托 WeKnora 使用工具和技能 | `chat` |
| [GET /knowledge/search](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L153) | 文件名或标题维度的文档查找，见 [客户端用法](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/src/client.ts#L218) | 已知文档名称，定位原件 | `retrieve` |
| [GET /chunks/:knowledge_id](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L35) | 读取指定文档分块 | 核对原文和切分结果 | `retrieve` |

**接入细节**　`hybrid-search` 的文本字段为 `query_text`，`knowledge-search` 使用 `query`。后者同时支持 `query_image`，并要求给出知识库、文档或带范围的标签目标。图片查询不能关闭向量匹配。[请求结构](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/types.go#L108) · [参数校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1000) · [底层请求](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/search.go#L265)

### 5.2　检索链路的四层职责

1. **范围。** Handler 检查 Key 和请求。[buildSearchTargets](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L445) 把库、文档和标签合并为检索目标，并检查访问权。指定库时与只给文档 ID 时的授权条件不同。
2. **召回。** [searchByTargets](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/search.go#L424) 处理目标和向量模型分组。[HybridSearch](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search.go#L194) 执行底层召回，[按存储分组](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_storegroup.go#L106) 后可 [并发访问多个实例](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_fanout.go#L49)。一次底层多库查询会 [校验向量模型身份](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_storegroup.go#L217)，不能假定只要维度相同就能混用。
3. **融合。** [fuseOrDeduplicate](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_fusion.go#L48) 在混合命中时用加权 RRF 合并排名，单路时走相应去重逻辑。融合分数、单路相似度和重排得分含义不同，不建议跨阶段共用同一分数阈值。
4. **检索结果加工。** [runKnowledgeSearchPipeline](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L981) 依次触发 `CHUNK_SEARCH → CHUNK_RERANK → CHUNK_MERGE → FILTER_TOP_K`。重排阶段是否真正调用模型取决于配置和可用性。[模型不可用时](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L844) 有退回检索顺序并返回诊断的分支，HTTP 200 不能证明发生了重排。诊断组装见 [meta.rerank](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L920)。

**引用契约**　[SearchResult](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/search.go#L159) 中 `id` 对应片段，`knowledge_id` 对应知识记录，`knowledge_base_id` 和 `source_locators` 等字段可能省略。外部系统宜保留原始 ID、标题、正文、命中方式、分数、可用的页码或区域，以及返回的 `meta`。展示给用户之前仍需确认引用资源的访问权限。[响应包装](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1049)

### 5.3　知识问答与 Agent 执行

```mermaid
flowchart TD
    Q["会话请求"] --> B{"实际启用 Agent 模式？"}
    B -->|是| A["创建 AgentEngine 与工具注册表"]
    A --> L["模型决策"]
    L -->|需要工具| T["工具执行与观察"]
    T --> L
    B -->|否| R{"有知识范围或开启联网？"}
    R -->|有| P["查询理解、并行召回、重排与上下文组装"]
    R -->|无| C["历史、记忆与纯聊天"]
    P --> G["生成答案"]
    C --> G
    L -->|回答| E["流式事件、消息与引用"]
    G --> E
```

- [问答分派](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1202) 以解析后的 Agent 配置为重要依据。`agent-chat` 这个路径名本身不能证明工具执行过。应在响应事件或消息中的 `agent_steps` 核对工具名和结果。
- [KnowledgeQA](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L191) 动态组装阶段。RAG 分支依次考虑历史、记忆、查询理解、并行召回、重排、可选网页抓取、合并、截断、可选表格分析、上下文和流式生成。[事件触发](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L733) 与 [容器注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L589) 是两个不同位置。
- [AgentQA](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_agent_qa.go#L310) 创建引擎，[执行入口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_agent_qa.go#L423) 进入 [ReAct 迭代](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/engine.go#L834)。[工具许可与注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/agent_service.go#L1383)、[每次请求的技能与 MCP 范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_agent_qa.go#L732) 决定本次可调用什么。
- [SSE 初始化](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1501)、[服务端续流](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/stream.go#L37) 与 [前端消费](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/api/chat/streame.ts#L303) 共同决定用户看到的流式行为。自建工作台应区分中断、恢复同一条消息与重新发起问答。

## 06　插件、集成和编译扩展的分界

### 6.1　同一个“MCP”有三条路径

| 方向 | 服务端和入口 | 当前源码能确认的行为 |
|---|---|---|
| 外部 Agent 调 WeKnora | Go 内置服务。管理面 `/api/v1/mcp-endpoints`，调用面 `/mcp/:endpoint_id` | [独立 Bearer 鉴权](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/mcp_endpoint_auth.go#L17)，[Streamable HTTP](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/server.go#L118)，工具发现及调用都检查允许列表。 |
| WeKnora 调企业工具 | WeKnora 作为 MCP 客户端。管理面 `/api/v1/mcp-services` | [连接与测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L164)、[客户端管理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcp/manager.go#L132)、[注册到 Agent](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/agent_service.go#L603)。适合按需查询运行中的外部业务系统。 |
| 外部客户端经独立 Python 桥接 | 根目录 [mcp-server](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/mcp-server/README.md#L23) | 该项目有自己的启动、传输和后端 REST 地址与 Key 配置。应先确认消费者使用的是哪一个实现，再核对凭据和工具名。 |

内置服务 [工具目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/server.go#L207) 定义 12 个工具。[名称常量](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/mcp_endpoint_tools.go#L22) 将其区分为以下用途。某个端点只会暴露获准的子集。

| 用途 | 工具 |
|---|---|
| 检索与阅读 | `list_knowledge_bases`、`search_knowledge`、`grep_chunks`、`list_documents`、`read_document` |
| 问答 | `ask`。[实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/tools_ask.go#L99) 会创建或延续会话并记录消息 |
| Wiki | `wiki_search`、`wiki_read_page`、`wiki_index` |
| 内容写入 | `add_document`、`update_document`、`delete_document` |

**需要单独验证的质量差异**　[MCP 检索处理器](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/tools_retrieve.go#L195) 创建 `NewSearchKnowledgeTool(..., targets, nil, s.cfg)`。[构造函数](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/tools/search_knowledge.go#L145) 对应参数是 `rerankModel`。工具在 [模型非空时](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/tools/search_knowledge.go#L275) 才执行这一步重排，底层仍调 [HybridSearch](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/tools/search_knowledge.go#L763)。相比之下，REST 独立检索会解析租户或请求重排配置，Agent 内部注册工具时也可 [传入重排模型](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/agent_service.go#L1520)。因此三者不能直接互换排名预期。该判断限于这条代码路径，不涵盖 MCP `ask` 或外部调用方另做的重排。

### 6.2　Skill 与 DSH 插件

**WeKnora 内部 Skill。** [技能目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L81) 与 [沙箱技能管理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L72) 分开。前者用于发现、注册与安装，后者支持对指定配置上传、查看文件、重装、停止及查看安装事件。[实际有效集合](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/tenant_skill_effective.go#L35) 会考虑会话固定的配置、镜像与启用状态。内置技能有独立逻辑。目录可见、安装任务成功、本轮 Agent 可用、脚本实际执行成功应分别验证。此机制适合工作方法与工具流程，不能直接改变文档切分和检索引擎。

**DSH 侧已有可读的完整样例。** 当前仓库随附 [@wxg-prc-cpg/dsh-weknora](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/package.json#L2)，包版本 `0.1.0`。[工具定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/src/tools.ts#L190) 和 [REST 客户端](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/src/client.ts#L202) 分离。默认前缀下的 `weknora_list_knowledge_bases`、`weknora_search`、`weknora_read_document` 可作为检索型插件样板。`weknora_ask` 另走会话及 SSE，使用 `chat` 能力。其 [文档说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/README_CN.md#L98) 与上述调用路径一致。未验证 npm 发布状态或与任何特定 DSH Desktop 版本的兼容性。

**前端扩展。** [平台壳](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/views/platform/index.vue#L26) 引用 [菜单组件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/components/menu.vue)，[Vue Router](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/router/index.ts#L113) 显式导入页面。新建原生页面通常要处理路由、导航、视图、API 封装与权限。仅想嵌入对话可先看 [Embed 通道](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L250) 的 token 交换与会话路由。本次检查的启动、路由与注册路径中，未见可统一热装 Vue 页面、Go 业务模块与 RAG 阶段的通用宿主。

## 07　员工私有库与企业共享库的权限边界

**对 Work Knowledge 最重要的发现**　默认库列表以工作空间为范围。创建者身份有助于归属判断和编辑授权。仅凭 `creator=mine`、前端过滤或给每名员工建一个同空间知识库，不能证明其他成员读不到该库。

| 证据 | 能得出的结论 |
|---|---|
| [列表仓储](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledgebase.go#L83) 与 [Handler](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L653) | 仓储按 `tenant_id` 与非临时库查询，Handler 可选过滤 `mine / others`，之后还会应用 Key 范围。创建者过滤属于可选查询条件。 |
| [知识库对象](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledgebase.go#L64) 与 [ResolveKB](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/knowledgebase.go#L95) | 同空间在该资源解析函数中直接获得知识库层授权。跨空间继续检查共享权限或共享 Agent 只读范围。此处的授权不提升调用人的空间角色，路由仍有其他约束。 |
| [路由护栏](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/rbac.go#L109) 与 [工作空间角色](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_member.go#L21) | 工作空间有 Owner、Admin、Contributor、Viewer。角色门控受 `EnableRBAC` 配置影响。[组织权限](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/organization.go#L13) 单独区分 admin、editor、viewer。 |
| [跨库授权](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/kb_search.go#L23) 与 [资源上下文](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/kb_access.go#L202) | 请求身份和资源所属空间需要区分。共享库读取时，后续查询可能在源空间执行。直接改上下文中的租户 ID 无法代替授权。 |
| [API Key 路由策略](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/api_key_gate.go#L130) 与 [能力定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L78) | 先校验操作能力，再检查资源范围。`retrieve`、`chat`、`ingest`、`manage_kbs` 等用途不同。未登记的路由默认对 API Key 拒绝。 |
| [API Key 范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L322) 与 [MCP 范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/scope.go#L34) | 两处空知识库列表都不代表拒绝全部。前者不施加额外库 ID 限制，后者未限定时调用工作空间库列表。仅授权少量库时必须显式列出 ID。 |
| [受限 Key 的请求体校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L392) | 在调用此校验的检索和问答路径中，限定了库范围的 Key 若直接传入非空 `knowledge_ids` 会被拒绝，即使同时给出库 ID。按文档读取应另查有资源绑定的接口。 |

### 7.1　终端员工身份与调用凭据

| 入口 | 源码行为 | 对接注意事项 |
|---|---|---|
| Web 登录 | [JWT 工作空间选择](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L324) 与 [前端请求](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/utils/request.ts#L82) 处理用户身份和目标空间 | `X-Tenant-ID` 表示目标空间，不能用它声明“此用户已获授权”。 |
| 租户 API Key | [主体解析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L607) 支持 `tenant`、`direct_header`、`signed_token`。后两种分别读取 `X-External-User-ID`、`X-External-User-Token` | 默认按租户主体。直传身份头只适于可信服务端。签名模式可识别终端主体，但知识库访问范围需另行授权。 |
| 平台 API Key | [鉴权](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L429) 和 [主体构造](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L548) 使用独立机器身份，部分请求需指定工作空间 | 管理与员工检索分别选凭据，避免把平台级凭据下发至员工客户端。 |
| 内置 MCP | [端点主体](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/mcp_endpoint_auth.go#L70) 由空间与端点生成，[工具过滤](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/server.go#L147) 在发现与调用两侧生效 | 多人共用一个端点 token 时，不能从这个 token 自动区分员工。尤其要单测 `ask` 的会话归属。 |

**建议，尚未批准或实测**　将“个人空间承载私有资料，组织共享授予企业库”作为优先验证的原生方案。如果采用统一服务代查，服务端应把已认证员工映射到已授权库集合，空集合在调用前直接返回。还须分别验证 Web 直达路径、原文件与引用资源、会话续聊、共享撤回。未取得现场版本、空间成员与 RBAC 配置前，不对现网隔离效果下结论。

## 08　模型适配层与向量服务

### 8.1　按职责寻找改动位置

| 问题 | 首读源码 | 判断方法 |
|---|---|---|
| 页面能否选择厂商或模型 | [Definition](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/providers/definition.go#L148)、[Builtins](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/providers/builtin.go#L6)、[目录加载](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/catalog/loader.go#L14) | 厂商定义与模型元数据分离。运行时嵌入 `models.generated.json`，开发指南列出生成与检查命令。 |
| 库或会话实际选择了哪类模型 | [知识库绑定](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/knowledgebase.go#L76)、[模型服务](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/model.go#L615)、[聊天模型选择](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L271) | 分开跟踪 Embedding、摘要、图像理解、语音、聊天和重排模型。使用同一网关不代表请求协议相同。 |
| 供应商、模型、Base URL 如何组成请求 | [运行时解析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/runtime/resolve.go#L71)、[Embedding 路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/embedding/protocol.go#L26) | 追踪 Provider、Model、BaseURL、覆盖设置、最终协议和客户端。 |
| 文本与图片怎样序列化 | [OpenAI 兼容客户端](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/api/openaiembeddings/client.go#L80)、[DashScope 原生客户端](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/api/dashscopeembeddings/client.go#L53) | 前者文本通常为 `input` 数组，后者多模态使用 `input.contents`。图片还要看具体模型能力与客户端是否支持。 |
| 连通性、批量入库与查询是否一致 | [测试入口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/initialization.go#L2171)、[批量索引](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/retriever/keywords_vector_hybrid_indexer.go#L232)、[查询向量](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search.go#L27) | 当前测试入口有厂商和名称特判，正常分支调用 `Embed(ctx, "hello")`，失败也可能 HTTP 200 且 `data.available=false`。批量入库、文本查询、图像查询应分别取证。 |

**与 NEW-API 的关系**　以上源码足以定位请求构造位置，无法解释现场某一次 `input is empty` 的根因。若以后单独排查，最少需要在线构建版本、选中的 Provider 与 Model、实际路径、经脱敏的请求字段结构和网关同一 request ID 对应记录。保留字段类型与数组长度即可，无需提供密钥、原文或完整图片。

### 8.2　检索实例的两条装配路径

- [启动注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L1589) 使用驱动配置和注册表。[按实例构建](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/engine_factory.go#L56) 支持 PostgreSQL、Elasticsearch、Qdrant、Milvus、Weaviate、Doris、SQLite、Tencent VectorDB、OpenSearch 等类型。
- [注册表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/retriever/registry.go#L187) 还按具体 Store ID 注册、查找和按需加载。仅在启动分支新增一个驱动不代表后台创建的实例也可用。
- [多实例调用](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_fanout.go#L99) 对部分底层失败有显式不可用错误。验证时把“零命中”“上游失败”“重排降级”分开统计。

## 09　九类官方扩展点与一类内部流水线扩展

[官方扩展点速查表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/06-development/03-extension-points.md#L741) 适合发现入口。以下按实际代码校正名称。交付边界针对新增实现，选择已支持的厂商、后端或渠道通常只涉及配置。

| 要扩展的能力 | 契约与装配位置 | 通常涉及的交付物与验证 |
|---|---|---|
| 1. 文档解析器 | [BaseParser.parse_into_text](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/docreader/parser/base_parser.py#L37) → [Python 注册表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/docreader/parser/registry.py#L152)。独立引擎另看 [Go RegisterEngine](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/docparser/engine_registry.go#L49) | 更新 DocReader。若增加引擎或新扩展名，再核对 Go 的格式准入、引擎选择和前端可见性。用真实版式核对页码、表格和图片定位。 |
| 2. 分块策略 | [resolveChainWithProfile](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/chunker/strategy.go#L297) → [runTier](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/chunker/strategy.go#L328) | Go 构建。评估标题继承、超长段、中文边界、父子关系和回退。旧文档是否重切需另行决定。 |
| 3. 检索引擎 | [RetrieveEngineRepository 与 Service](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/interfaces/retriever.go#L23) → [启动注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L1589) / [实例工厂](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/engine_factory.go#L56) | Go 构建。测写入、召回、范围过滤、删除、重试及不同引擎分值。 |
| 4. 模型厂商 | [Definition](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/providers/definition.go#L148) → [Builtins](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/providers/builtin.go#L6)、目录种子与生成结果，必要时补协议客户端 | 先判断现有兼容协议能否配置。新增厂商时测模型发现、真实请求体、流式响应和错误透传。 |
| 5. 联网搜索 | [WebSearcher / WebFetcher](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/interfaces/web_search.go#L9) → [Spec 与 Registry](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/web_search/registry.go#L19) → [registerWebSearchProviders](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L2160) | Go 构建。官方速查表写作 `WebSearchProvider`，当前接口已细分。仓库有 [SearXNG 实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/infrastructure/web_search/searxng.go#L61)，可先评估现有配置。 |
| 6. 数据源连接器 | [Connector / StreamingConnector](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/datasource/connector.go#L11) → [元数据注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/datasource/connector.go#L230) + [initConnectorRegistry](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L2215) | Go 构建，按需增加凭据表单和资源选择 UI。测全量、断点、增量删除、撤权及幂等。参考 [实现指南](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/datasource/CONNECTOR_IMPLEMENTATION_GUIDE.md)。 |
| 7. IM 平台 | [Adapter / StreamSender / FileDownloader](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/im/adapter.go#L126) → [registerIMService](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L2189) | 工厂实际注册在 `registerIMService`，与文档速查表函数名有差异。测账号映射、重复回调、流式消息和附件。 |
| 8. 内置 Agent 工具 | [types.Tool](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/agent.go#L370) → [工具定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/tools/definitions.go#L121) → [按配置构建](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/agent_service.go#L1393) → [ToolRegistry](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/tools/registry.go#L60) | Go 构建。验证启用、禁用、出错、取消和授权。若要对外暴露，还须检查 MCP 服务端独立的工具目录。 |
| 9. 文件存储 | [FileService](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/interfaces/file.go#L11) → [后端工厂](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/file/factory.go#L16) → [后端范围包装](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/file/backend_scoped.go#L25) | Go 构建。测原文件读写、路径隔离、引用访问和删除。更换对象存储不自动迁移向量索引。 |
| 补充：RAG 阶段 | [Plugin.OnEvent 与 ActivationEvents](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/chat_pipeline.go#L11) → [EventManager](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/chat_pipeline.go#L40) → [Dig 注册](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L589) → [流程选择](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L222) | 编译进 Go 进程。监听已有事件要确认同事件的调用顺序及 `next`。新增事件还要安排触发位置。独立检索、知识问答和 Agent 工具应分别回归。 |

**维护判断**　事件插件、原生工具、连接器都有清晰的源码接口，但所在注册表、生命周期和运行条件不同。把实现集中在独立包内，保留尽量少的装配改动，能减小跟随腾讯上游时的合并成本。该建议无需现在修改 fork。

## 10　面向实际需求的选型和验证样例

### 10.1　后续需求应该从哪里开始

| 未来需求 | 建议优先入口 | 何时考虑深入修改 |
|---|---|---|
| Octop 召唤专家时查个人库或企业库 | REST `knowledge-search`。专家负责最终回答，保留引用和诊断 | 授权范围、检索质量或引用结构经对照测试仍无法满足时，定位到相应模块 |
| Hermes、DSH 或其他客户端按工具使用知识库 | 先核对内置 MCP 的只读工具。DSH 可先读仓库自带适配包 | 需要自定义工具参数、统一证据格式或 REST 重排语义时，考虑外部适配层 |
| OA / CRM 正文定期入库 | 来源系统已有同步机制时可走写入 API。希望在 WeKnora 管理凭据、资源树、日志、游标时选 Connector | 确认上游稳定 ID、附件替换、撤权及删除机制后再选定同步实现 |
| 实时查询订单、库存、任务进度 | 由 WeKnora Agent 作为 MCP 客户端查询业务服务，身份校验留在业务系统 | 需要使用进程内对象或现有工具生命周期时再评估内置工具 |
| 企业知识处理规范、固定工作步骤 | Skill 与已授权工具组合 | 若要求所有请求都强制执行某条规则，应在访问策略或处理服务实现，不依赖模型决定是否使用 Skill |
| 增加知识管理页面、员工工作台 | 原生管理页面走 Vue 路由与菜单。独立门户可用 REST 或 Embed | 需要复用库内编辑、全文预览等原生交互时再动工作台 |
| 增强检索质量 | 先做原始召回、REST 检索、MCP 工具、最终回答的分层对照 | 仅当证据定位到解析、切分、搜索、重排或上下文具体一层时改动对应实现 |

### 10.2　最小对照样例（未执行）

使用合成文档，将“差旅报销须在返程后 15 个工作日内提交”作为一条已知事实。用同一授权库、同一问题，对照三种读取方式。示例只表达请求体，`KB_A` 需替换为实际测试库 ID，具体接口使用各自的授权凭据。

**A · 单库底层召回**　`POST /api/v1/knowledge-bases/KB_A/hybrid-search`

```json
{"query_text":"差旅报销最迟什么时候提交？","match_count":5}
```

**B · 无会话检索**　`POST /api/v1/knowledge-search`

```json
{"knowledge_base_ids":["KB_A"],"query":"差旅报销最迟什么时候提交？","match_count":5}
```

**C · 内置 MCP 工具**　通过已连接的 MCP 客户端执行 `search_knowledge`。[参数定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/tools_retrieve.go#L43) 可用于核对客户端输入。以下为工具参数，不是直接 POST 到端点的完整协议报文。

```json
{"query":"差旅报销最迟什么时候提交？","knowledge_base_ids":["KB_A"],"mode":"hybrid","limit":5}
```

**观察顺序**　先确认切分结果含原文，再记录 A/B/C 的前五条命中、正确文档排名、耗时、可用的来源定位和重排诊断。若 A 已命中而 B 未返回，检查后续重排、合并、阈值和截断。若 B 命中而 C 不同，先对照工具参数、端点范围和模型注入。若证据正确而回答错误，再分析上下文与生成阶段。三条路径的分值不直接互比。

### 10.3　验证集与已有测试入口

| 验证目标 | 建议用例和通过条件 | 仓库已有测试，未运行 |
|---|---|---|
| 员工隔离 | A、B 各有唯一标记文档，另有一份共享文档。按真实角色分别验证列表、查库、检索、预览、下载、引用及会话。私有内容不应向另一方披露，共享撤回后应失去对应访问 | [知识库访问](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/kb_access_test.go) · [外部主体](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth_api_principal_test.go) |
| Key 与 MCP 范围 | 只允许 A 库的凭据请求 B 库、A+B、未授权工具和写操作。记录拒绝或过滤行为。空允许列表行为另测 | [路由能力](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router_api_key_capabilities_test.go) · [MCP 范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/scope_test.go) |
| 入库一致性 | 首次导入、重传、重解析、旧任务晚到。校验最终版本、可追溯片段及旧结果退出 | [发布并发测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication_test.go) |
| 检索质量 | 固定文档和问题集，分别测试重排启用、关闭与不可用。记录命中、排名、引用正确性和降级 | [独立检索](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_search_test.go) · [融合](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_fusion_test.go) · [工具重排](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/agent/tools/search_knowledge_rerank_test.go) |
| 模型协议 | 先核对脱敏的序列化结构，再比对单条连通、批量入库和在线查询的输出维度 | [OpenAI 协议样例](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/models/api/openaiembeddings/golden_test.go) |
| 数据源与技能 | 同步中断后从游标恢复，检查删除和改名。技能分别核对配置、启用、镜像和已有会话 | [同步服务测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/datasource_service_test.go) · [有效技能测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/tenant_skill_effective_test.go) |

## 11　后续开发交接索引

| 要回答的问题 | 建议阅读顺序 |
|---|---|
| 功能在哪里接入？ | [开发指南](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/06-development/01-dev-guide.md) → [后端设计](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/02-architecture/02-backend-design.md) → [路由总装](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router.go#L238) → [依赖容器](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/container/container.go#L123) |
| 文档怎样进入索引？ | [文档处理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/02-architecture/03-document-pipeline.md) → [异步任务](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/02-architecture/05-async-tasks.md) → [数据表与迁移](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/06-development/02-database-schema.md) → [发布事务](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication.go#L513) |
| 证据怎样变成回答？ | [RAG 文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/02-architecture/04-rag-pipeline.md) → [独立检索](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L817) → [问答编排](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L191) → [Agent 执行](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_agent_qa.go#L310) |
| 扩展的权限在哪里生效？ | [认证与空间](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/01-tenant-auth.md) → [访问边界](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/README.md) → [Key 策略](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/api_key_gate.go#L130) → [MCP 范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/scope.go#L34) |
| 直接复用什么？ | [扩展点](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/06-development/03-extension-points.md) → [MCP](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/08-mcp.md) → [Skill 与沙箱](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/22-skills-sandbox.md) → [DSH 示例](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/packages/dsh-weknora/README_CN.md) |

**仍待现场核实**　仅在进入具体二开或兼容性判断时，记录运行二进制或镜像对应的提交、工作空间与成员角色、RBAC 实际开关、目标库的索引与模型绑定、实际开放的接口。最简单的取证方式是从部署记录或构建信息确认提交，从管理界面记录脱敏配置，再用两个测试身份运行第 10 节样例。无需导出整份环境变量或凭据。

**本轮交付边界**　以上为架构研究与后续决策依据。没有指定新平台、实施改造、迁移存量数据或改变部署方式。建议先在需要的入口上验证权限和证据质量，再决定是否形成二开需求。

