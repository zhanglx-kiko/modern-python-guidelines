# 第21章 Web API 与框架实践

> **本章关联正式规则**：
> - [PY-WEB-001 Web API 应分离请求与响应契约，并区分 HTTP `If-Match` 前置条件失败（`412`）与普通业务冲突（`409`）](../rules/PY-WEB-001.md)（【推荐】）
> - [PY-WEB-002 列表接口应分页并设上限，游标分页优于深偏移](../rules/PY-WEB-002.md)（【推荐】）
> - [PY-WEB-003 错误响应应结构化且不泄露内部细节，状态码与错误码分工明确](../rules/PY-WEB-003.md)（【推荐】）
> - [PY-WEB-004 接口演进优先兼容新增：加字段不删字段，破坏性变更走新版本](../rules/PY-WEB-004.md)（【参考】）
> 根环境用标准库验证 HTTP 决策。[独立集成套件](../../integrations/README.md)通过真实框架请求核对 Pydantic 严格输入、FastAPI 响应裁剪、Django 异步 ORM 与事务，并用 SQLAlchemy 在 MySQL 和 PostgreSQL 上验证并发写入、约束和回滚。传输层、生产鉴权与异步 SQLAlchemy 会话需另验。

## 1. 本章解决什么工程问题

Python Web 服务在线上最常见的系统性事故，通常出在“接口契约含糊”与“误解框架并发及会话生命周期”：

1. **在异步路由里运行阻塞代码拖垮整个服务**：在 FastAPI 的 `async def` 路由中直接调用同步 ORM、同步 `requests` 或 `time.sleep`，冻结主事件循环导致全站并发请求雪崩。
2. **输入输出直接透传 ORM 模型**：把数据库表实体直接序列化返回给客户端，既容易意外泄露密码哈希/内部审计字段，又在懒加载关联属性时触发 N+1 查询或 `DetachedInstanceError` / `SynchronousOnlyOperation`。
3. **错误响应格式五花八门且泄漏内部堆栈**：不同接口有的返回 `200 + {"err": -1}`，有的返回 `500` 裸 HTML，有的直接把原始 SQL 或 Python 异常原文暴露给前端。
4. **忽略分页、幂等与并发更新保护**：列表接口不设上限被一次拉爆内存；创建/扣减接口没有幂等键或乐观锁，重试与并发点击造成双倍扣款。

---

## 2. 适用项目与版本条件

- **通用 Web 实践**：适用于 Python `3.11–3.15` 下任意 WSGI/ASGI Web 服务与 HTTP JSON API。
- **框架文档核验范围**：
  - **Pydantic v2**（[Pydantic Strict Mode 文档](https://docs.pydantic.dev/latest/concepts/strict_mode/)）
  - **FastAPI**（[0.163.2 的 Python 下限为 3.11](https://pypi.org/project/fastapi/0.163.2/)，参见 [异步调度说明](https://fastapi.tiangolo.com/async/)，2026-12-17 核验）。
  - **Django 6.1**（[Python 3.12–3.14，6.1.3 起支持 3.15](https://docs.djangoproject.com/en/6.1/faq/install/)，2026-12-17 核验）。Python 3.11 项目需另选兼容版本。
  - **SQLAlchemy 2.0** 同步与异步 `Session`（[SQLAlchemy 2.0 Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)）

---

## 3. 第一部分：通用 Web API 工程规范（跨框架）

### 3.1 HTTP 请求响应契约、状态码与统一错误体

1. **准确使用标准 HTTP 状态码**：
   - `200 OK` / `201 Created` / `204 No Content` 表达成功语义；
   - `400 Bad Request` / `422 Unprocessable Content` 表达请求语法或参数校验失败；
   - `401` 表示缺少有效认证凭据，响应须提供 `WWW-Authenticate` 挑战。`403` 表示服务器理解请求但拒绝执行，原因可以与凭据无关。
   - `404 Not Found`（资源不存在或按隐私策略隐藏无权资源）、`409 Conflict`（业务版本号冲突、资源状态不允许变更或幂等键同键异参冲突）、`412 Precondition Failed`（RFC 9110 条件请求头 `If-Match` 等前置条件不满足）、`429 Too Many Requests`（限流，尽量附 `Retry-After`）；
   - `500` / `502` / `503` / `504` 保留给服务端或上游故障，不要把客户端非法参数包装成 `500`。
2. **全服务统一脱敏错误响应结构**：包含稳定机器可读 `code`（如 `invalid_boxes`、`order_version_conflict`）、人类可读 `message`、可选字段级 `details` 以及用于排障关联的 `request_id`；生产响应**不要**返回 Python Traceback、SQL 语句或内部宿主机路径。

### 3.2 输入模型、输出模型与向后兼容演进

- **输入模型（Request Schema）与输出模型（Response Schema）分离，并与 ORM 持久化模型解耦**：
  - 入口显式定义允许接收的字段（防御 Mass Assignment 批量赋值越权，例如不允许用户直接传入 `is_admin` 或 `paid_amount`）；
  - 出口显式定义白名单输出字段，防止 ORM 表新增内部列时自动对外泄露。
- **演进原则**：对外 API 优先采用**向后兼容增量演进**（新增可选响应字段、新增带默认值的可选请求字段）；重命名或删除字段、改变字段类型或收紧必填约束属于破坏性变更，需通过版本路径或废弃过渡期治理。

### 3.3 分页、幂等与并发更新

1. **所有集合查询接口强制有界分页**：服务端强制校验并限制单页最大 `page_size`（如 `<= 100`）；大数据量高频变动列表优先采用**游标分页（Keyset / Cursor Pagination）**，避免深翻页 `OFFSET 100000` 扫表与漏重数据。
2. **先核对重放协议**。按[第15章](./15-networking-and-external-calls.md)确认服务端在整个窗口内保证同作用域、同键、同载荷重放。当前样例只识别可确认的上次成功，状态已变时按业务冲突处理并对账。`409` 是本例对同键异参的选择，存储端约束见[第16章](./16-databases-transactions-and-cache.md)。
3. **并发写保护与 `412` vs `409` 精确区分（关联 [PY-WEB-001](../rules/PY-WEB-001.md)）**：
   依据 [RFC 9110 §13.1.1（`If-Match`）](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1) 与 [§15.5.13（`412 Precondition Failed`）](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.13)，必须明确区分 HTTP 协议级条件请求失败与业务层版本冲突，不能笼统全部返回 `409`：

| 场景 | 请求形态 | 预期 HTTP 状态码 | 数据库/存储写入次数 | 说明 |
| --- | --- | --- | --- | --- |
| 现存资源强匹配 | `*` 或列表 `"old", "v2"` 命中 `"v2"` | `200 OK` | `1` 次 | 弱标签不能强匹配，标签内部的逗号不能当成分隔符 |
| 条件头语法错误 | 未闭合引号等 | `400 Bad Request` | `0` 次 | 样例拒绝畸形条件 |
| 条件更新 ETag 过期且目标状态不同 | `If-Match: "v1"`，当前已为 `"v2"` 且箱数不同 | **`412 Precondition Failed`** | `0` 次 | 标准 HTTP 前置条件失败，提示重新读取 |
| 已确认成功的重放 | 服务端留有该键和相同请求参数的成功记录，当前仍符合目标状态 | 允许 `200 OK` | `0` 次 | 仅箱数相同不足以证明已成功 |
| 请求体携带业务 `expected_version` 不匹配（未走 `If-Match`）或幂等键同键异参 | `{"expected_version": 1, ...}` 当前已是 `2` | **`409 Conflict`** | `0` 次 | 属于资源当前业务状态冲突而非 HTTP 条件头失败 |

**求值顺序是本地取舍，先说清。** 上表的样例先做业务检查（认幂等重放、同键异参报 `409`、业务 `expected_version` 不匹配报 `409`），再判断 `If-Match` 前置条件；条件头语法本身畸形时仍先报 `400`。这与 RFC 9110 的默认预期不同：[§13.2 前置条件求值](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.2) 要求在执行方法之前先求值前置条件，不满足就回 `412`，通用 HTTP 客户端和中间件也是按这个顺序理解的。

为什么本地反着来？因为重放请求带着的是旧 ETag。若先判 `If-Match`，一笔其实已经成功、只是回执丢了的请求会被误报 `412`，客户端以为没成功、换个键再提交，就成了两单。先认重放，才能把原结果还给它。代价也要认：这不是标准条件请求语义，对外文档必须写明顺序；没有幂等键的普通条件更新不受影响，ETag 过期照样 `412`。如果你的接口不做幂等重放，就别学这个顺序，按 RFC 先判前置条件。强比较规则见 [RFC 9110 §8.8.3.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-8.8.3.2)（2026-12-17 核验）。

> **实测依据** [PY-WEB-001](../rules/PY-WEB-001.md) · [`evaluate_order_update_request`](../../examples/patterns/security_and_web.py) · [`evaluate_if_match_returns_409_bug`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_web_001_strong_lists_and_zero_write_decisions`](../../tests/test_stage3_security_web_data_ai.py)

---

## 4. 第二部分：框架专项实践（文档核验与解释性示例）

> **示例性质说明**：以下片段用于说明边界。可执行样板和覆盖清单见[独立集成验证](../../integrations/README.md)。

### 4.1 FastAPI 专项：`async def` vs `def` 与阻塞隔离

根据 [FastAPI 官方异步文档](https://fastapi.tiangolo.com/async/)（2026-12-17 核验），线程池调度适用于框架调用的同步路由和依赖。业务代码直接调用的普通函数仍在当前线程运行。
- **原生非阻塞 I/O 或轻量纯内存逻辑 → `async def` 路由**：直接运行在主事件循环线程上，适合调用原生异步驱动（如 `httpx.AsyncClient`、`asyncpg`、`SQLAlchemy AsyncSession`）或微秒级内存逻辑；**不要**在 `async def` 路由中直接调用 `time.sleep()`、同步 `requests` 或同步数据库会话，否则会阻塞该事件循环。
- **阻塞型同步 I/O（同步 DB / 同步 HTTP SDK / 文件读取） → 普通 `def` 路由**：由底层 Starlette/AnyIO 自动放入外部线程池运行，避免阻塞事件循环；若 `async def` 中偶发需要调用少量同步 I/O，必须通过 `await run_in_threadpool(fn, ...)` 或 `await asyncio.to_thread(fn, ...)` 显式卸载。
- **重 CPU 计算（图像处理、大批量加密/压缩/解析）**：既不应放进 `async def` 冻结事件循环，也不应在带 GIL 的常规 CPython 中盲目塞进 Web 线程池互相争抢 GIL——应卸载到独立进程池（`ProcessPoolExecutor`）或异步任务队列 Worker 中执行。

```python
# 说明 FastAPI 路由的同步与异步分工。此片段不在集成套件中执行。
# from fastapi import FastAPI
# app = FastAPI()
#
# @app.get("/sync-db-orders")
# def list_orders_sync() -> list[dict[str, object]]:
#     # 使用同步数据库驱动时用普通 def，交由线程池执行而不阻塞事件循环
#     ...
#
# @app.get("/async-db-orders")
# async def list_orders_async() -> list[dict[str, object]]:
#     # 全链路使用 asyncpg / AsyncSession 等非阻塞 await 调用
#     ...
```

### 4.2 Pydantic v2 专项：Lax 默认强转 vs Strict 模式

根据 [Pydantic v2 Strict Mode 文档](https://docs.pydantic.dev/latest/concepts/strict_mode/)（2026-12-16 核验）：
- Pydantic v2 **默认为 Lax 模式**：会尝试把 `"3"` 转为 `int`，甚至把 `True`/`False` 转为 `int`（`1`/`0`）以及把 `"true"`/`1` 转为 `bool`；
- 对照本手册 [PY-VAL-001](../rules/PY-VAL-001.md) 的严格 JSON 契约，若接口禁止字符串数字和布尔值混充整数，必须显式启用 `model_config = ConfigDict(strict=True)` 或针对关键字段声明 `Field(strict=True)` / `StrictInt` / `StrictBool`（注意在 Strict 模式下 Pydantic 显式拒绝 `bool` 传入 `int` 字段），并在需要拒绝未知字段时显式配置 `extra="forbid"`（或按前向兼容策略保持 `extra="ignore"`）。

### 4.3 Django 专项：异步视图、异步 ORM 与事务边界

据 [Django 6.1 QuerySet 求值规则](https://docs.djangoproject.com/en/6.1/ref/models/querysets/#when-querysets-are-evaluated) 和 [异步支持](https://docs.djangoproject.com/en/6.1/topics/async/)（2026-12-17 核对文档）：
- 未求值时 `filter()` 和 `qs[:10]` 通常仍返回惰性查询集。`qs[::2]` 会求值并返回列表，`qs[0]` 通常执行有限查询。已完整求值后切片返回列表，索引可复用缓存。同步迭代、`list(qs)`、`len(qs)` 以及访问未加载的关联或延迟字段，若实际触发同步数据库 I/O，在异步上下文可能抛出 `SynchronousOnlyOperation`。
- 对实际查询使用 `await Order.objects.aget(pk=order_id)`、`acreate()`、`aupdate()` 或 `async for`。必须调用同步逻辑时通过 `asgiref.sync.sync_to_async` 桥接。
- **关键事务限制**：Django 的数据库事务控制（`@transaction.atomic`）目前在原生异步模式下仍存在限制；若业务需要可靠数据库事务，官方文档建议将事务单元封装为同步函数，再由异步视图通过 `await sync_to_async(run_in_tx)(...)` 调用，或在以同步 ORM 为主的项目中直接使用标准同步 WSGI 视图以避免不必要的异步复杂度。

### 4.4 ORM 会话与请求生命周期（以 SQLAlchemy 2.0 为例）

根据 [SQLAlchemy 2.0 Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)（2026-12-16 核验）：
- 每个并发任务独享 `AsyncSession`。若多个步骤必须同事务原子提交，在一个会话中顺序执行。请求结束时由创建方关闭会话。
- `async with session.begin():` 定义事务边界。`expire_on_commit=False` 可保留已加载的属性，未加载的关联仍需显式取得。在会话内备好响应需要的字段，避免序列化阶段隐式发起 I/O。

---

## 5. API 测试与契约验证

Web 服务测试不应只写单测绕过路由，也不应只靠端到端线上压测：

1. **核心业务与校验逻辑**：脱离 Web 框架直接运行高速纯单元测试（如本仓库补货单校验测试）；
2. **HTTP 契约测试**：使用框架测试客户端（ASGI/WSGI 内存客户端，如 `TestClient` / Django `Client`）验证路由参数解析、状态码、错误响应 JSON 结构、认证鉴权拒绝（401/403）、字段白名单不泄露内部属性；
3. **真实持久化集成测试**：在隔离测试数据库上验证完整“HTTP 请求 → 事务提交/失败回滚 → 独立连接/查询核验落盘状态”。

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-WEB-001](../rules/PY-WEB-001.md) · [PY-WEB-002](../rules/PY-WEB-002.md) · [PY-WEB-003](../rules/PY-WEB-003.md) · [PY-WEB-004](../rules/PY-WEB-004.md)
- **相关规则**：[PY-VAL-001](../rules/PY-VAL-001.md)、[PY-DBT-001](../rules/PY-DBT-001.md)、[PY-DBT-002](../rules/PY-DBT-002.md)
- [第14章 异步编程与结构化并发](./14-async-and-structured-concurrency.md)：保护事件循环与结构化取消。
- [第16章 数据库、事务与缓存一致性](./16-databases-transactions-and-cache.md)：SQLAlchemy 与关系型数据库事务原则。
- [第17章 项目结构与模块边界](./17-project-structure-and-boundaries.md)：Web 路由层与领域核心解耦。

---

## 7. 权威来源

- [section-15.5.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.2) · [section-15.5.4](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.4) · [using-asyncsession-with-concurrent-tasks](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks)（官方文档，2026-12-18 核验）

- [RFC 9110 — HTTP Semantics (`If-Match` §13.1.1 & `412 Precondition Failed` §15.5.13)](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1)（标准参考，核验日期：`2026-12-16`）
- [FastAPI Documentation — Concurrency and `async` / `await`](https://fastapi.tiangolo.com/async/)（`tool-docs`，核验日期：`2026-12-16`）
- [Django 6.1 Documentation — Asynchronous support](https://docs.djangoproject.com/en/6.1/topics/async/)（`tool-docs`，核验日期：`2026-12-16`）
- [Pydantic v2 Documentation — Strict Mode](https://docs.pydantic.dev/latest/concepts/strict_mode/)（`tool-docs`，核验日期：`2026-12-16`）
- [SQLAlchemy 2.0 Documentation — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)（`tool-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. FastAPI `async def` 路由中是否混入了同步阻塞 I/O、同步 ORM 或 `time.sleep`？
2. 请求与响应模型是否与底层 ORM 实体分离，防止批量赋值越权与敏感字段泄露？
3. Pydantic 模型是否明确核对过 Lax 隐式转换与 `strict=True` 的边界？
4. 所有列表接口是否有分页上限，写接口是否考虑了幂等键与乐观锁？
5. ORM 会话是否严格绑定在单次请求生命周期内，且避免在事务提交后触发隐式懒加载？

---

## 补充：常用写法与取舍

列表接口不分页，平时数据少没人察觉；某天一张表涨到几十万行，一次请求把全表拉回来，数据库和服务一起被拖垮。§3.3 已经要求服务端强制上限，这里补两个选型时容易漏的：排序键要唯一稳定，否则翻页时同一条记录出现两次、另一条永远看不到；游标分页的代价是没法跳页、总数也贵，前端要页码和总条数时得提前说清、别硬凑。

接口演进同理，「加字段」也不是绝对安全——响应模型被多处复用时，新字段可能把不该给这个消费方的数据带出去。消费者不受你控制，破坏性变更的成本最终都算在自己头上，删字段改语义就走新版本并给下线窗口。

相关正式规则：[PY-WEB-002](../rules/PY-WEB-002.md)、[PY-WEB-003](../rules/PY-WEB-003.md)、[PY-WEB-004](../rules/PY-WEB-004.md)。
