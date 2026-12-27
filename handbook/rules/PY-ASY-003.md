# PY-ASY-003 异步超时应用 asyncio.timeout 并区分超时与外部取消

## 规则元数据

```toml
id = "PY-ASY-003"
title_zh = "异步超时应用 asyncio.timeout 并区分超时与外部取消"
title_en = "Use asyncio.timeout for Async Deadlines and Distinguish Timeout from External Cancellation"
level = "recommended"
level_zh = "推荐"
chapter_number = 14
chapter_zh = "第14章 异步编程与结构化并发"
chapter_en = "Chapter 14 · Async Programming and Structured Concurrency"
python_scope = "Python 3.11–3.15"
min_python = "3.11"
max_target_python = "3.15"
applicability_zh = "Python 3.11+ 的异步调用设期限时；无期限长连接靠心跳和空闲超时，不套总期限。"
applicability_en = "Setting deadlines on async calls on Python 3.11+; indefinite long connections use heartbeats and idle timeouts, not a total deadline."
summary_en = "Wrap awaits with asyncio.timeout; use timeout.expired() or a dedicated exception to tell your own deadline from an inner TimeoutError, and let external cancellation propagate."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "工具分不清捕获的 CancelledError 是自家超时还是外部取消，超时预算逐层怎么分也要人算。",
]
not_covered_en = [
  "Tools cannot tell whether a caught CancelledError is your own timeout or external cancellation, nor how budgets nest.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "fetch_with_deadline"
description_zh = "fetch_with_deadline 用 asyncio.timeout 包住等待，自家期限到抛 DeadlineExceededError，内部的 TimeoutError 和外部取消都原样传播。"
description_en = "fetch_with_deadline wraps the wait in asyncio.timeout; its own expiry raises DeadlineExceededError while inner TimeoutError and external cancellation propagate untouched."

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "nested_deadline_budget"
description_zh = "内层预算逐层递减，串行求和、并行取最慢，外层留余量。"
description_en = "Inner budgets must fit inside the outer one."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "fetch_no_deadline_unsafe"
description_zh = "fetch_no_deadline_unsafe 干等对方返回，对端卡住这边就无限挂着，关停也关不掉。"
description_en = "fetch_no_deadline_unsafe waits forever on a stuck peer, hanging shutdown along with it."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "inner_budget_unsafe"
description_zh = "每个内层都拿满外层预算，必然先耗光。"
description_en = "Counterexample for PY-ASY-003: each inner gets the whole budget."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_asy_003_timeout_distinguished"
description_zh = "快任务正常返回、慢任务触发 DeadlineExceededError、内部 TimeoutError 不被冒名、外部取消仍是 CancelledError。"

[[sources]]
title = "Python Standard Library — asyncio.timeout"
url = "https://docs.python.org/3/library/asyncio-task.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "asyncio.timeout 文档（3.11+）：期限到时把 CancelledError 转成 TimeoutError，Timeout 对象提供 expired() 判断是否已过期。"
[agent]
priority = 2
trigger_terms = ["第14章 异步编程与结构化并发", "PY-ASY-003", "异步超时应用 asyncio.timeout 并区分超时与外部取消", "asyncio.timeout", "异步超时", "wait_for", "超时取消区分", "超时还是被取消", "超时别当取消", "asyncio.TimeoutError", "超时异常分不清", "timed out or cancelled", "区分超时和取消"]
preflight_zh = ["先算超时预算怎么逐层分：串行内层按耗时求和、并行按最慢的一个留余量，别让内层耗光外层。", "分清哪类是自家期限、哪类是调用方取消，后者必须向上传播不能吞成超时处理。"]
required_evidence_zh = ["超时、外部取消、正常完成三个测试用例各有断言，取消没有被误报成超时。", "关停时正在等的任务能被取消干净，服务关得掉。"]
stop_conditions_zh = ["下游本身没有期限概念、超时后请求在对方还会继续执行且有副作用时停下，先谈幂等和取消语义。"]
human_decision_zh = ["各层期限定多少、超时后重试还是直接失败，由负责人结合用户可等时长拍板。"]
```

---

## 规则正文

**【推荐】** 异步超时应用 asyncio.timeout 并区分超时与外部取消。

1. 异步操作设期限用 `async with asyncio.timeout(...)`（3.11+），不用手写竞速任务拼超时。
2. 捕获时别只看异常类型：被等待的代码自己也可能抛 `TimeoutError`，光凭类型分不清是不是自家期限到了。用 `timeout.expired()` 核对，或像正例那样把自家期限转成专用异常（如 `DeadlineExceededError`）；`CancelledError` 是调用方取消，必须向上传播（见 PY-ASY-001），不吞成超时处理。
3. 超时预算逐层递减：外层期限要留足内层预算：串行内层按耗时求和，并行子任务按最慢的一个算留余量，不让内层先把外层耗光。

---

## 设计理由

1. 把取消误当超时会吞掉关停信号，服务关不掉；把超时误当取消会误报故障。
2. `asyncio.timeout` 是上下文管理器，不用为超时再包一层任务；`expired()` 还能帮你确认到底是不是自家期限。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `fetch_no_deadline_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#fetch_no_deadline_unsafe -->
```python
async def fetch_no_deadline_unsafe(coro: Awaitable[int]) -> int:
    """Counterexample for PY-ASY-003: waits forever on a stuck peer."""
    return await coro
```

<!-- sync-code: fixtures/counterexamples/extended_rules.py#inner_budget_unsafe -->
```python
def inner_budget_unsafe(outer_seconds: float, inner_count: int) -> list[float]:
    """Counterexample for PY-ASY-003: each inner gets the whole budget."""
    return [outer_seconds] * inner_count
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `fetch_with_deadline`）。

<!-- sync-code: examples/patterns/extended_rules.py#fetch_with_deadline -->
```python
async def fetch_with_deadline(coro: Awaitable[int], seconds: float) -> int:
    """Await with a deadline; cancellation still propagates. Ref: PY-ASY-003.

    A bare ``TimeoutError`` does not prove our deadline fired: the awaited
    code may raise one itself. ``timeout.expired()`` tells the two apart,
    so only an actually-expired deadline becomes DeadlineExceededError;
    an inner TimeoutError and external CancelledError pass through as-is.
    """
    if isinstance(seconds, bool) or not math.isfinite(seconds) or seconds < 0:
        close = getattr(coro, "close", None)
        if callable(close):
            close()
        raise ValueError("seconds must be a finite, non-negative number")
    timeout = asyncio.timeout(seconds)
    try:
        async with timeout:
            return await coro
    except TimeoutError as exc:
        if timeout.expired():
            raise DeadlineExceededError(f"deadline of {seconds}s exceeded") from exc
        raise
```

<!-- sync-code: examples/patterns/extended_rules.py#nested_deadline_budget -->
```python
def nested_deadline_budget(
    outer_seconds: float, inner_seconds: Sequence[float], *, parallel: bool
) -> float:
    """Inner budgets must fit inside the outer one. Ref: PY-ASY-003.

    Serial inners add up; parallel inners cost the slowest one. Either
    way the outer deadline keeps the remainder as headroom, and an
    inner plan that already exceeds it is rejected up front.
    """
    if outer_seconds <= 0 or any(s <= 0 for s in inner_seconds):
        raise ValueError("budgets must be positive")
    needed = max(inner_seconds, default=0.0) if parallel else sum(inner_seconds)
    if needed >= outer_seconds:
        raise ValueError("inner budgets leave no headroom inside the outer deadline")
    return outer_seconds - needed
```

---

## 适用边界与例外

1. 低于 3.11 的环境不在本条作用域内；确需 `wait_for` 时另行核对取消语义差异。
2. 无期限的长连接靠心跳与空闲超时管理，不套总期限。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。工具分不清捕获的 CancelledError 是自家超时还是外部取消，超时预算逐层怎么分也要人算。不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_asy_003_timeout_distinguished`：快任务正常返回、慢任务触发 DeadlineExceededError、内部 TimeoutError 不被冒名、外部取消仍是 CancelledError。

---

## 权威来源

- [Python Standard Library — asyncio.timeout](https://docs.python.org/3/library/asyncio-task.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
