# WeKnora Gateway 0.3.0rc3

本包以 [master · 80b0b00](https://github.com/smc-copilot/weknora-gateway/commit/80b0b00065fd0483768be216f11703919975b103) 的 RC2 为增量起点。开发、测试、构建和 Compose 从仓库根目录运行。数据库结构继续使用 005。正式发布仍待独立验收。

## 1. 开发入口

| 任务 | 入口 |
|---|---|
| PyCharm 启动和断点 | [main.py](src/wkg/main.py) · [WKG Local](.run/WKG-Local.run.xml) · 见下方步骤 |
| 生产进程 | [server.py](src/wkg/server.py) 导出 `wkg.server:app`，[bootstrap.py](src/wkg/bootstrap.py) 组装依赖 |
| MCP 与业务 REST | [MCP](src/wkg/interfaces/mcp.py) · [8 个工具](src/wkg/interfaces/tools.py) · [业务 REST](src/wkg/interfaces/rest.py) · [共用的知识读写入口](src/wkg/application/knowledge.py) |
| 管理 REST | [25 个操作](src/wkg/interfaces/admin.py) · [动作分派](src/wkg/application/management.py) · [邮箱开通与空间 Key](src/wkg/application/workspace.py) · [模型配置](src/wkg/application/models.py) |
| 领域和原生接口 | [领域规则](src/wkg/domain/) · [应用端口](src/wkg/application/ports.py) · [WeKnora](src/wkg/weknora/) |
| 计费、审计和数据库 | [计费归属](src/wkg/infrastructure/billing.py) · [审计](src/wkg/infrastructure/audit.py) · [数据库](src/wkg/infrastructure/database.py) · [SQL](src/wkg/migrations/) |
| 测试和验收 | [33 条 REST 契约](docs/rest-v1.openapi.json) · [协议与资源管理用例](tests/test_modules.py) · [验证范围和门禁](VERIFICATION.md) |

应用进程保持单体。业务 REST 和 MCP 共用授权、选库、回执、计费归属和审计。管理 REST 有独立的凭证及授权范围。下游应用只使用网关业务 Key。直接共享只读，DEF-002 沿用拒绝。LLM 网关负责实际计费。

### 1.1 在 PyCharm 单进程调试

用 PyCharm 打开有 `pyproject.toml` 的项目根目录。解释器选择 Python 3.12 的项目虚拟环境。将 `src` 标记为 Sources Root 可改善 IDE 导航。开发入口自己定位源目录，无需安装项目 wheel。以下为 Windows PowerShell 示例，已设置好解释器时可以跳过建环境步骤。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
if (-not (Test-Path .env.local)) { Copy-Item .env.local.example .env.local }
```

本机 PostgreSQL 16 需有一个由专用本地账号拥有的空库 `wkg_local`。例如在独立开发实例的 psql 中以具备创建权限的账号执行下列一次性操作。已有专用空库及角色时跳过。

```sql
CREATE ROLE wkg_local LOGIN;
\password wkg_local
CREATE DATABASE wkg_local OWNER wkg_local;
```

在根目录 `.env.local` 只填写 `WKG_LOCAL_DATABASE_URL`。使用 `127.0.0.1`，URI 中的特殊字符需百分号编码。首次执行以下命令，创建 schema 005 和只读演示数据。已存在的本地目录或非空 public schema 会触发拒绝。启动时不会自动初始化、迁移或清库。

```powershell
.\.venv\Scripts\python.exe src\wkg\main.py --init-db
```

选 `WKG Local` 后点击 Debug，也可以直接在 `src/wkg/main.py` 右键 Debug。工作目录可设为 `src/wkg`。如 IDE 未自动识别共享配置，直接选该文件，参数留空。服务只侦听 `127.0.0.1:18080`，单进程，无 reload。启动断点设在 `server.lifespan`，请求断点可用 `interfaces/rest.handle`、`application/knowledge.Knowledge.execute`、`weknora/knowledge.Native._request`。

```powershell
Invoke-RestMethod http://127.0.0.1:18080/readyz
.\.venv\Scripts\python.exe scripts\smoke.py --endpoint http://127.0.0.1:18080/mcp --key-file .local\wkg\business.json
$token = (Get-Content -Raw .local\wkg\business.json | ConvertFrom-Json).business_key
Invoke-RestMethod http://127.0.0.1:18080/api/v1/knowledge/bases -Method Post -Headers @{Authorization="Bearer $token"} -ContentType 'application/json' -Body '{}'
Remove-Variable token
```

演示库只模拟列出一个知识库。上游使用进程内 MockTransport，其他上游请求拒绝。演示业务 Key 有效 30 天，`.local/wkg/` 存放本机调试凭证，勿提交、共享或用于运行环境。管理端没有附带任何授权。邮箱开通与四类模型的成功断点可在独立可销毁测试库调试 `tests/test_modules.py` 的 `test_email_and_model_replay`、`test_simultaneous_ensure_two_staff`，前置条件见 [验证说明](VERIFICATION.md)。严禁把调试库或运行库交给测试夹具。

### 1.2 合并提示

- 目录迁移涉及旧文件删除。优先从随包的 Git bundle 在独立工作树验证，避免将两组包同名文件混放。原库的 `src/.env`、`src/private/` 和 registry 不随 Git 自动迁移。原 `src/docs/baseline/` 留作历史冻结输入。交付 ZIP 中的 `SHA256SUMS` 覆盖交付文件。
- 保留 `wkg.server:app`、`wkg` 命令和 `python -m wkg.cli`。旧的内部 Python 导入转发已移除。原 `wkg.bootstrap.http:app` 改成 `wkg.server:app`，`wkg.core` 的数据库与审计函数分别进入 `wkg.infrastructure.database`、`wkg.infrastructure.audit`。旧 `wkg.workspace` 的组合入口位于 `wkg.bootstrap`。自有脚本需更新导入。
- Compose 工程名沿用 `weknora-gateway`。相对挂载移到项目根目录下的 `private/`，部署前请显式核对原卷、主密钥、DSN 与 registry 的绝对路径。已经升级到 005 的 RC2 不需要重新建库、开通或签发。保持旧部署目录可回退。

## 2. 安装与数据库

### 2.1 安装

在 Linux 和 Python 3.12 下执行。命令从仓库根目录运行。部署选择 wheel，依赖由锁文件提供。

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
```

使用交付 ZIP 时先在解压目录校验 `sha256sum -c SHA256SUMS`，然后安装其中的 `dist/weknora_gateway-0.3.0rc3-py3-none-any.whl`。从 Git 仓库独立构建时可执行 `python -m pip wheel --no-deps --no-build-isolation -w dist .`。安装时指定实际 wheel 路径。

```bash
python -m pip install --no-deps "$WKG_WHEEL"
python -m pip check
wkg tools
```

源码和制品需与本次候选摘要一起复核。自行修改、重建或提交合并后要重新固定最终候选。

### 2.2 服务配置

使用同一服务账号。POSIX 下私有目录权限为 0700，私有文件为 0600。建议把主密钥、数据库连接串、管理策略和审批文件以只读方式挂载。只给存放 registry 的专用目录写权限，因为需要原子替换及文件锁。不要让外部用户写入这些文件，勿记录 Authorization、管理请求体、业务 Key 首次交付响应和凭证文件。

| 变量 | 内容 |
|---|---|
| `WKG_DATABASE_URL_FILE` | 只含 PostgreSQL DSN 的私有文件。也支持 `WKG_DATABASE_URL`。不会回退读取 `DATABASE_URL` |
| `WKG_MASTER_KEY_FILE` | 原有实例沿用原主密钥。只在新库用 `wkg master` 生成并私下保存。也支持 `WKG_MASTER_KEY` |
| `WKG_REGISTRY` | 空间凭证文件的绝对路径。全新实例可由开通流程在已有私有目录内创建。含原生空间 Key 明文，按秘密保管 |
| `WKG_ADMIN_POLICY_FILE` | [管理调用方策略](examples/admin-policy.example.json)，默认禁用。文件只存摘要和授权范围 |
| `WKG_ADMIN_ENV_FILE` | 人工维护的 [实例环境文件](.env.example) 的绝对路径，读 WeKnora 四项、可选 `WEKNORA_API_KEY_NAME` 和模型模板。该文件不自动注入服务进程 |
| `WKG_RUN_ID`、`WKG_APPROVAL_FILE` | 对应本轮运行 ID 和 [H1 授权记录](examples/approval.example.json)。样例已禁用且过期 |
| `WKG_CANDIDATE_DIGEST` | 管理进程由部署方固定的候选清单摘要。与 H1 文件中的 `candidate_ref` 严格相等，禁止从请求或该文件反填。业务端不用设置 |
| `WKG_CONFIRMED_BASE_URL`、`WKG_CA_FILE` | 可选。业务连接固定的 WeKnora 实例，以及私有 CA 证书路径 |

示例只设置路径，未生成凭证或授权。

```bash
umask 077
export WKG_DATABASE_URL_FILE=/srv/wkg/private/dsn
export WKG_MASTER_KEY_FILE=/srv/wkg/private/master
export WKG_REGISTRY=/srv/wkg/vault/registry.json
export WKG_ADMIN_POLICY_FILE=/srv/wkg/private/admin-policy.json
export WKG_ADMIN_ENV_FILE=/srv/wkg/private/instance.env
export WKG_APPROVAL_FILE=/srv/wkg/private/approval.json
wkg config-check --env-file "$WKG_ADMIN_ENV_FILE"
```

`config-check` 只核对实例四项的本地格式。准备实例配置、运行 ID 和授权属于现场人工步骤。没有本轮授权时停在这里，不尝试真实连接。请勿把任何真实值发送到聊天或写进仓库。

### 2.3 新装和旧库升级

- **新库**使用空的专用数据库和已私存的主密钥。依次执行 `wkg migrate`、`wkg schema`。新库版本应为 5。在受控环境经授权后才执行 `wkg open`。无检查点的首次开放要求审计表为空。
- **旧库**先停流量并排空写入。旧程序执行 `wkg close`，然后 `wkg checkpoint > checkpoint.json`。保留原库一致性备份、原主密钥、旧程序、registry、检查点。停止旧进程，切换到新包，使用原主密钥和同一数据库角色依次执行 `wkg migrate`、`wkg schema`。确认版本 5、连接及历史操作，再在隔离业务流量的条件下执行 `wkg open --checkpoint checkpoint.json`。执行下节的计费核对后才能恢复付费业务。
- **影响**　005 新建模型版本、使用归属及管理操作表。存量连接不会自动取得计费确认。检索和三种新增操作缺少匹配的归属记录会返回 `BILLING_NOT_READY`。列库、文档列表、正文和解析状态仍按原授权检查。冻结恢复改变连接版本，模型重新下发改变模型版本，都要重新确认归属。
- **回退**　停止流量。用旧程序和升级前备份恢复到隔离数据库，核对检查点、registry 和撤权结果。已发生的远端签发、用户变更、模型轮换及业务写入必须逐项核对，恢复本地数据库无法撤销它们。不要让旧程序直接操作版本 5。

受控启动命令为 `uvicorn wkg.server:app --host 127.0.0.1 --port 8765 --workers 1 --no-access-log --no-proxy-headers`。`GET /healthz` 为进程存活，`GET /readyz` 检查服务是否可接收请求。仅对业务网络开放 `/mcp` 和 `/api/v1/knowledge/*`。管理接口应限制在管理网络并使用受保护的传输。

项目根目录中的 `compose.yaml` 默认只挂载只读业务配置。可选 [管理覆盖文件](compose.management.yaml) 将 `private/admin` 只读挂载并单独挂载可写 `private/vault`。启用前应核对原 registry 的路径、完整内容、权限和归属，使用同一份受控数据。用 `docker compose -f compose.yaml -f compose.management.yaml config --quiet` 检查组合配置。Compose 未在本次环境实跑。

## 3. 资源管理的调用顺序

新员工或现有员工可按[RM-01 开通和下游接入说明](docs/RM01-Integration.md)使用 `workspaces/onboard`，一次完成下表步骤 1 和 2。请求只提交员工邮箱及唯一操作号，管理方须具备 `workspace.onboard`、`workspace.ensure`、相应邮箱和连接权限。缺用户时另需受信开户记录、`user.create` 及本轮许可。成功后从步骤 3 继续。按原操作号调用 `resources/status` 只读查询。

已注册员工只需提供注册邮箱。历史脚本 `scripts/configure.py` 供人工接管既有凭证时参考，正常邮箱开通无需手填空间 ID、空间 API Key、proof_ref，也无需调用旧的 `resource-handoff`。

全部为 `POST /api/v1/admin/...`，使用 `Content-Type: application/json` 和独立 `Authorization: Bearer <管理令牌>`。在安全终端用 `wkg admin-key` 一次生成新管理令牌和 SHA-256 摘要，输出重定向到新建的私有交付文件。管理系统保管 `admin_key`，服务端策略文件只填写 `sha256`。管理令牌与上游 Admin JWT 相互独立。

每个管理方独立配置 `actor`、`enabled`、有时区的 `expires_at`、`actions` 和所需的 `emails`、`accounts`、`subjects`、`connections`、`apps`、`users`、`independent_spaces`。以 OpenAPI 管理操作的 `summary` 作为动作名。按需列出资源和动作，示例仅包含 `workspace.resolve`。动作和独立空间需逐项列出。新取得的连接 ID 应纳入该管理方的连接范围。

| 步骤 | 管理路径 | 核实结果 |
|---|---|---|
| 1 | `users/create` | 只在获准创建新用户时单独调用。已注册员工直接按邮箱办理。创建后回查个人空间和 owner，生成的登录口令不通过本接口返还 |
| 2 | `workspaces/resolve`、`workspaces/ensure` | 两者只接收 `{"email":"employee@example.org"}`。核对唯一有效用户、个人空间、owner、管理员权限、平台目标。按范围办理空间 Key，托管、探测和绑定后读回 `CONNECTION_BOUND` 与 `connection_ref` |
| 3 | `subjects/sync`、`subjects/enable` | 同步企业稳定主体并启用。后续 `subject_id` 对应该主体，`connection_id` 使用第 2 步返回的 `connection_ref` |
| 4 | `models/configure`、`models/status` | 接收该员工的模型供应商 Key，回查四个默认用途。`CONFIGURED` 和 `confirmed_defaults=4` 仅说明配置回读通过 |
| 5 | `billing/confirm` | 受信管理方核对外部账户及实际配置后登记外部凭据引用。可在业务 Key 激活前完成 |
| 6 | `grants/preview`、`grants/publish` | 按主体、连接、库范围和读写能力发布授权。空间 Key 的签发范围与应用授权分别控制 |
| 7 | `keys/issue`、`keys/acknowledge` | 仅首次签发返回业务 Key。收到后确认激活。重放签发不会再次返回明文。`keys/rotate` 轮换的是业务 Key |
| 8 | `billing/usage` | 按主体和连接分页读取 WKG 使用记录。返回 `WKG_ACCESS_ONLY`，金额和实际模型消耗由 LLM 网关提供 |

- **授权**　涉及原生管理操作时必须有匹配的本轮 H1 记录，含 `approved`、`live_read`、`run_id`、`candidate_ref`、`environment_ref`、`actor_ref`、`approval_ref`、`target_ref`、`config_version`、UTC `expires_at`、`base_url` 与非重复 `actions`。`read` 只允许核验。首次发空间 Key 需 `provision` 及明确的 `issue_scope`，例如 `{"mode":"selected","kb_ids":["kb-a"]}`。`all` 须显式批准。`bind` 允许绑定。需要摄入能力另设 `allow_ingest=true`。模型写入、建用户、建独立空间、改成员需逐项授权对应的 `model.configure`、`user.create`、`space.create`、`member.add`、`member.role`、`member.remove`。
- **个人空间和独立空间**　未找到个人空间时停止。`spaces/create` 建独立空间，管理员是初始 owner。成员管理只对策略列明的独立空间开放。禁止拿独立空间冒充个人空间。
- **版本与失败**　主体、连接、授权和业务 Key 变更提交 `op_id`、`id`、`expected_version`，新建使用 0。响应丢失先用同一操作 ID 和相同内容核对。`PROVISION_UNKNOWN`、`RECONCILE_REQUIRED`、`CONFIRM_PENDING` 时先查上游和本地结果，不要更换操作 ID 盲目重发。`resources/status` 可查 `subject`、`connection`、`grant`、`key` 及当前管理方的 `operation`。部分不明结果仍需人工对账。
- **员工模型**　`MODEL_BASE_URL` 和四个名称取自环境文件，`MODEL_API_KEY` 在员工路径忽略。请确认实际向量维度并填写 `MODEL_EMBEDDING_DIMENSION` 或由管理系统提供 `embedding_dimension`。模板中的 HTTP 地址沿用现有示例，实际传输可能暴露供应商 Key，投用前需确认受保护的链路和 WeKnora 原生地址限制。对话与视觉同名时以一条声明视觉支持的模型承载两个默认项。实际多模态能力需另验。
- **计费**　管理方提供稳定主体、计费账户引用 `billing_ref`、分配引用 `allocation_ref` 和外部佐证引用 `evidence_ref`。WKG 只登记受信调用方提交的引用，不会读取外部账单核实真伪。旧空间已在外部核实且尚无网关管理的模型版本时，使用 `revision=0`。新配置从 1 开始。换 Key 需要新的 `op_id`、下一版本和新的 `allocation_ref`。检测到模型配置漂移时停止消费类操作，需处理后重新核实。网关不会为每次知识请求实时扫描远端模型配置，不会给已有库重建索引，也不会在 LLM 网关发起扣费。
- **下游边界**　下游只拿业务 Key。不可提交管理令牌、原生 API Key、空间 ID、模型 Key 或计费身份。直接共享只读，范围不完整时 DEF-002 继续拒绝。写入重试应沿用同一 `Idempotency-Key`。网页策略缺证时保持关闭。

### 模型下发示例

管理系统从自己的密钥管理设施注入 `api_key`。以下字段为接口形状示例，尖括号占位不能作为真实输入。假设服务端已配置实际向量维度。

```json
{
  "email": "employee@example.org",
  "subject_id": "staff-001",
  "billing_ref": "acct-001",
  "allocation_ref": "alloc-001-v1",
  "op_id": "model-001-v1",
  "revision": 1,
  "api_key": "<由上游管理系统注入>"
}
```

`billing/confirm` 使用本次实际 `connection_id` 和 `connection_version`，同一 `subject_id`、`billing_ref`、`allocation_ref`、`revision` 以及独立 `evidence_ref`。端到端请求体、调用先后和断言可直接查看 `test_full_management_business_lifecycle`。

## 4. 本次交付边界

管理链路针对单个 `primary` 实例和员工个人空间。自动办理空间 Key 仅接受明确的 `tenant` 身份模式，未知、direct 及 signed 的新签发保持关闭。沿用已有连接的兼容读取逻辑。原生空间 Key 的自动轮换、多实例调度、跨主机 registry 同步、已有知识库迁移、LLM 账单抓取和直接扣款均未包含。模型拓扑从同名合用改成两条独立模型或反向切换，需要另行迁移。真实效果和发布条件见 [验证记录](VERIFICATION.md)。
