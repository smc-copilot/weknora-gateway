# 网关工程执行约定

当前起点是 `src/` 里的 `wkg` 0.1.0。先读 `docs/README.md`。产品能力以 `docs/BP-WKG-v2.1.md` 为准，工程决策以 `docs/BP-WKG-v2.1.1.md` 为准。进度只改 `docs/DI-WKG-v2.2.md`，不要新建下一版交付索引。

## 先读

1. `docs/SB-WKG-v2.2.md`：现在哪些功能已有源码，D0～D6 怎么排。
2. `docs/DI-WKG-v2.2.md`：实现、证据和发布状态。45 项本地测试不是验收通过。
3. `docs/CODE-BASELINE-v0.1.0.md`：模块边界。
4. `docs/GAP-WKG-v0.1.0.md` 与 `docs/DEFECT-WKG-v0.1.0.md`：差在哪里。
5. 对应的 `prd/PRD-WKG-0N-v1.0.md`。需求正文仍是 V1.0。

下一轮代码计划是 `docs/DEV-PLAN-D1.md`。不要跳到重写整个服务。

## 开发时

- 在 `src/wkg/` 上增量修改。目录、检索、正文、写入和授权已有实现。
- 同一条授权规则只保留一处。工具层不拼接 WeKnora URL，不读取空间 Key。
- 共享库的写请求保持为零。不要为了让测试变绿而改成先 POST 再依赖上游拒绝。
- DEF-002 在产品裁决前保持 `SCOPE_INCOMPLETE`。
- 正式验收证据缺失时，`python scripts/gate.py` 必须失败。不要提交空的 `result.json` 来让它通过。
- 结构变更使用新的编号 SQL，并保证已经执行过 `001.sql` 的库可以升级。

## 不要做

- 不要按 PRD 从零再生成一套网关。
- 不要把 Dispatch 的 30 个工具、空间参数或静态 Key 回退加回来。
- 不要把本地 pytest 通过数写成交付索引里的验收通过或发布通过。
- 不要修改 `src/docs/baseline/` 里的冻结输入来迁就当前代码。
