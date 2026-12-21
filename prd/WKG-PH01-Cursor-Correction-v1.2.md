# WeKnora Gateway 一期修订 v1.2｜按注册邮箱解析个人空间并签发空间 Key

**计划准入已批准 · 2026-12-19 · PH-01 · 需求增量，非现场写入授权**

本稿 `status: APPROVED_FOR_PLAN`，`approval_ref: loudon`。冲突条款覆盖 [PRD-WKG-01](PRD-WKG-01-v1.0.md) 与 [PRD-WKG-PH01-Release-Handover](PRD-WKG-PH01-Release-Handover-v1.0.md) 的对应原文。原验收编号保留。计划准入不授权真实 WeKnora 访问、签发或知识写入。

本版替代 v1.1 的用户空间映射输入、凭证签发主体及等待逻辑。保留已通过的配置解析、管理员登录、H1、业务 Key 隔离与交接要求。原 PRD 未受影响的条款继续有效。执行前以目标工作树为准，核对实际 HEAD、未提交改动及 DEC-011 原文，保留已有实现。

## 0. 需求替换清单

按已批准的 [产品蓝图 V2.2](../docs/archive/BP-WKG-v2.2.md) 和 [阶段基线 V2.3](../docs/archive/SB-WKG-v2.3.md) 执行。以下文字覆盖原文冲突项。保留无冲突的现场限制和全部原验收编号。

| 原文 | 替换条款 |
|---|---|
| PRD-WKG-01 的 NON-GOAL-001、REQ-IAM-002/004 | 一期支持已注册用户的邮箱解析、空间核验、受限专用 Key 初始化与连接托管。外部映射、已有 Key 和已生成的 registry 均可为空。主体与授权仍须合法 |
| 上线交接卷 §4 NON-GOAL-001 | 排除隐式开户、另建空间、自动改角色、代登录和公共管理 API。取消对获准签发本用户专用空间 Key 的排除 |
| §8.2 H1、REQ-REL-002、A-REL-003/004 | 首次实调前停止，由现场人员在目标机完成四字段配置和实例、操作范围确认。邮箱经受控入口传入。取消要求人工提供空间 ID、签发记录和独立空间 Key 的通知。未获放行时不发请求 |
| §9.1、REQ-REL-001、A-REL-001/002 | 延续 v1.1 的双引号与 # 处理。不插值，拒绝歧义截断。本地 config-check 仅校验配置，四字段合法时无 registry 也返回 CONFIG_VALID、退出 0，网络与数据库调用 0 |
| §9.2、§17、REQ-REL-003、A-REL-005/006 | 原先前置的空间签发证明移到系统签发或复用时生成和校验。先查用户、空间和权限，后核验平台目标与空间 Key。既有平台凭据类型仍按受控来源确认 |
| Cursor 修订 v1.1 | 废止外部映射生产者假设。只读、资源初始化、知识写入独立授权。签发资格按 BP §5 |

## 1. 立即纠正当前阻塞

**外部只传用户在 WeKnora 的注册邮箱。网关负责调用 WeKnora 查用户、解析并验证个人空间，使用 Admin JWT 为该空间创建或复用网关专用 API Key，托管并绑定。**

v1.1 要求外部资源管理先推送映射，导致当前执行停在 WAIT_TARGET_SPACE。删除这条前置依赖。不要再等待 Portal、NocoBase、资源管理回调、映射表或另一个仓库。已有映射仅用于一致性核对。禁止用管理员邮箱、管理员当前空间、首个成员空间、空间名称或知识库 ID 代替员工个人空间。

根据本轮执行报告，本地配置检查与管理员身份已通过。保留相同候选和范围下可复用的结果。管理员会话到期时按已批准的流程重新认证，禁止持久化或转发登录令牌。当前未执行平台目标、空间签发、绑定和业务读取。尚无证据说明现场 Admin 有目标空间的签发权限。

### 给执行 Agent 的直接指令

1. 在当前仓库找到输出 WAIT_TARGET_SPACE 的分支，追到实际调用入口。保留四字段解析与已有认证实现。把“缺少映射直接退出”改为“接收注册邮箱并主动查询”。无外部系统时也能用受控 CLI 完成同一流程。
2. 离线完成邮箱解析、权限检查、签发或复用、托管、绑定与下表测试。不得只增加一个接收映射的接口就汇报完成。若已有等价入口，复用它。
3. 本轮只做离线实现和合成验证。在首个真实请求前按 H1 暂停，待人工配置及确认实例、操作范围后再从断点继续。邮箱通过受控外部输入提供，不在聊天中索取。严禁读取其他系统的凭证或猜测测试用户。
4. 后续仅有只读许可时，允许在授权范围内查询用户、验证个人空间、检查 Key 元数据并给出差异。发现缺少 Key 时停在 WAIT_PROVISION_APPROVAL。提交需求不代表已授权生产写入。创建空间 Key 与写入知识是两种不同的操作许可。
5. 如果真实接入被阻断，明确报告卡在邮箱输入、用户检索、空间归属、管理员权限、签发许可、托管还是绑定。保留脱敏 HTTP 状态、原业务码及 request_id。不要回退到“等待资源管理调用方”。

## 2. 输入与责任

| 项目 | 一期约定 |
|---|---|
| 外部业务输入 | 仅一个 JSON 字段 `email`，表示目标用户注册邮箱。空值、多个邮箱或夹带用户 ID、空间、权限、Key、上游地址均拒绝 |
| 受控调用 | 现有受信服务或本机授权运维 CLI。执行主体必须已获准为目标用户办理该动作。知道邮箱本身不获得任何访问权 |
| 实例配置 | 保留 `src/.env` 的 WEKNORA_BASE_URL、WEKNORA_ADMIN_USERNAME、WEKNORA_ADMIN_PASSWORD、WEKNORA_PLATFORM_API_KEY。支持裸值、单引号、双引号，不插值，保留引号内 #。不新增第五个空间 Key 字段 |
| 管理身份 | 本项目用户创建、空间创建、空间 Key 管理统一使用 Admin JWT。员工密码、员工 JWT、平台 Key 不参与这些动作。管理员账号与目标员工账号分开 |
| 一期业务范围 | 本次处理已有注册用户的个人空间解析及 Key 初始化。邮箱查无用户或查无个人空间时返回明确状态。禁止凭邮箱隐式开户、另建空间或改角色。后续获批的开户建空间流程仍用 Admin JWT |
| 网关内部输出 | 解析 user_id、tenant_id，生成 space_ref、proof_ref，维护现有私有 registry 和连接。外部不传这些字段 |
| 向授权调用方返回 | 已核实的 user_id、tenant_id、状态、非敏感连接引用与 Key ID。ID 按字符串无损传递。未核实项返回 null。禁止返回 Admin JWT、任何上游 Key 明文或 registry 原文 |
| 业务调用 | 客户端仍只持网关业务 Key。网关知识请求只使用对应空间 Key。平台 Key 单独核验，其结果不能代替目标用户、目标空间或签发资格 |

### 可执行入口契约

复用现有受控命令。若无等价入口，建议在 `wkg` 增加以下两个子命令，均从标准输入读取同一 JSON，不把邮箱写入命令行历史。命令名为拟交付接口，不能当成当前已存在。

```json
{"email":"employee@example.invalid"}
```

- `wkg workspace-resolve` 只读。得到已核验的用户和空间标识。不签发、不改绑定、不创建业务授权。
- `wkg workspace-ensure-key` 在有效的目标资源初始化许可下重新核对映射、复用或签发专用 Key、托管并完成获准的连接绑定。禁止只凭命令名或输入字段推定已获许可。

CLI 和未来外部调用共用同一服务函数。受控调用者、批准实例、运行号、授权范围来自既有运行上下文。执行模式由受控入口选择，不能通过公共 MCP 参数切换。无需新增管理 Web 页面、二期管理 API 或 MCP 工具。

### 现有代码的接入位置

在主线 81dc454b 中，src/wkg/native.py 的 Native 构造时就会调用 bound 和 registry，业务响应处理还要求 success=true 及 data。管理员用户查询使用顶层 users 和 has_more。若直接用这个业务客户端做首次查询，会先依赖尚未生成的空间凭证，响应结构也不匹配。优先复用工作树已有的管理员客户端，在其上实现分页查询。空间凭证完成托管后再接回 src/wkg/admin.py 的 connection.bind 和 probe。禁止删除业务客户端的绑定校验。

## 3. 一期主流程和接口契约

以下均相对既有规范化 API 根 `/api/v1`。真实实例版本需与静态参考对照。所有管理请求仅用 `Authorization: Bearer <Admin JWT>`，登录请求除外。

### 3.1 通过邮箱解析用户和个人空间

1. 复用管理员认证。必要时 `POST /auth/login` 使用配置中的管理员邮箱和密码，再 `GET /auth/me` 核验 `data.user.is_system_admin=true`。登录响应取顶层 token。登录成功仅建立会话。核验 /auth/me 的管理员 ID 及 data.user.can_access_all_tenants。后者由账户授权和实例开关共同决定，不能用 is_system_admin 替代。
2. 调用 `GET /system/admin/users?q={编码后的注册邮箱}&offset=0&limit=50`。使用 HTTP 库编码参数，尤其保留邮箱中的加号。此处不需要目标 tenant_id。读取响应**顶层** `users`、`offset`、`limit`、`has_more`，不得假设存在 `data.users`。
3. 此接口对用户名和邮箱做模糊检索。按返回的 offset + limit 继续至 has_more=false。缺页、不前进、同一 ID 出现冲突记录、结构异常时停止，禁止仅取第一条。相同用户 ID 的一致重复记录可去重。
4. 输入邮箱去除首尾空白后，与返回 email 做全值精确匹配，不做别名合并、前缀或用户名匹配。仅大小写不同不得擅自选用，按 EMAIL_CASE_MISMATCH 返回来源核对。零个精确匹配报 USER_NOT_FOUND，多个不同 ID 精确匹配报 USER_AMBIGUOUS。用户必须 is_active=true 且 id 非空。
5. 取 `users[i].id` 为稳定用户 ID，`users[i].tenant_id` 为该用户的归属空间候选。有效值必须为正整数。明确为 0 时返回 USER_HOME_SPACE_MISSING。字段缺失、类型不符或分页不完整报 UPSTREAM_CONTRACT_MISMATCH。不得把管理员 /auth/me 的 data.tenant.id 当作用户空间。

### 3.2 核验空间及 Admin 的实际权限

所有目标空间请求的 `X-Tenant-ID` 由服务端从上一步生成。路径 ID、目标头、返回空间 ID 和已核映射必须一致。目标员工与签发管理员分开核验。

| 操作 | 核验与失败行为 |
|---|---|
| `GET /tenants/current` | 使用带目标头的 Admin JWT，核对 success 与 data.id。无权访问记录 ADMIN_TARGET_DENIED，不尝试管理员默认空间 |
| `GET /tenants/{tenant_id}/members?page=1&page_size=100` | 按 data.total 和返回页信息查全 data.members。按稳定 user_id 核对目标用户的 status=active、role=owner。有其他有效业务成员或无法证明是该个人空间时，不签发，报 PERSONAL_SPACE_CONFLICT |
| `GET /tenants/{tenant_id}/api-keys` | 使用同一 Admin JWT。仅在核实个人空间与调用授权后查询。清单响应为 success 与 data 数组，可能含敏感字段，解析后只留获准元数据。禁止记录整包 |
| 独立平台核验 | 取得已核实 tenant_id 后，独立客户端仅带平台 X-API-Key 与目标 X-Tenant-ID 请求 GET /auth/me，核对 data.tenant.id，禁止用平台 Key 调 GET /tenants/current。核验状态单列，禁止把平台成功作为管理员签发授权，禁止因尚未核验平台而跳过邮箱查询 |

**权限口径修订**　由配置的超级管理员 JWT 签发指定用户的空间 Key，无需员工代登录，管理员无需成为该空间成员。须核实 `is_system_admin=true` 且 `can_access_all_tenants=true`。员工仍须是个人空间 active Owner。不得把员工是 Owner 当成管理员是 Owner，不自动改成员或服务端权限。GET 成功也不能保证 POST 成功，最终以实际授权响应为准。非超级管理员且非 Owner 时仍返回 WAIT_OWNER。

### 3.3 签发、托管与绑定

1. 按实例、稳定用户、空间、网关用途和批准的权限模板识别专用凭证。复用条件为归属、用途、权限、范围、有效性和受控凭证可用性均有证明。不得凭同名接管其他 Key。已有同用途记录但托管不明，报 KEY_RECONCILIATION_REQUIRED，先对账。
2. 仅有只读许可时至此为止，分别标记是否满足签发条件和本轮是否获准写入。返回已核实 ID 和是否需签发。不得把缺 Key 判成无法查用户或缺映射。
3. 签发资格、目标范围和资源初始化许可均已满足且确需新建时，由 Admin JWT 调用 `POST /tenants/{tenant_id}/api-keys`。按既定授权策略生成 name、full_access=false、capabilities、knowledge_base_ids 及约定有效期。只读使用 retrieve，新增权限另按获批策略核定 ingest。禁止把空白名单误当成无权限，禁止自动申请 full_access。knowledge_base_ids 为空表示不额外限制库。业务允许集合为空时不签发。受限白名单不能直接加入外部空间的共享库 ID，严禁通过自动清空列表或提高权限解决共享可见性。
4. 验证 HTTP 201、success=true、data.scope_type=tenant、data.id 有效、data.token 非空，核对目标和权限。新建后的上游秘密取 data.token，在受控存储中落地。所有日志、异常、证据与命令输出排除 token、api_key、JWT、密码、完整邮箱与查询串。
5. 系统以核验后的 tenant_id 生成 space_ref，生成稳定 proof_ref。复用当前 registry 机制，首次缺文件按私有权限创建。已有文件按条目原子更新，保留无关条目。复用现有 connection.bind 或受控恢复逻辑，以该空间 Key 做只读探测并核对绑定。不得把 registry.json 当外部输入。已有有效绑定不重复建连。未获绑定写许可时如实记录未绑定。
6. 并发与重入按同一受管目的串行，先记录操作号。发送后超时、响应缺失、托管失败均保留 PROVISION_UNKNOWN，禁止直接重复 POST。托管已成功而后续探测失败时保留受控引用，修复后从探测继续。不得删除用户、空间或现有凭证。账号停用、同邮箱换人或归属空间变化必须阻断原映射自动转移。
7. 后续仍按原授权流程接入网关业务 Key。完成空间 Key 初始化不自动授予知识写入权限。共享库只读和共享新增零请求要求继续有效。

## 4. 当前断点的状态规则

| 触发事实 | 状态 | 执行动作 |
|---|---|---|
| 受控入口还未收到目标注册邮箱 | WAIT_USER_EMAIL | 等待外部提供唯一字段，不请求 ID 或凭证 |
| 已收到邮箱，尚无本地映射 | RESOLVING_USER | 在有效只读范围内主动查询 WeKnora，禁止返回 WAIT_TARGET_SPACE |
| 用户不存在、停用或无归属空间 | USER_NOT_FOUND / USER_DISABLED / USER_HOME_SPACE_MISSING | 返回具体上游事实，不隐式开户或建空间 |
| 邮箱、成员或历史绑定冲突 | USER_AMBIGUOUS / PERSONAL_SPACE_CONFLICT / BINDING_CONFLICT | 不签发、不覆盖、不改投 |
| 无权切换或管理目标空间 | ADMIN_TARGET_DENIED / ADMIN_KEY_DENIED | 保留实际拒绝步骤、HTTP 状态及脱敏原因，不切换凭证 |
| 原签发规则下管理员非实际 Owner，且需签发 | WAIT_OWNER | 保留已核实的个人空间，不代登录或加成员 |
| 解析成功，签发资格满足，无有效专用 Key，当前只有只读许可 | WAIT_PROVISION_APPROVAL | 已核验的 user_id 与 tenant_id 仍为有效查询结果。只暂停写操作 |
| 已签发或复用并完成安全托管 | KEY_STORED | 在获准范围内继续连接探测与绑定 |
| 连接已核验 | CONNECTION_BOUND | 独立登记业务只读、业务写入与三端状态 |

禁止继续使用“等待资源管理系统产出映射”作为一期终态。每次报告按实例配置、管理员身份、邮箱输入、用户匹配、个人空间、平台核验、专用 Key、托管、连接、业务读、业务写逐项列明。未执行的步骤不冒充失败。

### 只读结果样例

下列为合成测试期望。运维查询结果与既有 config-check 输出分开。未验证的目标 ID 不对外当成确定结果。

```json
{"user_id":"sample-u1","tenant_id":"701","space_verified":true,"key_status":"WAIT_PROVISION_APPROVAL","key_id":null,"connection_ref":null,"knowledge_write_authorized":false}
```

## 5. Cursor 最小验收清单

沿用 A-REL-003～006 增加子例，保留四字段已有回归。仅替换与本版冲突的判据，不删除其他断言，不篡改历史证据。

| 用例 | 可验证结果 |
|---|---|
| 无资源管理回调、无映射表、无 registry，仅有注册邮箱 | 模拟只读查询得到稳定 ID 和个人空间。外部 ID 输入 0。等待映射次数 0 |
| 用户名匹配在首页，带加号的精确邮箱在第二页 | 使用正确编码且遍历两页，仅选第二页目标。管理员默认空间请求 0 |
| 缺邮箱、重名误命中、多个精确结果、停用、tenant_id=0、分页中断 | 各自返回明确状态。开户、建空间、发 Key、绑定写入均为 0 |
| 用户不是该空间有效 Owner、目标头不符、管理员跨空间被拒 | 不切换身份。无错误目标写入，保留脱敏拒绝原因 |
| 已查到目标，签发资格满足，仅有只读许可 | 无创建或绑定动作。缺 Key 时返回 WAIT_PROVISION_APPROVAL，已解析的目标不丢失 |
| 获批无 Key、重复执行、两路并发 | 同目的只创建 1 把，重跑新增 0。系统生成引用，其他连接不变 |
| 已有受管有效 Key、已有未知归属 Key | 前者复用且新增 0。后者停止对账，禁止无条件重发 |
| 远端已提交但响应超时、保管失败、绑定失败 | 未知操作自动重发 0，未核验连接激活 0，重试不产生第二把 Key |
| 终端和日志核对 | 管理员 JWT、上游 Key、用户密码和完整邮箱泄漏 0。业务访问使用平台身份次数 0 |

交付时回填修改文件、实际调用入口、离线测试命令和结果、现场已验证项、未执行项、下一项所需的最少授权。测试只用合成数据与明确的可清空专库。未经允许不访问真实实例。

## 6. 源码依据

截至本次核对，网关公开主线为 [81dc454b](https://github.com/smc-copilot/weknora-gateway/commit/81dc454b86e9ff156d2e079ad721acf5a7342c19)，Cursor 工作树进度以用户报告为准。WeKnora 对照提交为 [1ac70d7e](https://github.com/smc-copilot/WeKnora/commit/1ac70d7ee04e220bb1fd234caf847a00abfb7834)。

- [用户查询参数、模糊匹配及顶层分页响应](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/system.go#L1623-L1686) · [用户 ID、邮箱、归属空间及启用状态](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/types/user.go#L286-L314)
- [目标空间请求头与访问检查](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/auth.go#L341-L372) · [成员分页与角色](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant_member.go#L100-L163)
- [空间 Key 路由](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/router/routes_auth_tenant.go#L97-L109) · [角色与跨空间判定](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/middleware/rbac.go#L68-L110) · [管理员有效跨空间能力](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/auth.go#L679-L695)
- [签发与返回 token](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L654-L697) · [知识库范围校验](https://github.com/smc-copilot/WeKnora/blob/1ac70d7ee04e220bb1fd234caf847a00abfb7834/internal/handler/tenant.go#L777-L842)
- [网关连接绑定](https://github.com/smc-copilot/weknora-gateway/blob/81dc454b86e9ff156d2e079ad721acf5a7342c19/src/wkg/admin.py#L88-L112)

本页是静态源码核对与执行要求，未连接现场，未验证目标版本或管理员权限，未修改真实配置。
