# 缺陷与待裁决差异 v0.1.0

**2026-12-18**　｜　来源是源码阅读和评估复测　｜　修复不得放宽 PRD 的拒绝条件

## DEF-001　拒绝上传后加密附件仍然保留

| 项 | 内容 |
|---|---|
| 状态 | 本地回归覆盖三条拒绝路径。正式 A 未采集。数据库整体不可用未验证 |
| 优先级 | P0 |
| 需求 | `PRD-WKG-03@1.0#REQ-WRITE-003` |
| 现象 | 向共享库上传附件时请求被拒绝，原生写 POST 为 0。随后执行清理，`attachments.payload` 仍有加密内容 |
| D0 代码 | `wkg/write.py` 在显式目标不可写时于取用附件之前返回 `TARGET_INVALID`。`files.consume` 只有走到取用才把 payload 置空。`server.maintain` 只清理 `expires<=now()` 的行。暂存期限是 10 分钟 |
| 要求 | 完成、拒绝或超时都要关闭并删除本次临时副本。释放失败要隔离，并在 60 秒内再次清理。未知提交也不保留正文副本 |
| 不影响 | 共享目标的零写请求。修复清理时不得改成向上游 POST |
| 遗漏与修复 | 显式共享目标原先已清。默认库消失和共享目录超时发生在清理之前，密文会留下。`discard_upload` 在失败事务退出后按 domain 与 attachment_ref 清除。SQL 失败只记一条 `CLEANUP_FAILED`，过期标记不回滚，`maintain` 再清空。`housekeeping` 的等待为 30 秒，用取消睡眠验证，不是 60 秒实跑 |
| 验收 | 沿用 A-WRITE-008、A-WRITE-009。本地用例 `test_rejected_file_is_cleared`、`test_rejected_cleanup_retry`、`test_housekeeping_retries_within_sixty_seconds`。正式证据仍缺 |

## DEF-002　共享目录失败时，部分自有操作被一并拒绝

| 项 | 内容 |
|---|---|
| 状态 | 待裁决。D1 不改行为 |
| 优先级 | P0 产品裁决，不是直接改代码 |
| 需求 | `PRD-WKG-02@1.0#REQ-READ-003`、`PRD-WKG-03@1.0#REQ-WRITE-001`、RULE-014 |
| 复测 | 共享目录超时后，指定自有库检索可以成功。读取自有文档、查询自有文档状态、向明确自有库新增，返回 `SCOPE_INCOMPLETE` |
| 代码 | `read()` 只在 `list_knowledge_bases` 时把 `partial=True` 传给 `catalog`。其他调用在共享查询失败且范围不是单一 `own` 时抛出 `SCOPE_INCOMPLETE`。`write()` 固定以 `all` 取目录 |
| 为何先不改 | 当前是失败即拒绝。若要在共享目录不可用时继续操作自有库，必须先规定怎样独立证明该库属于当前空间。未裁决前保持拒绝 |
| 下一步 | 产品与上游给出判例后再决定是否修改 `catalog` 的 partial 条件 |

## DEF-003　空间 API Key 在部署文件中

| 项 | 内容 |
|---|---|
| 状态 | 部分纳入 D1，生产托管仍开放 |
| 优先级 | P0 |
| 需求 | `PRD-WKG-01@1.0#REQ-IAM-004`、DEC-007 |
| 现象 | `registry.json` 保存空间 API Key。附件正文已加密，空间 Key 本身依赖文件权限和部署隔离 |
| D1 范围 | POSIX 上启动和读取都会拒绝 mode 含 group/other 权限的 registry 与 DSN 文件。D1 另在 Linux 实测 registry 与 DSN 启动和重新读取，0600、0400 通过，0644、0640、0604 拒绝。日志继续禁止出现 Key |
| 不在 D1 | 更换为企业密钥管理系统。那是部署替换，不改变“网关托管、下游不可见” |

未列入缺陷、只列为缺口的事项：真实 WeKnora 归属、三端 MCP、网页抓取端、跨版本恢复。它们没有错误行为样本，见 [GAP-WKG-v0.1.0](GAP-WKG-v0.1.0.md)。
