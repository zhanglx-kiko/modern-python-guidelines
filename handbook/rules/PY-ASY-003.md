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
applicability_zh = "适用于 Python 3.11 至 3.15 通用工程场景，例外见适用边界与例外。"
applicability_en = "Applies across Python 3.11–3.15 general engineering scenarios; see exceptions."
summary_en = "Wrap awaits with asyncio.timeout; TimeoutError means deadline, CancelledError means caller cancelled—handle differently."
verified_date = "2026-12-27"

[automation]
coverage = "manual"
requires_human_review = true
not_covered_zh = [
  "静态检查无法完整判定本规则的业务语义，须配合行为测试与人工评审。",
]
not_covered_en = [
  "Static checks cannot fully judge this rule's semantics; behavior tests and human review are required.",
]

[[examples.compliant]]
path = "examples/patterns/extended_rules.py"
symbol = "fetch_with_deadline"
description_zh = "合规实现，见合规正例。"
description_en = "Compliant implementation; see the compliant example."

[[examples.violations]]
path = "fixtures/counterexamples/extended_rules.py"
symbol = "fetch_no_deadline_unsafe"
description_zh = "对照反例，见违规反例。"
description_en = "Counterexample; see the violation example."

[[tests]]
path = "tests/test_extended_rules.py"
symbol = "test_py_asy_003_timeout_distinguished"
description_zh = "行为测试覆盖合规路径与反例差异。"

[[sources]]
title = "Python Standard Library — asyncio.timeout"
url = "https://docs.python.org/3/library/asyncio-task.html"
kind = "python-stdlib-docs"
verified_date = "2026-12-27"
note_zh = "核验本规则所依据的标准库行为与安全边界。"
[agent]
priority = 2
trigger_terms = ["PY-ASY-003", "异步超时应用 asyncio.timeout 并区分超时与外部取消", "第14章 异步编程与结构化并发", "asyncio.timeout", "异步超时", "wait_for", "超时取消区分", "超时还是被取消", "超时别当取消", "asyncio.TimeoutError", "超时异常分不清", "timed out or cancelled", "区分超时和取消"]
preflight_zh = ["确认任务是否落入本规则适用范围与例外。", "核对现有实现与契约，再决定改法。"]
required_evidence_zh = ["运行对应行为测试并核对结果。", "评审时逐项对照规则正文与例外。"]
stop_conditions_zh = ["适用范围或例外前提不清时停止并请人裁决。"]
human_decision_zh = ["需要偏离本规则或改变对外契约时由负责人裁决。"]
```

---

## 规则正文

**【推荐】** 异步超时应用 asyncio.timeout 并区分超时与外部取消。

1. 异步操作设期限用 `async with asyncio.timeout(...)`（3.11+），不用手写竞速任务拼超时。
2. 捕获时区分：`TimeoutError` 是自己设的期限到了；`CancelledError` 是调用方取消，必须向上传播（见 PY-ASY-001），不吞成超时处理。
3. 超时预算逐层递减：外层期限要留足内层预算：串行内层按耗时求和，并行子任务按最慢的一个算留余量，不让内层先把外层耗光。

---

## 设计理由

1. 把取消误当超时会吞掉关停信号，服务关不掉；把超时误当取消会误报故障。
2. `asyncio.timeout` 与结构化并发配合干净，比 `wait_for` 包任务少一层竞态。

---

## 违规反例

对照反例：[`fixtures/counterexamples/extended_rules.py`](../../fixtures/counterexamples/extended_rules.py)（函数 `fetch_no_deadline_unsafe`）。

<!-- sync-code: fixtures/counterexamples/extended_rules.py#fetch_no_deadline_unsafe -->
```python
async def fetch_no_deadline_unsafe(coro: Awaitable[int]) -> int:
    """Counterexample for PY-ASY-003: waits forever on a stuck peer."""
    return await coro
```

---

## 合规正例

合规实现：[`examples/patterns/extended_rules.py`](../../examples/patterns/extended_rules.py)（函数 `fetch_with_deadline`）。

<!-- sync-code: examples/patterns/extended_rules.py#fetch_with_deadline -->
```python
async def fetch_with_deadline(coro: Awaitable[int], seconds: float) -> int:
    """Await with a deadline; cancellation still propagates. Ref: PY-ASY-003."""
    async with asyncio.timeout(seconds):
        return await coro
```

---

## 适用边界与例外

1. 低于 3.11 的环境不在本条作用域内；确需 `wait_for` 时另行核对取消语义差异。
2. 无期限的长连接靠心跳与空闲超时管理，不套总期限。

---

## 检查工具与覆盖边界

- **覆盖程度**：`manual`（人工与测试覆盖）。静态检查无法完整判定本规则语义，须以行为测试与代码评审闭环；不得宣称工具已完整覆盖。

---

## 对应自动化测试

- [`tests/test_extended_rules.py`](../../tests/test_extended_rules.py)：`test_py_asy_003_timeout_distinguished` 覆盖合规路径与反例差异。

---

## 权威来源

- [Python Standard Library — asyncio.timeout](https://docs.python.org/3/library/asyncio-task.html)（`python-stdlib-docs`，核验日期：`2026-12-27`）
