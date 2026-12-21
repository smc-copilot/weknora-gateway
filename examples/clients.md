# 客户端接入对照

每个端独立签发网关业务 Key。以下为通用 MCP 客户端配置示意，具体字段需按目标客户端版本设置。示例字符串不代表客户端支持环境变量插值，密钥应由连接凭证存储注入。

```json
{
  "mcpServers": {
    "weknora": {
      "type": "streamable-http",
      "url": "https://gateway.example.invalid/mcp",
      "headers": {"Authorization": "Bearer <gateway-business-key>"}
    }
  }
}
```

| 客户端 | 身份 | 验证重点 |
|---|---|---|
| 标准 MCP 测试客户端 | 独立进程，锁定协议实现 | 握手、工具清单、授权列库、检索、阅读 |
| 个人授权配置 | 每个应用实例和个人独立授权 | 两名用户交错会话和游标应失败 |
| 共享应用配置 | 应用级业务 Key | 禁止自报员工身份，只读与读写身份分开 |

### 工具参数

| 名称 | 参数示例 | 成功含义 |
|---|---|---|
| list_knowledge_bases | `{"scope":"shared"}` | bases 中仅有允许的共享库 |
| search_knowledge | `{"query":"差旅制度","scope":"all","match_count":5}` | hits 携带源库、文档与实际存在的分块定位 |
| list_documents | `{"knowledge_base_id":"KB-A","page_size":20}` | 各库独立分页。下次保持筛选条件并带 cursor |
| read_document | `{"knowledge_id":"DOC-A"}` | 返回分块及续页位置，先核验父库 |
| get_document_status | `{"knowledge_id":"DOC-A"}` | 解析状态和是否已核验可检索 |
| write_knowledge | `{"title":"行程","content":"出差计划","knowledge_base_id":"KB-A"}` | 仅新增。返回受理号和文档 ID |
| upload_document | `{"attachment_ref":"受控引用","knowledge_base_id":"KB-A"}` | 通过[业务 REST 暂存](../docs/RM03-Integration.md)取得引用，原 CLI 方式兼容 |
| import_url | `{"url":"https://approved.example.invalid/page","knowledge_base_id":"KB-A"}` | 需受控抓取规则，成功仅表示受理 |

工具参数不能携带空间 ID、原生 Key、网关 Key、终端身份或 API 地址。显式传 null 与省略不同。禁止不经用户明确要求调用写工具。下游若支持每次请求的独立元数据，可在写操作传 `Idempotency-Key`。不要给全部请求配置固定的同一个值。

MCP 采用 `2025-11-25` 或 `2025-06-18`。POST 请求需携带 `Accept: application/json, text/event-stream` 和 `Content-Type: application/json`。初始化后发送 `notifications/initialized`，客户端每次传会话和协商版本。GET 返回 405。会话空闲 15 分钟到期，DELETE 可结束会话。已撤权或切换过的凭证必须重新握手。协议错误和工具的业务失败分层返回，遇到 `complete=false` 不可把结果描述为完整。
