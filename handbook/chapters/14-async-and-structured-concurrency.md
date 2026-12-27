# 第14章 异步编程与结构化并发

> **本章关联正式规则**：
> - [PY-ASY-001 异步任务被取消时必须完成必要资源清理并允许取消向上传播](../rules/PY-ASY-001.md)（【强制】，已配套可执行正反例与确定性 `asyncio` 行为测试）
> - [PY-ASY-002 批量异步并发任务必须施加有界并发与背压限制并确保任务生命周期可控](../rules/PY-ASY-002.md)（【推荐】，已配套有界队列 Worker 正反例与自动化行为测试）

## 1. 本章解决什么工程问题

`asyncio` 通过单线程协作式事件循环支撑高并发 I/O，但也把取消传播、结构化生命周期和阻塞隔离的责任交给了开发者。实战中最常见的五类故障是：

1. **吞掉 `asyncio.CancelledError`**：在宽泛的 `except BaseException:` 或错误编写的 `except asyncio.CancelledError: return None` 里截断取消信号，导致 `asyncio.timeout()` 超时语义失真、任务状态错误报告为“正常完成”（`task.cancelled() == False`）、资源生命周期失控，若位于长循环中更可能导致任务无法及时退出。
2. **在协程里直接调用阻塞 I/O 或重 CPU 计算**：在 `async def` 中调用 `time.sleep()`、同步 `requests.get()` 或同步数据库查询，把整个事件循环线程冻结，所有并发请求一起超时。
3. **“发射后不管”的孤儿任务（Fire-and-Forget）**：调用 `asyncio.create_task(coro)` 却不保存强引用，任务在运行中途被垃圾回收器静默销毁，或者任务抛出的异常无人回收。
4. **用非结构化的 `asyncio.gather` 漏掉异常联动与任务清理**：某个并发子任务已经失败，其余子任务却仍在后台继续运行并写入脏数据，或者 `return_exceptions=True` 把 `CancelledError` 混进普通结果列表中。
5. **无界并发打垮下游或撑爆内存**：对 10 万条记录直接 `TaskGroup` 一次性创建 10 万个并发网络任务，瞬间耗尽文件描述符和下游连接池。

---

## 2. 适用项目与版本条件

- **适用范围**：Python `3.11–3.15` 中基于标准库 `asyncio`（以及异步 Web 框架、异步客户端）的服务与并发任务。
- **关键版本演进（2026-12-16 核验）**：
  - `asyncio.TaskGroup`、`asyncio.timeout()`、`asyncio.timeout_at()` 与 `asyncio.Runner` 均自 **Python 3.11** 起成为标准库正式能力，完全兼容本仓库 `3.11` 通用基线；
  - `asyncio.CancelledError` 自 Python 3.8 起继承自 `BaseException`（而非 `Exception`），常规 `except Exception:` 不会误捕它，但 `except BaseException:` 或裸 `except:` 会；
  - Python `3.14` 增强了 `asyncio` 并发任务调用图自省（如 `python -m asyncio pstree`）及自由线程构建下的多线程多事件循环支持（[Python 3.14 What's New](https://docs.python.org/3.14/whatsnew/3.14.html)）。

---

## 3. 核心工程决策

### 3.1 `coroutine`、`Task`、`Future` 与 `asyncio.run` 边界

- **协程对象（`coroutine`）**：调用 `async def` 仅创建惰性协程对象，必须被 `await` 或包装为 `Task` 才会执行；忘记 `await` 会触发 `RuntimeWarning: coroutine '...' was never awaited`。
- **`Task` 与 `Future`**：业务代码通常直接创建 `Task`（最好经由 `TaskGroup`），一般不需要手写底层 `Future`；若需要协程间确定性协调，优先使用高层同步原语 `asyncio.Event`、`asyncio.Queue`、`asyncio.Lock`、`asyncio.Semaphore`。
- **`asyncio.run(main())` 只放在同步顶层入口**：一次进程运行或单次同步测试只应有一个顶层 `asyncio.run(...)` 边界（或长生命周期复用 `asyncio.Runner`）；不要在已被事件循环驱动的协程内部再次调用 `asyncio.run()`（会立即抛出 `RuntimeError: asyncio.run() cannot be called from a running event loop`）。

### 3.2 保护事件循环：严禁阻塞操作

- 在 `async def` 中**禁止**直接调用 `time.sleep()`、阻塞型 `socket`/`urllib`/`requests`、同步数据库查询或长耗时 CPU 循环；
- 若必须从异步路径调用无法立刻替换的同步阻塞函数，使用 `await asyncio.to_thread(blocking_fn, *args)` 将其显式卸载到线程池（CPU 重任务则结合 `loop.run_in_executor(process_pool, ...)`）。取消等待已经运行的线程工作不能撤回它的副作用，写入型任务还需协作停止或事后核对。

### 3.3 结构化并发：优先 `asyncio.TaskGroup`，认清 `gather` 差异

| 维度 | `asyncio.TaskGroup`（Python 3.11+ 推荐） | `asyncio.gather(*coros)` |
| --- | --- | --- |
| 任务生命周期所有权 | 离开 `async with` 时保证组内所有任务均已完成或取消，杜绝孤儿后台任务 | 默认异常立即向上抛时，其余兄弟任务可能仍在后台悬空运行 |
| 子任务失败时 | 非取消失败触发兄弟取消和等待收尾，随后按异常类型传播。单独取消一个子任务时，其他任务仍可正常完成 | 默认传播首个失败，其他任务可以继续运行。`return_exceptions=True` 需要逐项判断 |
| 取消传播协同 | 兄弟任务失败触发组内取消时，若某任务吞掉 `CancelledError` 并立即返回普通值，`TaskGroup` 仍可收敛并抛出 `ExceptionGroup`，但该任务被误判为 `cancelled() == False`；若吞掉取消后继续停在循环内，则会拖慢或阻塞组退出 | 同样依赖子任务不吞 `CancelledError` |

若允许各分支独立完成，可用 `asyncio.gather(..., return_exceptions=True)`。对返回列表逐项处理。先识别并传播 `asyncio.CancelledError`，再按业务策略处理 `Exception`，对其余 `BaseException` 重新抛出，最后才接受普通返回值。`ValueError` 同时属于两个异常基类，先拦 `BaseException` 会让业务分支失效。外层 `gather` 自身被取消时，取消仍向未完成的分支传播。

`TaskGroup` 仅聚合普通异常时抛出 `ExceptionGroup`。混有其他非取消的基类异常时可抛出 `BaseExceptionGroup`。`KeyboardInterrupt` 与 `SystemExit` 是特例，组会等待其他任务收尾后原样重抛。参见 [Python 3.11](https://docs.python.org/3.11/library/asyncio-task.html#task-groups) 和 [3.15](https://docs.python.org/3.15/library/asyncio-task.html#task-groups)（2026-12-17 核验）。

### 3.4 取消传播、超时与资源清理（关联 `PY-ASY-001`）

这是 Python 异步工程最核心的红线之一（详见正式规则 **[PY-ASY-001](../rules/PY-ASY-001.md)**）：

1. **资源清理放进 `try...finally` 或 `async with`**：当任务被取消时，挂起点的 `await` 会抛出 `asyncio.CancelledError`，控制流会正常穿过 `finally` 与 `__aexit__` 执行清理。
2. **捕获 `CancelledError` 后必须重新抛出**：仅当需要在取消时执行取消专属回滚/指标登记时，才写 `except asyncio.CancelledError:`，且**末尾必须 `raise`**，使 `task.cancelled()` 真实为 `True`，并让外层 `asyncio.timeout()`（依赖捕获 `CancelledError` 转为 `TimeoutError`）和 `TaskGroup` 保持一致的超时与状态语义。
3. **清理代码中的 `await` 也要注意重取消与屏蔽边界**：如果清理阶段本身需要执行简短的异步释放（如刷新关闭协议帧），确保其有明确超时保护，避免无限挂起阻塞停机；仅在极少数必须保证原子完成底层协议握手的场景才审慎评估 `asyncio.shield()`，且不得用来永久吞掉取消。
4. **超时控制首选 `async with asyncio.timeout(seconds):`**（Python 3.11+）：比旧式 `asyncio.wait_for` 更容易覆盖多步复合操作并清晰表达整段超时预算。

### 3.5 有界并发、背压与任务强引用

1. **认清 `Semaphore` 与有界任务创建的区别（关联 [PY-ASY-002](../rules/PY-ASY-002.md)）**：
   - `asyncio.Semaphore(max_concurrency)` 只限制**同时进入临界区的并发度**，**不能自动限制已创建的 `Task` 对象总数**——若对 100 万条记录直接一次性 `create_task()` 再在协程里 `async with sem:`，100 万个 `Task` 和待处理载荷仍会瞬间占满内存！
   - 固定工作池配合有界队列。队列满时生产者等待，消费者单独取消时由监督逻辑中止整批并解除阻塞。外层取消继续传播，普通失败交给任务组聚合。退出前等待全部自建任务结束。成功时逐项保序，留存全部结果仍需 O(N) 空间。
2. **为后台任务指定负责人**。保留强引用，在完成时检查取消状态并取回异常，再移出集合。仅注册 `background_tasks.discard` 会遗漏失败。停机时取消并等待剩余任务，确认资源已归还。

> **实测依据** [PY-ASY-002](../rules/PY-ASY-002.md) · [`run_bounded_async_batch`](../../examples/patterns/concurrency_and_net.py) · [`run_unbounded_task_fanout`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_asy_002_cancel_or_fault_drains_pool`](../../tests/test_stage3_concurrency_and_net.py)

> **实测依据** [PY-ASY-002](../rules/PY-ASY-002.md) · [`run_bounded_async_batch`](../../examples/patterns/concurrency_and_net.py) · [`run_unbounded_task_fanout`](../../fixtures/counterexamples/stage3_patterns.py) · [`test_py_asy_002_bounded_worker_queue_limits_both_concurrency_and_task_count`](../../tests/test_stage3_concurrency_and_net.py)

### 3.6 异步生成器与异步上下文管理器

- 异步资源管理实现 `__aenter__` / `__aexit__` 或使用 `@contextlib.asynccontextmanager`（动态多资源使用 `contextlib.AsyncExitStack`）；
- 使用异步生成器（`async def gen(): yield ...`）并在循环中提前 `break` 时，应通过 `contextlib.aclosing(gen)`（Python 3.10+）包裹迭代，确保异步生成器的 `finally` 在离开代码块时立刻确定执行，而不延迟到事件循环关闭阶段。

---

## 4. 实战案例：确定性取消等待任务并验证清理与传播

本案例对应正式规则 [PY-ASY-001](../rules/PY-ASY-001.md) 的真实可运行代码（全程使用 `asyncio.Event` 做确定性握手，**零脆弱 `sleep`**）：

- **合规正例**：[`examples/patterns/async_cancellation.py`](../../examples/patterns/async_cancellation.py) 中的 `run_cancellable_batch_step` 获取 `ResourceTracker` 槽位后，触发 `started_event.set()` 通知外部“已进入预期等待状态”，随后等待 `release_event.wait()`。无论正常放行还是中途收到 `task.cancel()`，都在 `try...finally` 中释放资源槽位并记录事件；取消时 `CancelledError` 完整向上传播，`task.cancelled()` 为 `True` 且无未回收孤儿任务。
- **反例源码**：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py) 中的 `run_swallowing_cancellation` 捕获 `asyncio.CancelledError` 后直接返回 `"swallowed"`，导致调用方 `await task` 以为任务“正常完成”且 `task.cancelled()` 错误为 `False`，破坏了上游取消契约。
- **自动化验证**：[`tests/test_rule_py_asy_001.py`](../../tests/test_rule_py_asy_001.py) 使用标准库 `asyncio.run` 与有界 `asyncio.timeout` 保护验证了：（1）任务进入等待后取消并释放 `active_slots == 0`；（2）`CancelledError` 传播与 `asyncio.timeout` 超时语义对比（吞掉取消会破坏超时语义并使 `task.cancelled()` 错误为 `False`）；（3）单个子任务被取消时兄弟任务正常完成；（4）兄弟任务失败时吞掉取消的任务虽不阻止 `TaskGroup` 结束并抛 `ExceptionGroup`，但其返回值与取消状态失真。同时，[`tests/test_stage3_concurrency_and_net.py`](../../tests/test_stage3_concurrency_and_net.py) 验证了 `PY-ASY-002` 的有界队列 Worker 峰值并发严格不超过上限。

---

## 5. 工具覆盖与验证边界

| 检查项 | 自动化工具能力 | 不能覆盖的盲区（需测试与人工评审） |
| --- | --- | --- |
| 协程签名、返回 `Awaitable` / `Coroutine` 匹配 | mypy `strict = true` 静态核对 | 吞掉 `CancelledError`、在协程中调用阻塞库、无界并发洪峰、缺少任务强引用 |
| 取消清理与传播行为 | Ruff 与 mypy 均无法证明完整异步生命周期（[PY-ASY-001](../rules/PY-ASY-001.md) 为 `manual` 覆盖） | 必须依靠基于 `asyncio.Event` 确定性同步的行为测试与代码评审 |

---

## 6. 关联规范与延伸阅读

- **正式规则**：[PY-ASY-001](../rules/PY-ASY-001.md) · [PY-ASY-002](../rules/PY-ASY-002.md)
- **相关规则**：[PY-EXC-001](../rules/PY-EXC-001.md)（`BaseException` 与 `ExceptionGroup` 边界）
- [第10章 日志、上下文与资源生命周期](./10-logging-context-and-resources.md)：`contextvars` 与 `AsyncExitStack`。
- [第15章 网络请求与外部调用](./15-networking-and-external-calls.md)：异步 HTTP 客户端连接池释放与超时预算。
- [第21章 Web API 与框架实践](./21-web-apis-and-frameworks.md)：FastAPI `async def` vs `def` 与 Django 异步视图边界。

---

## 7. 权威来源

- [concurrent.futures.Future.cancel](https://docs.python.org/3.11/library/concurrent.futures.html#concurrent.futures.Future.cancel)（官方文档，2026-12-18 核验）

- [Python 3.15 asyncio.Queue](https://docs.python.org/3.15/library/asyncio-queue.html)（2026-12-17 核验）
- [Python 3.15 Standard Library — Coroutines and Tasks (`TaskGroup`, `timeout`, Task Cancellation)](https://docs.python.org/3.15/library/asyncio-task.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.11 Standard Library — Coroutines and Tasks](https://docs.python.org/3.11/library/asyncio-task.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — Synchronization Primitives (`Event`, `Semaphore`)](https://docs.python.org/3.15/library/asyncio-sync.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.15 Standard Library — contextlib (`aclosing`, `AsyncExitStack`)](https://docs.python.org/3.15/library/contextlib.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）

---

## 8. 代码评审要点

1. 是否存在任何捕获 `asyncio.CancelledError` 或 `BaseException` 后未重新 `raise` 的代码？
2. `async def` 函数中是否直接调用了 `time.sleep`、同步 HTTP/DB 客户端或长耗时阻塞文件/CPU 操作？
3. 并发子任务是否优先通过 `asyncio.TaskGroup` 管理；使用 `create_task` 时是否保存了强引用并在停机时收尾？
4. 批量并发请求是否通过 `Semaphore` 或有界 `Queue` 限制了并发上限？
5. 异步测试是否使用了 `asyncio.Event` 等确定性同步，而非靠随意 `asyncio.sleep(0.1)` 碰运气？

---

## 补充：常用写法与取舍

异步超时和外部取消混为一谈，会出两种事故。把取消当超时吞掉，服务关停时任务死活不退，最后被编排系统强杀，正在写的事务烂在半路；把超时当取消往上报，又会误报故障、触发不必要的告警。用 `asyncio.timeout`（3.11+）设期限：`TimeoutError` 是自己定的闹钟响了，可以按业务处理；`CancelledError` 是调用方喊停，必须向上传播，清理完资源就放行。

预算要逐层递减。外层总共给 3 秒，内层重试三次、每次 2 秒，账根本对不上——要么外层先超时、内层还在白跑，要么为了等内层把外层拖过网关时限。超时设太紧也有反作用：系统一抖动就大批超时、一起重试，把下游压得更死。所以超时值要跟下游的实际延迟分布对齐，而不是拍个整数。`shield` 这类保命手段只留给「取消了会留烂摊子」的那一小段，别拿它包住整个请求。

相关正式规则：[PY-ASY-003](../rules/PY-ASY-003.md)。
