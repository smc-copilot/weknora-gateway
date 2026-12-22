# WeKnora 开发与集成资料库 v1.2

2026-12-22 · [smc-copilot/WeKnora](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834) · VERSION 0.9.1 · main 核对提交 `1ac70d7ee04e220bb1fd234caf847a00abfb7834`

## 接入速查

使用员工独立工作空间 Key，业务能力取 `retrieve`。若获批范围为本空间所有库及全部有效直接共享库，签发时使用 `full_access=false` 和 `knowledge_base_ids=[]`。空列表取消库 ID 过滤。检索时必须另行明确目标。**原生白名单不能只授权某个自有库和某个其他工作空间共享库**。严格限定时不要扩大原 Key 的权限。先读共享指南第 4 节。

所有业务调用都用接收方的 `X-API-Key`。请求前缀为 `/api/v1`。默认主体模式下不必带 X-Tenant-ID，不向业务端提供管理凭证。

| 下游任务 | 入口 | 取值 |
|---|---|---|
| 查自有库 | GET `/knowledge-bases` | data[].id |
| 查外部直接共享库 | GET `/shared-knowledge-bases` | data[].knowledge_base.id |
| 按组织列库 | GET `/organizations/:id/shared-knowledge-bases` | 另核 is_mine、share_id、source_from_agent |
| 以文件名和标题找文档 | GET `/knowledge/search?keyword=验收` | 文档 ID，默认无白名单时包含自有及直接共享文档库 |
| 内容检索 | POST `/knowledge-search` | `{"query":"验收","knowledge_base_ids":["P","S"],"match_count":8}` |
| 取解析文本 | GET `/knowledge/:id` 后 GET `/chunks/:knowledge_id` | 校验文档归属并按页读取 content |

## 五类主资料

| 文档 | 适用任务 |
|---|---|
| [共享空间与共享库 API](WeKnora-Knowledge-Sharing-API-v1.2.md) | 空间 Key、权限决策表、组织来源、两类检索、读取正文、异常与验收、147 条明细 |
| [系统架构与扩展机制](WeKnora-Architecture-and-Extension-Guide-v1.2.md) | 技术栈、调用链及二次开发入口 |
| [知识库产品特性与使用边界](WeKnora-Knowledge-Product-Capabilities-v1.2.md) | 按业务任务理解产品能力与限制 |
| [通用接口鉴权与接入经验](WeKnora-API-Credential-Guide-v1.2.md) | JWT、平台 Key、空间 Key 及账户和资源初始化 |
| [权限矩阵 JSON](WeKnora-API-Permission-Matrix-v1.2.json) · [CSV](WeKnora-API-Permission-Matrix-v1.2.csv) | 同一份 200 条路由记录的两种格式，按方法与路径查询。16 条含 workspace_flow 补充说明 |

已有 v1.1 时不必重复导入路由。v1.2 主要更新业务流程和证据。架构、产品特性和通用鉴权保留原稿与本轮补充。`routes-147.json` 与 `routes-147.csv` 是共享指南的明细，`delta-138.json` 是相对 v1.0 的历史增量，均已包含在 200 条矩阵内。矩阵并非全部 WeKnora 功能的接口全集。

## 离线验证

解压后在本目录使用 Python 3.9+ 标准库执行以下命令。不要使用 -O 关闭断言。

```bash
python3 verify.py
python3 examples/test_read_only.py -v
```

`src/` 为 90 个原始文件的精选快照，含许可、版本、涉及的全部路由源文件、关键服务及 8 个 Go 测试源码文件。未包含完整可编译的上游工程。`source-manifest.json` 记录 Git blob SHA-1、SHA-256 和固定提交链接。`SHA256SUMS` 包含除自身以外的所有文件。请使用保留原始字节的解压方式。

`examples/read_only.py` 是可选的服务端只读调用示例。参数见共享指南第 6 节。示例测试采用合成数据，不代表 Go 测试已执行或真实环境验收通过。交付时没有访问业务实例，也没有修改现有 Key、组织或共享关系。


## GUIDE

1. WeKnora-Knowledge-Sharing-API-v1.2.md
   用于理解个人库、组织共享库、检索和正文读取流程。

2. WeKnora-API-Credential-Guide-v1.2.md
   用于理解 JWT、空间 API Key、平台 API Key 的使用边界。

3. WeKnora-API-Permission-Matrix-v1.2.json
   用于按 HTTP 方法和完整路径查询接口准入规则。
   如果只能读取 CSV，可使用同名 CSV。

执行要求：

- 先确认当前任务使用的凭证类型、调用工作空间和目标知识库。
- 按“HTTP 方法 + 路径”查矩阵，检查对应凭证的准入和能力。
- 同时检查调用限制、资源归属、知识库白名单和组织共享关系。
- CSV 或 JSON 中字段为空时，标记为待确认，并查看对应源码。
- 区分空间 Key 配置中的 knowledge_base_ids 与检索请求中的
  knowledge_base_ids，不能混用两者的含义。
- 对个人库与共享库联合检索，先发现可访问的目标库，再显式传入
  本次检索目标。
- 不得为解决权限问题自动切换管理员 JWT、平台 Key、其他用户的
  空间 Key，或自动清空现有白名单。
- 实现后分别验证个人库、直接共享库、无权库和撤销共享场景。
- 输出时区分源码已确认、实例已验证、待验证事项。