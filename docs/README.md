# WeKnora Gateway 文档

**首次接入从这里开始。** 业务系统用网关地址和业务 Key 访问 WeKnora。管理系统负责提交员工资料及专属模型凭证，调用网关开通资源。运行版本、实测结果及上线决定统一见[发布状态](RELEASE.md)。

| 你要做什么 | 读哪一份 | 读完能完成什么 |
|---|---|---|
| 确认首版范围 | [产品蓝图与开发基线](PRODUCT.md) | 查清两阶段能力、权限边界、验收条件和未决范围 |
| 接入下游应用 | [业务 REST 与 MCP](API_CONTRACTS.md) | 用同一业务 Key 列库、上传、查状态、检索和读回 |
| 首次启用员工办理 | [实例登记](OPERATIONS.md#员工办理前的实例登记) | 运维确认实例并核对登记结果。日常办理免逐次 H1 |
| 给新员工开通或换钥 | [资源管理](RESOURCE_MANAGEMENT.md) | 工号加邮箱取得业务 Key，随后用员工 Token 配置模型与自有库 |
| 开发与排障 | [架构与源码](ARCHITECTURE.md) | 追踪请求、定位状态记录、判断改动位置和回归范围 |
| 在 Linux 部署或恢复 | [部署与运维](OPERATIONS.md) | 用 systemctl 管理服务、升级库、排查异常及恢复。保留可选容器方案 |
| 判断能否发版 | [验证与发布](RELEASE.md) | 区分离线实测、现场记录、正式验收和生产放行 |

## 直接使用的契约

- [OpenAPI](rest-v1.openapi.json) 覆盖业务和管理 REST。业务调用使用 `BusinessKey`，管理调用使用 `AdminKey`。
- [MCP 工具定义](tools.json) 给出完整输入输出结构。运行时通过 `tools/list` 获取当前身份真正可用的工具。
- [WeKnora 原生管理路由摘录](contracts/WeKnora-RM-routes-v1.1.json) 供维护上游适配器时核对。应用开发者使用前两项。

## 维护方式

首版范围在 `PRODUCT.md` 原位修订，接口行为变更同步对应指南和生成契约，测试结果及发布状态只登记在 `RELEASE.md`。修订历史由 Git 保存。正文与身份稳定的文件不再按补丁号复制。

[历史资料索引](archive/README.md) 供回查决策、旧测试和旧计划。需求原文保留在 [prd](../prd/)，[冻结输入](../src/docs/baseline/)供验收重放。仓库内的 `patch/` 是交付区，里面的旧材料不作为日常开发入口。
