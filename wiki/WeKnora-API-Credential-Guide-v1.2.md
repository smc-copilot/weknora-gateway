# WeKnora 管理员 JWT、空间 Key 与平台 Key 接入基线

资料库 v1.2 · 2026-12-22 · 本次沿用 0.9.1 相同提交。下方原稿的日期与版本号保留用于追溯。

**业务调用补充**　若授权覆盖自有及直接共享库，空间 Key 可仅授予 `retrieve` 并保持库 ID 白名单为空。检索时显式传入目标库 ID。若 Key 已限定本方库，外部共享库不能直接追加。见同包共享指南第 1 至 4 节。

**Work Knowledge · 2026-12-18 · v1.0（源码核对稿）**  
面向 NocoBase Portal、Octop、Hermes 及后续服务端调用方。本篇保留 62 条常用接口的说明，配套 v1.2 矩阵合并后共 200 条。本文只分析原生 REST API，MCP 端点令牌和 Embed 通道凭据另行管理。

## 1　先按动作分配凭据

**开户要用系统管理员 JWT，日常检索优先用受限空间 Key，跨空间自动化可评估平台 Key。** 系统管理员、跨空间访问者、实际空间 Owner 是三个独立条件。当前项目要求核实签发人是目标空间的实际 Owner，缺少该身份时只暂停空间 Key 签发。

| 维度 | 管理员 JWT | 空间 API Key | 平台 API Key |
|---|---|---|---|
| 身份来源 | 管理员账号登录后取得的用户访问令牌 | `scope_type=tenant`，绑定单一 `tenant_id` | `scope_type=platform`，不绑定特定租户 |
| 请求头 | `Authorization: Bearer <access_token>` | `X-API-Key: <workspace_key>` | `X-API-Key: <platform_key>` |
| 目标空间 | 对员工空间显式设置 `X-Tenant-ID`，必须有访问权 | 通常省略该头，若提供须与绑定空间一致 | 空间接口必须指定该头，少量全局路径例外 |
| 权限依据 | 系统管理员属性、空间角色、跨空间授权、资源权限 | `full_access` 或显式能力，可限制知识库 ID | 必须显式授权，可选系统级及空间级能力。无全权模式 |
| 凭据管理者 | 登录账号管理会话 | 原生 Owner 级路由，项目要求实际 Owner 签发 | 已登录的 SystemAdmin |
| 适合 | 平台员工开户、Key 管理、人工身份核验 | 单空间检索、问答、入库或授权的后台处理 | 跨空间模型维护、成员核验、平台运维 |
| 主要限制 | SystemAdmin 本身不授予跨空间权限 | 不能切换到其他空间，不能管理两类 Key | 不能管理员工账号，不能管理两类 Key，不能成为员工身份 |

[官方 API 总览](https://github.com/Tencent/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/website-docs/04-api/01-api-overview.md) 的认证说明与 [认证实现](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L411)、[Key 范围类型](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L14) 交叉核对。平台创建接口只接收名称、能力、到期时间，未暴露限制目标空间 ID 列表或知识库白名单的字段。[平台创建请求](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/system.go#L108) · [前端能力组合](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/config/apiKeyCapabilities.ts#L97)

### 1.1　请求如何判定

1. **选择凭据。** 外部请求先尝试 Bearer。JWT 验证失败时仍可能转向 `X-API-Key`。JWT 已验证但目标空间无权访问时，该分支直接结束。每次请求仅携带一种主凭据，禁止失败后静默切换身份。[认证顺序](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L157)
2. **选择空间。** 平台 Key 只在 `/system/admin` 及其子路径、`GET /tenants/all`、`GET /tenants/search`、`POST /tenants` 可以省略空间头。免填空间头不代表该路由已向平台 Key 开放。[例外清单](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L482)
3. **检查路由。** API Key 按 HTTP 方法与路由模板查表，未登记即拒绝。先校验平台专属约束，再检查空间全权或任一允许的能力。空间 Key 即使全权也不能调用平台专属或未登记路径。[统一门控](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/api_key_gate.go#L130) · [路由挂接](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router.go#L264)
4. **检查对象。** 再核目标空间、知识库、资源归属和会话主体。路径含空间 ID 时，项目要求路径 ID、业务绑定和本次目标空间一致，即便原生跨空间管理员可通过例外检查。[路径核验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/access.go#L152) · [知识库授权](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/access/knowledgebase.go#L95)

### 1.2　三个容易混淆的管理员条件

| 条件 | 核验方法 | 能证明的内容 |
|---|---|---|
| SystemAdmin | 管理员 JWT 调 `GET /auth/me`，检查 `data.user.is_system_admin` | 平台用户管理与平台 Key 管理身份 |
| 跨空间访问者 | 同请求检查 `data.user.can_access_all_tenants`，源码合并账号属性和全局开关 | 对未加入工作空间的访问条件。仅管理已加入空间时可依实际角色 |
| 实际 Owner | `GET /tenants/:id/members` 逐页查 `data.members`，核对 `user_id`、`active` 与 `owner` | 指定账号是目标空间实际 Owner。员工与管理账号必须分别核对 |

[用户信息](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/auth.go#L679) · [跨空间判定](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/access.go#L71) · [临时 Admin](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L828) · [原生角色例外](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/rbac.go#L68) · [成员响应](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant_member.go#L137)

原生跨空间管理员可能取得临时 Admin，并经角色例外通过 Owner 级路由。RBAC 未强制时部分角色门控也可能放行。**接口成功不能证明签发人有实际 Owner 成员记录。** 两种机器 Key 也能通过 `GET /auth/me` 的路由检查，平台 Key 此处还须带目标空间。只在明确使用登录 JWT 时将该响应作为管理账号身份凭据。[auth/me 声明](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L263) · [机器主体构造](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L545)

## 2　按附件执行个人空间初始化

附件《WeKnora 管理员身份与个人空间管理接入要求》v1.0 是本项目操作规则。下表保留其约束。所有相对路径以 `/api/v1` 为前缀。

| 步骤 | 本项目采用的身份与调用 | 通过标准或异常分支 |
|---|---|---|
| 1. 管理身份 | 原生管理员登录，再用 JWT 请求 `GET /auth/me` | 完成开户需 SystemAdmin。管理未加入的员工空间另需有效跨空间权限。管理账号应启用并可解析出工作空间 |
| 2. 员工核对 | SystemAdmin JWT 调 `GET /system/admin/users`，缺失时才 `POST /system/admin/users/create` | 优先核对已绑定用户 ID。列表读取顶层 `users / has_more`，用 `offset / limit` 分页。新建 201，已有 200，身份冲突 409 停止。创建响应为顶层 `user`，另可能含 `generated_password`，不得写入日志 |
| 3. 个人空间 | 读取员工的 `user.tenant_id`。部署策略应为 `create_personal` | 绑定“实例 ID + 员工稳定 ID → WeKnora 用户 ID + 主空间 ID”。保留 ID 精度。新建后复查仍无空间记 `PERSONAL_SPACE_MISSING`，历史用户无空间记 `WAIT_SPACE` |
| 4. 写前核验 | 授权 JWT 携带员工 `X-Tenant-ID`，请求 `GET /tenants/current` 和 `GET /tenants/:id/members` | 对照 `data.id`，按 `data.total` 完整分页。目标员工为 active Owner，且无其他普通业务成员，才允许写个人模型凭据。跨空间 403 单独记权限不足 |
| 5. 模型 | 既有流程用有权的 JWT 读取 `GET /models`、创建 `POST /models` 或 `PUT /models/:id/credentials` | 模型配置与真实调用结果分别记录。不得把 NEW-API 的模型访问密钥用作 WeKnora 身份凭据 |
| 6. 空间 Key | 核对签发账号自身的有效 Owner 成员记录，再由该账号授权的 JWT 请求 `POST /tenants/:id/api-keys` | 仅员工是 Owner、当前管理账号不是实际 Owner 时，空间 Key 记 `WAIT_OWNER`。禁止代登录、自动提权、另建托管空间或改发平台 Key。其他已授权步骤继续 |
| 7. 运行与撤权 | 按业务授权使用空间 Key，停用后独立核对并撤销相关机器 Key | 员工停用、JWT 退出、空间 Key 撤销、平台 Key 撤销分别记录。结果未知先对账，避免重复开户、重发 Key 或重复创建模型 |

[员工查询](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/system.go#L1648) · [管理开户](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/system.go#L1856) · [个人空间与 Owner](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/user.go#L169) · [成员列表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant_member.go#L100) · [模型路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L21) · [模型凭据限制](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/model.go#L392)

**平台 Key 可承担的部分（备选，未变更附件流程）**　若另行决定采用机器身份，`GET /tenants/:id` 可用 `system_tenants_read`，`GET /tenants/:id/members` 可用 `manage_members`，普通空间模型可用 `manage_models`。各请求指定相同 `X-Tenant-ID`。其中 `manage_members` 也授权成员写操作，且 `/tenants/current` 对两类 Key 均未开放。此方案改变附件的核验方式，不能直接宣称满足原流程。

**不应混用的两个创建动作**　平台 Key 的 `system_tenants_manage` 可调用 `POST /tenants`。该分支跳过调用者的 Owner 初始化和默认全权空间 Key 创建。通过成员接口也不能用机器 Key 授予 Owner。员工开户继续走用户创建及原生个人空间策略。[创建分支](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L354) · [跳过默认 Key](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L452) · [禁止机器授予 Owner](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/tenant_member.go#L143)

## 3　凭据签发、更新与撤销

### 3.1　管理员登录令牌

| 操作 | 请求与响应 |
|---|---|
| 登录 | `POST /auth/login` 发送 `email`、`password`。成功时从顶层 `token`、`refresh_token` 读取 |
| 刷新 | `POST /auth/refresh` 的请求体字段为 `refreshToken`，响应字段为 `access_token` 和 `refresh_token`。两者一起更新，避免并发刷新同一令牌 |
| 时效 | 本提交原生签发代码为访问令牌 24 小时，刷新令牌 7 天。刷新逻辑会尝试撤销旧刷新令牌 |
| 退出 | `POST /auth/logout` 调用按用户撤销令牌的逻辑。同一管理员的其他会话可能一起失效，不能把它当成单个业务请求结束的清理动作 |

[登录响应](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/dto/auth.go#L6) · [刷新请求](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/auth.go#L602) · [签发时间](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/user.go#L1204) · [刷新与退出](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/user.go#L1597)

### 3.2　两种 API Key

| 动作 | 空间 Key | 平台 Key |
|---|---|---|
| 列表与创建 | `GET / POST /tenants/:id/api-keys` | `GET / POST /system/admin/api-keys` |
| 更新授权 | `PUT /tenants/:id/api-keys/:key_id` | 该路由组未提供 PUT 或 PATCH。需要换发 |
| 撤销 | `DELETE /tenants/:id/api-keys/:key_id` | `DELETE /system/admin/api-keys/:key_id` |
| 创建入参 | `name`、`full_access`、`capabilities`、`knowledge_base_ids`、可选 `expires_at_unix` | `name`、非空 `capabilities`、可选 `expires_at_unix` |
| 创建结果 | 201，优先从 `data.token` 取明文 | 201，从 `data.token` 一次取得明文，`data.api_key` 掩码 |
| 列表敏感性 | 当前实现会读取可还原的 `api_key` 并传给前端，列表与更新响应都按含密数据处理 | 列表明确调用掩码函数，不能依赖列表恢复完整 token |

[空间 Key 管理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L635) · [平台 Key 管理](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/system.go#L122) · [服务层创建](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/tenant_api_key.go#L34) · [存储钩子](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L245) · [前端读取](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/frontend/src/views/integrations/ApiIntegrationSettings.vue#L1179)

- **范围。** 空间 Key 设为 `full_access=true` 时，服务层清除能力清单和知识库限制。受限 Key 的 `knowledge_base_ids=[]` 表示不额外限制库。若业务允许集合为空，调用方应停止签发，不能无意中扩大范围。指定库须属于该空间。
- **更新。** 空间 Key 的 PUT 覆盖名称、全权标记、能力、库范围、到期时间。省略原有字段可能清空范围或有效期。该动作不更换 token。创建时若设置过期时间，使用未来的 Unix 秒值。
- **轮换。** 新发、验证、切换引用、撤旧、确认旧 Key 失效。认证逻辑检查撤销与过期，列表查询只过滤已撤销项，列表存在不保证仍有效。只存密钥系统引用和 Key ID 到业务映射表，不记录令牌原文。
- **身份。** 空间 Key 默认 `tenant` 模式的会话所有者包含空间 ID 和 Key ID。共享一把 Key 无法自然区分员工，换 Key 还会影响旧会话延续。`direct_header` 只适用于可信后端，`signed_token` 可绑定外部用户。平台 Key 始终保留机器主体，不能通过外部用户头模拟员工。独立检查知识库授权。

[库范围](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L322) · [归属校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L822) · [更新字段](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/repository/tenant_api_key.go#L71) · [撤销与时效](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/application/service/tenant_api_key.go#L86) · [会话所有者](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/principal.go#L235) · [主体模式](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L607)

### 3.3　最小请求体示例（未执行）

**检索当前工作空间和经组织直接共享的库**　授权可以覆盖所有有效自有和直接共享库时，签发示例如下。不会额外授予组织管理或文档写入能力。

```json
{"name":"workspace-search","full_access":false,"capabilities":["retrieve"],"knowledge_base_ids":[]}
```

请求 `POST /api/v1/knowledge-search` 时再将 P、S 填入 `knowledge_base_ids`。以下单库示例会排除其他工作空间的共享库，不能用于这个组合。

**只检索一个已核实的库**　使用实际 Owner JWT 向目标空间签发，替换示例库 ID。若需要 WeKnora 建会话并回答，另核 `chat` 授权。

```json
{"name":"octop-retrieve","full_access":false,"capabilities":["retrieve"],"knowledge_base_ids":["<verified_kb_id>"]}
```

**跨空间维护普通模型**　经批准后由 SystemAdmin JWT 创建。此 Key 可把任一空间作为目标，调用方须独立限制目标与操作者。不会授予员工开户权限。

```json
{"name":"portal-model-maintenance","capabilities":["manage_models"]}
```

## 4　常用接口凭据矩阵

按 `HTTP 方法 + 路径` 读取。下表是当前提交的静态路由判定，假设正常启用 RBAC。JWT 栏标记一般角色要求，跨空间例外、资源归属和 Handler 限制另核。`—` 表示该类型未获路由授权。空间 Key 列所列能力可由该空间全权 Key 满足。`仅全权` 表示受限 Key 不可用。斜线分隔的能力符合任一即可。平台栏的 `*` 表示允许省略空间头，其他允许的平台调用必须带 `X-Tenant-ID`。


### 4.1　身份、用户和平台 Key

| 方法与路径（点击源码） | 用户 JWT | 空间 Key | 平台 Key | 边界 |
|---|---|---|---|---|
| [`GET /auth/me`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L263) | 已认证 | 有效 Key | 有效 Key | 查看当前主体，机器身份不能证明真人角色 |
| [`GET /system/admin/users`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L340) | SystemAdmin | — | — | 平台员工查询 |
| [`POST /system/admin/users/create`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L343) | SystemAdmin | — | — | 开户，依据注册策略处理个人空间 |
| [`POST /system/admin/users/status`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L341) | SystemAdmin | — | — | 员工启停，另查机器凭据 |
| [`POST /system/admin/users/reset-password`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L342) | SystemAdmin | — | — | 重置员工密码 |
| [`POST /system/admin/promote`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L337) | SystemAdmin | — | — | 授予系统管理身份 |
| [`POST /system/admin/revoke`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L338) | SystemAdmin | — | — | 取消系统管理身份 |
| [`GET /system/admin/api-keys`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L344) | SystemAdmin | — | — | 平台Key列表，密钥掩码 |
| [`POST /system/admin/api-keys`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L345) | SystemAdmin | — | — | 创建平台Key |
| [`DELETE /system/admin/api-keys/:key_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L346) | SystemAdmin | — | — | 撤销平台Key |

### 4.2　空间、成员、空间 Key 与外部主体

| 方法与路径（点击源码） | 用户 JWT | 空间 Key | 平台 Key | 边界 |
|---|---|---|---|---|
| [`GET /tenants/all`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L55) | 跨空间权限 | — | `system_tenants_read` / `system_tenants_manage` * | 枚举工作空间 |
| [`GET /tenants/search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L58) | 跨空间权限 | — | `system_tenants_read` / `system_tenants_manage` * | 检索工作空间 |
| [`POST /tenants`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L80) | 已登录且符合创建策略 | — | `system_tenants_manage` * | 独立创建空间，不用于员工开户 |
| [`GET /tenants/current`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L67) | Viewer+ | — | — | 附件指定的当前空间核验 |
| [`GET /tenants/current/members`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L70) | Viewer+ | — | — | 当前空间成员，依赖成员服务 |
| [`GET /tenants/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L99) | Viewer+ | — | `system_tenants_read` / `system_tenants_manage` | 读取指定空间 |
| [`PUT /tenants/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L102) | Owner | — | `system_tenants_manage` | 更新指定空间 |
| [`DELETE /tenants/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L104) | Owner | — | `system_tenants_manage` | 删除指定空间，另核业务限制 |
| [`GET /tenants/:id/members`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L121) | Viewer+ | `manage_members` | `manage_members` | 读取成员与实际角色 |
| [`POST /tenants/:id/members`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L122) | Owner | `manage_members` | `manage_members` | 添加成员，Key不能授予Owner |
| [`PUT /tenants/:id/members/:user_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L123) | Owner | `manage_members` | `manage_members` | 更改角色，Key不能授予Owner |
| [`DELETE /tenants/:id/members/:user_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L124) | Owner | `manage_members` | `manage_members` | 移除成员，保护最后一位有效Owner |
| [`GET /tenants/:id/api-keys`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L106) | Owner | — | — | 空间Key列表，按含密数据处理 |
| [`POST /tenants/:id/api-keys`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L107) | Owner | — | — | 项目要求签发者为该空间实际有效Owner |
| [`PUT /tenants/:id/api-keys/:key_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L108) | Owner | — | — | 替换配置，不轮换密钥 |
| [`DELETE /tenants/:id/api-keys/:key_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L109) | Owner | — | — | 撤销空间Key |
| [`GET /tenants/:id/api-principal-config`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L110) | Owner | — | — | 查询空间API调用主体配置 |
| [`PUT /tenants/:id/api-principal-config`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L111) | Owner | — | — | 更新空间API调用主体配置 |
| [`GET /tenants/:id/audit-log`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L154) | Admin+ | — | — | 空间审计，依赖审计服务 |

### 4.3　全局设置、运行与审计

| 方法与路径（点击源码） | 用户 JWT | 空间 Key | 平台 Key | 边界 |
|---|---|---|---|---|
| [`GET /system/admin/settings`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L354) | SystemAdmin | — | `system_settings_read` / `system_settings_manage` * | 全局设置 |
| [`PUT /system/admin/settings/:key`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L360) | SystemAdmin | — | `system_settings_manage` * | 更新全局设置 |
| [`GET /system/admin/runtime/queues`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L368) | SystemAdmin | — | `system_runtime_read` / `system_runtime_manage` * | 运行队列 |
| [`POST /system/admin/runtime/queues/:queue/tasks/:task_id/actions/:action`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L382) | SystemAdmin | — | `system_runtime_manage` * | 任务操作 |
| [`GET /system/admin/audit-log`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L402) | SystemAdmin | — | `system_audit_read` * | 平台审计，依赖审计服务 |
| [`GET /system/capabilities`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L294) | Viewer+ | 有效 Key | 有效 Key | 部署能力，不能证明某个动作已获授权 |
| [`GET /system/info`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L295) | Viewer+ | `manage_vector_stores` | `manage_vector_stores` | 系统信息，非通用Key健康检查 |

### 4.4　模型、数据源和工具接入

| 方法与路径（点击源码） | 用户 JWT | 空间 Key | 平台 Key | 边界 |
|---|---|---|---|---|
| [`GET /models`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L32) | Viewer+ | `manage_models` | `manage_models` | 空间模型列表 |
| [`POST /models`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L30) | Admin+ | `manage_models` | `manage_models` | 创建空间模型 |
| [`PUT /models/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L40) | Admin或内置模型SystemAdmin | `manage_models` | `manage_models` | 空间模型更新，内置模型另受限 |
| [`PUT /models/:id/credentials`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L46) | Admin或内置模型SystemAdmin | `manage_models` | `manage_models` | 机器Key限普通空间模型凭据 |
| [`POST /models/:id/debug`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L34) | Admin+ | `manage_models` | `manage_models` | 调试已保存模型，可能产生费用 |
| [`POST /initialization/embedding/test`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L130) | Admin或内置模型SystemAdmin | `manage_models` | `manage_models` | 测试Embedding，需检查业务结果 |
| [`POST /sandbox-configs`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L65) | Admin+ | 仅全权 | — | 沙箱配置，受限Key不可用 |
| [`POST /mcp-services`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L167) | Admin+ | `manage_mcp_services` | `manage_mcp_services` | 接入外部MCP服务 |
| [`POST /mcp-endpoints`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_mcp_endpoint.go#L24) | Admin+ | `manage_channels` | `manage_channels` | 创建对外MCP端点，实际调用另用端点令牌 |
| [`POST /datasource`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L333) | Admin+ | `manage_datasources` | `manage_datasources` | 创建数据源 |
| [`POST /datasource/:id/sync`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L352) | Admin+ | `manage_datasources` | `manage_datasources` | 同步数据源 |

### 4.5　知识库、Agent 和会话

| 方法与路径（点击源码） | 用户 JWT | 空间 Key | 平台 Key | 边界 |
|---|---|---|---|---|
| [`GET /knowledge-bases`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L237) | Viewer+ | `retrieve` | `retrieve` | 知识库列表 |
| [`POST /knowledge-bases`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L235) | Contributor+ | `manage_kbs` | `manage_kbs` | 可新建，受限Key不会自动获得新库范围 |
| [`POST /knowledge-bases/:id/knowledge/file`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L73) | 归属或Admin并有库写权限 | `ingest` | `ingest` | 文件入库 |
| [`GET /knowledge/:id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L135) | Viewer+且有库读权限 | `retrieve` | `retrieve` | 读取文档 |
| [`GET /chunks/:knowledge_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L35) | Viewer+且有库读权限 | `retrieve` | `retrieve` | 读取分块 |
| [`POST /knowledge-bases/:id/hybrid-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_knowledge.go#L264) | Viewer+且有库读权限 | `retrieve` | `retrieve` | 单库底层召回 |
| [`POST /knowledge-search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L167) | Viewer+ | `retrieve` | `retrieve` | 检索，另核目标库与文档范围 |
| [`GET /agents`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L42) | Viewer+ | `read_agents` / `chat` / `manage_agents` | `read_agents` / `chat` / `manage_agents` | 查看Agent |
| [`POST /agents`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L40) | Contributor+ | `manage_agents` | `manage_agents` | 创建Agent |
| [`POST /sessions`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L55) | Viewer+ | `chat` | `chat` | 创建会话 |
| [`POST /knowledge-chat/:session_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L155) | Viewer+ | `chat` | `chat` | 知识问答，另核会话与资源 |
| [`POST /agent-chat/:session_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L161) | Viewer+ | `chat` | `chat` | Agent问答，另核会话与资源 |
| [`GET /sessions/continue-stream/:session_id`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L106) | Viewer+ | `chat` | `chat` | 续流 |
| [`GET /messages/:session_id/load`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L32) | Viewer+ | `chat` | `chat` | 读取会话消息 |
| [`POST /messages/search`](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_chat.go#L28) | Viewer+ | `message_history` | `message_history` | 历史消息搜索 |

**能力全集**　[25 个能力常量](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L78) 分为 18 个空间业务能力和 7 个系统能力。平台 Key 可选择两组，仍以每个方法实际登记的策略为准。

- 空间业务能力包括 `retrieve`、`chat`、`read_agents`、`ingest`、`manage_kbs`、`manage_agents`、`message_history`、`manage_models`、`manage_mcp_services`、`manage_datasources`、`manage_channels`、`manage_vector_stores`、`manage_storage_backends`、`manage_web_search`、`run_evaluations`、`manage_members`、`manage_spaces`、`manage_tenant_settings`。
- 系统能力包括 `system_tenants_read`、`system_tenants_manage`、`system_settings_read`、`system_settings_manage`、`system_runtime_read`、`system_runtime_manage`、`system_audit_read`。

`manage_spaces` 面向组织协作，不能代替 `system_tenants_manage`。`manage_tenant_settings` 也不能打开未授权的 `/tenants/:id/api-keys` 和 `/api-principal-config`。本表按具体路由而非注释推定。[空间路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L97) · [组织协作](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_agent.go#L104)

## 5　上线前的只读验证与异常判断

以下为建议用例，尚未在用户环境执行。用授权测试身份和合成数据验证，禁止把凭据或个人知识原文放入测试报告。

| 场景 | 源码预期或项目验收条件 |
|---|---|
| 管理员 JWT 读取 `/auth/me` | 分别记录 SystemAdmin、有效跨空间能力。再用已核实目标 ID 核对 `/tenants/current`、成员分页与 Owner 身份 |
| 有效平台 Key 查询 `/system/admin/users` | 预期路由拒绝，通常 403。查询工作空间的权限不等于读取平台员工 |
| 带 `system_tenants_read` 的平台 Key 调 `/tenants/search`、`/tenants/:id` | 前者可省略空间头，后者缺头时预期 409 `TENANT_REQUIRED`。显式匹配头和路径再核对结果 |
| 带 `manage_models` 的平台 Key 请求已授权测试空间的 `GET /models` | 预期通过路由。用同一目标请求 `/tenants/current` 预期拒绝。仅列出模型不能证明供应商凭据有效 |
| 空间 Key 请求与绑定空间不同的 `X-Tenant-ID` | 预期 403。非法或零 ID 通常 400。不要自动退回管理员默认空间 |
| `retrieve` 受限空间 Key | 授权库内可检索，未授权库不可披露。直接提交 `knowledge_ids` 受 [请求体校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/tenant_api_key.go#L392) 限制。另测预览、引用、下载 |
| 任一 API Key 管理 Key | 在目标头正确时，两个 Key 管理路由组均预期拒绝，包括全权空间 Key。使用 GET 验证即可 |
| 已过期或已撤销的 Key | 受保护路由通常 401，不将其解释为权限配置缺失。禁止因失败自动升级凭据 |

**错误处理**　区分 409 `TENANT_REQUIRED` 与开户 409 身份冲突。403 不证明目标空间不存在。写入超时或 5xx 先按已绑定身份与已知资源对账。记录接口模板、HTTP 状态、脱敏业务错误、凭据类型、Key ID、目标空间和时间，禁止记录认证头、密钥、初始密码、签名令牌或原始含密响应。

## 6　版本差异与证据边界

- 附件基准为 [腾讯 0.9.0](https://github.com/Tencent/WeKnora/tree/f17ee8a8da901bd658a4cb25f40b5fd41adbfdd7)。本次核对 [企业 fork 0.9.1](https://github.com/smc-copilot/WeKnora/tree/1ac70d7ee04e220bb1fd234caf847a00abfb7834)，提交 `1ac70d7ee04e220bb1fd234caf847a00abfb7834`。日期为 2026-12-18。
- 两个提交的 `internal/middleware/auth.go`、`api_key_gate.go`、`internal/types/tenant_api_key.go`、`internal/application/service/tenant_api_key.go`、`tenant_member.go` 和 `frontend/src/config/apiKeyCapabilities.ts` 内容逐文件一致。两版员工创建、两类 Key 管理和空间成员关键路由保持相同的凭据分工。
- 0.9.1 的 [用户列表](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/system.go#L1648) 增加 `q` 查询，兼容旧版时仍需支持完整分页。部分 [模型检测路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_infra.go#L126) 增加内置模型 SystemAdmin 分支。不能将系统内置模型的例外扩展为对任意员工空间的管理权。
- 已检查仓库的 [平台身份测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth_platform_api_key_test.go)、[Key 管理拒绝测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router_api_key_management_test.go)、[平台授权测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/router_api_key_capabilities_test.go#L50) 和 [全权限制测试](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/api_key_gate_test.go#L174)。未执行自动化测试，未登录或修改任何线上环境。确认具体实例行为还需运行提交、实际配置和上述脱敏测试结果。
- 配套 JSON 记录每项的方法、完整路径、角色简写、Key 路由规则、是否需要目标空间头、补充约束和源码链接。用于接口设计与测试用例生成。未列路由按未知处理，最终授权由服务器决定。

