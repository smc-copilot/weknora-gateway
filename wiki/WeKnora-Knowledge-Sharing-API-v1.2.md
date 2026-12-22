# WeKnora 个人库与组织共享库接入指南

**知识库产品线 · v1.2 · 2026-12-22**　适用于 [smc-copilot/WeKnora 0.9.1](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，提交 `1ac70d7ee04e`。以下以工作空间 API Key 和原生 REST 为主。源码核对、示例离线测试、部署实测分开记录。没有使用生产凭证或调用部署实例。

## 一把空间 Key 能查哪些库

**可以用同一把 Key 查询个人空间及其他空间经组织直接共享过来的库。** 适用条件是调用方工作空间有相应授权，Key 包含 `retrieve`，签发时没有附加库 ID 白名单。全权 Key 无需参与这个流程。现有只允许部分个人库的 Key 无法在保留这组限制的同时直接加上外部共享库。

假设员工 A 的个人工作空间为 T1，自有文档库 P 和 Q。部门空间 T2 将库 S 直接分享到组织 O，T1 和 T2 都是 O 的有效成员。G 仅随智能体共享，X 从未分享。下文的字母都是示例标识。

| 签发给 T1 的空间 Key | 本空间目录 | 外部直接共享目录 | `POST /knowledge-search` 的目标 [P,S] |
|---|---|---|---|
| `retrieve`，白名单 `[]` | P、Q | S | 可同时提交，实际命中受索引、模型、授权、排序影响 |
| `retrieve`，白名单 `[P]` | P | S 被过滤 | 在请求校验阶段整次拒绝，不能依靠自动保留 P |
| `retrieve`，白名单 `[P,S]` | 无法按标准接口签发 | 同左 | 外部库的所有权仍在 T2 |
| 只有 `manage_spaces`，白名单 `[]` | 无普通列库能力 | 可列直接共享 | 缺少 retrieve，检索路由拒绝 |
| `full_access=true` | 权限过宽 | 仍取决于共享关系 | 服务层清空库限制及能力列表，不适合作为检索凭证 |

### 两处同名字段，两个不同阶段

| 位置 | `knowledge_base_ids` 的语义 | 空数组的含义 |
|---|---|---|
| Owner 创建或更新空间 Key | 持久的资源范围上限。非空时逐项校验库归属 | 取消这层库 ID 限制。调用主体的工作空间和资源授权继续生效 |
| 下游调用无会话检索 | 单次检索的目标集合。可填 P 和 S | 没有其他目标时返回 400。仅有 query 不会自动遍历所有库 |
| 下游产品自己的业务授权 | 由业务系统决定允许哪些库和操作 | **建议空集合拒绝**，不能直接把空集合写回上游作为“拒绝全部” |

**权限判断顺序**　先校验凭证、路由能力和 Key 的库范围，再按原始调用方判断库归属、直接分享或已有的精确授权。公共业务路径建议只处理本空间库及直接共享库。普通 Key 的 Viewer 上下文会限制跨空间分享权限，不能凭分享记录中的 editor 字样决定可写。

## 1　管理端一次性准备

1. 确认用户与 T1 的绑定。这里的“个人”指员工独立工作空间。多人共享一个工作空间时，空间 Key 表达的是整个空间的权限，默认列库可能含他人创建的库。`creator=mine` 依据请求中的用户上下文过滤，不足以证明员工身份或实现隔离。
2. 确认 T1 已加入组织 O，T2 仍是成员，T2 已把 S 直接分享到 O，且有效权限至少 viewer。组织成员单位是工作空间。仅共享一个引用 S 的智能体时，按第 5 节处理。
3. 已有 Key 时先核对签发记录或由 T1 的实际 Owner 用 JWT 调 `GET /api/v1/tenants/:id/api-keys`。按 Key ID 检查 scope_type、full_access、capabilities、knowledge_base_ids、expires_at。列表可能含明文，禁止转发原响应或写入日志。仅拿着业务 Key 不能调用 Key 管理接口。`GET /api/v1/auth/me` 可辅助核对 `data.tenant.id`，其 capabilities 并非当前 Key 的能力清单。
4. 如业务授权确实允许检索 T1 全部自有库和有效直接共享库，可由 T1 实际 Owner 的 JWT 使用下列请求创建一把独立的检索 Key。保留已经在用的受限 Key，不自动放宽原配置。若只允许指定库，先阅读第 4 节。

```http
POST /api/v1/tenants/<T1>/api-keys HTTP/1.1
Authorization: Bearer <OWNER_JWT>
X-Tenant-ID: <T1>
Content-Type: application/json

{"name":"workspace-search","full_access":false,"capabilities":["retrieve"],"knowledge_base_ids":[]}
```

路径和请求头中的 T1 使用同一个工作空间数字 ID。创建成功返回 201，取 `data.token` 存入服务端密钥存储，另存 `data.id` 用于核对。若有到期策略，按策略显式传 `expires_at_unix`。更新用 `PUT /api/v1/tenants/:id/api-keys/:key_id`，覆盖配置而不轮换 token，漏传原有白名单或到期时间会改变授权。签发和配置不进入每次检索请求。

**白名单为何失败**　[创建与更新校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L654-L738) 调用 [归属检查](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L777-L841)。非空白名单遇到已查到但 `kb.TenantID != tenantID` 的库，返回 `knowledge_base_ids contains a knowledge base outside this workspace`。查不到或查询出错进入 `unknown knowledge base`。校验没有将组织共享作为归属例外。[仓库查询](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledgebase.go#L31-L42) 与 [项目自带的归属测试源码](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant_api_key_validation_test.go#L39-L62) 可交叉核对。运行时 [空列表判断](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L322-L356) 和 [目标校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L392-L404) 是独立判断。

## 2　每次请求如何选择目标

以下均使用 `/api/v1` 前缀。服务端从已认证业务用户映射到实例、T1 和相应空间 Key。若已有网关，外部业务 Key 只发给网关，网关内部才使用 WeKnora 空间 Key。普通租户主体模式只传 `X-API-Key: <T1_SPACE_KEY>`。不混用 Bearer、平台 Key 或来源空间 Key。不要将 T2 或 O 写成 `X-Tenant-ID`。若携带此头，值只能等于 T1，跨空间值返回 403。

配置为强制外部用户头或签名主体的实例仍需按配置补齐相应身份。外部主体不能扩大库的范围。[认证与工作空间匹配](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L411-L478) · [空间 Key 的用户及角色上下文](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L548-L650) · [原始调用人写入](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth_context.go#L53-L91) · [脱离请求时保留 Key 范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/context_clone.go#L24-L51)。

| 步骤 | 方法与相对路径 | 输出及用途 |
|---|---|---|
| ① 自有库 | GET `/knowledge-bases` | `data[].id`，默认是 T1 中允许访问的库。可与②并行 |
| ② 所有直接共享库 | GET `/shared-knowledge-bases` | `data[].knowledge_base.id`。保留 share_id、organization_id、source_tenant_id、permission。排除 T1 自己分享出去的行 |
| ③ 可选，指定组织 | GET `/organizations/:id/shared-knowledge-bases` | :id 为 O。区分 is_mine、source_from_agent、share_id。普通 retrieve 已能查已知组织 |
| ④ 标题和文件名搜索 | GET `/knowledge/search?keyword=验收&offset=0&limit=20` | `data[].id` 是文档 ID，另读 knowledge_base_id、has_more、total。按需使用 |
| ⑤ 正文检索 | POST `/knowledge-search` | 显式传目标库 ID 数组，返回片段和检索元数据。无须先创建会话 |
| ⑥ 读取命中文档 | GET `/knowledge/:id`，再 GET `/chunks/:knowledge_id?page=1&page_size=100&chunk_type=text` | 两个参数都用命中的 knowledge_id。校验归属后分页读解析文本 |

### 构造候选集合

- 检索所有可用的自有与直接共享库时，取①与②的并集。主键为实例和 KB ID，保留来源关系。②按库去重，保留权限较高的分享行，无法用这一行还原库所在的全部组织。
- 检索个人库加指定组织 O 的直接外部共享时，取①，加上②与③外部直接分享行的 **库 ID 交集**。③要求 `is_mine=false`、`share_id` 非空、没有 `source_from_agent`。不要先按②的 organization_id 等于 O 过滤，可能漏掉多组织共享的同一座库。若只搜组织，就不要再并入个人库全集。
- 再与服务端业务授权和用户选择取交集。用户显式指定的库若有一项不在允许集合，建议整次拒绝并提示刷新。目录失败、结果为空、无权限、检索零命中需要分开表示。不要用空目标触发更大范围的搜索。
- 列组织 `GET /organizations` 需要 `manage_spaces`，返回 `data.organizations[].id`。已有组织 ID 或只需全部直接共享时，可省去该调用。仅有 retrieve 的 Key 不能据此枚举所有组织。管理端可提供已授权组织目录，普通下游无需增加管理能力。

依据 [自有目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L620-L726)、[全局共享列表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1353-L1384)、[去重](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/kbshare.go#L285-L359)、[组织视图](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1726-L1765)、[组织路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L101-L231)。

## 3　文档查询、联合检索和正文读取

### 按文件名或标题找文档

没有指定 agent_id 且 Key 未设库白名单时，`GET /knowledge/search` 默认汇总当前空间和直接共享的 **文档型库**。服务层对共享查询还要求调用上下文有 UserID，正常空间 Key 认证会设置代表用户或合成用户。数据库按工作空间与库的组合过滤，匹配文件名和标题。支持 keyword 或 query，翻页读 has_more。空关键词只用于显式的 `recent=true` 浏览。

有白名单时会走另一分支，用当前 T1 和白名单 ID 构造范围。若下游只允许 P、S，不能假设给这个全局接口加 knowledge_base_ids 会缩小范围。应按目标分别调用 `GET /knowledge-bases/:id/knowledge?keyword=验收&page=1&page_size=20` 并合并，防止额外暴露标题、总数及其他元数据。

[全局文档检索入口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2942-L3079) · [受限 Key 构造范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L3688-L3702) · [默认范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge.go#L1188-L1235) · [标题匹配](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge.go#L1120-L1159)。

### 按内容联合召回

```http
POST /api/v1/knowledge-search HTTP/1.1
X-API-Key: <T1_SPACE_KEY>
Content-Type: application/json

{"query":"项目验收需要哪些证明材料？","knowledge_base_ids":["<P_ID>","<S_ID>"],"match_count":8}
```

传库 ID，勿传 share_id、organization_id 或 tenant_id。处理器兼容单数 knowledge_base_id 并将其合入数组，下游只组装一种形式。非空白名单 Key 传入任何越界库会整次拒绝，传入非空 knowledge_ids 也会被拒绝。后者指无会话检索的请求体字段，和已获授权的文档详情路径参数不同。

1. 处理器校验目标与能力。[请求入口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L938-L1054)。
2. [构建目标](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L445-L512) 分别识别 P 的 T1 和 S 的 T2，对查到但没有读取授权的库可能跳过。没有目标时可返回空结果。[库读取判定](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/context.go#L69-L94) 会检查 Key 范围、同空间、精确授权与组织分享。
3. [检索流水线](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/search.go#L419-L640) 按向量模型分组，组内可合并检索，服务层[再次核对各库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search.go#L233-L267)。单独诊断时用 `POST /knowledge-bases/:id/hybrid-search`，正文为 `{"query_text":"项目验收","match_count":5}`。其多库参数有模型一致性检查。建议跨库统一使用前述 knowledge-search。
4. 结果经合并、重排和总量筛选。`match_count` 作用于整体，显式 rerank.top_k 可覆盖它。[数量设置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L952-L975) · [组间部分失败](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/search.go#L123-L136)。一组有命中时，其他组出错仍可能返回结果。`meta.rerank` 不能证明每个目标库都成功检索。

**需要两个来源都被检查时**，用完全相同的 `POST /knowledge-search`，分别传 `[P]` 和 `[S]`，各自记录状态、耗时、命中数量和库来源。需要逐库证明时每个库单发。联合调用更适合取得总体相关结果，分开调用便于诊断和按来源保留名额。单库请求返回空也不能独立证明授权成立。用已知存在、已解析的标记文档做对照。

### 从命中追溯到正文

| 结果字段 | 含义 | 后续操作 |
|---|---|---|
| `data[].id` | 检索片段 ID | 需要单块时 GET `/chunks/by-id/:id` |
| `data[].knowledge_id` | 文档 ID | GET `/knowledge/:id`，核对 `data.knowledge_base_id` |
| `data[].knowledge_base_id` | 所属库 ID，可省略 | 缺失时按文档详情回查，无法证明归属则不返回该命中 |
| content、score、chunk_index、knowledge_title | 片段文本、得分、顺序、标题 | 保留引用关联，不用标题反推库 |
| `data[].knowledge_base.id` | 仅出现在共享库列表的嵌套对象 | 作为检索目标，不要混用三种 ID |

普通文档按文档 ID 调 chunks。默认文本，默认每页 10，最大 100。按 page、page_size、total 翻页，检查每页 knowledge_base_id、knowledge_id 及分块 ID。按 chunk_index 和 id 保序，注意相邻分块可能有重叠。解析文本与原文件版式有差别。预览用 `GET /knowledge/:id/preview`。下载原件与批量下载额外挂库写权限，Viewer 的共享读取可能被拒。不要把下载作为正文读取的兜底。

[结果结构](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/search.go#L158-L240) · [文档详情](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L692-L724) · [分块分页](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L106-L160) · [排序与状态过滤](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/chunk.go#L244-L353) · [预览与下载守卫](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L144-L151)。


## 4　现有白名单怎样处理

以下是集成建议，需以已批准的业务范围为准。不要为了让检索通过而直接清空生产白名单。

| 业务要求 | 可行做法 | 必须接受的边界 |
|---|---|---|
| T1 全部自有库及全部有效直接共享库可检索 | 使用仅含 retrieve、无库 ID 限制的空间 Key，运行时显式指定目标 | 新建自有库和今后新获分享也可能可见。若授权是固定集合，应另外收窄 |
| T1 已有仅 P 的 Key，仍要求上游限制为 P | 保留现有配置，只检索 P | S 无法加入当前 Key。拆成两次请求、增加 manage_spaces 都无法解决 |
| 业务只允许 P 和 S，允许受信服务持有更宽的读权限 | 经批准后由服务端单独保管无库限制的 retrieve Key。对每次请求重新求交集，强制校验所有读路径，外部只持业务凭证 | WeKnora 仍允许该上游 Key 查看 Q。下游若直接拿到此 Key，可绕过业务过滤。两个这样的 Key 也不能形成原生 S 专用权限 |
| 业务只允许 P 和 S，且必须在 WeKnora 凭证层强制 | 保持原限制，暂不向下游开放 S。需单独评估原生扩展，或调整资源归属和授权模型 | 当前标准空间 Key 接口不能同时满足。只移除签发检查不足以解决运行时文档搜索范围和撤权 |
| 个人库有写入需求，共享库只读 | 建议独立的 ingest 凭证仅列获准的本空间写库。检索仍按上面选择 | 不给无库限制的业务检索 Key 顺带开放写入。此为建议，非检索所需 |

### 受信服务端需要覆盖的范围

- 业务用户、实例、绑定工作空间、上游 Key 标识、组织与资源授权从可信绑定取得。访问路径和参数按用途构造，不通传客户端给出的 tenant、agent、文档 ID 或额外过滤条件。即使只有 retrieve，也不要开放任意 REST 透传，部分路由还允许个人置顶等操作。
- 目录、总数、文档列表、片段、预览、引用原文、图片、附件及缓存同样需要范围检查。限制文档搜索时按库查询，避免先取全局敏感内容再返回其中一部分。对于外部直接提供的文档或片段 ID，先检查与获准 KB 的映射，再核对实际返回。
- 缓存按实例、主体、工作空间、Key 及授权版本隔离。分享撤销、来源空间退组、用户解绑或 Key 轮换后失效。旧 ID 只能用作定位线索，每次读取仍要复核有效授权。上游错误不能回退到管理员、其他工作空间或缓存正文。
- 若项目要求上游 Key 本身具有严格的 P、S 限制，外部过滤不等价。该场景应记录为未满足，并保持拒绝。

## 5　组织共享、智能体来源与分享管理

| 来源 | 关键表现 | 本指南处理 |
|---|---|---|
| 直接共享 S | `/shared-knowledge-bases` 返回其他工作空间的共享库。同一库跨组织去重 | 纳入普通合并检索候选。记录组织与来源，保持 T1 的 Key |
| 本方分享到 O 的 P | O 的视图中 is_mine=true | 归入自有库去重 |
| 仅由共享智能体带入的 G | O 视图可带 source_from_agent，share_id 为空，权限为 viewer | 普通直接共享流程排除。按库守卫可通过智能体授权分支读取，裸多库请求不会从该列表自动继承智能体授权 |
| 组织内的分享记录 | GET `/organizations/:id/shares` 返回 `data.shares[]`，要求 manage_spaces | 用于管理，不是检索前置条件 |
| 源库的分享配置 | GET、POST `/knowledge-bases/:id/shares`，PUT、DELETE `/knowledge-bases/:id/shares/:share_id` | 对机器凭证只允许空间全权 Key。普通查询不使用这些路径 |

直接共享按每条有效关系计算授权，受分享等级、接收空间在组织中的等级、调用者工作空间角色上限共同制约。多条有效关系可以保留最高权限。受限空间 Key 的角色上下文为 Viewer，路由能力和共享授权是两个条件。读取共享对象时按原始调用方认证，服务端为特定库切换执行空间，不授权访问 T2 的其他库。

[分享有效性](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/kbshare.go#L475-L516) · [来源空间成员约束](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/kbshare.go#L106-L180) · [智能体合并](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1595-L1765) · [带来源的按库授权](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/knowledgebase.go#L95-L155) · [普通多库读取检查](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_access.go#L12-L20)。

## 6　排障与联调

| 现象 | 优先核实 |
|---|---|
| 401 | Key 是否有效、已撤销或到期，是否要求可信外部主体头。不要发送实际密钥排障 |
| 403，workspace API key cannot switch workspaces | 下游是否把来源空间写进了 X-Tenant-ID。保持 T1 |
| 403，API key scope does not allow this operation | 核对实际方法、路径与 capability。特别检查是否错误地把列组织或列分享配置作为必经步骤 |
| 共享列表 200 但空 | 先核对 Key 白名单、T1 的组织成员资格、T2 的有效直接分享、是否仅智能体共享。不要由空列表直接断定故障 |
| 检索提示 scope 不允许库或 knowledge_ids | 核对请求中合并后的所有库目标和文档目标，核对签发范围。名单外目标不能靠分批调用规避 |
| 详情 403、404 或 503 | 复查库与文档归属、当前分享和精确授权。无权可能以 404 表示。503 可代表服务端暂时无法完成授权检查 |
| 目录能见，检索空或只有个人结果 | 核对两库的文档类型、解析状态、索引、检索词、模型和阈值。分别做单库标记词查询，再对照联合查询及服务端部分失败日志 |
| 能预览不能下载 | 核对原件下载的 KBAccessWrite 守卫，保留只读边界 |

### 推荐的最小验收集

以预置合成样本验证。准备 P、S 各一份含相同检索词和不同唯一标记的文档，再准备一个未共享的 X。验收报告只记录脱敏的主体标识、库标识、目标集合、命中归属、状态、追踪号、时间及版本。真实环境未执行下列用例。

| 编号 | 操作 | 判据 |
|---|---|---|
| A01 | 无 ID 限制的 retrieve Key 读取两张目录 | 能确认 P、S，不能披露 X |
| A02 | 同一 Key 搜标题，再分别用正文标记词单搜 P、S | 两个已索引样本各有可追溯的命中。标题搜索与内容检索分别判定 |
| A03 | 相同主题混搜 P、S | 请求含两库，所有返回均能验证归属。若本次验收要求双侧命中，记录两侧实际证据，缺一侧则该项未通过 |
| A04 | 读取 S 命中的文档详情及所有文本分块 | 每页 KB 和文档 ID 一致，核对唯一标记、页数和 total |
| A05 | 已限定 [P] 的 Key 重复查目录、提交 [P,S] | 不披露 S，混合目标应被拒绝。不能自动改用更宽凭证 |
| A06 | 仅共享智能体带入 G，组织视图可见 | 常规候选集合不含 G。单独记录智能体路径的实际授权结果 |
| A07 | 测试环境由授权管理员撤销 S 的最后一条有效分享，确保无其他授权 | 刷新后目录、直读、正文、搜索与缓存均不再返回 S 内容 |
| A08 | 核查只允许 P、S 的下游遇到自有 Q | 即使上游 Key 看得到 Q，下游也不能通过目录、总数、详情、片段或缓存获得 Q |

### 随包示例

`examples/read_only.py` 用 Python 3.9+ 标准库，适用于默认租户主体模式。配置可信服务端环境变量 `WEKNORA_API_ROOT`（含 `/api/v1`，HTTPS 或回环地址）和 `WEKNORA_SPACE_KEY`。脚本拒绝重定向，不接收平台 Key 或 JWT 专用参数。凭证类型由操作者在签发记录确认。该 CLI 仅供获授权人员自测，业务系统必须在服务端另外校验业务身份和选择范围。

```bash
python3 examples/read_only.py
python3 examples/read_only.py --kb P_ID --kb S_ID --query "项目验收"
python3 examples/read_only.py --kb P_ID --kb S_ID --query "项目验收" --separate --read-first
python3 examples/read_only.py --org O_ID --kb P_ID --kb S_ID --query "项目验收"
```

替换示例 ID。第一条仅列可见库 ID。第二条联合查询。第三条逐库检索并对各自首条命中的文档分页读取文本，默认仅输出计数与库 ID。第四条将外部直接共享部分限制到 O。仅在授权终端追加 `--show-content` 才打印内容。样例不承担生产网关的用户认证、缓存或策略管理。

`python3 examples/test_read_only.py` 只跑模拟响应，`python3 verify.py` 离线核对源文件及清单。两者都不能替代真实环境联调。

## 附录　路由、管理接口及凭证查询

以下保留原有 147 条详细路由和分享管理说明。完整合并矩阵有 200 条常用路由，覆盖范围与 v1.1 相同。v1.2 增补调用语义，未宣称覆盖 WeKnora 所有模块。JSON 中的 `project_only_rules` 是本项目要求。



| 范围 | 声明数 | v1.0 已收录 | 相对 v1.0 新增 |
|---|---:|---:|---:|
| [routes_knowledge.go](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go) 全文件 | 105 | 6 | 99 |
| [routes_agent.go 的 RegisterOrganizationRoutes](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L102-L231) 全函数 | 35 | 0 | 35 |
| 关联接口，图谱 1、检索与问答 3、按库初始化与配置 3 | 7 | 3 | 4 |
| 按 HTTP 方法和完整路径统计 | 147 | 9 | 138 |

### A　三类凭证与资源判定

| 凭证 | 请求头 | 如何读后面的清单 |
|---|---|---|
| 用户 JWT，含管理员登录令牌 | `Authorization: Bearer <token>` | 看 JWT 守卫、工作空间角色、创建者、组织关系和库授权。Admin 指工作空间角色，不能直接推导组织管理权 |
| 空间 API Key | `X-API-Key: <key>` | 绑定工作空间，不切换来源空间。受限 Key 需命中列出的任一能力。空间全权 Key 可通过已为 Key 开放的路由，仍有资源检查 |
| 平台 API Key | `X-API-Key: <key>` 加 `X-Tenant-ID: <调用方工作空间数字ID>` | 本批路由要求选工作空间。仅显式能力可用，无 full_access，不能调用“仅空间全权”项 |

每次请求只选一种身份。JWT 的角色守卫是否强制还与实例 RBAC 配置有关。API Key 按声明的策略放行，缺失策略默认拒绝。下表的 KB 读要求 viewer，KB 写要求 editor。没有显式 KB 守卫的行仍可能在处理器和服务中校验。库活动记录只对符合条件的 JWT 开放。

### B　维护分享关系

| 方法与相对路径 | 输入和限制 |
|---|---|
| POST `/knowledge-bases/:id/shares` | `{"organization_id":"<org_id>","permission":"viewer"}`。库属于调用方工作空间，工作空间须为该组织 editor 或 admin。成功返回 data.id。重复分享可能更新原权限 |
| GET `/knowledge-bases/:id/shares` | 列表仅库归属工作空间可用。JWT 声明 Viewer+。机器凭证仍需空间全权 |
| PUT `/knowledge-bases/:id/shares/:share_id` | `{"permission":"viewer"}`。检查分享记录和路径库是否匹配，并执行管理权限检查 |
| DELETE `/knowledge-bases/:id/shares/:share_id` | 撤销对应关系。若同库仍经其他组织或智能体可见，应按其余有效授权判断 |
| POST、GET `/agents/:id/shares` 及 DELETE `/agents/:id/shares/:share_id` | 管理智能体分享。本注册函数未声明 PUT 修改智能体分享权限 |

上表七条对机器调用均只开放空间全权 Key。JWT 写库分享使用 OwnedKBOrAdmin，智能体分享三条使用 OwnedAgentOrAdmin。服务层仍会检查归属和管理条件。组织的成员接口按 tenant_id 操作，search-users 是兼容别名，新接入使用 search-tenants。

证据见 [源路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L101-L231)、[分享管理服务](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/kbshare.go#L79-L276)、[路径匹配](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1166-L1258)、[组织成员定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/organization.go#L109-L126)。

### C　逐条路由索引

路径已带完整前缀。点击方法与路径查看注册行，点击用途查看处理函数。JWT 列省略角色的“及以上”。Owned 系列通常要求创建者达到 Contributor 或调用者达到 Admin，具体以对应守卫为准。Key 列斜线表示任选，列出能力时也接受空间全权 Key。“均拒绝”指两类 API Key。KB 列的横线表示路由未显式挂 KBAccess。部分模块在处理器为空时跳过注册，如 FAQ、图谱、标签和库活动。

#### 组织与共享（35）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`POST /api/v1/organizations`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L107) | [创建组织，name 必填](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L73) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L110) | [列当前工作空间加入的组织](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L158) | Viewer | — | manage_spaces |
| [`GET /api/v1/organizations/preview/:code`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L112) | [按邀请码预览](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L569) | Viewer | — | manage_spaces |
| [`POST /api/v1/organizations/join`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L114) | [凭 invite_code 加入](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L625) | Admin | — | manage_spaces |
| [`POST /api/v1/organizations/join-request`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L116) | [提交加入申请](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L666) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L118) | [搜索可发现组织，q、limit](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L738) | Viewer | — | manage_spaces |
| [`POST /api/v1/organizations/join-by-id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L120) | [按 organization_id 加入](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L772) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L122) | [组织详情](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L114) | Viewer | — | manage_spaces |
| [`PUT /api/v1/organizations/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L127) | [修改组织设置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L310) | Admin | — | manage_spaces |
| [`DELETE /api/v1/organizations/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L131) | [删除组织，另验组织所有者](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L353) | Admin | — | manage_spaces |
| [`POST /api/v1/organizations/:id/leave`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L133) | [退出组织](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L886) | Admin | — | manage_spaces |
| [`POST /api/v1/organizations/:id/request-upgrade`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L137) | [申请调整工作空间角色](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L828) | Admin | — | manage_spaces |
| [`POST /api/v1/organizations/:id/invite-code`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L141) | [生成邀请码](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L534) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/:id/search-tenants`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L146) | [按 q 精确查询待邀请工作空间](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1917) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/:id/search-users`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L150) | [旧别名，返回工作空间维度](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1976) | Admin | — | manage_spaces |
| [`POST /api/v1/organizations/:id/invite`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L152) | [邀请成员，优先 tenant_id 和 role](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1993) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/:id/members`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L154) | [列组织成员](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L381) | Viewer | — | manage_spaces |
| [`PUT /api/v1/organizations/:id/members/:tenant_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L159) | [按 tenant_id 调整成员角色](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L458) | Admin | — | manage_spaces |
| [`DELETE /api/v1/organizations/:id/members/:tenant_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L164) | [按 tenant_id 移除成员](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L499) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/:id/join-requests`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L168) | [申请列表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L932) | Admin | — | manage_spaces |
| [`PUT /api/v1/organizations/:id/join-requests/:request_id/review`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L170) | [审批申请，approved、role、message](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1002) | Admin | — | manage_spaces |
| [`GET /api/v1/organizations/:id/shares`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L172) | [组织内的库分享记录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1273) | Viewer | — | manage_spaces |
| [`GET /api/v1/organizations/:id/agent-shares`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L174) | [组织内的智能体分享记录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1506) | Viewer | — | manage_spaces |
| [`GET /api/v1/organizations/:id/shared-knowledge-bases`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L178) | [组织视图，包含本方和智能体带入的库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1726) | Viewer | — | retrieve / manage_spaces |
| [`GET /api/v1/organizations/:id/shared-agents`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L182) | [组织智能体视图](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1776) | Viewer | — | manage_spaces |
| [`POST /api/v1/knowledge-bases/:id/shares`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L194) | [将本方库分享到组织](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1063) | OwnedKBOrAdmin | — | 仅空间全权 |
| [`GET /api/v1/knowledge-bases/:id/shares`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L196) | [从库归属方列分享记录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1102) | Viewer | — | 仅空间全权 |
| [`PUT /api/v1/knowledge-bases/:id/shares/:share_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L198) | [修改指定分享的 permission](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1166) | OwnedKBOrAdmin | — | 仅空间全权 |
| [`DELETE /api/v1/knowledge-bases/:id/shares/:share_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L200) | [撤销指定分享](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1242) | OwnedKBOrAdmin | — | 仅空间全权 |
| [`POST /api/v1/agents/:id/shares`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L214) | [共享智能体](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1388) | OwnedAgentOrAdmin | — | 仅空间全权 |
| [`GET /api/v1/agents/:id/shares`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L215) | [从归属方列智能体分享](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1426) | OwnedAgentOrAdmin | — | 仅空间全权 |
| [`DELETE /api/v1/agents/:id/shares/:share_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L216) | [撤销智能体分享](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1477) | OwnedAgentOrAdmin | — | 仅空间全权 |
| [`GET /api/v1/shared-knowledge-bases`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L223) | [外部直接共享库，按库去重](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1353) | Viewer | — | retrieve / manage_spaces |
| [`GET /api/v1/shared-agents`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L226) | [列共享智能体](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1581) | Viewer | — | manage_spaces |
| [`POST /api/v1/shared-agents/disabled`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L230) | [工作空间级隐藏或恢复智能体，agent_id、disabled](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/organization.go#L1802) | Admin | — | manage_spaces |

#### 分块预览（1）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`POST /api/v1/chunker/preview`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L19) | [预览分块](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunker_debug.go#L124) | Viewer | — | retrieve / ingest |

#### 分块与问题（10）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/chunks/:knowledge_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L35) | [列出文档分块](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L106) | Viewer | 读 | retrieve |
| [`GET /api/v1/chunks/by-id/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L37) | [按分块 ID 读取](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L55) | Viewer | 读 | retrieve |
| [`GET /api/v1/chunks/:knowledge_id/:id/revisions`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L38) | [分块历史版本](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L282) | Viewer | 读 | retrieve |
| [`DELETE /api/v1/chunks/:knowledge_id/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L40) | [删除单块](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L410) | OwnedChunkKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/chunks/:knowledge_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L42) | [删除文档全部分块](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L444) | OwnedChunkKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/chunks/:knowledge_id/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L44) | [更新分块](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L223) | OwnedChunkKBOrAdmin | 写 | ingest |
| [`POST /api/v1/chunks/:knowledge_id/:id/revert`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L45) | [回退分块](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L317) | OwnedChunkKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/chunks/by-id/:id/questions`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L51) | [删除生成的问题](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L481) | OwnedChunkKBOrAdminFromChunkID | 写 | ingest |
| [`PUT /api/v1/chunks/by-id/:id/questions`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L52) | [写入生成的问题](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L363) | OwnedChunkKBOrAdminFromChunkID | 写 | ingest |
| [`POST /api/v1/chunks/by-id/:id/questions/regenerate`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L53) | [重新生成问题](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/chunk.go#L382) | OwnedChunkKBOrAdminFromChunkID | 写 | ingest |

#### 文档与图库（34）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`POST /api/v1/knowledge-bases/:id/knowledge/file`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L73) | [上传文件，multipart 字段 file](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L358) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/knowledge/url`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L74) | [导入 URL，JSON 字段 url](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L541) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/knowledge/manual`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L75) | [创建 Markdown，发布索引用 status=publish](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L631) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/knowledge/:knowledge_id/reparse`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L78) | [按库重解析文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2607) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/knowledge/batch-reparse`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L79) | [按库批量重解析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L3406) | OwnedKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledge-bases/:id/knowledge`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L80) | [分页列文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1126) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/:id/knowledge/batch-download`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L82) | [批量下载原件，要求库写权限](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge_download.go#L59) | Contributor | 写 | retrieve |
| [`GET /api/v1/knowledge-bases/:id/knowledge/folders`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L83) | [列文档目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1605) | Viewer | 读 | retrieve |
| [`PUT /api/v1/knowledge-bases/:id/knowledge/folders`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L84) | [重命名目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1736) | OwnedKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/knowledge-bases/:id/knowledge`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L87) | [清空库内容，保留库本身](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2029) | Admin | 写 | 仅空间全权 |
| [`GET /api/v1/knowledge-bases/:id/images`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L96) | [列图片](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1265) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/:id/images`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L100) | [按条件筛选图片](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1442) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledge-bases/:id/gallery-config`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L105) | [读取图库配置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1564) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/:id/rebuild-index`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L114) | [重建索引](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L3536) | OwnedKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledge/batch`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L134) | [批量读取文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2203) | Viewer | — | retrieve |
| [`GET /api/v1/knowledge/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L135) | [文档详情与解析状态](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L692) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledge/:id/stages`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L136) | [解析阶段](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L753) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledge/:id/spans`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L137) | [解析链路，复用 stages 处理器](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L753) | Viewer | 读 | retrieve |
| [`DELETE /api/v1/knowledge/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L138) | [删除文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1861) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledge/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L139) | [更新文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2426) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge/:id/regenerate-summary`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L140) | [重新生成摘要](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2481) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledge/manual/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L141) | [更新手工文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2540) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge/:id/reparse`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L142) | [按文档 ID 重解析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2607) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge/:id/cancel-parse`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L143) | [取消解析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2681) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledge/:id/download`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L150) | [下载原件，要求库写权限](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2103) | Contributor | 写 | retrieve |
| [`GET /api/v1/knowledge/:id/preview`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L151) | [预览文件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2153) | Viewer | 读 | retrieve |
| [`PUT /api/v1/knowledge/image/:id/:chunk_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L152) | [更新图片信息](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2872) | OwnedKnowledgeKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledge/search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L153) | [检索文档列表，keyword 或 query](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2942) | Viewer | — | retrieve |
| [`GET /api/v1/knowledge/move/progress/:task_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L154) | [移动进度](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L3319) | Viewer | — | retrieve |
| [`PUT /api/v1/knowledge/tags`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L160) | [批量改标签](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2791) | Contributor | — | ingest |
| [`POST /api/v1/knowledge/batch-reparse`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L161) | [跨文档批量重解析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L3406) | Contributor | — | ingest |
| [`POST /api/v1/knowledge/batch-delete`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L162) | [批量删除文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1935) | Contributor | — | ingest |
| [`POST /api/v1/knowledge/folder`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L163) | [移入目录](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L1657) | Contributor | — | ingest |
| [`POST /api/v1/knowledge/move`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L164) | [移动知识](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L3119) | Contributor | — | ingest |

#### FAQ（14）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/knowledge-bases/:id/faq/entries`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L187) | [列 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L85) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledge-bases/:id/faq/entries/export`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L188) | [导出 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L442) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledge-bases/:id/faq/entries/:entry_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L189) | [FAQ 详情](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L490) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/:id/faq/entries`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L190) | [批量写入 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L164) | OwnedKBOrAdmin | 写 | ingest |
| [`PATCH /api/v1/knowledge-bases/:id/faq/entries`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L191) | [批量局部更新 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq_batch_patch.go#L66) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/faq/entry`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L192) | [新建单条 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L212) | OwnedKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledge-bases/:id/faq/entries/:entry_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L193) | [更新 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L252) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/faq/entries/:entry_id/similar-questions`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L194) | [添加相似问法](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L599) | OwnedKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledge-bases/:id/faq/entries/fields`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L196) | [批量更新字段](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L328) | OwnedKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledge-bases/:id/faq/entries/tags`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L197) | [批量更新标签](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L295) | OwnedKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/knowledge-bases/:id/faq/entries`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L198) | [删除 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L363) | OwnedKBOrAdmin | 写 | ingest |
| [`POST /api/v1/knowledge-bases/:id/faq/search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L201) | [检索 FAQ](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L398) | Viewer | 读 | retrieve |
| [`PUT /api/v1/knowledge-bases/:id/faq/import/last-result/display`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L203) | [更新最后导入结果的显示状态](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L560) | OwnedKBOrAdmin | 写 | ingest |
| [`GET /api/v1/faq/import/progress/:task_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L211) | [FAQ 导入进度](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/faq.go#L525) | Viewer | — | retrieve / ingest |

#### 知识库（14）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`POST /api/v1/knowledge-bases`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L235) | [创建知识库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L476) | Contributor | — | manage_kbs |
| [`GET /api/v1/knowledge-bases`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L237) | [列当前工作空间的库，agent_id 另有分支](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L620) | Viewer | — | retrieve |
| [`GET /api/v1/knowledge-bases/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L239) | [库详情](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L583) | Viewer | 读 | retrieve |
| [`PUT /api/v1/knowledge-bases/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L248) | [更新库配置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L867) | OwnedKBOrAdmin | 写 | manage_kbs |
| [`PATCH /api/v1/knowledge-bases/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L249) | [局部更新库配置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1264) | OwnedKBOrAdmin | 写 | manage_kbs |
| [`POST /api/v1/knowledge-bases/:id/profile/generate`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L251) | [生成库画像](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1355) | OwnedKBOrAdmin | — | manage_kbs |
| [`DELETE /api/v1/knowledge-bases/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L253) | [删除知识库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1408) | OwnedKBOrAdmin | 写 | manage_kbs |
| [`PUT /api/v1/knowledge-bases/:id/pin`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L261) | [切换置顶](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L796) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/:id/hybrid-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L264) | [单库混合检索，JSON 用 query_text](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L373) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledge-bases/:id/hybrid-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L265) | [同一处理器仍绑定 JSON，建议用 POST](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L373) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/copy`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L271) | [复制知识库](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1482) | Contributor | — | manage_kbs |
| [`POST /api/v1/knowledge-bases/:id/duplicate`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L274) | [创建副本](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1638) | Contributor | 读 | manage_kbs |
| [`GET /api/v1/knowledge-bases/copy/progress/:task_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L278) | [复制进度](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1708) | Viewer | — | retrieve / manage_kbs |
| [`GET /api/v1/knowledge-bases/:id/move-targets`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L281) | [列移动目标](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1827) | Viewer | 读 | retrieve |

#### 图片处理（3）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/image-attrs/schema`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L295) | [图片属性定义](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1897) | Viewer | — | retrieve |
| [`GET /api/v1/image-pipelines`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L301) | [列图片处理流水线](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1919) | Viewer | — | retrieve |
| [`POST /api/v1/image-pipelines/validate`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L307) | [验证图片流水线](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledgebase.go#L1938) | Viewer | — | retrieve |

#### 库活动（1）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/knowledge-bases/:id/activity`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L318) | [库活动记录，仅 JWT](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/audit_log.go#L132) | OwnedKBOrAdmin | 读 | 均拒绝 |

#### 标签（4）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/knowledge-bases/:id/tags`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L341) | [列标签](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tag.go#L89) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledge-bases/:id/tags`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L342) | [创建标签](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tag.go#L138) | OwnedKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledge-bases/:id/tags/:tag_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L343) | [更新标签](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tag.go#L189) | OwnedKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/knowledge-bases/:id/tags/:tag_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L344) | [删除标签](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tag.go#L238) | OwnedKBOrAdmin | 写 | ingest |

#### Wiki（24）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/knowledgebase/:kb_id/wiki/pages`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L362) | [列 Wiki 页面](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L108) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledgebase/:kb_id/wiki/pages`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L363) | [创建页面](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L381) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledgebase/:kb_id/wiki/move-page`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L364) | [移动页面](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L318) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/pages/*slug`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L365) | [按多段 slug 读取页面](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L444) | Viewer | 读 | retrieve |
| [`PUT /api/v1/knowledgebase/:kb_id/wiki/pages/*slug`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L366) | [按 slug 更新页面](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L506) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/knowledgebase/:kb_id/wiki/pages/*slug`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L367) | [删除页面](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L778) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/revisions/*slug`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L371) | [查看修订](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L615) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledgebase/:kb_id/wiki/revert`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L372) | [恢复版本](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L726) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/folders`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L375) | [列 Wiki 文件夹](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L175) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledgebase/:kb_id/wiki/folders`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L376) | [新建文件夹](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L216) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`PUT /api/v1/knowledgebase/:kb_id/wiki/folders/:folder_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L377) | [更新文件夹](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L250) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`DELETE /api/v1/knowledgebase/:kb_id/wiki/folders/:folder_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L378) | [删除文件夹](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L286) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/index`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L381) | [Wiki 索引](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L824) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/documents`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L384) | [Wiki 文档列表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_recovery.go#L29) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledgebase/:kb_id/wiki/retry`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L385) | [重试文档](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_recovery.go#L74) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/graph`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L388) | [关系图](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L887) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/stats`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L389) | [统计](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L989) | Viewer | 读 | retrieve |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L392) | [库内 Wiki 检索](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1102) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledgebase/:kb_id/wiki/rebuild-links`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L393) | [重建链接](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1251) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/lint`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L394) | [质量检查](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1279) | Viewer | 读 | retrieve |
| [`POST /api/v1/knowledgebase/:kb_id/wiki/auto-fix`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L395) | [自动修复](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1304) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`GET /api/v1/knowledgebase/:kb_id/wiki/issues`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L398) | [列问题](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1020) | Viewer | 读 | retrieve |
| [`PUT /api/v1/knowledgebase/:kb_id/wiki/issues/:issue_id/status`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L399) | [更新问题状态](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1052) | OwnedWikiKBOrAdmin | 写 | ingest |
| [`POST /api/v1/wiki-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L404) | [跨库 Wiki 检索](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/wiki_page.go#L1159) | Viewer | — | retrieve |

#### 图谱（1）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`POST /api/v1/knowledge-bases/:id/graph-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_graph.go#L16) | [图谱检索](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/graph_search.go#L46) | Viewer | 读 | retrieve |

#### 检索与问答（3）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`POST /api/v1/knowledge-chat/:session_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L155) | [会话知识问答](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1164) | Viewer | — | chat |
| [`POST /api/v1/agent-chat/:session_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L161) | [智能体问答](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1194) | Viewer | — | chat |
| [`POST /api/v1/knowledge-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L167) | [无会话检索，JSON 用 query 和 knowledge_base_ids](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L938) | Viewer | — | retrieve |

#### 库初始化（3）

| 方法与路径 | 用途 | JWT | KB | Key |
|---|---|---|---|---|
| [`GET /api/v1/initialization/config/:kbId`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L106) | [读取库初始化配置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/initialization.go#L1568) | Viewer | 读 | retrieve |
| [`POST /api/v1/initialization/initialize/:kbId`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L111) | [执行库初始化](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/initialization.go#L645) | OwnedKBOrAdminFromKbIDParam | 写 | manage_kbs |
| [`PUT /api/v1/initialization/config/:kbId`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L113) | [更新库初始化配置](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/initialization.go#L256) | OwnedKBOrAdminFromKbIDParam | 写 | manage_kbs |

### D　随包文件

| 文件 | 用法 |
|---|---|
| WeKnora-API-Permission-Matrix-v1.2.json | 新接入直接读取 routes 数组，200 条。兼容 v1.0 的方法、路径及凭证字段 |
| routes-147.json 和 routes-147.csv | 本次详细清单。scope 可选 knowledge、organization_sharing 或 related。CSV 适合筛选 |
| delta-138.json | 从 v1.0 升级时可按 method 与 path 两列合并新增项。如需旧记录的增强字段，使用合并版 |
| src/ 和 source-manifest.json | 源码快照和原仓库链接、Git blob SHA-1、SHA-256 |
| verify.py | 解压后在本目录执行 `python3 verify.py` 复核快照、清单和路由行号，不连接 WeKnora |

路径采用 Gin 语法，:id 等须替换为实际标识，*slug 可匹配多段路径。接入时保留单数 knowledgebase 的 Wiki 路径。JSON 的 version 是产品版本，matrix_version 是清单版本。请按字段解析，避免依赖行序或从 HTTP 动词推断访问权限。
