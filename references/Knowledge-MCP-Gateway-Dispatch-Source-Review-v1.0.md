# 统一知识库 MCP 网关｜Dispatch 源码评估与第一阶段开发决策

**V1.0 · 2026-12-18 · 架构评审建议**　依据《统一知识库 MCP 网关｜产品蓝图与产品设计基线》V1.0 评审稿。范围限于 Octop、Hermes Agent、Dify 的连接与知识读写。未修改任何业务仓库，未对旧工程提出改造清单。

## 1　结论与决策依据

**建议独立建一个小型 Python MCP 服务，定向复用 Dispatch 的请求隔离实现、部分 REST 方法和测试。生产主线不长期维护 Dispatch 的整仓分支。** 如果只需演示“带不同 Key 访问一个已知库”，直接运行隔离环境中的 Dispatch 更省步骤。完整第一阶段还需保证每次读写都遵守同一套范围规则。

例如，员工要“查共享差旅制度，核对我的计划，保存结论”。Dispatch 能分别列库、对单库搜索、取分块、向指定库提交文本。它把选哪些库、同名怎么处理、何处能写交给调用方及 WeKnora。网关产品必须自己判断这些问题。同一把 Key 有权读取整个空间时，某条仅对制度库开放的 Dify 连接仍须维持自己的范围。

| 决策量 | 本次证据 | 对开发的含义 |
|---|---|---|
| 完整工具 | 按基线 B05 建议目录，8 项均不能原样验收 | 6 项可以组合已有 REST 方法，检索与附件两项需要替换核心路径 |
| REST 方法 | 7 个主要方法可保留请求构造，合计 56 行，含注释、签名与文档字符串。另有 1 个可选库详情方法 | 复用价值主要集中在请求隔离与测试。56 行不代表整个可复用代码量或工时 |
| 工具暴露 | 实测完整模式 30 个，29 个含 `tenant_id`。启用只读策略剩 13 个 | 两个开关状态都不符合第一阶段。新服务只注册产品工具 |
| 共享写入 | 已知共享库 ID 下，文本、文件、URL 各发出一次模拟上游 POST | 均不满足 T08 的零写请求要求。模拟上游拒绝了三次请求，未在真实共享库写入 |
| 请求隔离 | 两把模拟 Key 交替并发的 100 个 MCP 检索请求，返回标记 100 个正确 | 保留这条实现与回归用例。不能据此宣布生产隔离验收通过 |

上一轮将 Dispatch 列为快速验证首选。本次增加实际 SDK 调用和逐工具核查，明确区分验证样例与生产代码所有权。没有实测两条开发路线的工时，以下决策按必须保留、补写、移除的代码和长期兼容负担作出。

### 证据边界

- **候选仓库**　[mwe-support/weknora-mcp-dispatch 固定提交](https://github.com/mwe-support/weknora-mcp-dispatch/tree/a898bcbd553c03f1db96652c59b531090c7180c7)，分支 `weknora-v0.8.0`，提交 `a898bcbd553c03f1db96652c59b531090c7180c7`。[包元数据](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/pyproject.toml#L5-L39) 声明面向 WeKnora 0.8.0、依赖 MCP 2.x。核对 28 个文件，覆盖主服务、鉴权、上传、启动、配置、测试与许可证，文件清单和 SHA-256 见附件。
- **接口对照**　沿用蓝图的 [smc-copilot/WeKnora 0.9.1 源码](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834) 固定提交 `1ac70d7ee04e`。版本标签不同仅提示需要验证。下文按路由与处理函数判断，不据此断定不兼容。
- **本地执行**　Python 3.12.16、mcp 2.3.0、requests 2.34.2。取回的 10 个测试文件由 pytest 运行，55 项测试及 75 项子测试通过。另用真实 MCP SDK、原仓库的 `run_http` 和鉴权中间件，通过 ASGI 进程内请求调用工具。仅替换监听动作和 WeKnora HTTP 响应，使用合成数据。
- **尚未验证**　实际 WeKnora 构建、强制身份配置、生产权限、向量召回、文件解析、三端认证和附件交接均未实测。没有使用业务 Key 或访问公司线上知识库。工具目录是基线建议，产品约束以空间 Key、可选库、共享只读、自有新增为准。

## 2　从入口到上游，哪些行为影响选型

### 2.1　一次调用如何选择身份

1. [HTTP 入口](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L1126-L1154) 创建无状态 Streamable HTTP 应用。动态模式由 `MCP_AUTH_MODE=weknora_api_key` 开启。[默认设置](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L79-L128) 仍为共享密钥模式。原仓库的 [部署覆盖文件](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/production.request-scoped.override.yml#L1-L21) 显式启用动态模式，同时开放完整目录。
2. [中间件](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L365-L442) 读 Bearer 和可选 `X-Tenant-ID`，调用 [验证器](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L224-L323)。它以 `GET /knowledge-bases` 做探测，短期缓存指纹和有效性。动态模式下只送 `X-API-Key` 到 MCP 入口实测为 401。发往 WeKnora 的 REST 请求则使用 `X-API-Key`。两段认证要分别测试，基线允许为三端选用受控的连接头适配。
3. [请求上下文与客户端](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L131-L214) 用 ContextVar 绑定 Key，锁保护按请求创建客户端，动态上下文丢失时拒绝。每个同步线程有自己的 [Session](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L110-L149)，请求完成关闭并复位。这是首选移植部分。
4. [初始化指令与工具装饰器](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L602-L654) 引导模型枚举空间，工具参数可覆盖请求头。模拟头为 22、参数为 11 时，探测头为 22，业务调用头为 11。该观察只证明路由选择。[对照后端](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L428-L471) 会拒绝空间 Key 切到其他空间，未证明越权。
5. [通用 REST 调用](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L150-L171) 依赖 HTTP 状态和原始 JSON。模拟 HTTP 200 搭配 `success=false` 时，工具返回了该错误体，MCP 的 `isError` 仍为 false。验证器已有超时，普通业务方法和上传没有显式传入超时。要增加业务响应判断、按操作设定超时、错误分类和脱敏。

**三个需要单独处理的边界**

| 情形 | 观察或源码事实 | 第一阶段处理建议 |
|---|---|---|
| 平台 Key | 模拟 `409 TENANT_REQUIRED` 时仍能获取工具目录，符合该项目支持平台 Key 的目标 | 禁用空间选择头与工具参数。固定目标版本下，将此探测结果视为连接类型不支持，不能据此进入业务调用 |
| 只有写入能力 | [列库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L230-L239) 走 retrieve 或完全访问，[新增](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L67-L80) 走 ingest 或完全访问。模拟探测 403 返回 `invalid_or_unscoped_api_key` | 读写连接先验证 retrieve 与 ingest 的实际组合。区分密钥无效、目录权限不足和[强制用户身份缺失](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L607-L650)。未核实时不承诺纯写 Key 可用 |
| 凭证撤销 | 缓存预热后模拟撤销，立即列工具仍返回 200，随后读文档被模拟上游拒绝 | 工具发现与数据授权分开。缓存不能代表当前可见库或可写能力。收到撤权信号清除相应缓存，续页与状态重新核验 |

### 2.2　共享发现与跨空间选择必须拆开

**保留双目录，剔除切空间。** [两个列表方法](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L204-L214) 已分别调用自有和共享目录。模拟自有为空时，按共享库名称仍能找到共享库并发起单库检索。这一点可直接作为回归样例。

当前共享列表工具会返回上游原始结构。只在[名称解析的扁平化步骤](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L72-L93)中，嵌套库被单独取出，外层组织、共享关系和权限不再保留。[解析器](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L258-L277) 先查自有再查共享，首个同名项胜出，UUID 直接返回。实测同名时只搜到自有目标。若要保留来源并严格选库，建议统一执行以下规则。

- 从[共享行结构](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L205-L217)读取 `knowledge_base.id`，以实例和库 ID 去重，合并来源关系。保留组织和权限信息。名称仅用于展示或提示消歧，`share_id` 不能用于检索。
- 可读范围取当前 Key 可见目录、受信任连接限制、操作适用类型、请求 scope 和显式 ID 的交集。缺省 ID 展开有效范围，显式目标含越界项则整次拒绝。空集不发检索。仅查自有时不依赖共享目录，合并查时任一必要目录失败要标明未查全。
- 可写目标只从当前连接可用的自有库产生。归属冲突、共享库或类型不支持均不发写请求。显式目标优先，其次合法默认库，最后唯一已确认可写库。显式或默认目标失效即停止。列库成功不足以确认可写。
- [受限 Key 签发校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L822-L841) 要求指定库属于当前空间，[共享目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1353-L1384) 又按 Key 过滤。不得假定只限自有 A1 的 Key 还能读共享 B1。先以允许检索、未限制到自有库清单的测试 Key 验证共享，再验证受限 Key 的拒绝路径。
- 若下游持有原始 Key，网关限制只对经过网关的流量有效。同一 Key 对应多条不同策略时，需可信来源区分连接，不能让模型自报策略。第一阶段单实例即可，不需要建设配置控制台。

## 3　八个产品工具的逐项处置

“直接复用”仅指在可信输入和统一 HTTP 客户端下，可以原样保留的方法体或独立函数。“组合开发”表示重新定义 MCP 工具、按统一策略调用已有 REST 方法。“替换”表示核心调用或输入模型发生变化。下表工作范围均是评审建议。

| 基线工具 | Dispatch 已有入口与源码 | 处置 | 必须补齐的行为 |
|---|---|---|---|
| `list_knowledge_bases` | [自有和共享列表](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L713-L731) | 组合开发 | 合并为 own、shared、all 三种读范围。保留来源、组织和可写状态。同名不合并。共享为空、被拒和超时分开返回 |
| `search_knowledge` | [hybrid_search](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L743-L762) | 替换检索实现 | 原方法需要单库，发送 `query_text`。新方法对非空 `knowledge_base_ids` 调用 `POST /knowledge-search`，传 `query`、可选 `match_count`，返回结果、来源与可用排序信息。保留 FAQ 命中 |
| `list_documents` | [list_knowledge](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L350-L355) | 组合开发 | 已有单库分页。省略库时按有效范围分库查询，限制并发，每库保存继续位置与失败项。续页重算权限 |
| `read_document` | [get_knowledge](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L357-L359) 与 [list_chunks](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L566-L571) | 组合开发 | 先用文档元数据核父库，再按分页读取文本，标明顺序、页尾、截断与继续位置。未通过范围校验不返回元数据或分块。FAQ 无原文时明确说明 |
| `write_knowledge` | [create_knowledge_from_text](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L325-L348) | 组合开发 | 沿用 manual 请求结构，移除首个同名库匹配。用户明确保存后才新增。清楚区分已接收、解析中和可检索。只在产品需要时开放草稿和标签 |
| `upload_document` | [create_knowledge_from_file](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L290-L312) 与 [本地路径检查](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/upload_paths.py#L39-L66) | 替换附件入口 | 复用 multipart 字段约定。受控附件引用必须绑定连接，核验过期、大小和类型。先判目标再读附件。三端分别验证，人工上传单列 |
| `import_url` | [create_knowledge_from_url](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L313-L323) | 组合开发 | 校验自有目标与来源规则，按允许策略处理跳转。仅向固定 WeKnora 发送凭证。明确是否启用多模态，记录来源与回执 |
| `get_document_status` | [get_knowledge](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L357-L359)，无专门状态工具 | 新增工具并组合已有方法 | 复用元数据及父库检查。按需接入 [spans](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L815-L842)，返回阶段、原生状态、可理解的脱敏错误。解析完成后另做召回和读回验证 |

**两处不能靠改工具名解决的差异**

- **检索结果语义。** [原单库请求](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L279-L287) 可以保留在对照测试中。逐库跑完再拼接会缺少统一的跨库排序依据。对照 WeKnora 已有[多目标校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L975-L1008)、[检索结果与 meta](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1034-L1054) 及[数量选项](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1126-L1145)。优先复用上游检索，网关不重做检索与重排算法。需在实服验证混合库的返回来源及排序配置。
- **文档归属。** 实测直接调用 `list_chunks` 只发出 `GET /chunks/doc`。上游本身有[文档访问检查](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L692-L723)和[分块权限及共享上下文](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L106-L158)。当连接范围小于 Key 范围时，网关仍须校验父库。正文、续页和状态共享同一条校验路径，不能将旧 ID 当成授权凭据。

## 4　复用清单与剔除清单

### 4.1　哪些代码值得直接拿来

| 复用层级 | 源码定位 | 明确的取舍 |
|---|---|---|
| 可保留方法体 | [双目录](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L204-L210)、[URL、文本、单库分页、文档详情](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L313-L359)、[分块分页](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L566-L571) | 共 7 个方法。保留 HTTP 动词、路径、字段构造。入参由策略层校验，底层统一处理超时和上游错误。不要复制“发布即可检索”的承诺 |
| 按需直接使用 | [库详情](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L212-L214)、[路径和正整数配置解析](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L51-L68)、[线程 Session 获取与关闭](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L134-L149) | 详情仅在目录字段不足时按需取。同步 requests 方案可沿用 Session 管理。若改成异步 HTTP，线程代码省去 |
| 需裁剪后移植 | [ContextVar、延迟初始化和锁](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L131-L214)、[请求结束清理](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L429-L442)、[HTTP 启动](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L1126-L1154) | 删除静态 Key 分支、`tenant_id`、`use_tenant` 和多模式分支。保留请求独立、缺失拒绝、结束释放。仅绑定固定上游 |
| 优先迁移用例 | [鉴权与隔离测试](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/tests/test_auth_module.py#L85-L205)、[SDK 上下文测试](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/tests/test_request_scoped_auth.py#L62-L149)、[文本请求体测试](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/test_create_knowledge_from_text.py#L17-L48) | 保留错误 Key 不回显、并发无串用、释放、限流、线程传播和手工写入字段断言。按新模块调整导入、夹具及认证头 |
| 需重新设计 | [认证策略与只读开关](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L224-L442)、[工具注册](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L602-L1088) | 不整体导入旧服务。请求上下文与选库策略分开，显式注册工具。源文件模块级即创建服务、全局客户端代理并注册工具 |

移植代码或测试时按仓库 [MIT LICENSE](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/LICENSE) 保留原版权和许可文本，另记录来源提交及本地变更。附件只含本次编写的验证脚本、结果与索引。

### 4.2　30 个原工具逐项归类

表中每个原工具只出现一次。第一阶段保留的是底层能力，所有对外入口由新服务注册。用于验证或后台运维的能力不向下游模型开放。

| 去向 | 数量 | 原工具 |
|---|---:|---|
| 复用内部请求构造 | 7 | `list_knowledge_bases`、`list_shared_knowledge_bases`、`list_knowledge`、`get_knowledge`、`list_chunks`、`create_knowledge_from_text`、`create_knowledge_from_url` |
| 仅可选内部辅助 | 1 | `get_knowledge_base` |
| 替换实现，保留业务目的 | 2 | `hybrid_search`、`create_knowledge_from_file` |
| 移除空间及库管理 | 4 | `create_tenant`、`list_tenants`、`create_knowledge_base`、`delete_knowledge_base` |
| 移除内容删除 | 2 | `delete_knowledge`、`delete_chunk` |
| 移除模型管理 | 3 | `create_model`、`list_models`、`get_model` |
| 移除会话及对话 | 6 | `create_session`、`get_session`、`list_sessions`、`delete_session`、`chat`、`agent_chat` |
| 移除智能体发现 | 2 | `list_agents`、`get_agent` |
| 移除 Wiki 专用工具 | 3 | `wiki_search`、`wiki_read_page`、`wiki_index_view` |

**还要剔除入口之外的行为。** 去掉平台 Key 兼容、空间发现提示、头和工具两条空间路由、共享密钥配静态上游 Key 的运行模式、面向服务端路径的上传契约、名称首命中选库。不将 stdio、旧 SSE、部署示例的宿主机目录和网络带入第一阶段生产服务。只读连接仍然需要，按可信连接政策和实际 Key 权限执行。原 [只读名单](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L28-L44) 多出空间、智能体与 Wiki 工具，同时移除了三种必要写入，不能用作产品目录。

原测试中 [平台 Key](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/tests/test_platform_api_key.py) 和 [多空间工具路由](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/tests/test_tool_tenant_routing.py) 两个文件共 17 个测试方法。保留隔离与失败清理场景，把“允许平台 Key”“29 个工具可选空间”等断言改为拒绝或字段不存在。上游 [30 工具数量测试](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/test_mcp_transports.py#L65-L90) 改成精确工具集合和参数检查，避免新增工具无意暴露。

## 5　逐项对照第一阶段验收

以下“冲突”表示已有明确行为与基线不一致。“部分支持”表示已有可用于验收的能力，还缺实现或实际环境证据。“未覆盖”表示缺少完整产品流程。测试里的 A1 为自有库，B1 为已共享库，B2 未共享。模拟返回和目标后端源码分别取证，未把任何一项标为生产通过。

| 编号 | 判断 | 已有证据 | 新服务还需验证 |
|---|---|---|---|
| T01 三端接入 | 冲突 | 初始化包含空间发现指令。30 个工具中 29 个含空间参数。模拟无 Key 401，错误 Key 403，平台 Key 探测冲突时目录仍可列 | 三端连接头、强制身份缺失、平台 Key 拒绝、只出现允许工具。不能只按名称隐藏参数 |
| T02 两把 Key 并发 | 部分支持 | 100 个交替请求的模拟返回标记全部匹配，且含前序失败后的再次调用 | 使用两组真实独有短语和文档 ID，覆盖持续并发、失败恢复、状态和附件隔离 |
| T03 自有、共享、合并 | 部分支持 | 自有空时按共享名可发起单库搜索。双目录方法可用 | 三种模式精确集合，自有空共享非空、B2 不可见、重复关系和一次多库检索 |
| T04 连接限制 | 未覆盖 | 现有工具接受单库或文档 ID，未统一执行可选连接限制 | 对允许 A1 的连接，即使 Key 还可读 B1，也应拒绝混合请求、B1 正文与状态 |
| T05 目录异常 | 部分支持 | 模拟共享超时返回工具错误，目录空和检索空均为各自工具的空数组 | 分开标明无可用库、无命中、访问被拒、目录不全。有效目标为空时搜索调用为零 |
| T06 同名与正文 | 冲突 | 同名时先取自有，按 ID 取分块能请求一页 | 同名可区分，同 ID 合并共享来源，PDF、DOCX、手工文档跨页读到标记，显式标记截断 |
| T07 撤销共享 | 部分支持 | 模拟上游拒绝分块时没有返回正文。未观察到网关按连接范围复核父库 | 在真实共享撤销后使用旧 ID、旧续页和状态重查。不可将历史成功当授权 |
| T08 禁止误写 | 冲突 | `write_shared`、`write_file_shared`、`write_url_shared` 每项记录 1 次 POST，模拟服务各返回 403 | 所有共享目标写请求数为 0。只读、无默认多库、默认失效和类型不符均不误写 |
| T09 三类入库 | 部分支持 | 有三条提交路径。模拟自有文本获得文档 ID 和 processing，文件入口使用服务端路径 | 三端逐类留存提交、状态、唯一短语召回、读回和目标库证据，验证其他库无新增 |
| T10 异常与撤权 | 部分支持 | 模拟提交超时仅发一次，但只得到通用工具错误。解析失败为原始字段。模拟撤 Key 后上游拒读 | 超时返回结果待确认与关联 ID，禁止自动重放。解析失败与提交拒绝分开，撤权后无新内容 |

## 6　为什么建议独立开发

| 在相同交付标准下比较 | 长期 Fork Dispatch | 独立服务，选择性复用 |
|---|---|---|
| 第一次跑通现有工具 | 最快，已有启动、单库检索和读写入口 | 需要建立入口、依赖、部署和测试。可迁入隔离与 REST 代码 |
| 八工具业务规则 | 重新定义工具，增加范围、目标选择、文档核验、回执、附件适配 | 需要同一批业务代码。已有 REST 方法减少机械工作 |
| 必须额外处理的历史行为 | 清除或隔离旧注册、启动提示、两条空间路由、静态模式及相关断言。若另建入口，旧主服务剩余利用价值降低 | 仅注册产品工具。需要自行跟踪 WeKnora REST 与 SDK 变更，维护移植代码来源 |
| 安全与回归 | 既要证明新工具正确，又要防旧入口、旧配置或上游合并重新开放不需要的能力 | 用工具清单、字段、上游调用次数和结果做单套验收，仍需真实服务测试 |
| 第二阶段衔接 | 需把当前按 Key 和目标空间路由改成受信连接策略 | 从第一天分离获取连接策略与执行工具，阶段二替换配置来源 |
| 适用前提 | 明确要兼容原 30 工具、平台 Key 或已有大量依赖旧工具的客户端时再评估 | 适合现有边界，即按空间 Key 固定连接、按知识库收窄、共享只读、自有新增 |

**即使 Fork 后只新增一个独立入口**，仍要处理原服务模块在导入时建立全局状态、共享的认证假设和原测试要求。抽出有用代码后，两条路径要写的产品逻辑已很接近。当前没有要求兼容原客户端，保留整仓同步义务的收益有限。完全重写也会丢掉已经通过并发验证的实现与用例。建议新仓按需迁入，并记录来源提交，后续按接口变化选择性同步。

### 最小实现边界

建议单进程、固定 WeKnora 地址、一个 Streamable HTTP 入口。下图各部分属于同一服务的代码职责，无需拆成独立部署组件。

```mermaid
flowchart TD
  A["三端连接"] --> B["请求身份与连接限制"]
  B --> C["八个产品工具"]
  C --> D["目录与检索"]
  C --> E["正文与状态"]
  C --> F["文本、附件和网页"]
  D --> G["计算可读库"]
  E --> H["查元数据并核验父库"]
  H --> G
  F --> I["确认唯一自有目标"]
  G --> J["WeKnora REST 适配"]
  I --> J
  J --> K["结构化结果与错误"]
```

- **连接**负责固定实例、当前请求的 Key、可信外部身份和可选库限制。仅在确实有受信绑定时执行连接级差异策略。
- **范围与目标**集中处理发现、交集、父库校验和写入决策。读写工具不得各自复制一份判断。已授权目标在本次操作内使用。
- **WeKnora 客户端**处理所有 REST 调用，包含目录、元数据预读和最终操作。无状态入口不额外维护聊天会话，不引入第二套知识索引。
- **工具与结果**只负责输入、编排及结构化输出。提交未知时引导核对目标库、标题和业务标记，未经确认不重试。

### 建议开发次序与判断点

| 阶段 | 首要交付 | 后续工作的判断依据 |
|---|---|---|
| 1.1 连接 | 移植请求隔离和测试，搭一个明确注册工具的入口 | 两把 Key 错误后不串用。无 Key、平台 Key、空间参数和身份条件不满足均不可取数 |
| 1.2 发现与检索 | 先跑“只有共享 B1”，再跑 A1、B1 同名和合并检索 | 若上游未给出 B1，先核实目标版本、Key 限制与共享关系。不要借用其他空间 Key 补查 |
| 1.3 正文 | 列文档、读详情和分块、续页、查状态共用父库检查 | 限 A1 的连接及撤销共享后的旧 ID 都拿不到 B1 |
| 1.4 新增 | 先文本写 A1、查状态、召回并读回，再补受控附件与网页 | 三类写 B1 的模拟 POST 均为零。提交超时后不自动重复，真实上游可核对文档 ID |
| 1.5 三端验收 | Octop、Hermes、Dify 各自运行适用的 T01–T10 场景 | 分别记录连接头、附件方式、翻页和错误展示。未完成的客户端能力逐项列明 |

**第二阶段只预留配置来源。** 第一阶段使用部署侧受信设置。第二阶段再管理实例、凭证引用、可选库、默认写入库和连接发布状态。第二阶段不会自动引入 WeKnora 的租户、模型或聊天管理工具。

## 7　复核材料

配套 `Dispatch-Phase1-Verification-v1.0.zip` 包含核对过的源文件哈希、环境版本、原测试输出、合成数据脚本、实测工具目录与模拟请求轨迹及结果断言。按压缩包内 README 复跑。脚本中的 `check=true` 代表验证器探测，业务请求另计。验证脚本断言的是本提交观察到的行为，其中包含产品不允许的行为，不能直接作为新服务的通过标准。

**决策可在当前证据下作出。** 生产上线结论仍需 T01–T10 实测。最影响排期的未决项是三端受控附件如何交接，以及目标环境是否能用预期空间 Key 发现、检索、阅读并撤销共享库。两条开发路线都须完成这两项验证。
