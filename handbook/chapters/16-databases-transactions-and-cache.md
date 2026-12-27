# 第16章 数据库、事务与缓存一致性

> **本章关联正式规则**：
> - [PY-DBT-001 多步数据库写入在事务中途失败时必须完整回滚并经独立连接核验持久化状态](../rules/PY-DBT-001.md)（【强制】）
> - [PY-DBT-002 关系型数据库约束与重复提交幂等必须由数据库唯一与外键约束兜底，SQLite 外键须在无活动事务时开启并读回确认](../rules/PY-DBT-002.md)（【强制】，本章侧重幂等冲突处理与 SQLite 外键初始化顺序）
> - [PY-DBT-003 查询应走索引并避免 N+1：批量取数、只查所需列、分页带稳定排序](../rules/PY-DBT-003.md)（【推荐】）
> - [PY-DBT-004 数据库迁移应可回滚或向前修复，结构变更走 expand-contract](../rules/PY-DBT-004.md)（【推荐】）
> - [PY-DBT-005 缓存应有失效策略与容量上限，防穿透、击穿与雪崩](../rules/PY-DBT-005.md)（【推荐】）

## 1. 本章解决什么工程问题

持久层一旦出错，后果远比内存异常严重——半截脏数据会直接落盘并传播给对账、报表和下游服务。Python 数据库开发中最常见的六类问题包括：

1. **多步写入中途失败残留半完成数据**：先 `commit()` 了订单主表，再插第二条明细时触发约束失败，数据库中永久留下一个“没有完整明细的孤儿订单”。
2. **误解 `sqlite3` 的 `with conn:` 语义与版本差异**：以为 `with sqlite3.connect(...) as conn:` 退出时会自动关闭连接（其实它只负责提交/回滚事务，**不关闭连接**！），或不清楚 Python 3.11 `isolation_level` 与 Python 3.12+ `autocommit` 的差异。
3. **测试在同一个未提交事务里“自证清白”**：事务测试只检查当前连接内存状态或假 Mock，从未通过**独立连接**重新读取磁盘持久化状态，导致假通过。
4. **把外部网络调用塞进数据库事务内**：在打开数据库连接与行锁期间等待外部 HTTP 响应和重试，瞬间拖垮数据库连接池并造成大面积锁等待。
5. **N+1 查询与无保护并发覆盖**：循环内逐条查库，或先 `SELECT` 再覆盖写而无唯一约束、乐观锁或原子条件更新。
6. **在数据库事务尚未提交前就更新/失效缓存**：并发读请求立刻把旧值重新回填进缓存，造成长期脏缓存。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 中使用标准库 `sqlite3` 或第三方驱动/ORM（如 `psycopg`、`PyMySQL`、`SQLAlchemy 2.0`、`Django ORM`）的服务与工具。
- **跨版本 `sqlite3` 事务模式与外键初始化顺序（2026-12-16 核验自 Python 与 SQLite 官方文档）**：
  - **四个必须区分的概念**：Python `sqlite3` 的 `autocommit` 属性（3.12+）、传统 `isolation_level` 属性、SQLite 底层自身的自动提交状态，以及反映底层是否处于活动事务的只读属性 `conn.in_transaction`；
  - **SQLite 外键硬性顺序要求**：SQLite 官方明确规定，`PRAGMA foreign_keys = ON` **在存在活动事务（`conn.in_transaction == True`）时为无操作（no-op）且不抛异常**；同时不同构建的 SQLite 编译默认外键状态可能不同，不能依赖默认值，必须在**无活动事务状态**下执行 `PRAGMA foreign_keys = ON` 并**读回结果确认为 `1`**；
  - **Python 3.11**：仅支持 `isolation_level`（不支持 `autocommit` 参数，3.11 代码不要传入 `autocommit`）；采用 `sqlite3.connect(db_path, isolation_level=None)`（此时 `in_transaction` 为 `False`）→ 执行 `PRAGMA foreign_keys = ON` 并读回 `1` → 手工 `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK`（参考 [`open_sqlite_foreign_keys_verified`](../../examples/patterns/sqlite_transactions.py)），在 `3.11`、`3.14` 与 `3.15` 上表现完全一致；
  - **Python 3.12+（含 3.14 / 3.15）PEP 249 `autocommit=False` 正确顺序**：若直接以 `sqlite3.connect(db_path, autocommit=False)` 建连，连接建立瞬间即已开启活动事务（`conn.in_transaction == True`），随后执行 `PRAGMA foreign_keys = ON` 会静默失效，读回保持原值。反例在事务外预设并确认 `OFF`，因此非法子行可插入。若原值为 `ON`，事务内尝试关闭也不会生效，非法子行仍被拒绝。正确顺序是**先以 `autocommit=True` 打开连接 → 执行 `PRAGMA foreign_keys = ON` 并读回确认 `1` → 再切换 `conn.autocommit = False`** 进入 PEP 249 事务模式（参考 [`open_sqlite_pep249_with_foreign_keys`](../../examples/patterns/sqlite_transactions.py) 与反例 `enable_sqlite_fk_inside_active_tx_bug`）！
- **重要边界声明**：**绝对不得将本仓库 SQLite 局部实验的事务、外键与锁行为直接外推为 PostgreSQL、MySQL 或 Oracle 的保证**（例如 SQLite 为单文件写入锁、`PRAGMA foreign_keys = ON` 需按连接在事务外显式启用、DDL 行为及隔离级别与 InnoDB/PostgreSQL MVCC 存在本质差异）。

---

## 3. 核心工程决策

### 3.1 数据库连接、会话生命周期与所有权

1. **连接/会话按“单次业务单元或单次请求”创建并确定关闭**：不要把单个裸连接或 ORM `Session` 作为模块级全局对象跨请求或跨线程共享。
2. **显式区分“关闭连接”与“结束事务”**：
   - 标准库 `sqlite3`：`with contextlib.closing(sqlite3.connect(...)) as conn:` 确保关闭连接，再在内部管理明确事务边界；
   - SQLAlchemy 2.0（参考 [SQLAlchemy 2.0 Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)，2026-12-16 核验，同步会话见[独立集成验证](../../integrations/README.md)，异步会话需另验）：推荐使用 `with Session(engine) as session, session.begin():` 或 `with SessionLocal.begin() as session:` 明确框定事务与关闭边界；异步场景使用 `AsyncSession` + `async with session.begin():`，并注意 `expire_on_commit=False` 与禁止跨协程并发复用同一个 `AsyncSession`。

### 3.2 事务边界、原子写入与失败回滚（关联 `PY-DBT-001`）

1. **由应用用例编排层拥有事务边界**：底层仓储方法（插入主表、插入明细）应接收调用方传入的连接/会话，**不要在每个子步骤里各自 `commit()`**，否则中途失败时前面已提交的步骤无法回滚。
2. **失败路径必须完整回滚并暴露异常**：当多步写入中任意一步抛出约束错误、校验错误或系统异常时，整个事务必须执行 `ROLLBACK` 并向上传播错误，不要留下部分提交的半完成数据。
3. **验证持久化状态必须使用独立连接**：测试事务提交与回滚时，不要只查内存对象或同一个未关闭连接，应在事务结束后新开一条**独立数据库连接**查询主表与明细表，证明正常提交对外部可见、失败回滚后零残留脏行（完整条款见 **[PY-DBT-001](../rules/PY-DBT-001.md)**）。

### 3.3 唯一约束、幂等性与并发更新（关联 `PY-DBT-002`）

仅靠应用层“先 `SELECT` 检查不存在，再 `INSERT`”在并发环境下容易产生竞态覆盖或重复数据：

- **持久数据唯一性由数据库 `UNIQUE` 约束/索引兜底**：并发写入相同业务幂等键时，由数据库保证至多一条成功，应用层捕获唯一冲突（`IntegrityError`）并核对具体约束、创建人和有序明细——同键同参返回原结果、同键异参抛出冲突异常（见 [`submit_order_idempotent_sqlite`](../../examples/patterns/sqlite_transactions.py) 与正式规则 **[PY-DBT-002](../rules/PY-DBT-002.md)**）；
- **防并发丢失更新**：采用带业务条件或版本号的原子更新（如 `UPDATE orders SET status = ?, version = version + 1 WHERE order_no = ? AND version = ?`）并检查 `cursor.rowcount == 1`，零行命中时明确回滚并报版本冲突；
- **参数化查询防 SQL 注入**：所有动态值通过驱动参数占位符（SQLite 的 `?`、PostgreSQL 的 `%s`、SQLAlchemy 的绑定参数）传入，**不要**用 f-string 或 `%` 拼接 SQL 值。

### 3.4 ORM 与显式 SQL、N+1 查询与批量访问

- **不教条排斥 ORM，也不迷信 ORM**：标准 CRUD 与对象关系映射可用 ORM 提升可维护性；复杂统计聚合、特定索引提示、批量条件更新与性能关键路径可直接使用显式参数化 SQL 或 SQLAlchemy Core；
- **杜绝循环内逐条查库（N+1）**：查询订单列表后再在 `for` 循环中逐单查询明细会产生 `1 + N` 次数据库往返；应使用预加载（ORM `selectinload`/`joinedload`）或单次批量 `IN (...)` 查询并在应用层按主键索引组装；
- **批量写入用 `executemany` / 批量插入**：避免在循环中逐条执行带往返与提交的单行 `INSERT`。

### 3.5 外部调用与事务边界、缓存一致性

1. **禁止在数据库事务内发起外部 HTTP/RPC 调用**：应在事务外完成外部只读查询；若写库后需要通知外部系统，采用事务提交后再触发或 Transactional Outbox（本地消息表）模式，避免把慢网络锁死在数据库连接上。
2. **缓存更新与失效必须在数据库事务成功提交之后执行**：
   - 先更新数据库并提交，再删除/刷新缓存（Cache-Aside 失效策略），避免先删缓存再写库导致事务回滚或并发读回填旧值；
   - 缓存只是性能优化层而非唯一事实源，必须设定合理 TTL 与防止击穿/空值穿透策略。

### 3.6 SQLite 与生产客户端-服务器数据库的客观差异

| 维度 | SQLite（标准库 `sqlite3`） | PostgreSQL / MySQL（InnoDB）等生产库 |
| --- | --- | --- |
| 并发写模型 | 数据库级单写锁（WAL 模式可读写并发，仍单写者） | 行级锁 + MVCC 多版本并发控制 |
| 外键约束 | 默认值依构建而定，每条连接须在事务外显式启用并读回 `1` | 默认启用（视表引擎，如 InnoDB） |
| 隔离级别与幻读 | 序列化文件锁语义 | 支持 `READ COMMITTED` / `REPEATABLE READ` 等，存在锁间隙与快照读差异 |
| 连接池与网络故障 | 进程内文件访问，无网络分区与连接池超时 | 存在网络断连、连接池耗尽、死锁重试等真实运维边界 |

因此：用隔离临时 SQLite 验证原子事务编排逻辑（如本仓库 `PY-DBT-001`）高效且零外部依赖，但上线前针对并发锁竞争、隔离级别、字符集排序规则与迁移脚本，仍必须在目标生产同款数据库上执行独立集成验证。

### 3.7 结构变更走 expand-contract（关联 `PY-DBT-004`）

滚动发布时新旧两个版本会同时在线跑一段时间。改表和新代码同批一步到位，旧实例还在按旧结构读写，当场集体报错。所以结构变更拆三步走，每一步都让新旧代码能共存：

1. **Expand（扩展）**：先加新列、新表、新索引，不删不改旧的。这一步上线后旧代码照常跑，新代码可以开始双写或读新结构；
2. **迁移数据**：回填存量数据，核对新旧两边对得上。回填要分批、能重跑，别一条大 `UPDATE` 把表锁死；
3. **Contract（收缩）**：确认旧版本全部下线、新结构稳定之后，再删旧列、收紧约束。这一步往往隔一到两次发布。

回滚也要提前想：expand 阶段加的东西留着无害，回滚代码即可；contract 删掉的就回不来了，所以收缩前先确认备份和向前修复的路径（写修复脚本往前走，而不是指望把删掉的列变回来）。赶时间的变更可以压缩步骤，但要清楚自己在赌什么——赌发布窗口里没有旧实例在跑。

---

## 4. 实战案例：写入订单主表后第二条明细失败的原子回滚

对应 [PY-DBT-001](../rules/PY-DBT-001.md)，正反例对照如下：

- **反例源码**：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py) 中的 `save_replenishment_order_partial_commit` 插入订单主记录后立刻 `conn.commit()`，随后逐条插入明细并提交。当第 2 条明细箱数为 `0` 触发 `CHECK (boxes > 0)` 约束失败时，独立连接重新查询数据库仍能读到**残留的订单主记录与第 1 条明细**（半完成脏数据）！
- **正例源码**：[`examples/patterns/sqlite_transactions.py`](../../examples/patterns/sqlite_transactions.py) 提供完整的原子持久化、外键验证与幂等写入示范——`open_sqlite_foreign_keys_verified` 与 3.12+ 的 `open_sqlite_pep249_with_foreign_keys` 保证在 `in_transaction is False` 时开启外键并读回 `1`；`save_replenishment_order_atomic` 通过 `contextlib.closing` 确保连接释放，在显式 `BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK` 事务边界内一次性写入主表与全部明细；`submit_order_idempotent_sqlite` 先校验并冻结明细，遇到订单号主键冲突时再核对创建人和有序明细（[PY-DBT-002](../rules/PY-DBT-002.md)）。
- **自动化验证**： [`tests/test_rule_py_dbt_001.py`](../../tests/test_rule_py_dbt_001.py)（隔离 SQLite 文件库：提交、回滚、主键冲突、外键开关顺序、同键重放）

同键重放时，拿什么判断「是同一笔」？只比显示出来的样子会出事：库里 SKU 存的是字节串 `b"A"`，打印出来和合法文本 `"b'A'"` 长得一模一样，按字符串比对就放行了；明细箱数存成了 `REAL 1.5`，重放提交 1 箱，粗看也「差不多」。这两种都应拒绝重放、保留原单——比对要比原始值和类型，订单号、创建人、SKU 都保留原文。写测试时同理：另开一条连接直查主表和明细，核对原始值、明细顺序和各字段的 `typeof(...)`，不要拿被测的读取函数算预期，它把类型转错了你也看不出来（[订单流程测试](../../tests/test_order_workflow.py)；校验顺序见 [PY-DBT-002](../rules/PY-DBT-002.md)）。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 参数类型与数据模型字段类型 | mypy `strict = true` | 事务边界划分是否过细、SQLite 外键未开启、连接忘记关闭、测试未用独立连接验证最终持久化状态、N+1 查询与并发竞态 |
| 持久化原子性证明 | 静态工具无法覆盖（[PY-DBT-001](../rules/PY-DBT-001.md) 为 `manual` 覆盖） | 必须依靠真实数据库（本仓隔离 SQLite；生产项目另配目标库集成测试）与独立连接核验 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-DBT-001](../rules/PY-DBT-001.md) · [PY-DBT-002](../rules/PY-DBT-002.md) · [PY-DBT-003](../rules/PY-DBT-003.md) · [PY-DBT-004](../rules/PY-DBT-004.md) · [PY-DBT-005](../rules/PY-DBT-005.md)
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：连接与会话资源所有权。
- [第15章 网络请求与外部调用](./15-networking-and-external-calls.md)：不要将外部网络调用留在事务内。
- [第21章 Web API 与框架实践](./21-web-apis-and-frameworks.md)：Web 请求周期中的 ORM 会话管理与 Django 异步事务限制。

---

## 7. 权威来源

- [Python 3.15 Standard Library — sqlite3 (Transaction control & autocommit)](https://docs.python.org/3.15/library/sqlite3.html#sqlite3-controlling-transactions)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.11 Standard Library — sqlite3](https://docs.python.org/3.11/library/sqlite3.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [SQLite Documentation — PRAGMA `foreign_keys`](https://www.sqlite.org/pragma.html#pragma_foreign_keys) 与 [SQLite Foreign Key Support](https://www.sqlite.org/foreignkeys.html)（`tool-docs`，明确规定事务内修改 `foreign_keys` 为无操作，核验日期：`2026-12-16`）
- [PEP 249 — Python Database API Specification v2.0](https://peps.python.org/pep-0249/)（`pep`，Final，核验日期：`2026-12-16`）
- [SQLAlchemy 2.0 Documentation — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)（`tool-docs`，框架文档核验，同步会话见[独立集成验证](../../integrations/README.md)，异步会话需另验，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 多步关联写入是否处于同一明确事务边界内，避免在子仓储函数中各自提前 `commit()`？
2. `sqlite3` 代码是否既管了事务又通过 `contextlib.closing` / `finally` 关闭了连接，且明确处理了 `3.11` 与 `3.12+` 的事务模式？
3. 持久化回滚测试是否使用**独立连接**重新读取磁盘结果，而非只看原连接或 Mock？
4. 是否存在循环内 N+1 查库、字符串拼接 SQL，或在事务内部发起外部 HTTP 调用与提前改写缓存？
5. 是否错误把 SQLite 单机测试结果当成了 MySQL/PostgreSQL 并发锁与隔离级别的等价证明？

---

## 补充：常用写法与取舍

这章的事故多半不是 SQL 写错，而是用法不对。列表页查 200 个订单、再逐个查关联用户，201 次往返，每次 2 毫秒就是 400 毫秒，还没算数据库被打的那一下；缓存没过期时间，数据错一次就永久错下去，改了库也没用。§3.4、§3.5 已经讲了批量取数和提交后失效缓存，这里补适用范围：后台管理页一次最多几十行、一天开几次，N+1 的代价可以接受，为它写复杂的预取不划算；缓存要带 TTL（加一点随机抖动，避免同一批键同时过期把数据库打穿）和容量上限，余额、库存这类强一致数据干脆别进缓存，省下的那点查询时间不值一次对账事故。

难的不是知道这些，而是评审时逐项对一遍、别靠自觉。

相关正式规则：[PY-DBT-003](../rules/PY-DBT-003.md)、[PY-DBT-004](../rules/PY-DBT-004.md)、[PY-DBT-005](../rules/PY-DBT-005.md)。
