# PY-ASY-001 异步任务被取消时必须完成必要资源清理并允许取消向上传播

## 规则元数据

```toml
id = "PY-ASY-001"
title_zh = "异步任务被取消时必须完成必要资源清理并允许取消向上传播"
title_en = "Complete Necessary Cleanup and Propagate Cancellation When Async Tasks Are Cancelled"
level = "mandatory"
level_zh = "强制"
chapter_number = 14
chapter_zh = "第14章 异步编程与结构化并发"
chapter_en = "Chapter 14 · Async Programming and Structured Concurrency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "适用于 Python 3.11 至 3.15 下所有运行在 `asyncio` 事件循环、`asyncio.TaskGroup` 或 `asyncio.timeout` 内的协程与异步资源管理逻辑。"
applicability_en = "Applies across Python 3.11–3.15 to coroutines and async resource handlers executing under `asyncio`, `asyncio.TaskGroup`, or `asyncio.timeout`."
summary_en = "Release acquired resources in `finally` or `async with` when an async task is cancelled, and always re-raise `asyncio.CancelledError` instead of swallowing it so task state, `asyncio.timeout`, and `TaskGroup` structured concurrency stay consistent."
verified_date = "2026-12-18"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "Ruff 与 mypy 无法验证异步协程在被取消时是否真正释放了资源槽位，也无法可靠阻止通过返回默认值或宽泛 `except BaseException:` 静默吞掉 `asyncio.CancelledError`。",
  "异步取消行为与 `TaskGroup` 联动必须依赖基于确定性同步原语（如 `asyncio.Event`）的真实事件循环测试验证。",
]
not_covered_en = [
  "Neither Ruff nor mypy verifies that async coroutines release acquired resources on cancellation or refrain from swallowing `asyncio.CancelledError` via fallback returns.",
  "Cancellation propagation and `TaskGroup` interaction must be verified with deterministic event-loop tests using primitives such as `asyncio.Event`.",
]

[[examples.compliant]]
path = "examples/patterns/async_cancellation.py"
symbol = "run_cancellable_batch_step"
description_zh = "获取资源槽位并经 `asyncio.Event` 确定性等待；取消时在 `finally` 释放资源并原样重新抛出 `asyncio.CancelledError`。"
description_en = "Acquires a tracked slot, waits deterministically via `asyncio.Event`, releases the slot in `finally`, and re-raises `asyncio.CancelledError`."

[[examples.violations]]
path = "fixtures/counterexamples/stage2_rule_gaps.py"
symbol = "run_swallowing_cancellation"
description_zh = "捕获 `asyncio.CancelledError` 后返回降级字符串而未重新抛出，导致任务错误呈现为正常完成（`task.cancelled() is False`）。"
description_en = "Catches `asyncio.CancelledError` and returns a fallback string without re-raising, causing the task to report `task.cancelled() is False`."

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_compliant_cancellation_runs_cleanup_and_propagates_cancelled_error"
description_zh = "确定性验证任务进入等待后取消：资源清理被执行、`active_slots == 0` 且 `CancelledError` 正确传播。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_compliant_task_group_cancels_sibling_cleanly_on_error"
description_zh = "验证 `asyncio.TaskGroup` 兄弟任务失败时，等待任务被干净取消、释放资源且无遗留任务。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_compliant_normal_completion_path_succeeds_and_releases_slot"
description_zh = "验证无取消的正常完成路径返回预期结果并释放资源。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_counterexample_swallowing_cancellation_hides_cancelled_state"
description_zh = "对比验证吞掉 `CancelledError` 的反例破坏 `task.cancelled()` 状态。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_a3_swallowing_cancellation_inside_task_group_still_exits_but_distorts_state"
description_zh = "验证反例在 TaskGroup 兄弟失败时虽能退出并抛出 ExceptionGroup，但被吞取消的子任务错误表现为正常返回（`cancelled() == False`）。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_a3_cancelling_single_task_in_task_group_lets_sibling_finish"
description_zh = "验证单独取消 TaskGroup 中的一个子任务不会误取消正常兄弟任务。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_a3_swallowing_cancellation_distorts_asyncio_timeout_contract"
description_zh = "验证吞掉取消会破坏 `asyncio.timeout` 契约，使调用方收到降级返回值而非 `TimeoutError`。"

[[tests]]
path = "tests/test_rule_py_asy_001.py"
symbol = "test_timeout_cancels_started_child_releases_slot_and_allows_reuse"
description_zh = "超时取消正在等待的子任务，验证槽位释放并可再次使用。"

[[sources]]
title = "Python 3.15 Standard Library — asyncio Coroutines and Tasks (Task Cancellation & TaskGroup)"
url = "https://docs.python.org/3.15/library/asyncio-task.html#task-cancellation"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "官方明确指出 `TaskGroup` 与 `asyncio.timeout` 内部依赖取消机制，吞掉 `CancelledError` 会破坏结构化并发正确性。"

[[sources]]
title = "Python 3.11 Standard Library — asyncio Coroutines and Tasks"
url = "https://docs.python.org/3.11/library/asyncio-task.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-16"
note_zh = "确认 Python 3.11 引入 `TaskGroup` 与 `timeout` 并沿用 `CancelledError` 继承自 `BaseException` 的传播语义。"
[agent]
priority = 1
trigger_terms = ["PY-ASY-001", "异步任务被取消时必须完成必要资源清理并允许取消向上传播", "第14章 异步编程与结构化并发", "任务取消", "取消传播", "CancelledError", "取消清理", "异步资源清理", "取消异步任务", "异步取消", "任务被取消", "取消释放资源", "取消路径", "处理取消", "并发取消", "流式取消", "取消生成", "取消流式", "stream cancellation", "cancel streaming", "取消了没清理", "别吞取消信号", "取消后收尾", "取消信号被吞了", "cancellation cleanup", "asyncio.shield", "取消后资源没释放"]
preflight_zh = ["列出任务父子关系、取消传播路径和每项资源的释放责任。", "设计取消、正常完成和清理失败时的预期状态。"]
required_evidence_zh = ["运行隔离验证，注入取消并核对任务、连接、文件和锁的最终状态。", "验证取消仍向上传播且清理异常不会吞掉原始取消。"]
stop_conditions_zh = ["资源释放责任或取消语义不清时停止修改。", "只测正常完成而未覆盖取消路径时不得宣称通过。"]
human_decision_zh = ["需要改变取消传播、重试或资源生命周期契约时由负责人裁决。"]
```

---

## 规则正文

**【强制】** 运行在 `asyncio` 事件循环中的协程在等待点收到取消信号（`asyncio.CancelledError`）时，**必须**通过 `try...finally` 或 `async with` 完成已申请资源的必要释放，并让 `asyncio.CancelledError` 继续向上传播，**严禁**在业务协程中吞掉 `CancelledError` 并伪装为正常返回。

具体要求：

1. **资源释放放进 `finally` / `async with`**：保证正常完成、业务异常与任务取消三条路径都能确定归还连接、信号量、文件句柄或内存槽位；
2. **捕获 `CancelledError` 时末尾必须 `raise`**：仅当需要在取消路径额外记录取消事件或触发补偿回滚时才显式编写 `except asyncio.CancelledError:`，且处理完毕必须原样重新抛出 `raise`；
3. **测试取消行为应确定性同步**：编写异步取消测试时，使用 `asyncio.Event` 等确定性握手原语确认任务确实已进入预期等待点后再调用 `task.cancel()`，避免依赖脆弱的 `asyncio.sleep(...)` 竞态时序。

---

## 设计理由

1. **`TaskGroup`、`asyncio.timeout()` 与任务生命周期依赖取消传播语义**：Python 官方 `asyncio` 文档（3.11 与 3.15）明确说明，`asyncio.TaskGroup` 联动取消、`asyncio.timeout()` 超时转换与服务优雅停机均依赖 `CancelledError` 正常传播。吞掉 `CancelledError` 并返回普通值时，**并不会在所有场景下立刻导致 `TaskGroup` 必然卡死**（例如单次吞掉后立即返回的协程仍会让 `TaskGroup` 退出并抛出兄弟任务的 `ExceptionGroup`），但它会导致三类严重失真：（a）任务状态错误（`task.cancelled()` 变为 `False`，调用方误以为任务正常完成）；（b）`asyncio.timeout()` 语义被破坏（超时触发后返回降级值而非 `TimeoutError`）；（c）若协程在循环中反复吞掉取消并继续等待，则会演变为真正的无法及时终止与停机卡死。
2. **资源泄漏比单次取消更致命**：当一个已占用连接池槽位、临时锁或流句柄的协程在 `await` 处被取消时，若清理代码未放在 `finally` 或 `async with` 中，每次超时/取消都会永久泄漏一个槽位，最终拖垮整个服务。
3. **任务组的失败与取消**。`except Exception` 不捕获 `CancelledError`。单个子任务取消不会自动取消健康的兄弟任务。普通未处理错误可汇入异常组。子任务直接抛出 `KeyboardInterrupt` 或 `SystemExit` 时，`TaskGroup` 会取消并等待其他任务，随后重新抛出原特殊异常。

---

## 违规反例

源码位置：[`fixtures/counterexamples/stage2_rule_gaps.py`](../../fixtures/counterexamples/stage2_rule_gaps.py)（函数 `run_swallowing_cancellation`）。虽然 `finally` 释放了槽位，但 `except asyncio.CancelledError:` 返回了 `"swallowed:..."` 而未重新抛出，导致调用方无法感知取消，且 `task.cancelled()` 错误返回 `False`。

<!-- sync-code: fixtures/counterexamples/stage2_rule_gaps.py#run_swallowing_cancellation -->
```python
async def run_swallowing_cancellation(
    step_id: str,
    tracker: ResourceTracker,
    started_event: asyncio.Event,
    release_event: asyncio.Event,
) -> str:
    """Counterexample for PY-ASY-001: catches ``CancelledError`` without re-raising.

    Returning a fallback string suppresses cancellation so callers observe a
    normal completed task (``task.cancelled() is False``) and structured
    concurrency primitives cannot rely on cancellation propagation.
    """
    tracker.acquire(step_id)
    try:
        started_event.set()
        await release_event.wait()
        return f"done:{step_id}"
    except asyncio.CancelledError:
        tracker.events.append(f"swallowed:{step_id}")
        return f"swallowed:{step_id}"
    finally:
        tracker.release(step_id)
```

---

## 合规正例

源码位置：[`examples/patterns/async_cancellation.py`](../../examples/patterns/async_cancellation.py)（函数 `run_cancellable_batch_step`）。取消发生时记录取消事件、原样 `raise` 传播，并通过 `finally` 确定释放资源槽位。

<!-- sync-code: examples/patterns/async_cancellation.py#run_cancellable_batch_step -->
```python
async def run_cancellable_batch_step(
    step_id: str,
    tracker: ResourceTracker,
    started_event: asyncio.Event,
    release_event: asyncio.Event,
) -> str:
    """Acquire a tracked slot, wait deterministically, clean up, and propagate cancel.

    Ref: PY-ASY-001. Signals ``started_event`` once actively waiting on
    ``release_event``, releases the resource in ``finally``, and re-raises
    ``asyncio.CancelledError`` so callers and ``TaskGroup`` observe cancellation.
    """
    tracker.acquire(step_id)
    try:
        started_event.set()
        await release_event.wait()
        tracker.events.append(f"complete:{step_id}")
        return f"done:{step_id}"
    except asyncio.CancelledError:
        tracker.events.append(f"cancelled:{step_id}")
        raise
    finally:
        tracker.release(step_id)
```

---

## 适用边界与例外

1. **调度方收尾**。可以接收自己取消的子任务的取消结果，但必须让调度方自身收到的取消继续传播。`Task.cancelling()` 表示尚未抵消的取消请求数，不能证明来源。收尾时可用 `await asyncio.gather(worker, return_exceptions=True)` 并逐项检查结果，调用方自身被取消时仍向上传播。
2. **`asyncio.timeout()` 的边界转换**：`async with asyncio.timeout(5.0):` 内部会先向块内注入 `CancelledError`，待块内传播出该上下文边界后，由 `timeout` 管理器自身将其转换为 `TimeoutError`（前提恰恰是块内协程没有提前吞掉 `CancelledError`！）。
3. **清理阶段本身包含异步 `await`**：若 `finally` 中的资源关闭（如发送网络关闭帧）需要 `await`，必须设定有界超时防止清理挂死，避免无界阻塞停机。

---

## 检查工具与覆盖边界

- **工具映射**：无完整自动化静态检查器替代（`coverage = "manual"`，`requires_human_review = true`）。
- **明确边界**：`run_swallowing_cancellation` 通过 Ruff 与严格 mypy 零告警，证明静态检查不能替代真实的事件循环取消测试与人工评审。

---

## 对应自动化测试

- [`test_timeout_cancels_started_child_releases_slot_and_allows_reuse`](../../tests/test_rule_py_asy_001.py) 超时取消正在等待的子任务，验证槽位释放并可再次使用。

- [`tests/test_rule_py_asy_001.py`](../../tests/test_rule_py_asy_001.py)：使用标准库 `asyncio.run`、`asyncio.Event` 与有界 `asyncio.timeout(5.0)` 覆盖确定性取消清理与传播、`asyncio.TaskGroup` 兄弟失败联动取消、单独取消单个子任务不影响兄弟任务、反例在 `TaskGroup` 与 `asyncio.timeout` 中的状态与超时语义失真对照，全程无 `sleep` 竞态依赖。

---

## 权威来源

- [Python 3.15 Standard Library — Task Cancellation & TaskGroup](https://docs.python.org/3.15/library/asyncio-task.html#task-cancellation)（`python-stdlib-docs`，核验日期：`2026-12-16`）
- [Python 3.11 Standard Library — asyncio Coroutines and Tasks](https://docs.python.org/3.11/library/asyncio-task.html)（`python-stdlib-docs`，核验日期：`2026-12-16`）
