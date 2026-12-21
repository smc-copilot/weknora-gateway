# 运维与数据核对

> 0.3.0rc3 RM-03 Fix1 的迁移、资源管理、凭证分工和数据库 006 操作见[交付入口](../README.md)。


RM-03 增加[按连接查看健康指标、按请求号追踪和受控空间换钥](RM03-Integration.md)。生产进程保留 `--no-access-log`，采集网关输出的结构化事件。

## 1. 访问边界

`wkg` 只在受控终端执行。命令权限依靠宿主机账号、容器执行权限和私有配置访问权限。实例四字段只放在人工维护的 `.env`。`wkg config-check --env-file <绝对路径>` 只做本地检查。`wkg instance-check` 在 H1 放行前必须退出 3。首次开通由 `wkg workspace-resolve` 与 `wkg workspace-ensure-key` 从标准输入读取 `{"email":"..."}`。缺邮箱记 `WAIT_USER_EMAIL`。映射文件只用于一致性核对。`WKG_ACTOR` 用于登记经运维环境核实的操作人，本身不能证明身份。应限制 Docker 和数据库权限。不要把 CLI 包装成未鉴权的网络服务。业务面不提供任意 URL 代理、SQL、目录路径、原生管理操作或静态回退。

Compose 对应的命令前缀为 `docker compose run --rm --no-deps -T gateway wkg`。下文示例使用安装 wheel 后的 `wkg`。向 CLI 传结构化输入时读取标准输入，密钥不作为命令行参数。`wkg inventory` 在受控终端返回主体、连接、授权、凭证状态和版本，输出包含资源代号，按受限资料处理。

| 资源 | 命令（action） | 约束 |
|---|---|---|
| 主体 | subject.sync、subject.enable、subject.disable | 同来源、类型和外部标识唯一。禁用后不可访问，重新启用仍需满足其他链路 |
| 连接 | connection.bind、connection.freeze、connection.resume | 使用私有清单中的 proof_ref，冻结后才可恢复，只准同实例同空间 |
| 授权 | grant.publish、grant.revoke | 版本化整份替换，授权与主体、连接不得改绑。撤销后另建 |
| Key | key.issue、key.acknowledge、key.rotate、key.revoke | 一次交付，换发确认与旧 Key 失效同事务。明文不可找回 |

每次命令有唯一 op_id，创建期望版本为 0。重复操作同人同内容只返回脱敏回执。身份、口令、数据库地址或策略不应直接写入日志。下面的 ID 和版本均为示意，执行前先查实际值。

```bash
wkg inventory
echo '{"action":"subject.disable","id":"employee01","op_id":"disable-001","expected_version":2}' | wkg apply
echo '{"action":"key.revoke","id":"k-old","op_id":"revoke-001","expected_version":2}' | wkg apply
```

对同一授权收窄到一个自有库的示例。未提供的可选权限默认关闭。重新发布会令旧会话失效。

```json
{
  "action":"grant.publish","id":"g-01","op_id":"narrow-01","expected_version":1,
  "subject_id":"employee01","connection_id":"space-proof1",
  "allow_read":true,"allow_write":false,"allow_shared_read":false,
  "kb_scope_mode":"selected","allowed_kb_ids":["KB-A"]
}
```

`key.issue` 还支持 `limit_ids` 和 `read_only`。换发需用全新 id、独立 op_id 及 `previous` 指向活动旧 Key。命令输出只允许重定向到全新私有文件。确认接收前旧 Key 保持原始有效期。未确认的新 Key 不可用于业务请求。

```bash
umask 077
echo '{"action":"key.rotate","id":"k-new","previous":"k-old","op_id":"rotate-001","expected_version":0,"expires_at":"2027-01-15T00:00:00Z"}' | wkg apply > private/delivery/new-key.json
echo '{"action":"key.acknowledge","id":"k-new","op_id":"ack-001","expected_version":1,"recipient_ref":"hermes"}' | wkg apply
```

上例日期须替换为将来的 UTC 时间且不超过授权截止时间。两个命令分两次执行，第二次由受信接收人完成确认后再执行。

## 2. 原生凭证和身份

[管理开通与下游接入](RM01-Integration.md)列明许可、核查、候选和业务授权交接。服务保全获准签发的候选，回读原生记录并探测真实空间。历史条目缺少同版凭证与原生 Key ID 的关联依据时保留原件并对账，禁止补字段、重算绑定或重签。新库没有旧记录不能证明历史操作已完成。

- `tenant` 只向固定 API 写入 X-API-Key。
- `direct` 另需 subject_id 和 external_user_id，使用受信绑定生成 X-External-User-ID。
- `signed` 还需 signing_key，使用 HS256，受众 weknora，有效期 300 秒，tenant_id 与空间对应。私有签名材料由运维托管，未接外部 KMS。
- 变更凭证、私有 CA、抓取策略或绑定前先冻结相应连接。核验同一空间、更新清单与 secret_version，再用 `connection.resume` 提交当前版本和 proof_ref。更换实例或空间需建立新连接，重新授权。
- `verified_write_ids` 仅登记上游已验证可写的自有文档库。显式目标和默认库仍校验归属。未传目标且未设默认，只有唯一已验证可写库时才自动选择。已指定目标失效时绝不改投。

## 3. 附件与网页

通过持有受限执行权限的可信附件适配器传入原始文件。只接受 PDF 与 DOCX，最大 20 MiB。引用绑定用户、应用、授权和连接，10 分钟失效。暂存正文加密写入数据库，取用与提交资格同事务清空密文。未使用或预检拒绝的暂存到期后由 30 秒周期任务清理。需按组织规定处理数据库备份和 WAL 中的历史密文。

```bash
wkg stage KEY_ID report.pdf < /secure/drop/report.pdf
```

也可从业务 REST 的 stage 模式获取同类引用。只将 attachment_ref 交给 MCP 工具。客户端不能发送网关本地路径。附件到适配器的交接由受控服务提供。协议验收使用标准客户端。不得让模型持有 CLI 权限。

网页工具默认隐藏。先独立核验实际 WeKnora 抓取进程的 DNS 重解析、内网阻断、重定向和出站策略，确保重定向被禁止且连接时复核目标地址。然后在受控资源记录设置精确 `url_hosts` 并将 `fetch_policy_verified` 设为 true。网关拒绝用户信息、查询串、片段、未授权端口、非公网解析和非 HTTPS。网关无法替上游保证实际出站行为，缺证时保持关闭。

## 4. 写入、待核和追溯

写入承诺以数据库的 SENDING 预占记录为界。失去响应或明确结果前中断时，操作返回 SUBMISSION_UNKNOWN，相同操作不会自动重发。超过 4 分钟的 SENDING 由后台转 UNKNOWN，核对前必须确认旧进程和上游工作已经结束。显式 Idempotency-Key 同域同号不同内容拒绝，未提供时按内容指纹归并相同未决操作或 24 小时内的终态。重试不能改传输策略、重生成操作号或更换授权来规避核对。

```bash
echo '{"kid":"KEY_ID","op":"OP_ID","mode":"inspect"}' | wkg receipt
echo '{"kid":"KEY_ID","op":"OP_ID","mode":"verify","marker":"唯一测试标记","wait":true}' | wkg receipt
```

`verify` 分别查目标库、文档 ID 和正文标记。只读回同一新增文档后才标记已核实。对不明提交，运维核实原始证据后使用 `mode=accept` 和 `doc`，或 `mode=not-sent`。两者都需要 `evidence` 字段提供 64 位小写十六进制的独立证据摘要，网关检查格式和关联，不能独立证明人工结论。已证未提交时使用新意图再发。

```bash
wkg events --after 0 --limit 100
wkg metrics 2026-12-18T00:00:00Z 2026-12-19T00:00:00Z
wkg checkpoint > private/checkpoint.json
```

允许受信归档程序按序号拉取事件。持久归档成功后，将连续末条的 seq 与 checksum 以 JSON 传给 `wkg ack`。保留事件以供复核。指标只统计选定时间窗口内的业务请求。未核数反映当前存量，verified_ms 表示接受至读回确认的观测值，非精确上游索引耗时。

## 5. 恢复与停机

1. 在代理端摘流、等待在途任务结束，再执行 `wkg close`。关闭会话并暂停新业务。分开保管最新的 `wkg checkpoint`、数据库一致备份、必要的增量日志与密钥配置版本。
2. 只在隔离实例还原。备份可能保留 ready=true，禁止直接暴露给客户端。使用相同 master，先运行 `wkg close` 和 `wkg schema`，检查权限和水位。权威撤销、冻结、待核提交和备份后变化需按数据库恢复流程补齐，不允许旧快照自行生成新证据替代外部最新检查点。
3. 执行 `wkg open --checkpoint /secure/latest.json`。若序号落后、摘要不匹配或仍有 SENDING，保持隔离。对待核提交只查证，不重放。Compose 运行时把受控检查点挂到容器可读路径。
4. 独立验证旧 Key 被拒、正常主体可用、共享外发写入为零，以及旧回执不会重发。再经运行负责人批准恢复流量。不能证明一致性时继续关闭。程序不自动恢复外部 WeKnora 已写入的文档，也不自动执行数据库时间点恢复。
