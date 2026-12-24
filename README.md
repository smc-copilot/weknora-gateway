# WeKnora Gateway

通过统一的业务 Key 使用员工的 WeKnora 知识库。业务系统走 REST 或 MCP，管理系统通过独立接口开通员工、管理空间模型与授权。直接共享只读。模型用量和费用由外部模型服务处理。

**[文档首页](docs/README.md)** · [产品范围与阶段基线](docs/PRODUCT.md) · [验证记录和发布状态](docs/RELEASE.md)

| 使用者 | 入口 |
|---|---|
| 业务开发 | [列库、上传、检索、读回](docs/API_CONTRACTS.md) · [OpenAPI](docs/rest-v1.openapi.json) · [MCP 工具](docs/tools.json) |
| 管理系统开发 | [NocoBase 两次调用、员工 Key 回传和空间凭证管理](docs/RESOURCE_MANAGEMENT.md) |
| 运维 | [Linux 安装、systemctl、监控与恢复](docs/OPERATIONS.md) · [服务单元](deploy/systemd/weknora-gateway.service) |
| 网关维护者 | [源码导航](docs/ARCHITECTURE.md) · [开发约束](AGENTS.md) · [历史索引](docs/archive/README.md) |

默认部署为 Linux 安装 wheel，systemd 管理服务。保留 Docker 和 Compose 方案，原生服务上线无需启动容器。开发调试步骤如下，勿用于生产。

## 在 PyCharm 单进程调试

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

在根目录 `.env.local` 只填写 `WKG_LOCAL_DATABASE_URL`。使用 `127.0.0.1`，URI 中的特殊字符需百分号编码。首次执行以下命令，创建 schema 007 和只读演示数据。已存在的本地目录或非空 public schema 会触发拒绝。启动时不会自动初始化、迁移或清库。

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

演示库只模拟列出一个知识库。上游使用进程内 MockTransport，其他上游请求拒绝。演示业务 Key 有效 30 天，`.local/wkg/` 存放本机调试凭证，勿提交、共享或用于运行环境。管理端没有附带任何授权。邮箱开通与四类模型的成功断点可在独立可销毁测试库调试 `tests/test_modules.py` 的 `test_email_and_model_replay`、`test_simultaneous_ensure_two_staff`，前置条件见 [验证说明](docs/RELEASE.md)。严禁把调试库或运行库交给测试夹具。
