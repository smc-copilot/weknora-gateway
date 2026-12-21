# Dispatch 源码复用登记

本项目是独立的 WeKnora Gateway。上游候选为 [mwe-support/weknora-mcp-dispatch](https://github.com/mwe-support/weknora-mcp-dispatch/tree/a898bcbd553c03f1db96652c59b531090c7180c7)，源提交 `a898bcbd553c03f1db96652c59b531090c7180c7`。基于此前核对的本地源码快照，28 项 SHA-256 校验一致。原路径和摘要见 [源文件清单](../../third_party/Dispatch-source.sha256)，未打包原仓库其余源码。保留 [原 MIT 许可和版权](../../third_party/Dispatch-LICENSE)，wheel 内附同一许可。许可只说明第三方部分，不替组织为新工程选定开源许可。

| 上游位置 | 本包路径 | 处理 |
|---|---|---|
| [weknora_mcp_server.py L204–210](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L204-L210) | wkg/dispatch.py | 移植自有和共享两个目录方法 |
| [L313–359](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L313-L359) | wkg/dispatch.py | 移植 URL、手工文档、文档目录与详情的请求构造，改类型注解和文本说明 |
| [L566–571](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_server.py#L566-L571) | wkg/dispatch.py | 移植分块分页参数与路径 |
| [weknora_mcp_auth.py L131–214](https://github.com/mwe-support/weknora-mcp-dispatch/blob/a898bcbd553c03f1db96652c59b531090c7180c7/weknora_mcp_auth.py#L131-L214) | wkg/context.py | 保留上下文、客户端锁、延迟初始化与释放思路，改存网关授权投影，退出时关闭客户端并 reset |
| tests/test_request_scoped_auth.py、test_create_knowledge_from_text.py | tests/conftest.py、tests/test_gateway.py | 依据请求隔离、释放和请求体场景重新编写断言，使用新鉴权链与 PostgreSQL |

未继承原项目整体启动器、静态回退、原生 Key 透传、tenant 切换、自动注册全部工具和服务器文件路径参数。上下文之外的 HTTP 传输、网关身份存储、鉴权、选择策略、统一检索、附件准入、回执、恢复和证据重放在本包独立实现。

## WeKnora 接口基准

参考 [smc-copilot/WeKnora 固定源码](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)。本轮对照了 internal/middleware/auth.go、handler/session/qa.go、handler/organization.go、handler/chunk.go、handler/knowledge.go 及 types 下相关字段。该提交不是现场运行版本的证明。身份头、共享可见范围、召回字段、分页与写入异步状态均需现场核对。

协议设计参照 [MCP Streamable HTTP](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)。采用 SDK 的 Tool、CallToolResult 与正式 Python 客户端，服务端的会话及 HTTP JSON-RPC 分派由本工程实现，覆盖本阶段约定的方法。抓取边界参照 [OWASP SSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)。
