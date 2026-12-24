# Linux 部署与运维

默认方式为 Linux 上安装 Python wheel，由 systemd 托管，用 `systemctl` 管理。使用独立 PostgreSQL 16。反向代理对业务网络只开放 `/mcp` 和 `/api/v1/knowledge/*`，`/api/v1/admin/*` 限管理网络。使用受保护的传输。文件直传需允许 20 MiB，并保留鉴权、幂等、MCP 会话及请求号相关头。代理不要记录头、请求体或响应体中的秘密。

下面是目标机操作手册。整理文档、应用补丁、离线复测均不需要执行这些步骤。已有系统沿用已核实的库、主密钥和 registry，先核对路径再改服务配置。

## 1. 安装和目录

用 Python 3.12 和 [requirements.lock](../requirements.lock)。构建机从仓库根目录执行，保存实际 wheel 与摘要。已有核准 wheel 的目标机直接安装该制品，不能重建后复用原批准。

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip wheel --no-deps --no-build-isolation -w dist .
sha256sum dist/weknora_gateway-0.3.0rc3-py3-none-any.whl
```

以下示例用于全新主机。由管理员准备服务账号和独立虚拟环境。先检查同名账号和目录，已有环境按现场路径适配。升级使用独立新环境，保留原程序可回退。离线主机从已核验的本地依赖源安装。

```bash
sudo useradd --system --user-group --home-dir /var/lib/weknora-gateway --no-create-home --shell /usr/sbin/nologin wkg
sudo install -d -o root -g root -m 0755 /opt/weknora-gateway /etc/weknora-gateway
sudo install -d -o wkg -g wkg -m 0700 /etc/weknora-gateway/private /var/lib/weknora-gateway /var/lib/weknora-gateway/vault
sudo python3.12 -m venv /opt/weknora-gateway/venv
sudo /opt/weknora-gateway/venv/bin/python -m pip install -r requirements.lock
sudo /opt/weknora-gateway/venv/bin/python -m pip install --no-deps dist/weknora_gateway-0.3.0rc3-py3-none-any.whl
/opt/weknora-gateway/venv/bin/python -m pip check
```

## 2. 分开配置服务与实例

`/etc/weknora-gateway/service.conf` 由 root 维护，root 所有，wkg 组可读，0640。仅用下列简单赋值，不写秘密、shell 命令或变量插值。服务与受控 CLI 共用这组路径。示例为业务服务的最小配置。

```dotenv
WKG_DATABASE_URL_FILE=/etc/weknora-gateway/private/runtime.dsn
WKG_MASTER_KEY_FILE=/etc/weknora-gateway/private/master
WKG_REGISTRY=/var/lib/weknora-gateway/vault/registry.json
```

启用管理功能时再加入以下项。NocoBase 的两个员工入口依赖管理策略、实例文件和有效的实例登记。首次登记或更换实例时由运维完成人工确认。登记完成后，日常办理免 H1。

```dotenv
WKG_ADMIN_POLICY_FILE=/etc/weknora-gateway/private/admin-policy.json
WKG_ADMIN_ENV_FILE=/etc/weknora-gateway/private/instance.env
```

首次登记、更换实例或办理其他要求 H1 的运维操作时，按实际批准内容追加下列变量。示例占位值不能作为许可。

```dotenv
WKG_APPROVAL_FILE=/etc/weknora-gateway/private/approval.json
WKG_RUN_ID=REPLACE_WITH_RUN_ID
WKG_CANDIDATE_DIGEST=REPLACE_WITH_APPROVED_DIGEST
```

| 变量 | 内容 |
|---|---|
| `WKG_DATABASE_URL_FILE` | 只含 PostgreSQL DSN 的私有文件。也支持 `WKG_DATABASE_URL`。不会回退读取 `DATABASE_URL` |
| `WKG_MASTER_KEY_FILE` | 原有实例沿用原主密钥。只在新库用 `wkg master` 生成并私下保存。也支持 `WKG_MASTER_KEY` |
| `WKG_REGISTRY` | 空间凭证文件的绝对路径。全新实例可由开通流程在已有私有目录内创建。含原生空间 Key 明文，按秘密保管 |
| `WKG_ADMIN_POLICY_FILE` | [管理调用方策略](../examples/admin-policy.example.json)，默认禁用。文件只存摘要和授权范围 |
| `WKG_ADMIN_ENV_FILE` | 人工维护的 [实例环境文件](../.env.example) 的绝对路径，读 WeKnora 四项、可选 `WEKNORA_API_KEY_NAME` 和模型模板。该文件不自动注入服务进程 |
| `WKG_RUN_ID`、`WKG_APPROVAL_FILE` | 登记和受控操作对应本轮运行 ID 和 [H1 授权记录](../examples/approval.example.json)。样例已禁用且过期。日常 `ensure` / `models` 不读取这两项 |
| `WKG_CANDIDATE_DIGEST` | 由部署方固定的候选清单摘要，与 H1 文件中的 `candidate_ref` 严格相等，禁止从请求或该文件反填。日常员工办理和业务端不用设置 |
| `WKG_CONFIRMED_BASE_URL`、`WKG_CA_FILE` | 可选。主实例附加地址约束，以及私有 CA 证书路径。单独指定固定地址不能代替登记 |

- DSN 和主密钥优先取 `_FILE`，避免同时设置明文变量。服务不自动选择仓库根目录或 `src/` 的 `.env`、`private/`。实例文件的四项是 `WEKNORA_BASE_URL`、`WEKNORA_ADMIN_USERNAME`、`WEKNORA_ADMIN_PASSWORD`、`WEKNORA_PLATFORM_API_KEY`。同一文件放空间 Key 名称和[模型模板](RESOURCE_MANAGEMENT.md)，供应商 Key 按员工下发。NocoBase 的管理策略、默认值和旧员工换钥影响见[接入指南](RESOURCE_MANAGEMENT.md)。数据库中的 `resource_operations` 含员工身份绑定和加密后的个人 Key，禁止将其作为临时日志清空，恢复时与原主密钥、registry 一起核对。
- 私有目录 0700、私有文件 0600，归服务账号所有，使用普通文件。服务仅在指定的 vault 持久化目录写 registry 和锁文件。迁移到自定义路径时同步调整 unit 的 `ReadWritePaths`。`--registry-file` 和 `WKG_REGISTRY` 指向两个不同的已有文件会报 `REGISTRY_SOURCE_CONFLICT`。
- 首次初始化空库时才可用 `wkg master`，以 `umask 077` 防覆盖地重定向到新私有文件。已有库必须用原密钥。管理授权和注册资料由负责人配置，禁止把示例文件当作真实许可。

## 3. 首装、升级和恢复

下文 `wkg` 命令使用受控运维终端和服务账号。可在以下 Bash 会话中运行。先核对 `service.conf` 仅包含受控路径和标识赋值。`WKG_ACTOR` 可按已核实的操作人设置，不能替代身份认证。

```bash
sudo -u wkg -H /bin/bash --noprofile --norc
```

进入后执行以下准备命令。`config-check` 只在已提供实例文件时使用，仅检查四项的本地格式。

```bash
umask 077
export PATH=/opt/weknora-gateway/venv/bin:/usr/bin:/bin
set -a
. /etc/weknora-gateway/service.conf
set +a
cd /var/lib/weknora-gateway
wkg tools
if [ -n "${WKG_ADMIN_ENV_FILE:-}" ]; then wkg config-check --env-file "$WKG_ADMIN_ENV_FILE"; fi
```

- **新库**使用空的专用数据库和已私存的主密钥。依次执行 `wkg migrate`、`wkg schema`。新库版本应为 7。在受控环境经授权后才执行 `wkg open`。无检查点的首次开放要求审计表为空。
- **旧库**先停流量并排空写入。旧程序执行 `wkg close`，然后 `wkg checkpoint > checkpoint.json`。保留原库一致性备份、原主密钥、旧程序、registry、检查点。停止旧进程，切换到新包，使用原主密钥和同一数据库角色依次执行 `wkg migrate`、`wkg schema`。确认版本 7、连接及历史操作，再在隔离业务流量的条件下执行 `wkg open --checkpoint checkpoint.json`。复核就绪、旧连接读写策略和已撤权的状态后方可恢复流量。
- **影响**　007 增加动态授权和绑定，不自动改变已有员工范围。006 只在执行迁移时生效。保留连接、授权、业务 Key、空间模型版本、供应商凭证标识和审计链。旧引用保存在 `legacy_005_archive`，应用不读写。备份和访问控制按历史敏感记录管理。
- **回退**　停止流量。用旧程序和升级前备份恢复到隔离数据库，核对检查点、registry 和撤权结果。已发生的远端签发、用户变更、模型轮换及业务写入必须逐项核对，恢复本地数据库无法撤销它们。不要让旧程序直接操作版本 7。

保存检查点用新的私有文件，校验成功并在独立位置保留最新可信副本。还原后隔离流量，关闭服务闸门，补齐备份后的撤权、冻结与未决写入。核对审计链和外部检查点。`wkg open --checkpoint /secure/latest.json` 遇到序号落后、摘要不符或仍有 SENDING 必须保持隔离。禁止用旧快照重新制作放行证据。

## 4. 安装 systemd 服务

先完成库结构和开闸核对。退出服务账号终端，在管理员终端从仓库根目录执行。安装前检查是否已有同名 unit 或覆盖配置，保留原配置。[服务单元](../deploy/systemd/weknora-gateway.service)以单 worker 运行 `wkg.server:app`，固定监听回环地址，失败自动重启，启动时不会迁移或开闸。

```bash
sudo systemd-analyze verify deploy/systemd/weknora-gateway.service
sudo install -o root -g root -m 0644 deploy/systemd/weknora-gateway.service /etc/systemd/system/weknora-gateway.service
sudo systemctl daemon-reload
sudo systemctl enable --now weknora-gateway.service
sudo systemctl status weknora-gateway.service --no-pager
curl -fsS http://127.0.0.1:8765/healthz
curl -fsS http://127.0.0.1:8765/readyz
```

`active` 仅表示进程运行。等待启动完成，核对两个探针、错误日志和授权范围内的协议冒烟。停服或升级时先摘流、排空在途请求并按需关闭业务闸门。修改 unit 后执行 `daemon-reload`，修改环境文件后重启服务。重启后检查旧 Key 拒绝、有效主体可用、共享写入上游请求为零、旧回执无重发，再按发布决定恢复流量。

```bash
sudo systemctl is-enabled weknora-gateway.service
sudo systemctl is-active weknora-gateway.service
sudo journalctl -u weknora-gateway.service --since "30 min ago" --no-pager -o cat
```

按需使用 `sudo systemctl stop weknora-gateway.service`、`sudo systemctl start weknora-gateway.service` 或 `sudo systemctl restart weknora-gateway.service`。遇到频繁退出先查日志和依赖，排除故障后再清除启动限流。仅在目标机现场验证启动、重启、开机自启、日志留存与备份恢复。

## 5. 监控和定位

- `GET /healthz` 检查进程，`GET /readyz` 检查数据库、开闸及已启用连接的本地托管情况。没有绑定时允许初始开通。全部启用连接均缺有效凭证时返回 503。部分受损时保留其他员工服务，按连接告警。探针不向上游发请求。
- `POST /api/v1/admin/operations/metrics` 需 `ops.metrics` 和实例、连接范围。请求如 `{"minutes":5,"connection_id":"conn-01"}`。省略连接时统计受权范围，时间窗 1～1440 分钟。`unavailable` 和 `open_unknown_now` 分别为当前不可用连接及发送中或未决回执数。窗口内业务请求看 `requests`、`incomplete`、`upstream_errors`、`unknown_submissions`、`max_ms`。监控系统可采集 `degraded`，分别跟踪当前状态和滑动窗口到期。数据库故障另看就绪和进程日志。
- `POST /api/v1/admin/operations/events` 需 `ops.events`。无连接时按自身管理身份查询。指定连接时限制主体、应用及账户范围。可传 `request_id`、`operation_id`、`code`、`subject_id`、`app`、带时区的 `since` 和 `until`，按返回的 `after` 续查，每页最多 200 条。
- 常规启动保留 `--no-access-log`。采集 Uvicorn 进程中的 JSON 事件，用 `X-Request-Id` 对应 `request_id`，关联协议、路由模板、HTTP 状态、业务码、耗时。操作号在进程日志仅留 `operation_tag`，完整号走受控审计。`AUDIT_UNAVAILABLE`、`MAINTENANCE_FAILED` 要立即检查服务依赖。不要采集身份头和正文。Compose 网关日志采用 local 驱动，每段 20 MiB，最多 5 段，部署前核对现场日志采集器。
- 扩展控制记录复用 schema 006 的 `resource_operations` 表。备份需同时保留数据库、主密钥和 registry。启用多实例、换钥或退役后，代码回退前先隔离流量并逐项核对授权、已撤销的权限和远端动作。旧程序不了解新增控制记录。

| 现象 | 优先核对 |
|---|---|
| 存活正常，就绪 503 | 数据库、开闸状态、所有已启用连接的本地托管。服务启动失败另查 schema、文件权限、主密钥 |
| 两个探针都正常，部分请求失败 | 以请求号查事件，检查连接级不可用数和上游错误。模拟上游故障时列库可返回 HTTP 200 和 `SCOPE_INCOMPLETE` |
| 408、超时、断连或 `SUBMISSION_UNKNOWN` | 保留原号，按下节查回执。切勿自动换号补发 |
| 业务与管理核对不同 | 同一账号下执行本地只读检查，核对连接、凭证和绑定，保留未决记录 |

```bash
echo '{"business_key_id":"key-01","expected_space_ref":"10005"}' | wkg workspace-audit
```

使用实际 Key 编号，禁止输入业务 Key 明文。该检查不证明远端归属。首次上线或更换实例时，由负责人确认实例和授权范围。日常员工办理不重复提交 H1。

## 6. 受控操作

### 员工办理前的实例登记

先隔离外部流量，核实服务就绪。使用独立运维管理 Key，通过受保护连接向 `/api/v1/admin` 下的路径发送 POST、JSON 和管理 Bearer。此处的步骤由运维办理。不要给 NocoBase 授予实例管理动作。首次涉及真实实例时停下，由现场负责人配置和确认目标。

1. 运维管理身份固定 `instance_id` 和 `instances` 范围，例如 `primary` 与 `["primary"]`，按需授予 `instance.status`、`instance.register`。调用 `/instances/status`，请求体为 `{}`。同时查看 `registered`、`enabled` 和 `version`。未登记的主实例也可能显示 `enabled=true`。健康探针和该字段都不能单独证明已登记。
2. 已登记且启用时核实实例配置，跳过登记。仅有旧版地址登记、尚无员工的环境沿用已确认地址，以实例标签作为目标，无需换钥或改库。未登记时人工核对 H1 有效期、`approved`、`live_read`、`read` 动作、运行号、独立候选摘要、规范化地址、实例和稳定的 `target_ref`，按[授权样例](../examples/approval.example.json)补齐操作者、授权、环境和配置版本。不要把员工邮箱或凭证写入目标引用。
3. 对未登记实例调用 `/instances/register`，示例为 `{"op_id":"register-primary-01","expected_version":0}`。每次新操作使用唯一操作号，响应丢失先查状态。同号重试保持原意图。登记保存本地地址约束和目标引用，不调用上游创建员工。需要核实管理员连通时另授予 `instance.probe` 并调用 `/instances/probe`，请求体为 `{}`。探测会访问上游，不会保存登记。
4. 复查状态，应有 `registered=true`、`enabled=true`，新登记版本为 1。日常办理可撤掉临时 H1 环境变量并重启服务。其他实例仍保留目录中规定的文件路径。仅保留[管理接入指南](RESOURCE_MANAGEMENT.md)中的员工动作，核对工号、邮箱、同一业务 Key 和模型配置结果。
5. 地址不符时先停止办理。误改地址可恢复登记时的正确配置。确定更换实例须按新标签、独立身份和新 H1 登记，禁止覆盖原记录。停用后如需恢复同一实例，由有 `instance.set` 权限的运维人员核对原目标，使用当前版本及有效 H1 重新启用。不要通过删库、删控制记录或修改 registry 解除冲突。

RM05 必须升级到 schema 007。恢复时同时核对实例、原主密钥、数据库与 registry。旧版不得加载动态授权。

### 原生凭证和身份

[管理开通与下游接入](RESOURCE_MANAGEMENT.md)列明许可、核查、候选和业务授权交接。服务保全获准签发的候选，回读原生记录并探测真实空间。历史条目缺少同版凭证与原生 Key ID 的关联依据时保留原件并对账，禁止补字段、重算绑定或重签。新库没有旧记录不能证明历史操作已完成。

- `tenant` 只向固定 API 写入 X-API-Key。
- `direct` 另需 subject_id 和 external_user_id，使用受信绑定生成 X-External-User-ID。
- `signed` 还需 signing_key，使用 HS256，受众 weknora，有效期 300 秒，tenant_id 与空间对应。私有签名材料由运维托管，未接外部 KMS。
- 变更凭证、私有 CA、抓取策略或绑定前先冻结相应连接。核验同一空间、更新清单与 secret_version，再用 `connection.resume` 提交当前版本和 proof_ref。更换实例或空间需建立新连接，重新授权。
- 动态员工无默认库。写前明确选择本人可写库，旧版 `verified_write_ids` 不能替代创建者或成员核验。

### 附件与网页

下游首选业务 REST 上传。受控命令也可通过运维适配器传入原始文件。只接受 PDF 与 DOCX，最大 20 MiB。引用绑定用户、应用、授权和连接，10 分钟失效。暂存正文加密写入数据库，取用与提交资格同事务清空密文。未使用或预检拒绝的暂存到期后由 30 秒周期任务清理。需按组织规定处理数据库备份和 WAL 中的历史密文。

```bash
wkg stage KEY_ID report.pdf < /secure/drop/report.pdf
```

也可从业务 REST 的 stage 模式获取同类引用。只将 attachment_ref 交给 MCP 工具。客户端不能发送网关本地路径。附件到适配器的交接由受控服务提供。协议验收使用标准客户端。不得让模型持有 CLI 权限。

网页工具默认隐藏。先独立核验实际 WeKnora 抓取进程的 DNS 重解析、内网阻断、重定向和出站策略，确保重定向被禁止且连接时复核目标地址。然后在受控资源记录设置精确 `url_hosts` 并将 `fetch_policy_verified` 设为 true。网关拒绝用户信息、查询串、片段、未授权端口、非公网解析和非 HTTPS。网关无法替上游保证实际出站行为，缺证时保持关闭。

### 写入、待核和追溯

写入承诺以数据库的 SENDING 预占记录为界。失去响应或明确结果前中断时，操作返回 SUBMISSION_UNKNOWN，相同操作不会自动重发。超过 4 分钟的 SENDING 由后台转 UNKNOWN，核对前必须确认旧进程和上游工作已经结束。显式 Idempotency-Key 同域同号不同内容拒绝，未提供时按内容指纹归并相同未决操作或 24 小时内的终态。重试不能改传输策略、重生成操作号或更换授权来规避核对。

```bash
echo '{"kid":"KEY_ID","op":"OP_ID","mode":"inspect"}' | wkg receipt
echo '{"kid":"KEY_ID","op":"OP_ID","mode":"verify","marker":"唯一测试标记","wait":true}' | wkg receipt
```

`verify` 分别查目标库、文档 ID 和正文标记。只读回同一新增文档后才标记已核实。对不明提交，运维核实原始证据后使用 `mode=accept` 和 `doc`，或 `mode=not-sent`。两者都需要 `evidence` 字段提供 64 位小写十六进制的独立证据摘要，网关检查格式和关联，不能独立证明人工结论。已证未提交时使用新意图再发。

```bash
wkg events --after 0 --limit 100
wkg metrics 2026-12-18T00:00:00Z 2026-12-19T00:00:00Z
(set -C && wkg checkpoint > checkpoint-new.json)
```

允许受信归档程序按序号拉取事件。持久归档成功后，将连续末条的 seq 与 checksum 以 JSON 传给 `wkg ack`。保留事件以供复核。指标只统计选定时间窗口内的业务请求。未核数反映当前存量，verified_ms 表示接受至读回确认的观测值，非精确上游索引耗时。

## 7. 可选 Docker 和 Compose 方案

保留 [Dockerfile](../Dockerfile)、[Compose](../compose.yaml) 和[管理配置覆盖](../compose.management.yaml) 的设计。业务配置只读，管理模式另挂载受控文件与可写 vault，端口默认回环。配置检查可用 `docker compose -f compose.yaml -f compose.management.yaml config --quiet`。沿用原 registry 前核对路径、内容和权限。若单独选用这一路径，需在目标环境验证镜像、挂载、日志和恢复，勿与原生服务同时占用同一端口或管理同一组凭证。**原生服务上线不强制构建镜像或启动 Compose。**

## RM05 逐员工切换

1. 先更新消费方，支持两代返回并显式提交目标库。使用本指南的 Linux/systemd 停流、备份、检查点、迁移和恢复流程升级到 007。禁止旧包接入 007。动态授权运行进程需要能读取该实例原有的 WKG_ADMIN_ENV_FILE 或实例目录指定的管理配置，以独立核验个人空间的当前成员。日常办理不需要 H1。不得把管理凭证交给客户端。
2. 以下命令只在已授权的现场窗口使用。使用服务虚拟环境及受控环境。preview 只读本地数据库和托管关系，remote_checked=false。versions 依次是 grant、个人 Key、连接和主体版本。仅对模板生成、来源清晰、无其他 Key 的个人授权执行。支持原单库双限制及从未启用的原始版本 1 预约。手工停用的授权不自动恢复。核对真实员工、原 Key、空间、成员、已授权共享和待定写回执。与上游只读目录比对预计新增和移除的 ID。若有手工限制、身份冲突或未决操作，先逐项核对。
3. apply 的四个参数必须逐项复制本次预览结果。事务内锁定并更新授权、Key 范围、绑定、控制记录与审计。切换不重新签发。超时先重复 preview，根据版本判断，不盲目重做。用原 Key 新开会话，核对 MCP 和 REST 的 own、shared 与拒绝项。
4. rollback 使用切换后重新核对的四个版本。恢复原限制可能重新开放旧管理员创建的库。若已撤权或不应恢复旧访问，停用授权并调查，禁止强制回滚。代码回退按升级前备份恢复到隔离库，再对账。

示意命令中的工号、版本均须替换。只执行当前步骤。

    python -m wkg.infrastructure.employee_scope preview EMPLOYEE_NO --instance primary
    python -m wkg.infrastructure.employee_scope apply EMPLOYEE_NO --expected G K C S
    python -m wkg.infrastructure.employee_scope rollback EMPLOYEE_NO --expected NEW_G NEW_K C S

现场排查时区分无库与目录不完整。先看请求号、访问模式、实例配置和成员核验，再核对上游目录字段、权限和受控日志。不要记录管理登录、业务 Key、模型 Token 或文档正文。监测成员核验延迟、上游登录限流、SCOPE_INCOMPLETE 和 ACCESS_DENIED。上线前实测并发和时延。
