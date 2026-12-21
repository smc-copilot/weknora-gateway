# 历史运行手册

> 当前包为 0.3.0rc3。请先看[安装、迁移和空间模型说明](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/README.md)。本次数据库版本为 6，下面保留 0.2.0 的历史说明。


本次 D1 修复显式目标拒绝后的附件清理，支持数据库 001 → 002 顺序升级，并检查 POSIX 上 registry 与 DSN 文件权限。共享库仍为只读。正式验收和真实上游联调待完成。

**已有 0.1.0 实例升级**。先停止业务流量，确认无在途写入。使用旧版本执行 `wkg close` 和 `wkg checkpoint > checkpoint.json`，安全保存检查点、原主密钥、配置及一致数据库备份。使用同一应用用户，确保 registry 和 DSN 文件仅所有者可读写。安装 0.2.0 后执行 `wkg migrate`，以 `wkg schema` 核对版本 2，再执行 `wkg open --checkpoint checkpoint.json`。验证就绪、授权和撤权，再恢复流量。若开放流量前需回退，用旧程序和隔离恢复的旧库复核检查点与撤权。不要对版本 2 数据库直接运行旧版。已发生新写入或授权变化时先对账。

面向 Octop、Hermes Agent 和 Dify 的独立 MCP 服务。应用只保存网关地址和网关业务 Key。网关根据主体、应用、授权、连接和上游实时可见范围决定是否可以执行操作。调用方无需空间 ID。共享空间只开放直接共享库的查询与阅读。

本包供第一阶段开发、部署验证和联调。初始版本采用 Python 3.12、FastAPI、MCP SDK 类型与客户端、HTTPX、PostgreSQL 16 与 psycopg 3。迁移和行锁使用显式 SQL。采用独立工程，未依赖 Dispatch 进程、旧 R3 服务或门户。第二阶段平台资源 Key、资源管理 REST 和 NocoBase Portal 尚未开放。

| 需要做的事 | 入口 |
|---|---|
| 从空环境部署、创建连接 | 本文第 1～3 节 |
| 接入应用、轮换、附件、回执、恢复 | [操作手册](https://github.com/smc-copilot/weknora-gateway/blob/233ee84e733be2e10d7fbe3d8b3f66d46e6481e0/docs/OPERATIONS.md) |
| 核查源码复用和第三方许可 | [复用清单](REUSE.md) |
| 对照需求、判定交付缺口 | [一期实现与验证记录](VERIFICATION.md) |
| 阅读八个工具的参数约束 | [工具 Schema](../tools.json) |
| 查阅冻结输入 | [产品蓝图](../../src/docs/baseline/BP-WKG-v2.1.md) · [阶段基线](../../src/docs/baseline/SB-WKG-v2.1.md) · [原交付索引](../../src/docs/baseline/DI-WKG-v2.1.md) |

## 1. 使用 Compose 启动新环境

从解压后的工程根目录运行。需要 Linux、Python 3、Docker Compose v2、可访问的 Python 包源及 WeKnora HTTPS 地址。默认仅监听宿主机 `127.0.0.1:8765`。Compose 提供一套新的 PostgreSQL 实例，无需连接 WeKnora 自身数据库。若已有 PostgreSQL，可采用第 4 节。

先在 WeKnora 管理端核对空间 ID、API 权限、密钥可见库及身份模式。用独立的空间密钥。由管理员在受控终端运行一次配置助手，密钥以隐藏输入方式写入宿主机私有文件。端点以 `/api/v1` 结尾。示例中的 `proof1` 是本次登记的受控资源引用。

```bash
umask 077
python3 scripts/configure.py
docker compose config --quiet
docker compose build gateway
docker compose up -d --wait db
docker compose run --rm --no-deps -T gateway wkg migrate
docker compose run --rm --no-deps -T gateway wkg open
docker compose up -d --wait gateway
curl --fail http://127.0.0.1:8765/readyz
```

只有首次空库执行不带检查点的 `open`。以后正常重启直接执行 `docker compose up -d --wait`。请保护 `private/`、`.env` 和数据库备份。数据库口令文件需供 PostgreSQL 容器读取，父目录限制为宿主机所有者可访问，禁止放入共享盘。不要把任何业务密钥交给模型。已有同名部署请先核对项目名、数据卷与端口。

内部 CA 可将 PEM 放入 `private/app/ca.pem`，在 `.env` 写入 `WKG_CA_FILE=/config/ca.pem` 后重建网关容器。公共证书保持默认。没有关闭 TLS 校验的选项。

## 2. 签发并确认一把业务 Key

先使用只读身份验证。下面的命令允许该身份访问当前连接可见的自有与直接共享知识库。生产环境需要限库时加一个或多个 `--kb 实际知识库ID`。`direct` 或 `signed` 模式要求 `--subject` 等于登记的受信主体。

```bash
python3 scripts/enroll.py --compose --subject employee01 --app hermes --shared
```

输出两个路径。第一个 JSON 内的 `business_key` 仅交付给该用户对应客户端的凭证存储。第二个文件以 `.ack.json` 结尾，只含确认指令。**受信接收方确认收到后**，把下面的占位文件名替换为实际确认文件。

```bash
docker compose run --rm --no-deps -T gateway wkg apply < private/delivery/KEY_ID.ack.json
docker compose run --rm --no-deps -T gateway wkg inventory
```

确认前该凭证不可用。密钥交付后按组织规范移除交付明文副本。交付不明时撤销，再以新后缀签发。脚本通过离散操作依次创建主体、启用、绑定、授权、签发，部分完成时保留已提交步骤。相同操作号与参数可重查，修改授权请走版本化命令。

单独建立允许写入的验证身份。将下例中的 `OWN_ID` 换成已确认支持新增的自有文档库 ID，`SHARED_ID` 换成直接共享库 ID。没有共享库时去掉对应 `--kb` 和 `--shared`。不要授予原本只读的制度助手写权限。

```bash
python3 scripts/enroll.py --compose --subject employee01 --app octop-sandbox \
  --shared --write --kb OWN_ID --kb SHARED_ID --default OWN_ID
```

应用级身份示例使用 `--kind application --subject dify-policy --app dify`。共享应用只代表应用。用户要访问各自私人空间时分别签发业务 Key，禁止通过工具参数模拟最终用户。

## 3. 客户端设置与探测

| 项目 | 值 |
|---|---|
| 传输 | MCP Streamable HTTP，JSON 响应，单进程 |
| 生产地址 | `https://你的网关域名/mcp` |
| 认证 | `Authorization: Bearer <网关业务Key>`，每次请求携带 |
| 会话 | SDK 协商版本并保留 `Mcp-Session-Id` 和 `MCP-Protocol-Version` |
| 工具 | 只读 5 项。可写加文本、附件。网页需先完成抓取侧策略验证，启用后共 8 项 |

生产由可信反向代理终止 HTTPS，透传上述请求头及响应会话头。关闭凭证明文日志、请求体日志和 POST 重试。显式 Origin 必须匹配 `WKG_ORIGINS` 的逗号分隔精确清单。其他主机或容器不能使用它们自己的 127.0.0.1 访问此网关。配置样例见 [客户端样例](../../examples/clients.md)。

使用装好依赖的 Python 运行只读探测，按提示输入网关业务 Key。脚本不打印文档正文或凭证。没有本地依赖时可直接在应用容器用官方客户端探测。

```bash
python scripts/smoke.py --endpoint http://127.0.0.1:8765/mcp
# 或者使用容器内 Python
docker compose exec gateway python /app/smoke.py --endpoint http://127.0.0.1:8080/mcp
```

## 4. 使用独立 PostgreSQL 与 wheel

准备一个空的专用数据库，在 public 模式给非超级用户 USAGE、CREATE 和建表权限。首次安装及后续运行使用同一数据库角色。依赖锁定以 Python 3.12 Linux 环境为准。本包包含本项目 wheel，第三方依赖需从包源安装。

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-deps dist/weknora_gateway-0.2.0-py3-none-any.whl
python -m pip check
umask 077
mkdir -p private/app
wkg master > private/app/master
export WKG_MASTER_KEY_FILE="$PWD/private/app/master"
export WKG_DATABASE_URL_FILE="$PWD/private/app/dsn"
export WKG_REGISTRY="$PWD/private/app/registry.json"
export WKG_ACTOR=operator01
```

仅新环境生成一次 master。重启、迁移、恢复时保留原文件。把实际 PostgreSQL DSN 通过安全方式写入 `private/app/dsn`。参照 [资源配置示例](../../examples/registry.example.json) 在私有目录创建 registry.json，按实际情况保留所需资源项并替换示例字段。此处不使用 Compose 的 db 主机名。

```bash
wkg migrate
wkg open
uvicorn wkg.server:app --host 127.0.0.1 --port 8765 --workers 1 --no-access-log --no-proxy-headers
```

第二个终端加载相同环境。使用第 2 节签发脚本时去掉 `--compose`，把 `docker compose run --rm --no-deps -T gateway wkg` 换成 `wkg`。检查 `/healthz` 只说明进程存活，`/readyz` 检查数据库开放状态。实际授权与上游连通性由 `scripts/smoke.py` 核验。
