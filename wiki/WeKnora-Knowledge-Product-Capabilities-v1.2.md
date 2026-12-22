# WeKnora 知识库产品特性与使用边界

资料库 v1.2 · 2026-12-22 · 本次沿用 0.9.1 相同提交。下方原稿的日期与版本号保留用于追溯。

**目录与搜索补充**　员工独立空间目录、组织直接共享目录和指定组织视图用途不同。默认文档搜索可匹配两侧标题或文件名，正文检索应显式提交获准的目标库。仅由共享智能体带入的内容单独处理。

Work Knowledge 产品研究 · v1.0 · 2026-12-18  
研究对象为 [smc-copilot/WeKnora 0.9.1](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，固定提交 `1ac70d7ee04e220bb1fd234caf847a00abfb7834`。本文从知识使用者、编辑者和维护者的任务出发。引用的产品说明和实现均来自该提交，未在实际部署环境运行。案例和验证方法为研究建议。

## 一　从一份制度文件可以得到什么

假设财务部发布《差旅报销办法》，员工既要查原文，又要迅速获得统一答复。四种不同需求可以使用同一份资料作为起点。

| 员工或维护者的任务 | 合适的产品能力 | 验收时看什么 |
|---|---|---|
| “哪一页写了提交期限？” | 文档入库、片段检索与引用定位 | 能否回到有效版本的具体位置 |
| “报销最晚哪天交？” | FAQ 的标准问、相似问、反例问和标准答案 | 该命中的不同说法都能命中，易混淆的问题不会误答 |
| “海外出差有哪些相关制度？” | Wiki 主题页、页面链接、来源引用 | 能否沿主题关系查看关联制度并追溯依据 |
| “今年各部门报销总额是多少？” | 表格资料召回后启用数据分析 | 参与计算的数据范围和结果能否用原表复核 |

**产品判断**　应先确定要保存的知识对象及其验收方式。原文件承载依据，FAQ 维护统一口径，Wiki 组织主题，表格分析负责计算。这些对象可以并存。没有证据表明修改任一对象会自动同步其余全部对象。

## 二　资料怎样成为可维护的知识

| 场景 | 已核对的能力 | 使用边界与证据 |
|---|---|---|
| 临时看一份附件 | 在会话中上传文件并围绕内容提问 | 普通会话附件不进入长期知识库列表和向量索引。跨会话复用应另行入库。[会话说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/18-chat-experience.md#L86) · [附件实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/temporary_document.go#L91) |
| 把一次问答沉淀为知识 | 回答工具栏可把问题、回答和参考来源带入 Markdown 编辑器，选择文档库，保存草稿或发布 | 草稿不进入检索，发布后开始索引。人工编辑与正式业务审批需要分别确认。[操作说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/18-chat-experience.md#L118) · [编辑器](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/components/manual-knowledge-editor.vue#L39) · [手工内容](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/knowledge.go#L2538) |
| 维护持续更新的资料 | 文件、网页、手写内容和外部数据源有不同入口。连接器支持资源选择、同步日志和游标 | 删除是否随源同步取决于连接器和配置。源系统撤权能否传播需要单测。[数据源说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/10-datasource.md#L44) · [同步实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/datasource_service.go#L702) |
| 整理资料 | 文件夹表示目录层级，标签用于分类和限定检索，自定义元数据可补充部门、密级、版本 | 自定义字段可进入回答上下文，但默认不会逐块写入向量文本。密级字段不能单独承担访问控制。[组织方式](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/02-knowledge-base.md#L94) · [索引输入](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_index_content.go#L12) · [回答上下文](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/into_chat_message.go#L322) |
| 批量调整存放位置 | 库内文件夹调整、跨库移动、复制知识库分别处理 | 跨库移动可选复用向量或重解析。复用至少要求相同存储，另有模型兼容检查。跨存储需重解析。[移动处理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_clone_move.go#L1500) · [模型校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_transfer.go#L188) |
| 判断处理进度 | 可读取文档处理阶段，区分解析状态、启用状态、摘要及其他增强任务 | 已启用仍可能处于处理中。单个增强子任务失败时，整篇文档仍可能完成。需按所依赖的功能分别核验。[阶段查询](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L136) · [状态赋值](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_process.go#L108) · [完成条件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/02-knowledge-base.md#L360) |

### 维护人员可以主动修正检索结果

**第一种情况，原文提取错了。** 例如 OCR 将“15 个工作日”识别成“75 个工作日”。可在文档详情中修订对应文本块，查看历史版本或回滚。服务端可检查预期版本以识别并发冲突。正文保存与索引更新还有不同状态，编辑后需重新检索验证。[分块修订](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chunk.go#L497) · [修订与回滚路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L38)

**第二种情况，原文正确但员工问法不同。** 可以围绕分块生成用于召回的问题，维护人员能改写、删除或重新生成。修订正文后还应核对旧问题是否过时。此处的问题服务于找到证据，标准问答由 FAQ 维护。[问题生成](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_question_generation.go#L53) · [问题操作](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L51) · [版本关系](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/02-knowledge-base.md#L477)

**第三种情况，知识加工方式要变。** 重新解析会从资料重建分块，重新向量化有读取已有分块的独立路径。修改库的切分参数后，老文档需重新解析才会使用新规则。原件、手工修订与外部引用在重解析后的保留情况应单独验证。[处理参数](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/02-knowledge-base.md#L38) · [重新向量化](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledge_reembed.go#L66) · [新旧片段切换](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/knowledge_publication.go#L510)

## 三　同一份内容可以怎样被使用

### 1. FAQ 维护高频标准答案

以“报销提交时限”和“财务付款到账时间”为例。二者都出现“报销”和“多久”，业务含义却不同。可以给前者添加相似问“出差回来几天内要交单”，再把“提交报销后多久能到账”列为反例问。

- 标准问可维护多个答案。启用 FAQ 优先且达到直接作答阈值时，产品提供标准答案直出能力。[产品说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/17-faq.md#L5)
- 当前反例过滤按规范化后的文本相等判断。增加一条反例不能保证挡住所有同义改写。[匹配函数](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_faq.go#L318)
- Excel / CSV 批量导入支持追加、替换和预校验。追加可能合并或更新已有条目，替换会移除旧条目。[导入说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/17-faq.md#L32)

### 2. Wiki、知识图谱与文档检索各有用途

| 方式 | 维护的对象 | 关键区别 |
|---|---|---|
| 文档检索 | 来源资料及片段 | 适合查询明确条款、页码和原句。[文档创建](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L70) |
| Wiki | 相互链接的 Markdown 页面 | 可自动生成，也可关闭自动生成、人工编辑。可看版本、回滚和检查孤立页、断链。直接写页不会创建源文档和文档分块。[Wiki 说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/14-wiki.md#L21) · [回滚](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/wiki_page.go#L495) · [质量检查](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/wiki_lint.go#L94) |
| Wiki 图谱 | 页面之间的链接 | 适合按主题浏览。[页面图谱](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L388) |
| 知识图谱 | 从内容中抽取的实体及其关系 | 另有图谱查询与问答中的实体检索。看到 Wiki 图谱不能证明实体关系抽取已经开启。[图谱入口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_graph.go#L16) · [实体检索](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/search_entity.go#L44) |

**对其他系统的影响**　若产品同时要求“资料可检索、页面可阅读、答案可追溯”，应分别验收源文档、Wiki 页面和来源链接。不能只凭 Wiki 页面创建成功就标记知识入库完成。

### 3. 图片和表格有独立的处理路径

- **画廊。** 可浏览提取的图片，按 OCR、图片描述或来源过滤。画廊有图只能证明已有图片资源。[画廊说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/02-knowledge-base.md#L72) · [图片接口](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L96)
- **图片向量召回。** 需核对库级开关、嵌入模型是否接受图片，以及实际是否已有图片向量。建议分别测试文字找图、图片找图及图片中可见文字的搜索。[召回条件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/knowledgebase_search_image.go#L39) · [图片请求](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/session/qa.go#L1016)
- **表格分析。** 问答流水线可以将命中的 CSV 或 Excel 数据交给 DuckDB 做计算。分析阶段受配置和表格召回影响。不能据此保证对任意上传表格或整个业务数据库执行统计。[启用条件](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/session_knowledge_qa.go#L222) · [表格分析](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/chat_pipeline/data_analysis.go#L60)

### 4. 答案需要保留证据

文档说明支持按格式定位至 PDF 页与段落、PPT 页面、表格行或文本位置。扫描件定位精度受解析器影响，旧资料可能缺位置，手工内容与 FAQ 没有原始文件，嵌入渠道也可能只展示引用列表。[引用体验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/18-chat-experience.md#L21) · [来源定位字段](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/search.go#L238)

外部产品应分别验证“返回了引用”“引用位置准确”“当前用户有权打开原件”。调用时保留可用的库 ID、文档 ID、片段 ID、标题、来源位置和实际命中正文。重解析后片段 ID 可能变化，长期归档应另存版本或内容指纹。

## 四　质量评估与个性化

**内置评估能回答什么。** 产品有评估 API，支持检索排名及生成指标。当前源码从固定样例目录读取五个 Parquet 文件，任务结果存在进程内存中。传入参考库时，创建评估库的分支显式带入 Embedding 和摘要模型 ID，不能假定其完整继承生产库的所有处理参数或真实语料。[评估说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/15-evaluation.md#L3) · [数据集读取](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/dataset.go#L55) · [评估库创建](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/evaluation.go#L175) · [结果存储](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/evaluation.go#L59)

**会话隔离与记忆隔离要分开验收。** 默认空间 API Key 模式下，会话所有者包含空间和 Key ID，记忆服务则按工作空间与调用主体的 `StorageID()` 确定范围。默认租户主体的 ID 来自空间。由此可知，仅分发不同 Key 不足以证明员工记忆分离。实际还取决于记忆开关、外部主体配置和入口。[默认主体](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L614) · [会话所有者](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/principal.go#L235) · [记忆范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/memory/scope.go#L48) · [产品说明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/03-features/23-memory.md#L3)

## 五　可复用的集成经验

以下按调用产品要完成的任务选入口。相对路径以 `/api/v1` 开头，MCP 调用面除外。

| 目标 | 可以先复用的入口 | 避免误判 |
|---|---|---|
| 把内容交给知识库长期管理 | `POST /knowledge-bases/:id/knowledge/file`、`/url` 或 `/manual` | 接收成功后再核对处理阶段和实际召回 |
| 查原始候选 | `POST /knowledge-bases/:id/hybrid-search` | 文本字段是 `query_text`，默认不重排 |
| 只取证据，由调用方答复 | `POST /knowledge-search` | 文本字段是 `query`。需传检索目标，核对 `meta.rerank` |
| 由 WeKnora 生成答案 | `POST /sessions` 后调用 `/knowledge-chat/:session_id` | 未提供知识范围且关闭联网时可能走纯聊天。要核实引用 |
| 外部 Agent 按工具查资料 | 内置 MCP 的 `search_knowledge` | 此版本构造工具时未传重排模型，与 REST 排名应做对照。[工具实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/mcpserver/tools_retrieve.go#L195) |
| 读取主题内容 | `POST /wiki-search` 或 `GET /knowledgebase/:kb_id/wiki/pages` | 路径中的 `knowledgebase` 为单数。Wiki 搜索与文档召回分开验证 |

**历史案例 · NocoBase 管理 WeKnora 资源**　管理员 JWT 用于查询及创建员工，项目通过当前空间和成员接口核验映射。平台 Key 可按能力维护普通空间模型，但无法替代管理员完成开户。附件对实际 Owner 的要求和 `WAIT_OWNER` 属于该项目签发流程。其他产品应复用“核对调用主体、目标空间、路由能力、资源范围和实际结果”的方法，不必复制 NocoBase 的员工初始化流程。[管理路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L328) · [空间路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L65)

## 六　推荐的产品验证样例

以下均为未执行的验证设计。用一套合成资料贯穿各功能，可以辨别能力差异，避免只验收界面上有没有开关。

| 样例 | 操作 | 观察结果 |
|---|---|---|
| 制度问答 | 制作带页码的制度 PDF、两条相近 FAQ 和一条反例问 | 谁负责回答，误答能否消除，能否跳到正确页 |
| 纠错与变更 | 修订一个错误分块，再更新制度原件 | 新旧数字能否区分，相关问题、FAQ、Wiki 与历史引用哪些需要人工维护 |
| 知识沉淀 | 先上传临时附件，再保存回答草稿，最后发布到文档库 | 在新会话中分别测试三种状态，确认长期可检索的起点 |
| 图文与统计 | 同一份产品手册内放图片、型号及参数表，另附一份金额明细表 | 区分 OCR 文字命中、图像内容命中和表格计算正确性 |
| 权限与撤回 | 两位测试员工分别读取个人和共享资料，再撤回共享 | 分别检查搜索结果、引用原件、旧会话和记忆，不用单次 200 判断隔离 |

**研究结论**　判断是否需要二开时，先用原生功能完成一个可观察的业务任务，再记录哪里缺少能力。接入系统的特定审批规则、现场配置与 WeKnora 原生功能分别归档。

