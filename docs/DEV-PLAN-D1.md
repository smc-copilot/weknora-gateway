# D1 工程修正实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `src/` 的 v0.1.0 上完成三件增量：拒绝后的附件密文立即清除、数据库脚本可按编号升级、部署文件权限不足时拒绝启动。

**Architecture:** 继续使用 `wkg` 的现有模块。清理放在 `write.py` 的拒绝路径和 `server.maintain`。迁移仍由 `core.schema` 在同一把迁移锁里执行。文件权限是启动检查，不把空间 Key 改存到新的存储系统。

**Tech Stack:** Python 3.12、pytest、psycopg 3、PostgreSQL、现有 FastAPI 与 HTTPX 测试夹具。

## Global Constraints

- 工作树是 `src/`。不要新建另一个网关，不要恢复 Dispatch 的 30 个工具。
- 共享目标的原生写请求保持为 0。
- DEF-002 的 `SCOPE_INCOMPLETE` 在本计划中不修改。
- 78 条正式验收证据仍然缺失。本计划的测试是本地回归，不能把交付索引改成验收通过。
- 测试数据库使用已有的 `WKG_TEST_DATABASE_URL`。没有该变量时不要改用生产库。

---

### Task 1: 拒绝上传后清除附件密文

**Files:**
- Modify: `src/wkg/write.py`
- Modify: `src/wkg/server.py` (`maintain`)
- Test: `src/tests/test_gateway.py`

**Interfaces:**
- Consumes: `stage(kid, name, data, actor)`，返回 `attachment_ref`。`Peer.call` 已能调用 `upload_document`。
- Produces: 显式目标不可写时，对应 `attachments.payload` 为 NULL，且 `upstream.posts` 仍为 0。`maintain()` 对已标记清除的行同样把 payload 置空。

- [ ] **Step 1: Write the failing test**

在 `src/tests/test_gateway.py` 增加：

```python
def test_rejected_upload_clears_payload(peer, upstream):
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    data = io.BytesIO()
    writer.write(data)
    ref = stage(peer.account["k"], "blank.pdf", data.getvalue(), "qa")["attachment_ref"]
    assert peer.call("upload_document", attachment_ref=ref, knowledge_base_id="s")["code"] == "TARGET_INVALID"
    assert upstream.posts == 0
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None
    maintain()
    with db() as c:
        assert one(c, "SELECT payload FROM attachments WHERE ref=%s", ref)["payload"] is None
```

`maintain` 从 `wkg.server` 导入。`db`、`one`、`stage` 与 `test_files` 使用同一来源。

- [ ] **Step 2: Run the test and confirm it fails**

Run from `src/`: `python -m pytest tests/test_gateway.py::test_rejected_upload_clears_payload -q`

Expected: FAIL，因为 payload 仍为加密字节。

- [ ] **Step 3: Clear the payload when the explicit target is not writable**

在 `wkg/write.py` 的 `write()` 中，显式目标不可写并即将抛出 `TARGET_INVALID` 之前，若存在 `attachment_ref`，只清除这一条，不调用 `consume`：

```python
with db() as c:
    c.execute(
        "UPDATE attachments SET payload=NULL WHERE ref=%s AND domain=%s",
        (ref, domain),
    )
```

`server.maintain()` 仍只清理已经到期的行。合法暂存在 10 分钟内必须保留。测试的第二次 `maintain()` 只确认拒绝路径已经把 payload 置空。

- [ ] **Step 4: Re-run the test**

Run: `python -m pytest tests/test_gateway.py::test_rejected_upload_clears_payload tests/test_gateway.py::test_files tests/test_gateway.py::test_shared_no_post -q`

Expected: PASS。`test_files` 的成功上传仍是一次 POST。`test_shared_no_post` 的 posts 仍为 0。

- [ ] **Step 5: Commit**

```bash
git add src/wkg/write.py src/tests/test_gateway.py
git commit -m "fix: clear staged attachment payload when the upload target is rejected"
```

### Task 2: 按编号执行后续 SQL

**Files:**
- Modify: `src/wkg/core.py` (`schema`)
- Create: `src/wkg/002.sql`
- Test: `src/tests/test_gateway.py`

**Interfaces:**
- Consumes: `wkg_schema(version, digest, structure, ready, master_check)` 已有版本 1。
- Produces: `schema(migrate=True)` 在版本 1 的库上执行 `002.sql` 后把版本改为 2。空库一次迁到 2。摘要与 `shape()` 不一致时仍是 `SCHEMA_DRIFT`。

- [ ] **Step 1: Write the failing test**

```python
def test_schema_upgrades_from_version_1(database):
    info = schema(migrate=True)
    assert info["version"] == 2
```

现有 `test_schema` 若断言版本等于 1，改为断言 2，并断言 `002.sql` 的摘要已写入 `wkg_schema`。

- [ ] **Step 2: Run it and confirm failure**

Run: `python -m pytest tests/test_gateway.py::test_schema tests/test_gateway.py::test_schema_upgrades_from_version_1 -q`

Expected: FAIL，当前 `schema()` 固定版本 1。

- [ ] **Step 3: Apply numbered scripts in order**

`002.sql` 内容只增加一张升级标记表，避免改动业务列：

```sql
CREATE TABLE schema_upgrades(
  version int PRIMARY KEY,
  applied_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO schema_upgrades(version) VALUES (2);
```

`schema()` 改为：

- 列出 `wkg/001.sql`、`wkg/002.sql`。
- 空库在 `migrate=True` 时按顺序执行，并插入版本 2 的摘要行。版本 1 的历史行保留或替换为一条当前版本行，二者择一后在测试里固定。选择保留单行：`UPDATE wkg_schema SET version=2, digest=..., structure=...`。
- 已是版本 1 的库只执行 `002.sql`，再更新该行。
- 版本大于文件数，或摘要与当前文件不一致，抛出 `SCHEMA_DRIFT`。

- [ ] **Step 4: Re-run schema tests**

Run: `python -m pytest tests/test_gateway.py::test_schema tests/test_gateway.py::test_schema_upgrades_from_version_1 tests/test_gateway.py::test_checkpoint_gap -q`

Expected: PASS。已有撤权数据的测试库仍能打开。

- [ ] **Step 5: Commit**

```bash
git add src/wkg/core.py src/wkg/002.sql src/tests/test_gateway.py
git commit -m "feat: apply numbered SQL migrations after the initial schema"
```

### Task 3: 拒绝宽松权限的部署文件

**Files:**
- Modify: `src/wkg/native.py` 或 `src/wkg/core.py` 中启动读取 registry 与 DSN 的位置
- Test: `src/tests/test_gateway.py`

**Interfaces:**
- Consumes: 环境变量 `WKG_REGISTRY`、`WKG_DATABASE_URL_FILE`。
- Produces: 在 POSIX 上，模式含 group/other 读权限时抛出 `PROOF_MISSING` 或单独的 `PRIVATE_FILE`。Windows 测试通过替换 `os.stat` 的 `st_mode` 调用同一判断函数。

- [ ] **Step 1: Write the failing test**

```python
def test_registry_must_be_private(tmp_path, monkeypatch):
    path = tmp_path / "registry.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr("wkg.native.os.name", "posix")
    monkeypatch.setattr(
        "wkg.native.os.stat",
        lambda p: type("S", (), {"st_mode": 0o100644})(),
    )
    with pytest.raises(Error) as caught:
        assert_private(path)
    assert caught.value.code == "PRIVATE_FILE"
```

函数名以最终实现为准，测试和实现使用同一个名字。

- [ ] **Step 2: Run it and confirm failure**

Run: `python -m pytest tests/test_gateway.py::test_registry_must_be_private -q`

Expected: FAIL，函数尚不存在。

- [ ] **Step 3: Add the mode check**

```python
def assert_private(path):
    if os.name != "posix":
        return
    mode = os.stat(path).st_mode
    check(mode & 0o077 == 0, "PRIVATE_FILE")
```

在 `registry()` 读取文件之前对 `WKG_REGISTRY` 调用。数据库 URL 文件在 `core.db` 打开前调用。不要把文件内容写入异常。`0o600` 通过，`0o644` 拒绝。

- [ ] **Step 4: Re-run**

Run: `python -m pytest tests/test_gateway.py::test_registry_must_be_private tests/test_gateway.py::test_audit -q`

Expected: PASS。审计日志断言仍然不包含业务 Key 和空间 Key。

- [ ] **Step 5: Commit**

```bash
git add src/wkg/native.py src/wkg/core.py src/tests/test_gateway.py
git commit -m "fix: refuse group-readable registry and database URL files"
```

### Task 4: 核对 Compose 只监听本机

**Files:**
- Test: `src/tests/test_gateway.py`

**Interfaces:**
- Consumes: `src/compose.yaml` 的 gateway `ports`。
- Produces: 测试失败时说明端口绑定不是 `127.0.0.1`。不启动 Docker。

- [ ] **Step 1: Write the test**

```python
def test_compose_binds_loopback():
    text = Path("compose.yaml").read_text(encoding="utf-8")
    assert "127.0.0.1:${WKG_PORT:-8765}:8080" in text
    assert "0.0.0.0:" not in text
```

- [ ] **Step 2: Run it**

Run from `src/`: `python -m pytest tests/test_gateway.py::test_compose_binds_loopback -q`

Expected: PASS。若失败，只修正测试所依赖的当前合法绑定写法，不要改成监听所有网卡。

- [ ] **Step 3: Commit**

```bash
git add src/tests/test_gateway.py
git commit -m "test: keep the compose gateway bound to loopback"
```

## 计划自检

- DEF-001 由 Task 1 覆盖。DEF-002 明确不在本计划修改。DEF-003 只做文件权限，不做密钥管理系统。
- 顺序迁移由 Task 2 覆盖。Compose 监听范围由 Task 4 覆盖。
- 正式 78 项证据、真实 WeKnora 和三端联调留给后续已准入的工作。D2 仍是 REVIEW / BLOCKED_FOR_PLAN，本文件不生成 D2 计划。

## D1 差额复核

| ENG / ITEM / REQ / A 或 EXIT | 触发条件 | 预期返回与禁止副作用 | 涉及函数 | 测试 ID | 执行结果或缺口 |
|---|---|---|---|---|---|
| ENG-009、ENG-012 / ITEM-01-010 / REQ-WRITE-001、REQ-WRITE-003 / A-WRITE-002、A-WRITE-008 / T08、T14 | 显式共享库 | TARGET_INVALID，不读正文，不写上游，本次密文立即为空 | `discard_upload` | `test_rejected_file_is_cleared[explicit_shared]` | 2026-12-19 通过。上游 posts 为 0 |
| 同上 | 默认库消失且不传库 ID | TARGET_INVALID，不改投其他库，本次密文为空，同域其他暂存不变 | `choose`、`discard_upload` | `test_rejected_file_is_cleared[default_disappears]` | 2026-12-19 通过 |
| ENG-012 / REQ-WRITE-003 / DEF-002 | 共享目录超时且指定自有库 | SCOPE_INCOMPLETE，不降级为 own，不写上游，仍清除本次副本 | `catalog`、`discard_upload` | `test_rejected_file_is_cleared[shared_timeout]` | 2026-12-19 通过。未改变 DEF-002 的拒绝码 |
| ENG-008、ENG-012 / A-WRITE-009 | 一次清除 SQL 失败 | 引用不可再消费，一条 CLEANUP_FAILED，维护任务再清空 | `_clear_rejected`、`maintain`、`housekeeping` | `test_rejected_cleanup_retry`、`test_housekeeping_retries_within_sixty_seconds` | 通过。调度用取消 30 秒睡眠验证，不是 60 秒实跑。数据库整体不可用未测 |
| ENG-007、ENG-010、ENG-016 / Task 2～4 | 迁移、权限、Compose | 沿用已有测试，不重做 | `schema`、`assert_private`、`gateway_ports` | `test_schema_upgrades_from_version_1`、`test_registry_must_be_private`、`test_compose_binds_loopback` | 随全量回归复跑。POSIX 用例在 Windows 跳过。无 Docker，不写容器部署通过 |
