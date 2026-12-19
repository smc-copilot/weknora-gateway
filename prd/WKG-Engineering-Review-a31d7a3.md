# WeKnora Gateway｜开发规范与发版规则执行核查

审查对象为 [master 提交 a31d7a3](https://github.com/smc-copilot/weknora-gateway/commit/a31d7a35190a7f788c54e089132ef4d3f626b0b6)。本文是核查意见，未改动仓库，未批准需求、修改阶段或授权发版。

**结论**　保留蓝图的统一开发规范、阶段基线、原有版本管理目标及职责复核。修正执行入口、阶段交接和测试覆盖。只有业务行为或验收口径确实需要调整的条款才进入 PRD 评审。撤回此前直接合并 D2、D3 及直接取消原评审规则的建议。

## 1. 为什么同一项目执行出两种相反结果

| 已核事实 | 对交付的影响 | 纠正方式 |
|---|---|---|
| [蓝图 §15.2～15.4](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/BP-WKG-v2.1.md#L571-L613) 已定义 ENG-001～016、工作流和交付记录。§0.2 区分已确认产品方向与待整版评审的细则 | ENG-015 要求单一变更目标、可追溯和相应岗位复核。没有由此规定每个测试或文档任务必须独立开 PR | 继续执行原工程约束，按已采纳的版本规则决定分支与评审方式。将任务、提交、PR、版本分别管理 |
| 独立版本规则 V1.0 标注 REVIEW。§4.2 为建议，§11 列待确认项。用户已指示 D1 参考该规则执行。该文件未见于本次 master 文件树 | 首份执行提示词第 3、6、7 节固化了七条分支、逐项人数和合入前置条件。后续简化指令又取消前置条件。两次都没有以同一份仓库规则说明哪些条款发生了变化 | 将原文件纳入仓库，在同一份文件注明适用版本、已采纳条款、待决项及变更记录。明确哪些约束适用于开发、合并、打标和生产发布。任务提示词只引用，不另写相反规则 |
| [AGENTS.md 第 3、13 行](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/AGENTS.md#L1-L15)、[文档导航](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/README.md#L17-L36) 和阶段文档末尾仍将 D1 指向下一轮 | 新会话可能重做 D1，或误把原计划当成尚未实现的需求 | 执行入口改为查当前主线、索引、缺陷和阶段，不长期写死版本。当前 D1 只处理已确认的余项 |
| [交付索引](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/DI-WKG-v2.2.md#L21-L32) 已写 0.2.0，但远端追溯只登记 D0。master 已有提交说明为 patch 的 D1 变更。PR #1～#5 仍开放，未发现版本标签 | 按 PR 状态会误判代码没进主线，按包版本会误判发布已完成 | 在原 DI 补录 D1 SHA，单列旧 PR 和标签。逐份比对仍有无独立差异，避免重复合入。历史 wheel 的摘要不能自动当成从该提交重建的证明 |
| GitHub 返回 master 未受保护、当前可见规则集为空，树中未见 Actions 工作流 | GitHub 可见设置未强制上述流程。无法据此断言仓库外无检查或无人复核 | 保留流程责任。只将团队明确采纳、能稳定执行的检查设为合并约束。上线门禁与开发测试分开 |

**直接原因可追溯到执行指令。** 我在第一份提示词里要求四项先分别合入 master 才允许准备版本，导致五个 PR 等待时没有交付统一候选。后续又提议把阶段合并。没有证据表明技术依赖要求这两种做法。不能单凭远端提交推断实际操作者、外部审批或其动机。

## 2. 代码核查与复现

对照 GitHub 文件树校验了本次使用的 src 文件。Python 3.12.16、隔离 PostgreSQL 16.2、仓库自带模拟 WeKnora。Ruff 通过，原有 pytest 54 通过、2 条依赖弃用警告。单独运行 test_wkg_review.py，3 通过、2 失败。未连接生产 WeKnora、三端或 Docker。

| 场景 | 实测结果 | 应处理的位置 |
|---|---|---|
| 显式指定共享库上传 | TARGET_INVALID，写请求 0，当前附件密文已清除 | 保留回归 |
| 已配置的默认库从自有目录消失，上传时未显式传库 | TARGET_INVALID，写请求 0，密文仍在，未标记过期 | 重开 DEF-001，修实现和测试 |
| 上传指定自有库，查询共享目录超时 | SCOPE_INCOMPLETE，写请求 0，密文仍在，未标记过期 | 同一缺陷。保留拒绝语义，独立修复清理 |
| 共享目录超时 | own 检索成功。自有文档正文、状态和显式自有写入均为 SCOPE_INCOMPLETE | DEF-002 保持待裁决，不能通过放宽授权修清理问题 |
| 正文末页 | truncated=false、next_cursor=null，未直接返回 has_more | 核对 A-READ-016 的取值规则。尚不能据此认定业务阅读失败 |

[PRD-03 §9.3](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/prd/PRD-WKG-03-v1.0.md#L268-L272) 和 ENG-012 已规定拒绝、超时后的清理。[D1 Task 1](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/DEV-PLAN-D1.md#L21-L50) 将主要用例收窄到显式不可写目标。[write.py](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/src/wkg/write.py#L43-L101) 第 50 行目录查询可先失败，第 51～67 行只处理显式目标，第 96 行默认选库又能单独失败。两个出口均绕过清理。

**最小修复建议**　复用当前授权域和附件引用的清理逻辑，覆盖已核实的两个终止路径。验证拒绝事务回滚后清理仍持久有效，正常存储下立即清除，释放失败则隔离并复查。不读取被拒绝附件，不删除其他暂存，不改投目标，不增加上游写请求，不重发未知提交。再按原需求检查取消、超时等相邻退出路径，未测项单列。现有主线索引只证明显式拒绝路径，缺陷册“本地已修复”应改为部分修复。

**复现**　将随附测试放入独立工作树 src/tests/，在 src/ 下用现有测试环境运行下列命令。测试会创建临时库，只能给 WKG_TEST_DATABASE_URL 指定可丢弃的测试 PostgreSQL。两项失败针对密文未清除。分页和 DEF-002 用例记录现行为，不能替代正式验收。

```bash
python -m pytest -q -s tests/test_wkg_review.py --tb=short
```

## 3. 哪些改 Agent，哪些改 PRD

按[蓝图 §17](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/BP-WKG-v2.1.md#L629-L637) 分工。

| 决定 | 维护位置与动作 |
|---|---|
| 开发规范和发版动作 | BP §15 继续管工程要求。版本规则管分支、评审、版本、标签和制品。AGENTS.md 负责指向原文及执行顺序。不要把人数、分支数复制进各卷 PRD |
| 测试范围比需求窄 | 在 D1 现有缺陷、回归和 DI 中补齐，沿用 PRD-03，不降低原清理要求 |
| 正文末页如何验 | [PRD-02 §9.2](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/prd/PRD-WKG-02-v1.0.md#L270-L274) 将 has_more 放在分库列表，而 [A-READ-016](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/prd/PRD-WKG-02-v1.0.md#L1551-L1573) 使用 page2.has_more。建议明确它是证据派生值，正文末页同时检查 next_cursor 为空及 truncated 为 false。若必须是原生响应字段，再评审契约变更 |
| 共享依赖异常是否允许自有读写 | [BP 2.1.1 §3](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/BP-WKG-v2.1.1.md#L38-L48) 保留裁决。先确定独立归属证明与禁止条件，涉及权限规则先回蓝图，再同步 02、03。当前不改 |
| 阶段或发布条件 | [阶段基线 §3](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/SB-WKG-v2.2.md#L58-L78) 继续保留 D2 实读、D3 实写及读回。两者依赖 D1，D4 依赖两者。版本号仍属建议，不能由执行指令改变阶段 |

正式计划准入与发布是两个独立决定。[SB 2.1 §7.4](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/docs/SB-WKG-v2.1.md#L394-L405) 要求核对 PRD 第 28、31、35 章。四卷当前均为 REVIEW / BLOCKED_FOR_PLAN。D1 继续限定在已登记修正。D2 优先核对 01、02 的身份和归属证据、真实上游目录样本、消费者输入与裁决，未满足前可准备样本和评审材料，不直接把正式计划标成获批。

[门禁脚本](https://github.com/smc-copilot/weknora-gateway/blob/a31d7a35190a7f788c54e089132ef4d3f626b0b6/src/scripts/gate.py#L17-L33) 从 src/docs/baseline/ 读取冻结断言。本次四对 PRD 仅导航行不同。若后续调整验收，须经评审绑定新版本和对应证据输入，禁止覆盖旧快照。本轮未提供正式证据，实跑 78 项缺失，退出码 1。保留正式发布阻断。

## 4. 建议写入现有 AGENTS.md 的执行条款

以下为建议文本，替换写死版本与“下一轮 D1”的句子。保留原有权限、数据与测试约束。版本规则文件落库后补其实际链接。

> 1. 先核对远端主线、当前工作树、相关 PR 实际差异与交付索引。版本读取工程文件，里程碑读取阶段基线。若记录冲突，先说明已实现、仍缺、已验证和待裁决的部分，不重做已存在能力。
> 2. 沿用 BP 第 15、17 章和项目版本规则。逐项引用适用的 ENG、ITEM、REQ、验收编号与出口。按任务列出成功、拒绝、超时、回滚后的可见结果与禁止副作用。未覆盖的强制路径不得随任务一并标为完成。
> 3. 区分需求计划准入、开发与测试、合并复核、标签、正式发布。每个限制只约束对应动作，写明规则出处。不得自设或取消批准人数、分支要求、阶段依赖或验收条件。存在条款冲突时列明冲突和需裁决的具体动作，继续其余已授权工作。
> 4. 以可验证功能为交付目标。按已采纳规则组织分支和 PR。即使待合并，也可在隔离工作区对固定提交做集成预检和试构建。记录实际源码与制品来源，不冒充主线正式构建。
> 5. 沿用唯一 DI，修复回写原缺陷、差额与测试证据。按当前阶段完成条件核实后再归档计划、切换导航。不得凭任务勾选、测试总数、PR 数量或版本号自动确认验收与上线。
